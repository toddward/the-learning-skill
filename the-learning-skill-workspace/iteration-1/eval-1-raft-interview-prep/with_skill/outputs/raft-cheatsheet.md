# Raft Consensus — Interview Cheat Sheet

> Built for a fintech architecture interview. Optimized for what gets asked: edge cases, partition behavior, log replication failure modes, and log compaction.

## The frame (one sentence)

Raft gets a cluster of machines to agree on a single, totally-ordered sequence of state-machine commands — even when machines crash, the network drops messages, or partitions form — **as long as a strict majority can talk to each other**. Everything in Raft falls out of three guarantees: a single leader per term, a log identical-up-to-some-prefix on every node, and entries that are committed once a majority has acked them.

It's deliberately not Byzantine fault tolerant. It assumes nodes are honest but unreliable — they can crash, drop messages, drift their clocks, and partition. They can't lie.

## Core mental model

```mermaid
stateDiagram-v2
    [*] --> Follower
    Follower --> Candidate: election timeout (no heartbeat)
    Candidate --> Leader: wins majority of votes
    Candidate --> Follower: discovers higher term OR sees valid leader
    Candidate --> Candidate: split vote, election timeout fires again
    Leader --> Follower: discovers higher term OR loses quorum (CheckQuorum)
```

```mermaid
sequenceDiagram
    participant C as Client
    participant L as Leader (term T)
    participant F1 as Follower
    participant F2 as Follower
    C->>L: cmd "X"
    L->>L: append to local log @ idx N (uncommitted)
    par
      L->>F1: AppendEntries(prevIdx=N-1, prevTerm=..., [X], leaderCommit)
      L->>F2: AppendEntries(prevIdx=N-1, prevTerm=..., [X], leaderCommit)
    end
    F1-->>L: success
    F2-->>L: success
    L->>L: majority acked + entry is from term T => commitIndex = N
    L->>L: apply X, reply to client
    L->>F1: next AppendEntries carries new leaderCommit
    L->>F2: next AppendEntries carries new leaderCommit
    F1->>F1: apply X
    F2->>F2: apply X
```

## The 5 safety properties (memorize these — they get asked)

| # | Property | What it says | Why it matters |
|---|---|---|---|
| 1 | **Election Safety** | At most one leader per term | No "split brain" within a term |
| 2 | **Leader Append-Only** | Leaders only append to their own log | Prevents leader from rewriting history |
| 3 | **Log Matching** | If two logs share an entry at (index, term), all preceding entries match | Lets us repair logs by walking back to a match |
| 4 | **Leader Completeness** | Any committed entry appears in all future leaders' logs | The "up-to-date" voting rule enforces this |
| 5 | **State Machine Safety** | If any node applied entry E at index i, no node will ever apply a different entry at i | The whole point of consensus |

## Key principles (in priority order)

1. **Majority is everything.** Every safety property reduces to "any two majorities of an N-node set share at least one node." Lose majority → no progress, but also no incorrect progress. This is the CP choice in CAP.

2. **Term + log up-to-date check together prevent stale leaders.** A node won't grant a vote unless the candidate's term is current AND the candidate's last log entry is at least as up-to-date as the voter's (higher term, or same term with longer log). Together these guarantee the new leader has every committed entry.

3. **Persist (currentTerm, votedFor, log) before responding.** A crash that loses any of these can produce two leaders in one term or lose committed entries. This is non-negotiable; it's the most common Raft implementation bug.

4. **The same-term commit rule is real and matters.** A leader can replicate an old-term entry to a majority all day — it's still not committed until at least one of its own term entries also reaches a majority. Practical workaround: leaders commit a no-op on election so prior uncommitted entries get covered.

5. **Heartbeats are AppendEntries with no entries.** They serve double duty: prevent followers from starting elections, and propagate `leaderCommit` so followers can apply.

6. **Reads need extra care.** Reading from local leader state can return stale values if leadership has secretly changed. Use ReadIndex (cheap) or full Raft round-trip (slow but bulletproof).

7. **Snapshots compact the log.** They must include `lastIncludedIndex` and `lastIncludedTerm` to preserve the AppendEntries consistency check at the boundary.

## Edge cases — the meat of the interview

### Network partition

5 nodes split into a 3-node side (with majority) and a 2-node side.

| Side | Sees | What happens | Client visibility |
|---|---|---|---|
| Majority (3) | Has quorum | Either keeps the leader (if it's on this side) or elects a new one. Commits new entries. | Writes succeed; reads consistent |
| Minority (2) | No quorum | Old leader (if here) loses CheckQuorum and steps down. Followers' election timers fire repeatedly, terms inflate, no one wins. | Writes fail/redirect; reads stale or refused |

**On heal**: minority side has higher terms (from failed elections). On contact, the (real) leader sees the higher term, steps down. New election; the up-to-date rule guarantees the winner has every committed entry. Minority's divergent uncommitted log gets truncated.

**Defense**: PreVote prevents the minority side from inflating terms in the first place. Almost every production Raft turns it on.

### Leader fails mid-replication

Leader appends entry X at index N, sends AppendEntries to followers, then crashes before:

| Crash point | Outcome |
|---|---|
| Before any follower acks | X may exist on 0 followers. New leader (winner of next election) may not have X — overwrites if any follower has it. **Client must retry.** |
| After 1 of 4 followers acks | X exists on 2 nodes (leader + 1). Not committed. New leader may or may not have X. **Client must retry.** |
| After majority ack but before leader marks committed | X is on a majority. New leader is guaranteed to have X (up-to-date rule). But the new leader doesn't know X is committed yet — until it commits a no-op (or any entry from its own term), it can't propagate `leaderCommit ≥ N`. **Client must retry; entry will eventually apply, but exactly-once requires deduplication.** |
| After leader committed and applied but before client got ack | Same as above from the cluster's view. Client retries → state machine sees duplicate (clientId, seq) → returns cached response. **Without dedup: double-apply.** |

**Critical for fintech**: every client request needs `(clientId, monotonic_seq)`. The state machine remembers the latest seq applied per client. Dedup table is part of replicated state and goes into snapshots.

### In-flight commits during leader failure

"In-flight" usually means uncommitted in Raft terminology. Anything truly committed (acked by majority + leader has advanced commitIndex) survives — that's the whole point. The hazard zone is:

- Replicated to a majority but the **leader hadn't yet advanced commitIndex** when it crashed — the new leader has the entry but doesn't know it's safe to commit until its no-op clears the same-term rule.
- Client got no ack yet, so from the client's perspective the request is **uncertain**. Retry, with dedup.

**The interview-bait answer**: "Raft guarantees committed entries survive. In-flight uncommitted entries may or may not survive, depending on which node wins the next election. Clients must retry idempotently."

### Log compaction (snapshots)

Why: log can't grow forever. Replay on restart would take longer and longer; disk fills.

Mechanism:

1. Each node decides independently when to snapshot (typically: log size threshold, or every N committed entries).
2. Snapshot the state machine at some committed index `lastIncludedIndex`.
3. Persist: snapshot bytes + `lastIncludedIndex` + `lastIncludedTerm` + cluster config-as-of-that-index.
4. Truncate log entries at index ≤ lastIncludedIndex.

**Boundary preservation**: when the leader sends AppendEntries with `prevLogIndex = lastIncludedIndex + 1`, it needs `prevLogTerm = lastIncludedTerm`. That's why the term must be in the snapshot.

**InstallSnapshot RPC**: when a follower lags so far the leader has discarded the entries it needs, the leader streams the snapshot directly. Follower replaces state, sets log start to lastIncludedIndex, resumes AppendEntries from there.

**Subtlety**: if the follower has *some* of the snapshotted entries already (its log overlaps with the snapshot), it keeps the entries past lastIncludedIndex. If everything is older or conflicting, it discards.

### Stale reads

The leader could be partitioned and not yet realize it. Another side could have elected a new leader and committed writes the old leader doesn't see.

Three read modes, in increasing cost:

| Mode | Linearizable? | Cost | Notes |
|---|---|---|---|
| Local on leader | No | 1 op | Fast, dangerous; OK if eventual consistency is fine |
| Lease read | Yes (under clock-skew bound) | ~0 RPCs | Trust a time-bounded leadership lease — must bound clock drift |
| ReadIndex | Yes | 1 round trip to majority | Confirm leadership, capture commitIndex, wait for state machine to catch up |
| Full Raft op | Yes | full consensus | Treat read as a no-op log entry. Simple, slow. |

Fintech preference: **ReadIndex**. Lease reads make assumptions about clock skew that fintech compliance teams don't love.

### Membership changes

Naive swap of {A,B,C,D,E} → {A,B,C,D,E,F} during operations can produce two disjoint majorities and two leaders.

Two safe options:

- **Joint consensus** (Raft paper): transition through `C_old,new` requiring majorities of *both* old and new configs to commit anything. After C_old,new commits, switch to C_new alone. Bulletproof but more complex.
- **Single-server changes** (etcd, most production systems): add or remove one server at a time. Majorities of consecutive configs always overlap, so safety is preserved without a joint phase. Simpler — recommended unless you need to swap many at once.

## Decision rules / common asks

| If the interviewer asks... | Answer with... |
|---|---|
| "How big should the cluster be?" | 2F+1 to tolerate F failures. 3 = tolerates 1 (dev/test). **5 = production default**. 7 for very high availability (more votes = more latency). Even sizes give no extra fault tolerance. |
| "Why not Paxos?" | Raft is engineered for understandability and a clean implementation roadmap. Paxos is older and more general (Multi-Paxos) but has notoriously fuzzy semantics for log replication. Raft is "Multi-Paxos with the implementation gaps filled." |
| "Why not Byzantine fault tolerance?" | Raft assumes non-malicious nodes. Switch to PBFT/HotStuff if you must tolerate adversaries. Cost: typically 3F+1 nodes and more rounds. |
| "How does Raft handle clock skew?" | Safety is independent of clocks (only depends on majority quorum). Liveness depends on election timeouts being well-tuned. Lease reads are the one place clock bounds matter for correctness. |
| "What's the latency of a write?" | One disk fsync per node + one network round trip to a majority. Bottleneck is usually fsync. Batching multiple client writes into one log entry helps throughput dramatically. |
| "What ops gotchas?" | (1) Don't deploy with even node count. (2) Persisted state matters — keep WAL on durable storage. (3) Watch leader CPU — leader does all the work. (4) Snapshots need careful sizing — large snapshots block. (5) Election timeout vs heartbeat ratio matters; rule of thumb: election ≥ 10× heartbeat. |

## Traps / things people get wrong

1. **"A majority of followers acks → committed."** No. The leader must observe the acks AND advance its commitIndex. If the leader crashes mid-ack, the entry is in limbo until a new leader's no-op covers it.
2. **"The new leader will overwrite everything to match itself."** No. The new leader runs the consistency check and walks `nextIndex` back per follower until matched, then sends from that point. It only overwrites diverging suffixes, not entire logs.
3. **"A 4-node cluster is more reliable than 3."** No. Both tolerate exactly 1 failure (4-node majority is still 3, so 1 failure leaves 3 surviving = exactly enough). 4 nodes adds latency without adding fault tolerance.
4. **"Reads on leader are always linearizable."** No. The leader could be a stale leader in a partitioned minority that hasn't heard from a majority recently. Use ReadIndex or a lease.
5. **"Raft gives you exactly-once."** No. Raft gives at-least-once apply. The state machine layer must implement (clientId, seq) deduplication. Critical for fintech.
6. **"Snapshots replace the log."** They replace the *prefix* of the log up to lastIncludedIndex. Entries past that index stay. The snapshot is not a substitute for the log going forward.
7. **"Adding a node is safe — it just receives entries."** Not safe naively: depending on how you change the configuration, you can create two majorities. Use single-server changes or joint consensus.
8. **"Election timeout should be small to recover fast."** Too small → false positives (transient network blip → unnecessary election → leadership churn). Too large → slow recovery from real failures. Default 150–300ms is a starting point, randomized; tune to your network.
9. **"PreVote is just an optimization."** It also fixes a real availability bug: a partitioned follower can disrupt a healthy leader on heal because its term has been inflated by failed elections. PreVote stops the term inflation. Strongly recommended in production.
10. **"Followers can serve reads to offload the leader."** Only if you do a ReadIndex round trip from follower to leader first, otherwise reads are stale. Lots of teams discover this in production.

## Headline numbers worth memorizing

- 5-node cluster: tolerates **2** simultaneous failures; majority = 3.
- Default election timeout: **150–300ms** randomized.
- Heartbeat: typically 50ms (≤ 1/3 of election timeout).
- Write latency floor: **1 fsync + 1 round trip** to slowest node in majority.
- Snapshot includes: state, lastIncludedIndex, lastIncludedTerm, config.

## Minute-by-minute interview structure (suggested)

If they say "walk me through Raft":

1. (30s) Frame: consensus problem, CP choice, majority assumption.
2. (60s) Roles + terms.
3. (90s) Election: timeout → candidate → vote → up-to-date rule.
4. (90s) Replication: append → majority ack → commit → apply → leaderCommit propagation.
5. (60s) Safety properties (name 3–5).
6. (rest) Edge cases — partitions, leader failure, stale reads, log compaction. Let them drive.

If they ask "what happens when X partition / fails / etc.":

1. Identify which side has majority.
2. Identify what each side can/can't do (writes, reads, elections).
3. Walk through what happens at heal time (truncation, term reconciliation).
4. Note any client-visible behavior (retries, dedup, idempotency).

## Production references for credibility

When asked "have you seen this in practice":

- **etcd**: Kubernetes' state store. Excellent reference implementation, well-documented quirks. Known for: PreVote, single-server membership changes, snapshots.
- **Consul**: HashiCorp's Raft library. Same patterns; good materials.
- **CockroachDB / TiKV**: Use Raft per-range (sharded Raft). Per-range membership changes happen constantly under load.
- **MongoDB replica sets**: not pure Raft but very similar (election + log replication). Good comparison point.

---

**One last note for the interview**: when you don't know something, say "I'd want to look at the paper / etcd source for that." It signals calibrated confidence. Worse than "I don't know" is "I don't know, but here's something that sounds right."
