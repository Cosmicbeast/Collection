# Transactions and isolation: System design concepts | WhiteBox

Source: https://whitebox.ac/system-design/concepts/transactions

---

System Design

12 of 63 lessons read

· 120 XP

19%

Distributed

Performance

Overview

Curriculum

1. 1  Foundations   8/8
2. 2  Data   3/11
  1. [Data modeling](https://whitebox.ac/system-design/concepts/data-modeling)
  2. [Indexes](https://whitebox.ac/system-design/concepts/indexes)
  3. [Transactions and isolation](https://whitebox.ac/system-design/concepts/transactions)
  4. [Storage engines](https://whitebox.ac/system-design/concepts/storage-engines)
  5. [Full-text search](https://whitebox.ac/system-design/concepts/search)
  6. [Replication](https://whitebox.ac/system-design/concepts/replication)
  7. [Sharding](https://whitebox.ac/system-design/concepts/sharding)
  8. [Consistency models](https://whitebox.ac/system-design/concepts/consistency-models)
  9. [Choosing SQL or NoSQL](https://whitebox.ac/system-design/concepts/sql-vs-nosql)
  10. [Distributed transactions](https://whitebox.ac/system-design/concepts/distributed-transactions)
  11. [Consensus and leader election](https://whitebox.ac/system-design/concepts/consensus)
3. 3  Messaging and streams   0/11
4. 4  Patterns   0/12
5. 5  Scale and reliability   0/11
6. 6  AI systems   1/10

1. [Software & Systems](https://whitebox.ac/spaces/system-design)
2. / [Data](https://whitebox.ac/system-design/roadmap)

Lesson 3 of 11

# Transactions and isolation

Prevent two requests from booking the last seat, using a conditional update, a row lock or serializable isolation.

2,245 words · 10 min read   Ultra Premium Useful background: [Data modeling](https://whitebox.ac/system-design/concepts/data-modeling)

## A transaction makes a group of writes atomic and isolated

*A transaction* groups database operations under one commit or rollback outcome. In a transfer, the debit and the credit either both become committed or both disappear; that grouping is *atomicity*. *Durability* says which failures an acknowledged commit survives under the database's storage and replication settings. The C in ACID refers to the application's own rules, such as a balance that never goes negative, which the transaction preserves through its checks and the database's constraints.

Concurrent requests raise a separate question: what may one transaction see of another that is still running, and which interleavings may both commit? *Isolation* answers it. The strongest level, serializability, makes concurrent transactions behave as though they ran one at a time. Databases default to weaker levels because they need less coordination, and each weaker level permits specific anomalies that the application must then prevent itself.

The standard example is the last seat for a show. Two requests each read that the seat is free, each decide to book it, and each write a booking. Each transaction is atomic, yet both can commit, because neither read stopped the other's write. The isolation level, and the way the booking SQL is written, decide whether this bug can happen.

## Follow two buyers to the last seat

What does it take for only one of two buyers to get the last seat? The scenario below runs that race in six steps: one buyer alone, then the bug in two steps, then three ways of writing the booking that prevent it. Step through it with Next, or press Play all.

Its numbers come from a small model of one seat row in PostgreSQL. A plain read never waits and sees only committed data. A write, or a read made with FOR UPDATE, locks the row until its transaction ends, and another transaction that asks for that lock waits. The two buyers send each statement at the same moment and A's reaches the database first, which is the worst case for a race. Saw seat free counts the transactions whose check found the seat free. SQL statements counts what the two transactions send after BEGIN, including a rerun and the ROLLBACK that ends a transaction without a booking.

With a separate read and write, both transactions saw the seat free and 2 tickets went out for 1 seat, although each buyer's statements ran inside one transaction. Each fix made the check and the write one protected step. The conditional update did it in a single statement, 5 statements in all. The row lock held the row from A's read to A's commit, and B waited all that time. Serializable let both run, rolled one back, and took 9 statements with the rerun.

The conditional update could do it alone because the rule, one holder per seat, lives in one row. The rest of this lesson names the anomalies each isolation level allows, gives the SQL for the three fixes, and then takes a rule that spans two rows, where a condition on your own row is not enough and only the lock or Serializable still work.

## Atomicity, isolation and application invariants

| Concern | Question | Example |
|---|---|---|
| Atomicity | Which writes commit together? | Debit and credit in one database transaction |
| Isolation | Which interleavings may commit? | Two requests both read the same remaining capacity |
| Application invariant | Which final states are legal? | A seat has at most one holder |
| External effects | Which system owns recovery? | An email or HTTP call cannot be undone by a database ROLLBACK |

## The anomalies weaker isolation allows

Most databases implement isolation with *multi-version concurrency control* (MVCC). A write creates a new version of a row instead of overwriting it, and each transaction reads from a *snapshot*: the versions committed before a chosen moment. Readers then never wait for writers. When the snapshot is taken decides what can go wrong. PostgreSQL's default level, Read Committed, takes a new snapshot for every statement; Repeatable Read keeps one snapshot for the whole transaction.

- *Dirty read:* a transaction reads a row written by another transaction that has not committed and may still roll back.
- *Non-repeatable read:* a transaction reads the same row twice and gets different values, because another transaction committed a change in between.
- *Phantom read:* a transaction repeats a search, such as free seats for show 7, and the set of matching rows has changed because another transaction inserted, deleted or updated rows.
- *Lost update:* two transactions read the same value, each computes a new value from it and writes it back, and the second write silently replaces the first. Two likes that each read 41 and write 42 lose one like.
- *Write skew:* two transactions read an overlapping set of rows, each makes a decision that is valid for what it read, and they update different rows. Together the updates break a rule that spans those rows, yet no row was written twice.

Lost updates and write skew are the anomalies that reach production most often, because they need no unusual timing. Two requests for the same seat or the same account a few milliseconds apart are enough.

## Isolation levels and the anomalies they allow

| Level | Dirty read | Non-repeatable read | Phantom | Lost update | Write skew |
|---|---|---|---|---|---|
| Read Committed (PostgreSQL default) | Prevented | Possible | Possible | Possible when application code reads, then writes a computed value | Possible |
| Repeatable Read (snapshot isolation) | Prevented | Prevented | Prevented in PostgreSQL | Prevented: the second writer is rolled back | Possible |
| Serializable | Prevented | Prevented | Prevented | Prevented | Prevented: one transaction is rolled back |

PostgreSQL accepts Read Uncommitted but runs it as Read Committed, so it never shows dirty reads. Its Repeatable Read is stricter than the SQL standard requires: it excludes phantoms, and a transaction that tries to update a row changed by another transaction after its snapshot is rolled back with `could not serialize access due to concurrent update`. Other databases attach different behavior to the same names. MySQL's InnoDB defaults to Repeatable Read, where plain `SELECT` statements read a snapshot but `UPDATE`, `DELETE` and locking reads act on the most recent committed rows, so a read followed by a computed write can still lose an update. Check the documentation of the database you use rather than relying on the level's name.

## Lost updates and the last seat

Booking a seat is a read-modify-write: check that the seat is free, then record the new holder. At Read Committed, two transactions can both run the check before either writes, and the later write replaces the earlier holder. Three standard fixes turn the check and the write into one protected step.

SQL

```
-- 1. Conditional update: the check is part of the write.UPDATE seatsSET holder = $1, held_until = now() + interval '10 minutes'WHERE id = $2 AND holder IS NULLRETURNING id;-- One row returned: the hold succeeded. Zero rows: someone else holds the seat.-- 2. Lock the row, then decide in application code.BEGIN;SELECT holder FROM seats WHERE id = $2 FOR UPDATE;-- If holder is NULL:UPDATE seats SET holder = $1 WHERE id = $2;COMMIT;-- 3. Serializable isolation: plain SQL, retried on conflict.BEGIN ISOLATION LEVEL SERIALIZABLE;SELECT holder FROM seats WHERE id = $2;-- If holder is NULL (otherwise roll back: the seat is taken):UPDATE seats SET holder = $1 WHERE id = $2;COMMIT;  -- can fail with SQLSTATE 40001: rerun the whole transaction, including the check
```

Three ways to stop two buyers from holding the same seat in PostgreSQL.

The conditional update is the cheapest. PostgreSQL locks the row while updating it, so a competing `UPDATE` waits for that lock, then re-evaluates its `WHERE` clause against the newly committed version, finds `holder` no longer null and changes nothing. The outcome arrives as a row count, so the booking code must treat zero rows as “seat taken” rather than as success.

`SELECT ... FOR UPDATE` locks the rows it returns until the transaction ends, and a second transaction requesting the same lock waits. It suits decisions too complex for one `WHERE` clause, at the price of holding the lock across a round trip to the application. Serializable isolation needs no explicit locks, but it only orders transactions: the code still has to check that `holder` is null before writing, exactly as in the locking version. The database may abort either transaction with a serialization failure, SQLSTATE `40001`, and the application must rerun the whole transaction, including that check, so a retry that finds the seat taken stops instead of overwriting the buyer who committed first. In every variant, create the ticket row in the same transaction as the seat change, so a failure after the update rolls back both.

## Write skew: two doctors leave the on-call rota

Write skew needs a rule that spans rows. A hospital requires at least one doctor on call per shift. Doctors A and B are both on call, and each asks to leave at the same moment. Each transaction counts the doctors on call, sees two, and sets its own row to off call. The writes touch different rows, so neither waits for the other and snapshot isolation detects no conflict. Both commit, and nobody is on call.

A conditional update on one's own row cannot help, because the rule depends on the other row. Two fixes work. Lock every row the decision depends on: with `SELECT * FROM doctors WHERE shift_id = 12 AND on_call FOR UPDATE`, the second transaction waits until the first commits; at Read Committed it then rechecks the locked rows, finds only one doctor still on call and refuses. Alternatively, run both at Serializable. PostgreSQL implements that level as Serializable Snapshot Isolation, which tracks which transactions read data that others then wrote and rolls one back when those dependencies could not have come from any serial order.

When the rows a rule depends on do not exist yet, there is nothing to lock. Two requests booking the same meeting room for overlapping hours each find no conflicting booking and each insert one: a phantom. Serializable isolation catches it, as does a constraint on the data itself, such as a PostgreSQL exclusion constraint that rejects overlapping time ranges for one room, or a pre-created row per room and slot that transactions can lock.

## Step through the two departures

When both doctors read the rota before either commits, does the one-doctor rule survive snapshot isolation, and what changes when the database checks at commit time that the rota each transaction read is still current?

Isolation model

Snapshot isolation

Schedule

Both read before either commits

#### Doctor A

On call

On-call count read: ?

#### Doctor B

On call

On-call count read: ?

Both doctors are on call. Neither transaction has read yet.

Committed on-call count: 2

Previous step

Next step

1 / 7

Committed cards exclude tentative writes. Revision validation models one aggregate; it does not implement PostgreSQL SSI.

Reset lab

With both snapshots taken before either commit, both departures commit and the on-call count reaches zero. With commit-time validation, B's read is stale once A commits, so B is rolled back; its retry reads one doctor on call and keeps B on duty. In the serial schedule, B reads after A commits and makes the right decision without any rollback.

What stays true

Under Serializable isolation, committed transactions have the same effect as running them one at a time in some order, so a rule each transaction checks against its own reads also holds in the final state.

Weaker levels drop that guarantee. The application then keeps a cross-row rule true by locking the rows it read, by writing the condition into the update itself, or by a database constraint.

## What stronger isolation and locking cost

Serializable transactions are rolled back under contention, and every rollback repeats the transaction's reads, decisions and writes. Bound the retries, add jitter between them, and keep serializable transactions short, because the longer a transaction runs, the more concurrent writes can conflict with it.

Row locks turn contention into waiting. A hot row, such as the last seats of a popular show, serializes every transaction that touches it, and `SELECT ... FOR UPDATE` holds its lock across any application round trip before `COMMIT`. Two transactions that lock the same rows in opposite orders deadlock; PostgreSQL detects the cycle and aborts one of them, so take locks in a consistent order.

Long transactions cost something even without conflicts. In PostgreSQL, an open transaction's snapshot stops `VACUUM` from removing row versions that later transactions deleted or replaced, so a transaction left open for hours bloats busy tables. Do not wait for a payment gateway, an email provider or any other external service while a transaction is open.

## Transaction boundaries that miss the rule

1. Reading a value, then writing a value computed from it, at Read Committed. The issueTwo requests read 41 likes and each write 42; one like disappears. The fixWrite `SET likes = likes + 1`, use a conditional update, or lock the row before reading it.
2. Ignoring the row count of a conditional update. The issueThe seat update matches no row because another buyer holds the seat, and the code still issues a ticket. The fixCheck `RETURNING` or the affected row count, and create the ticket only when exactly one row changed.
3. Assuming a stable snapshot makes every check safe. The issueBoth doctors read two on call, update different rows and commit, leaving the shift empty. The fixLock the rows the rule reads with `FOR UPDATE`, or run the transactions at Serializable.
4. Retrying only the failed final statement. The issueAfter a serialization failure, B reruns its update using its earlier count of two and leaves anyway. The fixRetry the transaction from its first read and repeat the decision.
5. Sending a confirmation email before commit. The issueThe transaction aborts after the customer receives confirmation. The fixWrite an outbox record in the transaction and deliver after commit.
6. Equating serializable with real-time ordering. The issueA serial order alone does not state when completed operations must appear relative to wall-clock time. The fixSpecify strict serializability when transaction order must also respect real time.

## Extend the transaction boundary carefully

### Related topics

- [Consistency models →](https://whitebox.ac/system-design/concepts/consistency-models)Read guarantees across replicas differ from transaction isolation.
- [Distributed transactions →](https://whitebox.ac/system-design/concepts/distributed-transactions)Coordinate a commit across independent participants.
- [Transactional outbox →](https://whitebox.ac/system-design/concepts/transactional-outbox)Record an external delivery intent with local data.

## Further reading

- [postgresql.org PostgreSQL: Transaction isolation The anomaly table, Repeatable Read rollbacks and Serializable Snapshot Isolation. postgresql.org (opens in a new tab)](https://www.postgresql.org/docs/current/transaction-iso.html)
- [postgresql.org PostgreSQL: Explicit locking Row locks taken by FOR UPDATE, lock conflicts and deadlock detection. postgresql.org (opens in a new tab)](https://www.postgresql.org/docs/current/explicit-locking.html)
- [dev.mysql.com MySQL: InnoDB transaction isolation levels How the same level names behave in InnoDB, including locking reads and gap locks. dev.mysql.com (opens in a new tab)](https://dev.mysql.com/doc/refman/8.4/en/innodb-transaction-isolation-levels.html)
- [jepsen.io Jepsen: Consistency models A clickable map of isolation and consistency levels. jepsen.io (opens in a new tab)](https://jepsen.io/consistency)

Read

Previous lesson:Indexes

Next lesson:Storage engines

0

## Comments

No comments yet.

Post

## On this page

1. [Transaction guarantees](https://whitebox.ac/system-design/concepts/transactions#concept)
2. [Two buyers, one seat](https://whitebox.ac/system-design/concepts/transactions#two-buyers)
3. [ACID and invariants](https://whitebox.ac/system-design/concepts/transactions#boundaries)
4. [Isolation anomalies](https://whitebox.ac/system-design/concepts/transactions#anomalies)
5. [Isolation levels](https://whitebox.ac/system-design/concepts/transactions#levels)
6. [Lost updates and the seat](https://whitebox.ac/system-design/concepts/transactions#last-seat)
7. [Write skew](https://whitebox.ac/system-design/concepts/transactions#write-skew)
8. [Step the schedule](https://whitebox.ac/system-design/concepts/transactions#lab)
9. [What stays true](https://whitebox.ac/system-design/concepts/transactions#invariant)
10. [Operational costs](https://whitebox.ac/system-design/concepts/transactions#costs)
11. [Common mistakes](https://whitebox.ac/system-design/concepts/transactions#mistakes)
12. [Related topics and practice](https://whitebox.ac/system-design/concepts/transactions#see-also)
13. [Further reading](https://whitebox.ac/system-design/concepts/transactions#reading)
