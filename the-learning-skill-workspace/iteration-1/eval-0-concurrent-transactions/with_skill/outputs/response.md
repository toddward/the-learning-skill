Good — this is a topic that's almost designed to slide off the brain because the names ("repeatable read," "serializable") sound like vague quality judgments instead of precise contracts. Once you reframe it, it sticks. Here's how we'll spend your hour:

**The plan, briefly.** I'll teach you isolation levels using one core mental model — the *four anomalies* — that the levels are defined against. Then we'll do active recall (you explain it back, no peeking), then I'll give you flashcards and a quiz to lock it in over 20-min daily reviews. By the end of today's hour you should be able to answer "what's the difference between RR and SI?" cleanly. By next month, with the spaced reviews, you should still own it.

**Default I'm assuming:** goal is *understand-it* (be able to explain and reason); secondary *remember-it*. Time horizon: today + ~5 minutes/day for two weeks, then drops off. If your real goal is "ace a system-design interview about isolation," tell me — the artifacts shift slightly.

---

## The reframe (read this carefully — it's the whole topic)

Stop thinking of isolation levels as "more correct" vs "less correct." That framing is what makes them un-rememberable. Instead:

> **Isolation levels are defined by which concurrency *anomalies* they prevent.**

There are four anomalies you need to know. They form a tidy ladder of weirdness:

1. **Dirty read** — you read data that another transaction wrote but never committed. It might roll back; you read a value that never officially existed.
2. **Non-repeatable read** — you read row R, time passes, you read row R again, and you get a different value because someone else committed an UPDATE in between.
3. **Phantom read** — you run the *same query* twice (e.g. `WHERE status='open'`), and the *set of rows* changes because someone INSERTed or DELETEd matching rows.
4. **Write skew** — the subtle one. Two transactions read overlapping data, each makes a decision based on what they read, each writes to *different* rows, no row-level conflict — but together they violate an invariant.

The four standard isolation levels, weakest to strongest, are defined by where you draw the line on this ladder:

| Level | Dirty | Non-repeatable | Phantom | Write skew |
|---|---|---|---|---|
| Read Uncommitted | allowed | allowed | allowed | allowed |
| **Read Committed** *(Postgres default)* | prevented | allowed | allowed | allowed |
| **Repeatable Read** | prevented | prevented | allowed in spec / **prevented in Postgres** | allowed |
| **Serializable** | prevented | prevented | prevented | prevented |

The two big surprises here, both Postgres-specific:

- **Postgres's "Repeatable Read" is actually snapshot isolation** — the entire transaction sees one consistent snapshot taken at first statement. So in Postgres, RR prevents phantoms (stronger than the SQL standard says it has to). MySQL InnoDB also does this; Oracle does similar. SQL Server's default RR follows the spec.
- **Snapshot isolation does NOT prevent write skew.** This is *the* gap that makes Serializable a real, separate level. If you only remember one new thing today, this is it.

The canonical write-skew example, because abstract definitions slide off the brain:

> Hospital rule: at least one doctor must be on call. Two doctors, both on call. Each opens a transaction: `SELECT count(*) FROM doctors WHERE on_call=true;` — both see 2. Each thinks "fine, I can go off." Each runs `UPDATE doctors SET on_call=false WHERE id=me;`. Different rows, no row conflict. Both commit. Now zero doctors are on call. Postgres's Repeatable Read won't save you. Serializable will — it'll spot the read-write dependency cycle and abort one of them with `SQLSTATE 40001`.

That `40001` is the second key concept: **higher isolation in Postgres = your application MUST retry on serialization failures.** Postgres aborts the second-conflicting transaction; it's your job to catch the error and replay the *whole* transaction.

The third concept is **MVCC**, the implementation that makes all this work in Postgres. One paragraph:

> Every row version has hidden columns `xmin` (txid that created it) and `xmax` (txid that obsoleted it). Your transaction has a snapshot — the set of txids committed at its start. A row version is visible iff `xmin` is in your snapshot's committed set and `xmax` isn't. UPDATE and DELETE never overwrite — they create new versions and tombstone the old. That's why **readers don't block writers, writers don't block readers**, and why **VACUUM** has to clean up dead versions later. Long-running transactions hold old versions "visible" and block VACUUM — that's the operational cost.

---

## Now you do the work — answer this before you read further

This is a real question. **Don't scroll up.** Don't peek at the table. Type out your answer — voice memo, scratchpad, sticky note, whatever. Quality of answer is what determines whether this sticks; the fact that the answer is "in your head somewhere" doesn't count.

> **Q1.** A user reports this bug to you. The app does, in one transaction at Postgres's default isolation level:
>
> ```
> BEGIN;
>   SELECT balance FROM accounts WHERE id=42;   -- got 100
>   -- 200ms of business logic
>   SELECT balance FROM accounts WHERE id=42;   -- got 80
> COMMIT;
> ```
>
> The two SELECTs returned different values within a single transaction.
>
> **(a)** Which of the four anomalies is this — name it.
> **(b)** Why does Postgres's *default* level allow this? What's it doing under the hood?
> **(c)** Name two different ways to fix it. (One per "category" — different mechanisms, not two flavors of the same thing.)

> **Q2.** Re-explain to me, in your own words and in three sentences max, why "snapshot isolation prevents phantoms" and "snapshot isolation prevents write skew" are not the same statement. Pretend you're explaining to a teammate who has heard of MVCC but never thought about it carefully. Use a concrete example.

When you come back with answers, I'll grade them honestly — that's the point. If you got something wrong, I'd rather we surface it now than have you carry the misconception into a design review.

---

## What I made for you (open these now, use them this week)

All saved into your outputs folder:

- **`concurrent-transactions-notes.md`** — the cheat sheet. The one-pager you'll come back to. Has the anomaly table, the decision tree for which level to use, the lost-update / write-skew code patterns, a serialization-failure retry pseudocode, and the traps section. Read this once carefully today; skim it during the spaced reviews.
- **`concurrent-transactions-flashcards.html`** — 22 self-contained flashcards. Open in any browser, click to flip, "got it / didn't get it" tracks progress in localStorage. **Use these for the daily 5-min drill.**
- **`concurrent-transactions-anki.tsv`** + `concurrent-transactions-anki-README.md` — same 22 cards as an Anki import file. If you already use Anki, this is the better path (FSRS scheduling, syncs across devices). README has import instructions.
- **`concurrent-transactions-quiz.html`** — 10-question quiz: scenario-based MCQ + short-answer. Includes the doctor write-skew, the lost-update fix-it, the SQLSTATE error code, the lock-vs-isolation tradeoff. **Take this once after you've done the flashcards a few times** — it tests scenario reasoning, which flashcards don't.
- **`postgres_concurrent_transactions-schedule.md`** — 7-touch spaced repetition schedule (Day 1, 3, 7, 14, 30, 60, 120). Each session has a different activity (brain dump, flashcards, teach-back, application, etc.) — varied retrieval beats repetitive flashcard grinding.
- **`postgres_concurrent_transactions-schedule.ics`** — same schedule as a calendar import. Drop it into Google Calendar or Apple Calendar to get reminders.

Roughly: **flashcards daily, quiz once after a few days, cheat sheet for reference, schedule to make sure you actually do the spacing.**

---

## How to spend your hour today

You've already used ~10 minutes reading this. Suggested rest of the hour:

1. **(15 min)** Answer Q1 and Q2 above in writing. Don't peek. Send them back to me.
2. **(20 min)** Read the cheat sheet (`concurrent-transactions-notes.md`) carefully. Pay extra attention to the *Patterns by anomaly* section and the *Traps* section — those are the highest-leverage parts.
3. **(15 min)** Go through the flashcards once. You'll fail half of them — that's normal and useful. The point is the retrieval attempt, not the grade.

Tomorrow and onward: **5–10 minutes/day of flashcards** is enough. Your 20-minute daily budget gives you headroom for the longer review sessions on schedule (Day 3, Day 7, Day 14).

---

## When you come back

When you come back next time, say one of:

- **"Drill me on isolation levels"** — I'll run a recall session.
- **"Grade my answers to Q1 and Q2"** + paste your answers — I'll give honest feedback and patch the gaps.
- **"Quiz me on Postgres concurrency"** — I'll generate fresh questions, harder than the canned quiz.

If you want to dig deeper later, the natural next chapters are: (a) **how SSI works internally** — the predicate locks and SIREAD locks Postgres uses to detect read-write dependency cycles, (b) **how isolation interacts with replication and read replicas** — what does "serializable" even mean across a primary and a hot standby, (c) **comparison with other databases** — InnoDB's gap locks, CockroachDB's serializable-by-default, MongoDB's transactions. Tell me which (if any) when you're back.

For today: answer the two questions, then read the cheat sheet. That's the work.
