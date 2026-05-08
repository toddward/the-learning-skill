# Understanding Database Isolation Levels

Great topic — and the reason it doesn't stick is almost always the same: people learn isolation levels as a *list of names with definitions*, when they're actually a list of **anomalies you're allowing or preventing**. Once you flip that around, it gets dramatically more memorable.

Let's spend your hour today building a mental model from the ground up, then I'll give you a spaced-repetition plan for the 20-min/day follow-ups.

---

## Part 1: The core insight (read this slowly)

**Isolation levels exist to answer one question: "When my transaction reads data, what concurrent activity am I willing to be affected by?"**

That's it. Every isolation level is a different answer to that question. The names ("Read Committed", "Repeatable Read", etc.) are SQL-standard labels, but the *real* content is: which **read anomalies** are possible.

There are four classical anomalies. Memorize these — everything else falls out of them.

| Anomaly | What happens |
|---|---|
| **Dirty read** | You read data another transaction wrote but hasn't committed. If they roll back, you read a value that never existed. |
| **Non-repeatable read** | You read row X, someone else commits an UPDATE to row X, you read row X again in the same transaction — you get a different value. |
| **Phantom read** | You run `SELECT ... WHERE condition`, someone else INSERTs a new matching row and commits, you re-run the query — a new row "appears." |
| **Write skew** (the sneaky one) | Two transactions read overlapping data, each makes a decision based on what they read, each updates *different* rows. Neither sees the other's write. The combined result violates an invariant that each transaction individually preserved. |

The first three are the SQL-92 trio. Write skew is the one that'll bite you in production at "Snapshot Isolation" and shows why "Serializable" actually matters.

---

## Part 2: The four isolation levels, defined by what they prevent

Now the levels become trivial — they're just "which anomalies do I block?":

| Level | Dirty read | Non-repeatable | Phantom | Write skew |
|---|---|---|---|---|
| **Read Uncommitted** | allowed | allowed | allowed | allowed |
| **Read Committed** | prevented | allowed | allowed | allowed |
| **Repeatable Read** (SQL standard) | prevented | prevented | allowed | allowed |
| **Snapshot Isolation** (what Postgres calls "Repeatable Read"!) | prevented | prevented | prevented* | **allowed** |
| **Serializable** | prevented | prevented | prevented | prevented |

*Snapshot Isolation prevents phantoms via MVCC snapshots, even though SQL-standard Repeatable Read doesn't.

**The single most important thing for a Postgres user:** Postgres's `REPEATABLE READ` is actually Snapshot Isolation. It is *stronger* than the SQL standard says it should be — but it still allows write skew. Postgres's `SERIALIZABLE` is "Serializable Snapshot Isolation" (SSI), which detects and aborts write-skew patterns.

If you remember nothing else from today, remember:
- **Postgres default = Read Committed** (each statement sees a fresh snapshot)
- **Postgres `REPEATABLE READ` = Snapshot Isolation** (whole transaction sees one snapshot; write skew possible)
- **Postgres `SERIALIZABLE` = SSI** (write skew detected and aborted)

---

## Part 3: Concrete examples (this is what makes it stick)

### Example A: Non-repeatable read (blocked at Repeatable Read+)

```
T1: BEGIN; SELECT balance FROM accounts WHERE id=1;  -- gets 100
T2:                                                    BEGIN; UPDATE accounts SET balance=200 WHERE id=1; COMMIT;
T1:        SELECT balance FROM accounts WHERE id=1;  -- gets 200 at READ COMMITTED, still 100 at REPEATABLE READ
```

### Example B: Phantom read (the SQL-standard kind)

```
T1: BEGIN; SELECT count(*) FROM orders WHERE user_id=5;  -- gets 3
T2:                                                       BEGIN; INSERT INTO orders (user_id) VALUES (5); COMMIT;
T1:        SELECT count(*) FROM orders WHERE user_id=5;  -- gets 4 at standard RR, still 3 in Postgres RR
```

### Example C: Write skew — the canonical "doctors on call" example

Rule: at least one doctor must always be on call.

State: Alice and Bob are both on call.

```
T1 (Alice goes off): BEGIN;
                     SELECT count(*) FROM doctors WHERE on_call=true;  -- sees 2
                     -- "2 >= 1, safe to take Alice off"
                     UPDATE doctors SET on_call=false WHERE name='Alice';

T2 (Bob goes off):                                                       BEGIN;
                                                                         SELECT count(*) FROM doctors WHERE on_call=true;  -- sees 2 (snapshot!)
                                                                         -- "2 >= 1, safe to take Bob off"
                                                                         UPDATE doctors SET on_call=false WHERE name='Bob';
                                                                         COMMIT;
T1: COMMIT;
```

Result: zero doctors on call. **Each transaction individually was correct. Neither saw a dirty read, non-repeatable read, or phantom.** They each took a snapshot, made a decision, and updated *different rows*. This is write skew, and only true Serializable prevents it.

In Postgres, run that sequence under `REPEATABLE READ` and the bug occurs. Run it under `SERIALIZABLE` and one transaction will be aborted with `could not serialize access due to read/write dependencies among transactions` — your job is to retry it.

---

## Part 4: How Postgres actually pulls this off (the "aha" layer)

Postgres uses **MVCC** (Multi-Version Concurrency Control). When you UPDATE a row, Postgres doesn't overwrite — it writes a *new version* of the row with a transaction ID stamp. Each transaction has a snapshot: "I can see versions committed before me, and I ignore versions from transactions still running."

- **Read Committed**: a fresh snapshot is taken **at each statement**. So between two statements in the same transaction, the world can change.
- **Repeatable Read (Snapshot Isolation)**: snapshot is taken **once at transaction start** and frozen.
- **Serializable (SSI)**: same snapshot mechanism, but Postgres also tracks read/write dependencies between concurrent transactions. If it detects a cycle that *could* produce a non-serializable result, it aborts one of the transactions at commit time.

This is why readers don't block writers and writers don't block readers in Postgres — everyone is reading their own version. Locks are mostly about row-level write conflicts, not reads.

---

## Part 5: How to actually remember this

Here's a 3-line mnemonic that compresses the whole thing:

> **RC** drops dirty reads. **RR** freezes the snapshot. **SI** is RR plus phantom protection. **Serializable** catches write skew.

And one rule of thumb for your day job:

> If your transaction makes a decision based on what it reads, and a *different* transaction making a similar decision could break an invariant — you need Serializable, or you need explicit `SELECT ... FOR UPDATE` locking on the rows you read.

---

## Your study plan

**Today (the rest of your hour):**
1. Open two `psql` sessions side-by-side. (15 min)
2. Reproduce Example A under both `READ COMMITTED` and `REPEATABLE READ`. Watch the second SELECT change vs. stay frozen. (15 min)
3. Reproduce Example C (doctors on call) under `REPEATABLE READ` (bug occurs) and `SERIALIZABLE` (one tx aborts). (15 min)

Doing this hands-on for 45 minutes will lock it in 10x better than reading.

**Day 2 (20 min):** Write down the 4 anomalies and the table from memory. Check yourself. Then re-derive: "what does Postgres call each level, and what does each block?"

**Day 3 (20 min):** Read the Postgres docs page on transaction isolation — now you have the scaffolding for it to mean something. https://www.postgresql.org/docs/current/transaction-iso.html

**Day 4 (20 min):** Find one transaction in your own codebase. Ask: "what isolation level is this running at? what anomalies could affect it? does it matter?" If your app uses the default, it's Read Committed — which is fine for *most* things but is the wrong default for any "read X, decide based on X, write Y" workflow.

**Day 5 (20 min):** Read about MVCC bloat and `VACUUM`. This is where MVCC's costs show up in practice and where your day-job knowledge will compound.

**Day 6 (20 min):** Self-test. Explain each isolation level out loud (or to a rubber duck) using only the anomaly table as a prompt. If you can't explain write skew with the doctors example, re-read Part 3.

**Day 7+ (20 min ongoing):** Skim the SSI paper abstract (Cahill, Röhm, Fekete 2008 — "Serializable Isolation for Snapshot Databases"). You don't need to understand the algorithm; just see that real engineers solved this and the trade-off is detection-and-abort, not pessimistic locking. That's the "why" of why Postgres Serializable can have spurious aborts that you must be ready to retry.

---

## The one thing you'll forget and shouldn't

**The retry loop.** If you use `SERIALIZABLE`, your application code MUST be prepared to retry a transaction that gets aborted with serialization failure. Most ORMs don't do this automatically. Decide *now* whether you'll handle this with a retry decorator, a middleware, or per-transaction logic — because the day you actually need Serializable is the day you'll wish you had this in place.

---

Want me to walk through any of this in more depth — the SSI abort detection, MVCC garbage collection (`VACUUM`), or specific patterns in your codebase? Also happy to generate flashcards if spaced repetition is how you study.
