# Raft prep — Tuesday's interview

You're in good shape. 8 years of senior backend, you understand the high-level idea, you know exactly where you freeze. That's diagnosable. Six hours over five days is plenty if we spend it right — meaning **not** re-reading the Raft paper.

Here's the read on your situation: the gap isn't conceptual. It's **performance under live questioning** on edge cases. You can't paper-explain your way out of that — you can only fix it with reps. The plan below is built around that.

## What I made for you

All saved in this folder:

- **`raft-cheatsheet.md`** — the one-page mental model + edge cases + traps. **This is your primary reference.** Read it once tonight, top to bottom. Then don't read it again for understanding — only to look things up after a drill.
- **`raft-edge-case-drills.md`** — 8 scenario-based drills targeting your stated weakness ("freezing on edge cases"). Each is 90–180 seconds, designed to mimic interview pacing. Includes partition cases, leader-failure-mid-replication, Figure 8, snapshots, membership changes, and read consistency.
- **`raft-flashcards.html`** — 26 flashcards on mechanics. Open in a browser. Use these for quick recall sessions (10 min each). Localstorage tracks your progress.
- **`raft-quiz.html`** — 12 mixed-format scenario questions (mostly MCQ + short answer). Designed to *feel* like the interview ("a 5-node cluster splits 3/2; what happens to client X?"). Use this twice — once on day 2, once on day 4 — to surface gaps.
- **`raft_consensus-schedule.md`** + **`raft_consensus-schedule.ics`** — a 5-day spaced study schedule. Import the .ics into Google Calendar (it'll drop reminders at 7pm each day) or use the markdown version directly.

## The plan (6 hours, 5 days)

| Day | Date | Time | What to do |
|---|---|---|---|
| Today (Thu) | May 7 | 75 min | Read `raft-cheatsheet.md` end to end. Then do drills 1, 2, 3 from `raft-edge-case-drills.md` out loud (or write answers in a notebook). Don't peek before answering. |
| Fri | May 8 | 60 min | Drills 4 (Figure 8) and 6 (linearizability). Then 30 min of `raft-flashcards.html` — mark anything you fail. Do those failures again before bed. |
| Sat | May 9 | 75 min | Take `raft-quiz.html` cold. Don't review notes first. Score yourself. The questions you miss are your study list. Read just those sections of the cheat sheet. Then drills 5 (snapshots) and 7 (membership). |
| Sun | May 10 | 60 min | Whichever drills felt shakiest, redo. Then drill 8 (decision question — when NOT to use Raft). Re-do flashcards on the cards you've previously failed. |
| Mon (interview eve) | May 11 | 90 min | **Speed run all 8 drills**, max 90 sec each. Then re-take the quiz. Then close everything 90 min before bed. Don't cram morning-of. |

That's ~6 hours, paced to leave you sharp not exhausted. The schedule.ics has 30-min review blocks at 7pm if you want calendar reminders.

## How to do the drills (this is the important part)

Most senior engineers' Raft prep fails the same way: re-reading the paper, feeling smarter, getting in the room and the interviewer says *"a leader crashes after replicating to 2 of 4 followers but before responding — what happens?"* and you blank.

You blank because reading isn't retrieval. Drills are. So:

1. **Speak your answer out loud** (or write it). Not in your head — your "in your head" answers will sound great and turn out to be vapor when you try to verbalize them.
2. **Time yourself, soft cap 2 minutes per drill.** Real interview pacing.
3. **Don't peek at the answer notes until you've finished.** Even if you're stuck — trying and failing to retrieve is what builds the memory. Failed retrievals are not wasted time; they're the deposit you cash in during the interview.
4. **When you check, name what you got right AND what you missed.** Don't just go "yeah I knew that." If you forgot the no-op trick on Figure 8, say so out loud, then re-explain Figure 8 with the no-op trick included. Re-encoding fixes the gap.

## Right now, before you do anything else — a 5-minute baseline

I want to know where your weak spots actually are before you start studying. Answer these out loud or in a scratchpad. Don't look at any of the artifacts yet. Take ~60 seconds per question.

1. **In your own words: why does Raft randomize the election timeout?**

2. **A 5-node Raft cluster has a leader. The network partitions into a 3-node side (with the leader) and a 2-node side. Walk through what happens on each side over the next few seconds. Then describe what happens when the partition heals.**

3. **A leader replicates an entry to a majority of followers but crashes before marking it committed. The next leader has the entry in its log. Can it commit it just by replicating it further? Why or why not?** (This one is hard — Figure 8. If you don't know it, just say "I don't know" — that's data, not a failure.)

4. **What's the difference between a snapshot's `lastIncludedIndex` and the log's `commitIndex`?**

5. **Your cluster needs to add a 6th node to a 5-node setup. Why is "atomic swap from {A..E} to {A..F}" unsafe? What's the safe approach?**

Answer those before reading anything in the artifacts. **The questions you can't answer cleanly are the topics you spend tomorrow's hour on.**

When you come back, send me your answers (or just say "drilled, ready for round 2") and I'll grade them and pick the next drill set.

## Reminder for the interview itself

When they ask a Raft edge case in the room, the structure that almost always works:

1. **Identify which side has majority** (in any partition / failure scenario).
2. **State what each side can and can't do** (write? read? elect?).
3. **Walk through the heal/recovery** (term reconciliation, log truncation, who has what).
4. **Note the client-visible behavior** (retries needed? dedup? stale reads?).

If you do those four things in order, you'll never freeze. The freeze comes from trying to enumerate every detail at once instead of running the structure.

Good luck. Hit me back after step "right now."
