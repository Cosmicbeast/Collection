# Unique IDs: System design concepts | WhiteBox

Source: https://whitebox.ac/system-design/concepts/unique-ids

---

System Design

42 of 63 lessons read

· 420 XP

67%

Distributed

Performance

Overview

Curriculum

1. 1  Foundations   8/8
2. 2  Data   10/11
3. 3  Messaging and streams   9/11
4. 4  Patterns   9/12
5. 5  Scale and reliability   5/11
  1. [Load balancing](https://whitebox.ac/system-design/concepts/load-balancing)
  2. [CDNs and edge caching](https://whitebox.ac/system-design/concepts/cdn)
  3. [File and media storage](https://whitebox.ac/system-design/concepts/file-storage)
  4. [Consistent hashing](https://whitebox.ac/system-design/concepts/consistent-hashing)
  5. [Unique IDs](https://whitebox.ac/system-design/concepts/unique-ids)
  6. [Observability](https://whitebox.ac/system-design/concepts/observability)
  7. [SLOs and error budgets](https://whitebox.ac/system-design/concepts/slos)
  8. [Deployments and migrations](https://whitebox.ac/system-design/concepts/deployments)
  9. [Case study: URL shortener](https://whitebox.ac/system-design/concepts/url-shortener)
  10. [Tail latency](https://whitebox.ac/system-design/concepts/tail-latency)
  11. [Multi-region and disaster recovery](https://whitebox.ac/system-design/concepts/multi-region)
6. 6  AI systems   1/10

1. [Software & Systems](https://whitebox.ac/spaces/system-design)
2. / [Scale and reliability](https://whitebox.ac/system-design/roadmap)

Lesson 5 of 11

# Unique IDs

Compare centrally allocated IDs with UUIDv7 and Snowflake IDs, including coordination and ordering costs.

1,796 words · 8 min read   Ultra Premium Useful background: [Data modeling](https://whitebox.ac/system-design/concepts/data-modeling)

## An identifier must stay distinct across independent writers

*A distributed identifier* gives a record a stable name even when independent processes create records at the same time. A database sequence allocates names through one authority. A distributed generator instead reserves disjoint parts of the identifier space for each writer, or draws random values large enough that a repeat is negligible, so most allocations need no coordination.

The design must explain why two writers cannot produce the same name. A timestamp alone is insufficient when two orders arrive in the same millisecond. A timestamp plus a worker number and a sequence can distinguish them, provided each worker number has one live owner and the sequence does not wrap within a millisecond.

Uniqueness is separate from ordering and from permission. A time-ordered identifier keeps index inserts close together and reveals approximate creation time. A random identifier is hard to guess, but holding it does not authorize access to the record. Decide which of these properties the system needs before choosing a format.

## Follow an order service as it changes where its IDs come from

Where should a new order get its ID: from one place that hands them all out, or from the server that takes the order? The scenario below follows an order service through five answers, in seven steps. Step through it with Next, or press Play all.

Its numbers come from a small model. Two order servers share the orders evenly, and each finishes 5,000 orders a second. The ID allocator answers 2,500 calls a second, and an order that gets no ID fails. The orders table finishes 10,000 inserts a second when IDs arrive in rising order. A quarter of its index fits in memory, and an insert that has to read its index page from disk takes 5 times as long, which is what happens to three random IDs in four. The servers are taken to have clocks that agree, so IDs that are sorted within 1 ms are in the order they were made whenever they were made more than a millisecond apart.

Each format moved the coordination somewhere else. The sequence paid for exact order with a call per order, and failed 37.5% of the sale. Blocks cut 4,000 calls a second to 4, but a block of 1,000 lasted only half a second once the allocator stopped. UUIDv4 needed nobody, and its random order cost the orders table three quarters of its capacity. UUIDv7 and Snowflake keep IDs in time order with no call per order: one spends 16 bytes, the other 8 bytes and a lease on a worker number.

The rest of this lesson gives the exact layout and limits of each format. The lab then takes the last step apart: what a Snowflake generator must refuse to do, and what happens when two servers hold the same worker number.

## Sequences, UUIDv4, UUIDv7 and Snowflake compared

*A database sequence* such as a `bigserial` column hands out 1, 2, 3 from one counter. Every insert depends on that database, which is simple until writes span several databases. *Block allocation*, also called hi-lo, reduces the round trips: each application server reserves a range such as 5,001 to 6,000 in one update and hands those values out locally. A crash leaves gaps, and values from different servers interleave out of creation order.

*UUIDv4* is 128 bits, of which 6 are fixed version and variant bits and 122 are random (RFC 9562, section 5.4). No coordination is needed. By the birthday bound, generating a billion of them gives a collision probability near 10^-19, provided the random source is sound. The cost is index locality: each new key lands on a random leaf page of a B-tree index, so once the index exceeds memory, inserts read and split pages across the whole index.

*UUIDv7* (RFC 9562, section 5.7) starts with a 48-bit Unix timestamp in milliseconds, followed by 4 version bits, 12 bits called `rand_a`, 2 variant bits and 62 bits called `rand_b`. Byte order matches creation time to the millisecond, so new keys land near the right edge of a B-tree index, as sequential integers do. Within one millisecond, ordering depends on the generator: section 6.2 lets it use a counter, a random increment or extra clock precision in `rand_a`. PostgreSQL 18 provides `uuidv7()`, which fills `rand_a` with a sub-millisecond timestamp.

*Snowflake*, published by Twitter in 2010, packs an ID into a 64-bit signed integer: one unused sign bit, 41 bits of milliseconds since a custom epoch (Twitter used 1288834974657, in November 2010), 5 bits of datacenter, 5 bits of worker and 12 bits of sequence. That allows 1,024 workers, 4,096 IDs per millisecond per worker, and about 69 years of timestamps. The original generator refuses to issue IDs if the clock moves backward and waits for the next millisecond when the sequence is exhausted.

## Each format moves coordination to a different place

| Format | Size | Coordination | Ordering | Weak point |
|---|---|---|---|---|
| Database sequence | 8 bytes | Every allocation | Strict within one database | Throughput and availability of one authority |
| Block allocation (hi-lo) | 8 bytes | Once per block | Roughly by block | Gaps after crashes; interleaved order |
| UUIDv4 | 16 bytes | None | None | Random B-tree inserts; wider keys |
| UUIDv7 | 16 bytes | None | By millisecond | Exposes creation time; wider keys |
| Snowflake | 8 bytes | Worker number assignment | By millisecond | Clock steps and duplicate worker numbers |

## Ordered IDs help B-trees, concentrate range shards and break JSON numbers

Time-ordered keys help a single B-tree index because recent inserts share the same few pages, which stay in memory. The same property hurts a range-sharded table keyed by that ID. Every new record falls into the highest key range, so the shard owning that range takes all inserts while the others take none. Hash the ID to choose the shard, or lead the shard key with another field such as the customer, when writes must spread.

A 64-bit integer also exceeds the largest integer JavaScript represents exactly, `Number.MAX_SAFE_INTEGER`, which is 2^53 - 1 or 9,007,199,254,740,991. A Snowflake ID generated in 2026 is about 2.1 × 10^18, and `JSON.parse` silently rounds such values: `1850000000000000001` becomes `1850000000000000000`. Send these IDs as strings in JSON, as Twitter's API did with its `id_str` field.

## Each field has a limit that the generator must enforce

A Snowflake-style identifier divides its bits into elapsed time, worker number and a per-tick sequence. Time distinguishes ticks, the worker field distinguishes generators, and the sequence distinguishes allocations by one worker in one tick. Because the fields occupy disjoint bits, different in-range tuples always encode to different integers.

The lab shrinks that layout to 16 bits: 12 timestamp bits, 2 worker bits and 2 sequence bits, so it admits four workers and four IDs per worker per tick. At timestamp 100, worker 1 and sequence 0 encode as 100 × 16 + 1 × 4 + 0 = 1604.

Duplicates come from operations, not from the encoding. A fifth allocation in one tick must wait for the next tick instead of wrapping the sequence to zero. A clock that steps backward must not reuse an earlier timestamp with the same sequence. Two live processes must never hold the same worker number.

## Independent processes need distinct worker numbers

Two order services generate IDs without a database round trip. With worker A assigned 0 and worker B assigned 1, their first IDs at tick 100 differ. If both processes receive worker 0, both start at sequence 0 and both produce 1600, and neither local counter can detect the other.

Worker numbers therefore come from a lease with an owner and an expiry, for example a row or a key in a coordination service that a process renews while it runs. A replacement takes the number only after the old lease expires, and the old process must stop allocating when it cannot renew. Changing the bit layout cannot repair duplicate ownership.

## Exhaust a tick, reverse the clock and duplicate a worker

What breaks uniqueness when the encoding itself is correct? Generate four IDs from A in one tick and request a fifth, then move the clock back and try again.

Then assign worker 0 to both generators and allocate once from each at the same tick.

Assign worker 0 to both generators

Timestamp

100

12 bits

Worker assignment

A: 0 / B: 1

2 bits

Sequence

0..3

2 bits

Generate on A

Generate on B

Next clock tick

Previous clock tick

Allocate a name to inspect its fields.

No identifiers emitted.

The 16-bit layout allows four sequences per worker per tick. Changing worker assignments clears generator state. A production service needs exclusive worker ownership and durable restart handling.

Reset lab

Worker A’s four IDs at tick 100 are 1600 to 1603, and the fifth request is refused until the clock advances. Worker B’s first ID at the same tick is 1604 because its worker field is 1. With both generators on worker 0, B also produces 1600 and the history marks the collision.

## Reject unsafe state before composing the number

Python

```
EPOCH_MS = 1288834974657  # Twitter's custom epochdef next_id(now_ms, datacenter, worker, last_ms, sequence):    if now_ms < last_ms:        raise RuntimeError("clock moved backward")    if not (0 <= datacenter < 32 and 0 <= worker < 32):        raise ValueError("datacenter and worker need 5 bits each")    if now_ms == last_ms:        sequence = (sequence + 1) & 0xFFF        if sequence == 0:            raise RuntimeError("4,096 IDs used this millisecond")    else:        sequence = 0    value = ((now_ms - EPOCH_MS) << 22) | (datacenter << 17) | (worker << 12) | sequence    return value, now_ms, sequence
```

One allocation step in the original Snowflake layout. A real generator holds a lock around it and waits for the next millisecond instead of raising on exhaustion.

The shifts place the sequence in bits 0 to 11, the worker in bits 12 to 16, the datacenter in bits 17 to 21 and the timestamp from bit 22 upward. The range checks keep one field from spilling into another, and the backward-clock check prevents reuse of an earlier millisecond. The caller must keep `last_ms` and `sequence` for the next call, and a restarted process must not resume before the last millisecond it used.

What stays true

Two Snowflake-style IDs are equal only if the same (timestamp, worker, sequence) tuple was allocated twice, so uniqueness holds while each worker number has one live owner, that owner never reuses a millisecond, and its sequence never wraps within one.

## Collisions come from violated allocation assumptions

1. Assigning the same worker number to two live processes. The issueBoth allocate sequence 0 at tick 100 and emit 1600. The fixUse expiring worker leases, and stop allocating when a lease cannot be renewed.
2. Wrapping the sequence after it reaches its bit limit. The issueThe fifth allocation in one tick reuses sequence 0. The fixWait for the next tick before allocating again.
3. Resetting the sequence after a backward clock step. The issueAn earlier timestamp and sequence pair is emitted again. The fixRefuse to allocate until the clock passes the last used millisecond, and persist that value across restarts.
4. Sending 64-bit IDs as JSON numbers. The issueA browser parses `1850000000000000001` as `1850000000000000000` and requests the wrong record. The fixSerialize 64-bit IDs as strings.
5. Using an identifier as proof of access. The issueA caller reads another customer’s order by guessing or obtaining its ID. The fixAuthorize each operation against the authenticated owner.

## Related topics and practice

### Related topics

- [Indexes →](https://whitebox.ac/system-design/concepts/indexes)Why random keys spread B-tree inserts across the index.
- [Sharding →](https://whitebox.ac/system-design/concepts/sharding)Why ordered IDs concentrate writes on one range shard.
- [Replication →](https://whitebox.ac/system-design/concepts/replication)Which generator state survives a writer replacement.

## Further reading

- [rfc-editor.org RFC 9562: UUIDs UUIDv4 and UUIDv7 layouts, monotonicity methods and distributed generation. rfc-editor.org (opens in a new tab)](https://www.rfc-editor.org/rfc/rfc9562)
- [github.com Twitter Snowflake: original IdWorker The 2010 bit layout, clock check and sequence wait. github.com (opens in a new tab)](https://github.com/twitter-archive/snowflake/blob/snowflake-2010/src/main/scala/com/twitter/service/snowflake/IdWorker.scala)
- [postgresql.org PostgreSQL: UUID functions `uuidv7()` and `uuidv4()` in PostgreSQL 18. postgresql.org (opens in a new tab)](https://www.postgresql.org/docs/current/functions-uuid.html)

Read

Previous lesson:Consistent hashing

Next lesson:Observability

0

## Comments

No comments yet.

Post

## On this page

1. [Distributed identifiers](https://whitebox.ac/system-design/concepts/unique-ids#concept)
2. [IDs for an order service](https://whitebox.ac/system-design/concepts/unique-ids#central-to-local)
3. [UUIDv4, UUIDv7, Snowflake](https://whitebox.ac/system-design/concepts/unique-ids#formats)
4. [Formats compared](https://whitebox.ac/system-design/concepts/unique-ids#formats-table)
5. [IDs in indexes and clients](https://whitebox.ac/system-design/concepts/unique-ids#storage)
6. [Time, worker, sequence](https://whitebox.ac/system-design/concepts/unique-ids#mechanism)
7. [Two order writers](https://whitebox.ac/system-design/concepts/unique-ids#scenario)
8. [Generate and collide](https://whitebox.ac/system-design/concepts/unique-ids#lab)
9. [Encode the fields](https://whitebox.ac/system-design/concepts/unique-ids#code)
10. [What stays true](https://whitebox.ac/system-design/concepts/unique-ids#invariant)
11. [Common mistakes](https://whitebox.ac/system-design/concepts/unique-ids#mistakes)
12. [Related topics and practice](https://whitebox.ac/system-design/concepts/unique-ids#see-also)
13. [Further reading](https://whitebox.ac/system-design/concepts/unique-ids#reading)
