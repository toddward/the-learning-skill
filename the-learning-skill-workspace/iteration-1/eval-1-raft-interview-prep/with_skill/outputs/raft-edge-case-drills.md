# Raft Edge-Case Drills

> Purpose: target the specific weakness — freezing on edge cases. The fix is reps under interview-like conditions. Use these in 20-minute blocks. Speak your answer out loud (or write in a notebook). **Don't peek at the cheat sheet until you've finished your answer.**

For each drill: try to answer in 90–180 seconds. Then check against the answer notes. If you got the structure right but missed a detail, note the detail and continue. If you got the structure wrong, redo it after reading the notes.

The format below mirrors how a good architecture interviewer probes: a single concrete scenario, then "what happens, why, what does the client see, what would you do about it."

---

## Drill 1 — The vanishing write

**Scenario:** 5-node Raft cluster (A leader, B–E followers, term 7). Client sends `transfer $500 A→B`. Leader appends to log at index 100, sends AppendEntries. Two followers ack. Leader hasn't yet advanced commitIndex. Leader's process gets SIGKILL'd.

**Your task:** Walk through what happens next. Specifically:
- Is the entry committed? Why or why not?
- Will it eventually apply, or could it be lost?
- What does the client see?
- What's the right client behavior?

<details><summary>Answer notes</summary>

- **Not committed.** Commit requires the leader to have observed majority acks AND advanced commitIndex. SIGKILL'd before that.
- **Either outcome is possible.** The two followers who got the entry plus the leader = 3 nodes have it. If the next election winner is one of the 2 followers who got it (or the dead leader on recovery), the entry is in their log and (eventually) commits via no-op. If the winner is one of the 2 followers who didn't get it, they'll truncate this entry on the others.
- **Client sees a timeout / error.** They had no commit ack.
- **Client must retry to whoever the new leader is, with the same `(clientId, seq)` so the state machine dedups if it happens to apply both copies.**

**Where people freeze**: trying to make the answer deterministic. The right interview move is to say "this is a non-deterministic outcome from the cluster's perspective; the state of that entry is a property of who wins the next election." That's a senior answer.

</details>

---

## Drill 2 — The asymmetric partition

**Scenario:** 5-node cluster (A leader, B–E followers). Network partition: A can send to B,C,D,E but cannot receive their replies. (One-way drop.) This goes on for 30 seconds.

**Your task:**
- What does A perceive? What does it do?
- What do B,C,D,E perceive? What do they do?
- Is the cluster making progress?
- What's the system-wide state at second 30?

<details><summary>Answer notes</summary>

- **A:** keeps trying to send AppendEntries. Never gets acks. Without CheckQuorum, it still "thinks" it's leader and accepts client writes (which never commit because no acks). With CheckQuorum, it steps down after one CheckQuorum interval — much better.
- **B,C,D,E:** they receive heartbeats, so their election timers don't fire... wait, actually they receive AppendEntries (because A→others works), so their election timers DO get reset, which is bad — they don't elect a new leader. **This is the asymmetric partition footgun.** Without leader-side liveness checks, the cluster halts: A is leader but can't commit, no follower starts an election.
- **Progress:** none. Writes are accepted by A but never commit.
- **Mitigation:** CheckQuorum on the leader side (step down if you can't hear back from a majority). Some implementations also have followers check that the leader's log is making progress; if it isn't, treat that as an "effective failure" and elect.

**Where people freeze**: assuming the partition is symmetric. Interviewers love asymmetric partitions because they expose whether you really understand the protocol or just the textbook diagram.

</details>

---

## Drill 3 — The split-brain that almost was

**Scenario:** 5-node cluster (A leader, term 5). Network partitions cleanly: {A, B, C} | {D, E}. Both sides see the partition immediately. 200ms later (after election timeout), what does each side do?

**Your task:**
- {A, B, C} side
- {D, E} side
- Is split-brain possible? Why or why not?

<details><summary>Answer notes</summary>

- **{A, B, C}:** A is still leader. It can still hear from a majority (B, C). It keeps committing. Term stays 5.
- **{D, E}:** election timer fires on D (or E). D becomes candidate, term=6, requests vote from E. E votes for D. D has 2 votes — needs 3. Stuck. Election timer fires again, term=7, repeat. They keep climbing terms forever, no leader.
- **Split-brain impossible:** any leader needs majority votes. {D,E} can't get 3. So at most one term has a leader at a time, and that leader only exists on the majority side.

**Bonus**: when the partition heals, D (or E) sends out a high-term RequestVote. A (term 5) sees a higher term, steps down. New election. But A's log has the most recent committed entries, so the up-to-date rule means A (or B or C) wins the new election. {D,E} get truncated where they diverge from the new leader.

**This is where PreVote earns its keep**: without PreVote, the term churn on the {D,E} side disrupts the (perfectly healthy) {A,B,C} leader at heal time, costing one election round of unavailability. With PreVote, {D,E} never increment term while they have no majority hopes.

</details>

---

## Drill 4 — The dead-on-arrival commit (Figure 8)

**Scenario:** Walk through this:
1. S1 leader in term 2, replicates entry E to itself + S2. Crashes.
2. S5 wins election in term 3 (gets votes from S3, S4). S5 has different entry F at the same index (no E). S5 crashes before replicating F to majority.
3. S1 comes back, wins election in term 4, gets votes from S2, S3, S4. (S1 has E; S5 didn't propagate F to a majority before crashing.)
4. S1 (term 4) replicates E to S3 — now E is on S1, S2, S3 (a majority).

**Your task:**
- Can S1 commit E now? Why is the answer "not without an extra rule"?
- What's the rule? What's the practical fix?

<details><summary>Answer notes</summary>

- **No, S1 cannot just mark E committed.** Suppose S1 marks E committed and then crashes. S5 comes back. S5's last log entry is from term 3 (its F entry). S1, S2, S3 have E from term 2. By the up-to-date rule, S5's last entry (term 3) > everyone else's (term 2). S5 wins election in term 5. S5 overwrites E on S1, S2, S3. **An entry was "committed" then overwritten = safety violation.**
- **The rule: a leader can only mark an entry committed if at least one entry from the leader's OWN current term is also replicated to a majority.** With this rule, when S1 (term 4) replicates E (term 2) to a majority, it cannot commit E unless it also has a term-4 entry on a majority. The interviewer-bait detail: "the most-up-to-date check uses the term of the entry, not the leader's current term — so an old entry replicated to majority isn't safe to commit until it's anchored by a fresh-term entry."
- **Practical fix: the no-op trick.** As soon as a new leader is elected, it immediately appends a no-op entry of its current term and tries to commit it. Once that no-op replicates to a majority, all preceding entries from earlier terms become committed transitively (because a same-term entry has reached a majority).

**Where people freeze**: the same-term commit rule sounds arbitrary until you walk through Figure 8. Be ready to draw the scenario.

</details>

---

## Drill 5 — Snapshot during a tail-lagging follower

**Scenario:** 5-node cluster, leader A. Follower E was offline for an hour. Meanwhile A snapshotted at index 10000 and truncated its log. A's current log is entries 10001–10500. E comes back; its last log entry is index 8000.

**Your task:**
- A sends AppendEntries to E with what `prevLogIndex/prevLogTerm`? What happens?
- What's the resolution path?
- What does the snapshot transfer look like? What state does E end up in?

<details><summary>Answer notes</summary>

- **A's `nextIndex[E]`** likely starts at 10501 (last index + 1). AppendEntries goes with prevLogIndex=10500. E rejects (E doesn't have 10500). A decrements and retries. After many rejections, A's nextIndex[E] approaches 10001. Then A tries prevLogIndex=10000 — but A has truncated index 10000! It has only the snapshot. A switches to **InstallSnapshot RPC** instead.
- **InstallSnapshot**: A streams the snapshot to E (lastIncludedIndex=10000, lastIncludedTerm=X, state machine bytes, cluster config). E:
  1. Replaces its state machine with the snapshot.
  2. Discards its local log (its 8000 entries are obsolete now since they're inside the snapshot).
  3. Sets log start to 10000.
- **Then normal replication resumes**: A sends AppendEntries with prevLogIndex=10000, prevLogTerm=X. E has that as its snapshot boundary — accepts. A sends entries 10001–10500. E catches up.

**Subtleties to mention**: (a) if the snapshot is large, the InstallSnapshot is chunked; (b) E should not apply the snapshot to its state machine and the log entries that are inside the snapshot — pick one (in practice, prefer snapshot since it's a strict prefix); (c) cluster config must come from the snapshot, not from E's stale memory, in case membership changed during E's downtime.

</details>

---

## Drill 6 — Read after write (linearizability)

**Scenario:** Client writes `set k=1` to leader L, gets a commit ack at time T0. At time T0+1ms, the same client reads `k` from a follower F. F replies `k=0`.

**Your task:**
- Is this a Raft bug, or expected behavior?
- Under what conditions would F return the wrong value?
- What are the fixes?

<details><summary>Answer notes</summary>

- **Not a bug — expected.** Raft commits on the leader once a majority acks, but followers learn of the new commitIndex on the *next* AppendEntries, and only apply to their state machine after that. F may simply not have applied the entry yet.
- **Worse case:** F could be partitioned from L and not even know L committed anything new. Or F could think L is leader but actually L just stepped down 50ms ago and a new leader on a different node has already committed entries F knows nothing about.
- **Fixes:**
  - Always read from the leader, using ReadIndex.
  - For follower reads: F asks L for `currentCommitIndex` via a ReadIndex-style exchange, waits for its own apply index ≥ that, then serves. Adds a round-trip but cheap.
  - Or: client-side "read your writes" by tracking the index of its last successful write and refusing to read until it sees `applyIndex ≥ that`.

**Fintech-relevant nuance**: most fintech systems don't allow follower reads at all because the operational complexity (and bug surface) outweighs the read-throughput gain. Be ready to argue that.

</details>

---

## Drill 7 — Membership change disaster

**Scenario:** You operate a 3-node cluster {A, B, C}, A=leader. You want to grow to 5 nodes by adding D, E. A junior engineer writes a config that atomically swaps from {A,B,C} to {A,B,C,D,E}.

**Your task:**
- Construct the failure mode.
- Show how the safe approach (joint consensus or single-server) fixes it.

<details><summary>Answer notes</summary>

- **Failure mode**: nodes apply the config change at slightly different times. Suppose A and B already see config {A,B,C,D,E} (majority of 5 = 3); C still sees {A,B,C} (majority of 3 = 2). At this moment:
  - In old config, {C, B} = 2 of 3 = majority. C could call an election; if it gets B's vote (B sees old config too at this instant), C is leader of the old config.
  - In new config, {A, D, E} = 3 of 5 = majority. They could elect A as leader.
  - **Two leaders in the same term → Election Safety violated.**
- **Joint consensus fix**: introduce intermediate config `C_old,new = {A,B,C} ∪ {A,B,C,D,E}`. Any commit (or election) requires a majority of *both* the old and new sets. Once the joint config is committed, switch to new config alone. The joint phase guarantees no two disjoint majorities exist.
- **Single-server fix (more common)**: change one node at a time. Old={A,B,C}, intermediate={A,B,C,D}, then {A,B,C,D,E}. Majority of {A,B,C} is 2, majority of {A,B,C,D} is 3 — these always overlap by at least one node, so you can't form two disjoint majorities. Repeat to add E.

**etcd's choice**: single-server. Simpler; same safety guarantee for incremental changes.

</details>

---

## Drill 8 — When NOT to use Raft (decision question)

**Scenario:** Your team is designing a new fintech transaction ledger. Someone proposes "we'll just use Raft for everything."

**Your task:**
- What are 3 cases where Raft is the wrong choice?
- What would you suggest instead?

<details><summary>Answer notes</summary>

1. **Adversarial / Byzantine environment** (e.g., cross-organizational consensus, blockchain). Raft assumes nodes are honest. Use PBFT, HotStuff, or a blockchain consensus.
2. **Geographic distribution with high RTT** (cross-region commits at 100+ ms). Each commit is bottlenecked by the slowest node in the majority. Acceptable for low-write rate (config / metadata); for high-throughput payment processing, you want regionally-sharded systems with eventual reconciliation, or Spanner-style multi-Paxos with TrueTime.
3. **Single-leader bottleneck unacceptable** (e.g., a write-throughput requirement that exceeds what one node's fsync/CPU can handle). Solutions: shard the data so each Raft group handles a subset (CockroachDB's per-range Raft), or use a multi-leader / CRDT-based design if your operations are commutative.

Bonus: **"I just need a lock service"** — use a hosted etcd/ZooKeeper rather than building your own.

**Where seniors win this question**: by being decisive. Don't list 8 things weakly. Pick 2–3, explain the failure mode crisply, suggest the alternative.

</details>

---

## How to use these drills (5-day plan)

- **Day 1 (today):** drills 1, 2, 3 — partition behavior. ~30–45 min total.
- **Day 2:** drill 4 (Figure 8) and drill 6 (linearizability). ~30 min.
- **Day 3:** drill 5 (snapshots) and drill 7 (membership). ~30 min.
- **Day 4:** drill 8 + redo whichever you fumbled most on day 1–3. ~30 min.
- **Day 5 (interview eve):** speed run. Cover all 8 drills, ≤ 90 sec each, no peeking. Identify any that still feel shaky → re-read just that section of the cheat sheet. Then sleep.

Speak the answers out loud. The point isn't to write essays — it's to build the muscle of producing a confident, structured response under time pressure. The interview is verbal; train verbally.
