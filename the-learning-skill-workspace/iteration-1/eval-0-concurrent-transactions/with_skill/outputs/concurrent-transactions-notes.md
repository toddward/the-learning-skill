# Concurrent Transactions & Isolation Levels — Cheat Sheet

## The frame

Isolation is a **contract about which anomalies are prevented** when multiple transactions run at the same time. Stricter levels prevent more anomalies — at the cost of throughput, blocking, or retries.

Stop thinking "Repeatable Read is *more correct* than Read Committed." Start thinking "Repeatable Read prevents non-repeatable reads, RC doesn't." Each level is a defined set of guarantees, not a vibe.

## Core mental model — the four anomalies

Every isolation level is defined by which of these it prevents.

```mermaid
flowchart TD
    A[Concurrency anomalies] --> B[Dirty read<br/>see uncommitted data]
    A --> C[Non-repeatable read<br/>same row, two values]
    A --> D[Phantom read<br/>same query, different row set]
    A --> E[Write skew<br/>no row conflict, but invariant broken]
    B --> RC[Stopped by Read Committed]
    C --> RR[Stopped by Repeatable Read]
    D --> SER[Stopped by Serializable<br/>and Postgres RR]
    E --> SER2[Stopped by Serializable only]
```

Order them in your head: **Dirty -> Non-repeatable -> Phantom -> Write skew**, "weird-est" last.

## The four levels — what each prevents

| Level | Dirty read | Non-repeatable read | Phantom | Write skew |
|---|---|---|---|---|
| Read Uncommitted (spec) | allowed | allowed | allowed | allowed |
| **Read Committed** *(Postgres default)* | prevented | allowed | allowed | allowed |
| **Repeatable Read** *(Postgres = snapshot isolation)* | prevented | prevented | **prevented in Postgres** (allowed in spec) | allowed |
| **Serializable** | prevented | prevented | prevented | prevented |

> **Postgres-specific gotcha:** Postgres's Repeatable Read is *snapshot isolation* — stronger than the SQL spec's RR. It prevents phantoms. It does **not** prevent write skew.

## How Postgres actually does it — MVCC in one paragraph

Every row has hidden columns `xmin` (the txid that created this version) and `xmax` (the txid that obsoleted it, or 0 if live). When you start a transaction, Postgres records a snapshot: the set of txids that were committed at that moment. A row version is "visible to you" iff its `xmin` is in that committed set and its `xmax` is not. UPDATE and DELETE don't overwrite — they create a new version and tombstone the old. This is why **readers don't block writers**, and why **VACUUM** has to come along later and clean up dead versions.

## The decision tree — which level should I use?

```
Is your transaction a single SQL statement (or expressible as atomic SQL like
UPDATE x = x - 1)?
    YES  ->  Read Committed is fine. Use atomic SQL.
    NO   ->  Continue.

Does the correctness of your write depend only on rows you're about to write?
    YES  ->  Read Committed + SELECT ... FOR UPDATE on the rows you're going to update.
    NO (it depends on a multi-row invariant — sums, "at least one X", overlap rules):
         ->  Serializable. And implement retry logic for SQLSTATE 40001.

Are you reading a lot, doing app-side computation, then writing one row, and you
need a stable view across several SELECTs?
    ->  Repeatable Read.
```

## Patterns by anomaly

### Lost update (Read Committed, app reads then writes)

```sql
-- BAD: classic lost update
SELECT balance FROM accounts WHERE id = 1;       -- read 100
-- in app: new = balance - 10
UPDATE accounts SET balance = 90 WHERE id = 1;   -- two of these race => one is lost

-- GOOD #1: atomic
UPDATE accounts SET balance = balance - 10 WHERE id = 1 AND balance >= 10;

-- GOOD #2: lock-then-update
SELECT balance FROM accounts WHERE id = 1 FOR UPDATE;   -- row-level X-lock
UPDATE accounts SET balance = ... WHERE id = 1;
```

### Write skew (Repeatable Read isn't enough)

```sql
-- INVARIANT: at least one doctor on call

-- Tx A and Tx B run concurrently:
BEGIN ISOLATION LEVEL REPEATABLE READ;
SELECT count(*) FROM doctors WHERE on_call = true;   -- both see 2
-- ok, safe to go off
UPDATE doctors SET on_call = false WHERE id = me;
COMMIT;
-- result: 0 on call. RR didn't catch it because Tx A and Tx B updated
-- DIFFERENT rows.

-- FIX: use Serializable. SSI detects the read-write dependency cycle and
-- aborts one of them with SQLSTATE 40001. App retries.
```

### Serialization failure handling — pseudocode

```python
for attempt in range(5):
    try:
        with conn.transaction(isolation="serializable"):
            do_business_logic(conn)
        break
    except SerializationFailure:        # SQLSTATE 40001
        time.sleep(0.01 * (2 ** attempt))   # tiny backoff
        continue
else:
    raise RuntimeError("too many serialization retries")
```

The retry **must replay the whole transaction** — the snapshot is dead.

## Key principles (the high-leverage rules)

1. **Read Committed is the default for a reason.** Most workloads don't need more if you write atomic UPDATEs. Reach higher only when you have a real anomaly to prevent.
2. **Postgres's RR == snapshot isolation, not the SQL spec's RR.** When colleagues say "repeatable read prevents phantoms," they're right in Postgres and wrong in the spec.
3. **Snapshot isolation does not prevent write skew.** This is *the* concept that makes "snapshot isolation" different from "serializable." If you remember nothing else, remember this.
4. **`SELECT FOR UPDATE` is the right tool when your write decision depends on a row you've just read.** Don't reach for higher isolation when an explicit lock will do.
5. **Atomic SQL beats application-side read-modify-write.** Always.
6. **Higher isolation in Postgres = retry logic.** SQLSTATE 40001 is part of the cost. Build retries before you raise the level.
7. **Long-lived transactions are a triple foot-gun:** they lock rows, they bloat the table by holding old MVCC versions visible, and they keep VACUUM from cleaning up. Open late, commit early.

## Decision rules — quick reference

| Situation | Use |
|---|---|
| Single-statement update with arithmetic | Read Committed + atomic UPDATE |
| Read-then-write on a known row | Read Committed + `SELECT ... FOR UPDATE` |
| Multiple reads must see the same snapshot | Repeatable Read |
| Multi-row invariant (sums, "at least one", overlap) | Serializable + retry |
| Reporting / analytics on live OLTP | Repeatable Read (consistent view, no row locking) |
| You don't know yet | Read Committed; raise it when you find an actual bug |

## Traps people fall into

- **Assuming Postgres RR matches the SQL standard.** It's stronger. Code written to the spec's RR is needlessly defensive in Postgres; code written to Postgres's RR breaks if ported to MySQL InnoDB or Oracle.
- **"Just use Serializable everywhere."** Without retry logic, the first conflict crashes your request. Plus you pay a real throughput cost under contention.
- **Putting expensive work inside a `BEGIN ... COMMIT`.** Long transactions block VACUUM, hold locks, and increase the chance of serialization failure if you're at higher isolation.
- **Confusing `SELECT FOR UPDATE` semantics with `LOCK TABLE`.** FOR UPDATE locks rows the SELECT returned, at the row level. It does not lock rows that don't yet exist (so it doesn't prevent phantoms by itself).
- **Forgetting that Read Committed re-evaluates UPDATE predicates against the latest committed row** — this is why a simple `UPDATE ... WHERE` is safer than people think, but it does *not* save you when your decision logic lives in the application.
- **Assuming MVCC means "no locks."** Writes still take row-level locks. MVCC eliminates reader-writer blocking, not writer-writer blocking.
- **Treating `serialization_failure` as a real error.** It's not — it's the database telling your app to retry. Don't return 500 to the user; replay the transaction.

## When to use which Postgres isolation level — one-page summary

```
READ COMMITTED  (default)
  + cheap, no retry needed for most writes
  + atomic UPDATEs are race-free
  - bare SELECT-then-UPDATE in app code is a race
  - within a tx, two SELECTs of the same row can disagree

REPEATABLE READ  (= snapshot isolation in Postgres)
  + whole transaction sees one consistent snapshot
  + great for reporting / multi-statement reads
  - write-write conflicts on the same row throw 40001 (need retry)
  - DOES NOT prevent write skew

SERIALIZABLE  (SSI)
  + as if transactions ran in some serial order — no anomalies
  - serialization failures more frequent; need solid retry logic
  - throughput cost under contention
  - use when correctness depends on multi-row invariants
```

## What to do next (after this session)

- Run the flashcards and quiz; come back tomorrow for a 5-minute drill.
- Open `pg_stat_activity` next time you're in your dev DB. Spot a long-running transaction and notice what locks it holds.
- Pick one transaction in your codebase. Ask yourself: at what isolation level does it run? What anomaly is it relying on the level to prevent? Are you sure it does?
