# Concurrency in LLD: System design concepts | WhiteBox

Source: https://whitebox.ac/system-design/concepts/concurrency

---

System Design

33 of 63 lessons read

· 330 XP

52%

Distributed

Performance

Overview

Curriculum

1. 1  Foundations   8/8
2. 2  Data   9/11
3. 3  Messaging and streams   9/11
4. 4  Patterns   6/12
  1. [Caching strategies](https://whitebox.ac/system-design/concepts/caching)
  2. [Design patterns for LLD](https://whitebox.ac/system-design/concepts/design-patterns)
  3. [Retries, backoff and jitter](https://whitebox.ac/system-design/concepts/retries)
  4. [LLD and machine coding method](https://whitebox.ac/system-design/concepts/lld-method)
  5. [Circuit breakers and timeouts](https://whitebox.ac/system-design/concepts/circuit-breaker)
  6. [Concurrency in LLD](https://whitebox.ac/system-design/concepts/concurrency)
  7. [Rate limiting](https://whitebox.ac/system-design/concepts/rate-limiting)
  8. [Authentication and authorization](https://whitebox.ac/system-design/concepts/auth)
  9. [Security basics](https://whitebox.ac/system-design/concepts/security)
  10. [Sagas](https://whitebox.ac/system-design/concepts/sagas)
  11. [CQRS](https://whitebox.ac/system-design/concepts/cqrs)
  12. [Event sourcing](https://whitebox.ac/system-design/concepts/event-sourcing)
5. 5  Scale and reliability   0/11
6. 6  AI systems   1/10

1. [Software & Systems](https://whitebox.ac/spaces/system-design)
2. / [Patterns](https://whitebox.ac/system-design/roadmap)

Lesson 6 of 12

# Concurrency in LLD

Find the lost update in a booking system and fix it with locks, compare-and-set or holds.

1,929 words · 9 min read   Ultra Premium Useful background: [LLD and machine coding method](https://whitebox.ac/system-design/concepts/lld-method), [Transactions and isolation](https://whitebox.ac/system-design/concepts/transactions)

## Concurrency makes the order of shared operations part of correctness

*Concurrency* means tasks have overlapping lifetimes, allowing their operations to interleave. Parallel execution can produce those interleavings, but one processor can do it too by suspending a task between its read and write. A program can look correct when each request is tested alone and still fail when two requests share state.

Incrementing a counter shows the problem in its smallest form. The operation reads the current value, computes a successor and writes it back. If another task reads the same old value before either write, both tasks store the same successor and one increment is lost. A booking system has the same shape: two requests read that the last seat is free, and both write a booking.

*A critical section* groups the steps that must not interleave. A mutex permits one cooperating task into that region at a time. Every participant must use the same protection, and the region must include the read used to calculate the write. Across servers, the same idea moves into the database as a conditional update, a version check or an expiring hold.

## Split an increment into its actual steps

Start the shared counter at zero. A reads zero into a local variable, B also reads zero, A writes one, then B writes one. Both operations finish, but the result is one. B's assignment used its earlier local value and replaced A's update. This is a lost update.

Either sequential ordering of two increments produces two, so the result one cannot come from running the operations one at a time. With a mutex around read-modify-write, A holds the lock from its read through its write. B waits, then reads one and writes two. The lock changes the allowed schedules rather than changing the arithmetic.

In CPython, the global interpreter lock (GIL) lets only one thread run Python bytecode at a time, but the interpreter can switch threads between the bytecodes that read `self.value` and the ones that store it. The GIL therefore does not make `self.value += 1` atomic, and the free-threaded builds available since Python 3.13 run threads in parallel. A process-local mutex also cannot protect a database row from a different server process.

## Which schedules lose an update, and which does a mutex allow?

In unprotected mode, step A, B, A, B: both local reads are zero and the final counter is one. Switch to mutex mode, which resets the counter, and step A, B, A, B, B. B waits on its first step, then reads the committed one and writes two.

Unprotected

Mutex around read and write

Shared counter

0

Lock owner

None

Expected final counter

2

### Task A

Local read: Not read yet

A: read counter

### Task B

Local read: Not read yet

B: read counter

Next task: A. Counter: 0. Choose which task reads first.

Reset lab

## Protect a read-modify-write operation in Python

Eight threads each perform 1,000 increments, first without the lock and then with it. `time.sleep(0)` between the read and the write gives other threads a chance to run, but the scheduler can still execute those steps without overlap. The unprotected result depends on the order of operations in that run.

Python

import time

3 lines

```
class Counter:    def __init__(self):        self.value = 0        self.lock = Lock()    def unsafe_increment(self):        before = self.value        time.sleep(0)  # let another thread run between read and write        self.value = before + 1    def safe_increment(self):        with self.lock:            before = self.value            time.sleep(0)            self.value = before + 1def run(increment, threads=8, per_thread=1_000):    def work():        for _ in range(per_thread):            increment()    workers = [Thread(target=work) for _ in range(threads)]    for worker in workers:        worker.start()    for worker in workers:        worker.join()unsafe = Counter()run(unsafe.unsafe_increment)print("Unprotected:", unsafe.value)assert 0 < unsafe.value <= 8_000safe = Counter()run(safe.safe_increment)print("Protected:", safe.value)assert safe.value == 8_000
```

The unprotected count can vary; the protected count must be 8,000.

The unprotected counter may lose updates, or it may finish at 8,000. A correct total in one run does not establish that the read and write are safe from interference. The widget above supplies a fixed failing schedule: A and B both read zero before either writes, leaving one. With the lock, the read, the yield and the write form one critical section, and every increment survives. The `with` block releases the lock on every exit path, including exceptions. A separate lock created inside each call would protect neither caller from the other.

## Book the last seat from two servers

What happens to the lock when the two tasks run on different servers? The scenario below follows two buyers, A and B, who want the last seat, C7, through six steps. Step through it with Next, or press Play all.

This is a story about state, so its numbers are counts. When two requests overlap, the scenario takes the worst order the code allows, the one from the widget above: both read the seat before either writes. A hold lasts 10 minutes, as in the SQL of the next section. Told booked counts the buyers told the seat is theirs, and turned away counts the buyers told it is not.

One server's mutex kept the seat to one buyer only while both requests ran in that server. With a second server each request took its own lock, both read the seat as free, and 2 buyers were told booked for 1 seat. Moving the check into one database statement fixed that whichever server ran the request. The hold stretched the claim over a checkout of minutes without holding a lock: it ended by itself at minute 10, and A's late payment was refunded instead of booking a seat that was B's.

The next section writes each of those claims in SQL, and adds the version check for decisions that need more than one column.

## Book the last seat with a conditional update, a version check or a hold

A booking service runs on several application servers, so a mutex inside one process cannot stop two servers from selling the same seat. The database row becomes the shared state. Take a table `seats(show_id, seat_no, holder, hold_until, version)`, where a row with no holder is free and a row with a holder and no `hold_until` is booked.

*A conditional update* puts the check and the write in one statement. The database evaluates the condition and changes the row atomically, and the caller learns the outcome from the number of rows changed:

SQL

```
UPDATE seatsSET holder = 'user-17'WHERE show_id = 42 AND seat_no = 'C7' AND holder IS NULLRETURNING seat_no;
```

One row returned: the seat is booked. No row: someone else holds it.

In PostgreSQL the first updater locks the row. A competing update of the same row waits, and under the default Read Committed isolation it rechecks the `WHERE` clause against the newly committed row once the first transaction commits. The holder is no longer null, so the second statement changes nothing and that request fails cleanly. General-admission inventory uses the same idea on a counter: `UPDATE events SET remaining = remaining - 1 WHERE id = 42 AND remaining > 0 RETURNING remaining`. Create the ticket in the same transaction, so a later failure rolls back the decrement.

*A version check*, also called optimistic concurrency or compare-and-set, helps when the decision needs more than one column, such as the seat's price tier and the buyer's other seats. Read the row and its version, decide in the application, then write only if nobody changed the row in between:

SQL

```
-- the earlier read returned holder = NULL and version = 7UPDATE seatsSET holder = 'user-17', version = version + 1WHERE show_id = 42 AND seat_no = 'C7' AND version = 7;
```

Zero rows changed means the row moved on: reread and decide again.

*An expiring hold* handles a checkout that takes minutes. Holding a database lock while the buyer enters payment details would block every other buyer and tie up a connection, so the seat is claimed with a deadline instead. The expiry test sits inside the atomic condition, so an abandoned hold frees itself without a cleanup job, and confirmation succeeds only while the hold is still valid:

SQL

```
-- hold the seat for 10 minutes if it is free or its hold has expiredUPDATE seatsSET holder = 'user-17', hold_until = now() + interval '10 minutes'WHERE show_id = 42 AND seat_no = 'C7'  AND (holder IS NULL OR hold_until < now());-- after payment, confirm only a hold that is still ours and still validUPDATE seatsSET hold_until = NULLWHERE show_id = 42 AND seat_no = 'C7'  AND holder = 'user-17' AND hold_until > now();
```

Both statements test and write in one step; a timestamp checked separately would not.

If payment succeeds but the confirm changes no row, the hold expired and someone else may have the seat. The service must refund or reconcile that payment rather than book the seat anyway. `SELECT ... FOR UPDATE` is the remaining option: it locks the row, lets the application check several conditions, then updates and commits. It holds the lock for the whole transaction, so keep that transaction short and never call a payment provider inside it.

## Deadlock: two tasks waiting on each other

Locks introduce a new failure. A transfer from account X to Y locks X, then waits for Y. At the same moment, a transfer from Y to X locks Y, then waits for X. Each holds what the other needs, and neither can proceed. A deadlock requires that tasks hold locks while waiting for others and that the waiting forms a cycle.

The standard fix breaks the cycle with a global lock order. If every task locks the account with the smaller id first, both transfers try X first, one of them waits before holding anything, and no cycle can form:

Python

from threading import Lock

2 lines

```
class Account:    def __init__(self, id, balance):        self.id, self.balance, self.lock = id, balance, Lock()def transfer(source, target, amount):    if source is target:            # Lock is not reentrant: taking it twice would hang        return False    first, second = sorted((source, target), key=lambda account: account.id)    with first.lock, second.lock:        if source.balance < amount:            return False        source.balance -= amount        target.balance += amount        return Truex, y = Account(1, 100), Account(2, 50)assert transfer(x, y, 30) and transfer(y, x, 10)assert (x.balance, y.balance) == (80, 70)assert not transfer(x, x, 10)
```

Both directions acquire the lower id first, so they cannot wait on each other in a cycle. A transfer to the same account is rejected before any lock is taken.

When a global order is impractical, acquire with a timeout: `lock.acquire(timeout=0.5)` returns `False` instead of waiting forever, and the task releases what it holds, backs off and retries. Databases detect deadlocks themselves. PostgreSQL checks for a cycle after a lock wait exceeds `deadlock_timeout`, one second by default, and aborts one transaction with a deadlock error, so the application must be ready to retry the whole transaction. Touching rows in a consistent order, such as by primary key, makes those aborts rare.

What stays true

A seat has at most one holder at any moment, whichever server handles the request.

The conditional update keeps this because the database tests `holder IS NULL` and writes the holder as one row operation; a competing update waits for the row lock and then rechecks the condition. An in-process mutex gives the same guarantee for state inside one process, and only for code that takes that mutex.

## What each technique costs under contention

| Technique | Cost | Fits when |
|---|---|---|
| In-process mutex | Serializes callers in one process; gives no protection across servers. | Shared memory in one process, such as an in-memory machine-coding solution. |
| Conditional `UPDATE` | One round trip; a hot row, such as one popular event's counter, serializes every buyer. | A single-row claim where the condition fits in `WHERE`. |
| Version check | No lock while the user decides, but each conflict costs a reread and a retry; poor under heavy contention. | Low-contention edits whose decision spans several fields. |
| `SELECT ... FOR UPDATE` | Holds row locks for the whole transaction; blocks others and can deadlock. | Multi-row checks inside a short transaction. |
| Expiring hold | An extra column and a confirm step; abandoned holds keep seats unavailable until expiry; late payments need refunds. | Checkouts that take minutes. |

## Concurrency mistakes in booking systems

1. Locking only the final assignment. The issueA and B both read zero before their locked writes, so both write one. The fixProtect the read, calculation and write together.
2. Giving each request its own lock. The issueA acquires lock A while B acquires lock B and both enter the section. The fixShare one lock among the tasks that share the resource.
3. Using an in-process lock for a multi-server service. The issueTwo server processes each acquire their local lock and book the same last seat. The fixEnforce the rule in the shared database with a conditional update or version check.
4. Checking a hold's expiry in one query and claiming the seat in another. The issueTwo buyers both see an expired hold, and both overwrite it with their own. The fixPut the expiry test inside the claiming `UPDATE` so check and write are atomic.
5. Acquiring account locks in request order. The issueA transfer holds X and waits for Y while the reverse transfer holds Y and waits for X. The fixAcquire locks in a common order and keep transactions short.

## Related topics and practice

### Related topics

- [Transactions and isolation →](https://whitebox.ac/system-design/concepts/transactions)Isolation levels decide which anomalies a transaction can still see.
- [LLD and machine coding method →](https://whitebox.ac/system-design/concepts/lld-method)Write the operation contract before choosing its synchronization mechanism.

## Further reading

- [postgresql.org PostgreSQL: Transaction isolation How Read Committed rechecks a concurrent update, and what Serializable adds. postgresql.org (opens in a new tab)](https://www.postgresql.org/docs/current/transaction-iso.html)
- [postgresql.org PostgreSQL: Explicit locking Row locks, `FOR UPDATE` and deadlock detection. postgresql.org (opens in a new tab)](https://www.postgresql.org/docs/current/explicit-locking.html)
- [docs.python.org Python: threading Lock acquisition with timeouts, context managers and thread lifecycle. docs.python.org (opens in a new tab)](https://docs.python.org/3/library/threading.html)

Read

Previous lesson:Circuit breakers and timeouts

Next lesson:Rate limiting

0

## Comments

No comments yet.

Post

## On this page

1. [Interleaved operations](https://whitebox.ac/system-design/concepts/concurrency#concept)
2. [Find the lost update](https://whitebox.ac/system-design/concepts/concurrency#mechanism)
3. [Schedule the tasks](https://whitebox.ac/system-design/concepts/concurrency#lab)
4. [A threaded Python example](https://whitebox.ac/system-design/concepts/concurrency#implementation)
5. [Two servers, one seat](https://whitebox.ac/system-design/concepts/concurrency#last-seat)
6. [Booking the last seat](https://whitebox.ac/system-design/concepts/concurrency#seat-booking)
7. [Deadlock](https://whitebox.ac/system-design/concepts/concurrency#deadlock)
8. [What stays true](https://whitebox.ac/system-design/concepts/concurrency#invariant)
9. [Costs and tradeoffs](https://whitebox.ac/system-design/concepts/concurrency#costs)
10. [Common mistakes](https://whitebox.ac/system-design/concepts/concurrency#mistakes)
11. [Related topics and practice](https://whitebox.ac/system-design/concepts/concurrency#see-also)
12. [Further reading](https://whitebox.ac/system-design/concepts/concurrency#reading)
