# Raft Interview Prep — 6 Hours, 5 Days

You're in a good spot. You already know the high-level shape (leader, log, voting). The freeze on edge cases is almost always one specific thing: you don't have a *mental simulator* for what each server's state looks like at any moment. Once you can narrate "Server A's term, log, commitIndex, and what message just arrived," every edge case becomes mechanical. That's what we're building in 6 hours.

Here's a plan that fits your constraints, plus the substantive content you'll need. I'd skim the plan, then dig into the content sections — they're where the interview will actually live.

---

## The 6-Hour Plan

**Day 1 (90 min) — Foundations + the paper**
- Read the Raft paper, Sections 1–5 only. Skip everything else for now. (~60 min)
  - Link: https://raft.github.io/raft.pdf — the "extended" version is the right one.
- Watch the Raft visualization at https://thesecretlivesofdata.com/raft/ end-to-end. (~15 min)
- Write down, from memory, the three sub-problems Raft decomposes consensus into. If you can't, re-skim. (~15 min)

**Day 2 (60 min) — Leader election deep-dive**
- Re-read paper Section 5.2 (leader election) and 5.4.1 (election restriction). (~25 min)
- Use raftscope (https://raft.github.io/raftscope/) — pause it, kill the leader, watch what happens. Try to predict each step before clicking. (~20 min)
- Write out the *exact* RequestVote RPC handler logic from memory. (~15 min)

**Day 3 (90 min) — Log replication + commit rules**
- Re-read Section 5.3 (log replication) and 5.4.2 (committing entries from previous terms). This is *the* section interviewers love. (~30 min)
- On paper, simulate Figure 8 from the paper (the famous one about why a leader can't commit a previous term's entry just because it's replicated to a majority). If you can't reproduce it, you don't understand it yet. (~30 min)
- Write out the AppendEntries handler logic from memory. (~30 min)

**Day 4 (60 min) — Edge cases drill**
- Network partitions: split-brain scenarios, what happens when partition heals.
- Leader failure mid-replication: does the entry commit or not?
- The "phantom commit" problem (Figure 8).
- Configuration changes (joint consensus vs. single-server changes).
- Log compaction / snapshots.

**Day 5 (60 min) — Mock interview, out loud**
- Whiteboard the whole protocol in 15 minutes, talking out loud as if to an interviewer.
- Then drill these 5 questions out loud (answers below):
  1. "Walk me through what happens when the leader fails right after appending to its own log but before sending AppendEntries."
  2. "Two partitions, one with the leader, one with a majority. What happens?"
  3. "Why can't a new leader commit an entry from a previous term just because it's on a majority?"
  4. "How does log compaction interact with a follower that's far behind?"
  5. "How would you change cluster membership safely?"

---

## Core Mental Model — Build This First

Every Raft server, at any instant, has this state. If you can hold this in your head, you can reason about anything:

**Persistent (survives crashes, must fsync before responding):**
- `currentTerm` — monotonic counter, the logical clock of the cluster
- `votedFor` — who I voted for in this term (or null)
- `log[]` — entries with `(term, index, command)`

**Volatile (lost on crash, that's fine):**
- `commitIndex` — highest index known to be committed
- `lastApplied` — highest index applied to state machine

**Volatile, leaders only:**
- `nextIndex[peer]` — next log index to send to each follower
- `matchIndex[peer]` — highest index known replicated on each follower

A server is one of three states: **Follower**, **Candidate**, **Leader**. State transitions are driven entirely by timeouts and incoming RPCs. There are only two RPCs: **RequestVote** and **AppendEntries** (heartbeats are just empty AppendEntries).

That's it. The whole protocol is just: rules for updating this state when an RPC arrives or a timer fires.

---

## The Two Rules That Trip Everyone Up

These are the rules interviewers probe. Memorize them.

### Rule 1: The Election Restriction (§5.4.1)

A candidate can only win an election if its log is **at least as up-to-date** as a majority of voters' logs. "Up-to-date" is defined precisely:

- If the logs have last entries with **different terms**, the one with the **later term** is more up-to-date.
- If the logs have last entries with the **same term**, the **longer log** is more up-to-date.

**Why this exists:** It guarantees the new leader has every committed entry. Without this, you could elect a leader that's missing a committed entry, which would either lose committed data or violate the State Machine Safety property.

### Rule 2: Leaders Only Directly Commit Entries from Their Current Term (§5.4.2)

This is the Figure 8 scenario. A new leader sees an entry from a previous term that's replicated on a majority of servers. Can it mark it committed? **No.** It must wait until an entry from its *own* term is committed, which by the Log Matching Property will also commit everything before it.

**Why:** Without this rule, an entry could be "committed" by one leader, then overwritten by a future leader, violating safety. The proof is in Figure 8 — walk through it on paper until you can reproduce it cold.

---

## Edge Case Drills — These Are What They'll Ask

### Edge case 1: Leader fails after local append, before replication

- Leader L appends entry E to its own log at index 10.
- L crashes before sending AppendEntries.
- Question: is E committed? **No.** Commitment requires majority replication.
- A new leader is elected. By the election restriction, the new leader's log is at least as up-to-date as a majority. The new leader may or may not have E.
- If new leader doesn't have E: when L recovers, its log conflicts at index 10. AppendEntries consistency check fails, and L's entry at index 10 is overwritten. **This is correct and safe** — E was never committed, so no client was ever told it succeeded.
- If new leader has E (it was one of the majority): E gets replicated normally going forward.

**Key insight:** A client sees no acknowledgement until commit. If you crash before commit, the client retries (with idempotency) — no data is lost from the client's perspective.

### Edge case 2: Network partition — leader on the minority side

- 5-node cluster: {A, B, C, D, E}. A is leader. Partition splits into {A, B} | {C, D, E}.
- {C, D, E} is a majority. Their election timeouts fire. One of them (say C) becomes candidate, increments term, wins election with votes from D and E.
- {A, B}: A keeps trying to replicate but can never get a majority. A's log may grow with uncommitted entries. A doesn't even know it's been deposed.
- Clients hitting A: their writes never commit. They time out and retry against another node, which redirects them to C.
- **Partition heals:** A receives an AppendEntries (or RequestVote) with a higher term. Rule: any server seeing a higher term immediately steps down to follower and updates its term. A's uncommitted log entries that conflict with C's log get overwritten. Safe.

### Edge case 3: The phantom commit (Figure 8)

This is the famous one. Five servers S1–S5.

1. S1 is leader (term 2). It replicates entry at index 2 to S2 only, then crashes.
2. S5 wins election for term 3 (votes from S3, S4, itself — all have shorter logs but its log is "up to date" because S1's entry was term 2 and S5's last term is also 2 from earlier or S5 had no entry; the comparison still permits it). S5 appends a new entry at index 2 (term 3) but crashes before replicating.
3. S1 comes back, becomes leader for term 4. It sees the term-2 entry on itself and S2. It replicates it to S3 (now on a majority: S1, S2, S3).
4. **If S1 marked that term-2 entry committed at this point, here's the disaster:** S1 crashes before committing anything from term 4. S5 wins term 5 election (its log is up-to-date by the rule because its last term is 3, beating term 2). S5 then overwrites the "committed" entry on S1, S2, S3 with its own. Committed entry lost. Safety violated.

**The fix:** S1 in step 3 must NOT commit the term-2 entry directly. It must wait until it commits an entry from term 4. By the Log Matching Property, committing a term-4 entry implies all prior entries are committed too — and crucially, by then the cluster has agreed on a term-4 leader having a log including the term-2 entry, so S5 can no longer win.

Practice drawing this on paper. If you can re-derive it without notes, you've understood Raft.

### Edge case 4: Log compaction / snapshots

Logs can't grow forever. Raft uses snapshots:

- Each server independently snapshots its state machine when log gets large.
- Snapshot includes: the state, plus `lastIncludedIndex` and `lastIncludedTerm` (so log consistency checks still work).
- Log entries up to `lastIncludedIndex` are discarded.
- **The follower-far-behind problem:** If a follower is so far behind that the leader has already discarded the entries it needs, the leader sends an `InstallSnapshot` RPC instead of AppendEntries. The follower replaces its state machine with the snapshot, then resumes normal replication.
- Snapshots are taken independently — Raft does NOT coordinate snapshot timing across the cluster.

### Edge case 5: Cluster membership changes

The naive approach is broken: if you switch from {A,B,C} to {A,B,C,D,E} all at once, there's an instant where two disjoint majorities can each elect a leader (split-brain).

Two correct approaches:

- **Joint consensus (original paper):** transitional config requires majority of *both* old and new configs. Two-phase: switch to C-old-new, then to C-new.
- **Single-server change (Diego Ongaro's dissertation, more common in practice):** add or remove one server at a time. Mathematically, any two majorities of configs that differ by one server must overlap, so split-brain is impossible.

If asked, mention you'd prefer single-server changes — simpler to reason about, used by etcd and most production systems.

---

## Things to Memorize Cold

- **The 5 safety properties:** Election Safety, Leader Append-Only, Log Matching, Leader Completeness, State Machine Safety. Don't recite all five unless asked, but know they exist and be able to name 2–3.
- **The Log Matching Property:** if two logs have an entry with the same index and term, then (a) they store the same command, and (b) all preceding entries are identical. This is what makes the AppendEntries consistency check work — you only need to check the previous entry's index and term.
- **Quorum math:** for N servers, majority is ⌊N/2⌋ + 1. Why odd N is preferred: 5 servers tolerate 2 failures, 6 servers also tolerate only 2 failures — you pay for the extra server with no extra fault tolerance.
- **Why heartbeats:** a leader sends empty AppendEntries on a fixed interval (well below the election timeout) so followers don't time out and start elections.
- **Election timeout randomization:** each server picks its election timeout uniformly from a range (e.g., 150–300ms). Without randomization, split votes happen repeatedly.

---

## Interview-Specific Tips

**They'll likely start with "explain Raft."** Don't dump everything. Structure it as:

1. "Raft is a consensus algorithm that decomposes the problem into three sub-problems: leader election, log replication, and safety."
2. "At any time exactly one server is leader; the leader receives all client requests, appends to its log, replicates to followers, and commits once a majority have it."
3. Then *stop* and let them probe.

**When they ask edge cases, narrate state.** Literally say "OK, so server A has term=4, last log entry (index 7, term 3), commitIndex=5. Server B has..." This shows rigor and gives you a scaffold so you don't freeze.

**When you don't know:** say "I'd want to think through this carefully — let me reason out loud." Then narrate the state and walk it forward. Senior engineers who do this get hired. Senior engineers who guess do not.

**Fintech-specific angle:** they may ask about durability and ordering guarantees, exactly-once semantics, and what happens to in-flight transactions. Raft gives you linearizable writes if you implement read-your-writes correctly (leader leases or read-index). Mention this — it shows you understand the gap between consensus and a usable distributed system.

---

## If You Have Time For One More Thing

Read the Raft TLA+ spec, even if you don't read TLA+. Just glance at it. It's about 200 lines of math, and seeing the protocol expressed formally crystallizes everything: https://github.com/ongardie/raft.tla

Or, if you prefer code, read etcd's raft package — it's the canonical production implementation: https://github.com/etcd-io/raft

---

## Quick Self-Test Before The Interview

Can you, in 60 seconds each, answer these without notes?

1. What are the two RPCs and what does each do?
2. What's the election restriction and why is it necessary?
3. Walk through Figure 8.
4. What's `nextIndex` vs. `matchIndex`?
5. What happens when the partition heals and the deposed leader rejoins?
6. How does InstallSnapshot work?
7. Why is single-server membership change safe?

If you can do all 7 cold, you're more than ready. Good luck Tuesday — you've got more than enough time if you stay focused on the rules and the figures rather than trying to memorize every paragraph of the paper.
