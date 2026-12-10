# Sharding: System design concepts | WhiteBox

Source: https://whitebox.ac/system-design/concepts/sharding

---

System Design

16 of 63 lessons read

· 160 XP

25%

Distributed

Performance

Overview

Curriculum

1. 1  Foundations   8/8
2. 2  Data   7/11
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

Lesson 7 of 11

# Sharding

Split data across machines by a shard key, and handle hot keys, cross-shard queries and resharding.

1,974 words · 9 min read Key topic  Ultra Premium Useful background: [Data modeling](https://whitebox.ac/system-design/concepts/data-modeling), [Replication](https://whitebox.ac/system-design/concepts/replication)

## Sharding: splitting writes across owners

*Sharding* divides a dataset into parts that different database servers own. Each part is a shard. A write goes to the shard owning its row, so several servers can process different parts of the write workload at once. This differs from replication, where each copy receives changes to the same data.

Consider a social app whose likes table has grown to 6 TB. In this example, its measured evening peak is 24,000 writes a second and the primary is near its CPU limit. A larger machine bought time, but the team now needs more write capacity than the chosen instance provides. Four shards could reduce the load to about 6,000 writes per shard if their keys distribute the traffic evenly.

Read replicas can remove read work from the primary, but each still has to replay the likes written there. Sharding reduces the write stream handled by each owner. The placement key determines whether this division also keeps the app's common queries local.

Input

likes table: 24,000 writes/s at peak, 6 TB, one primary at 95% CPU

Output

four shards that each own a quarter of the rows take about 6,000 writes/s each, if the key spreads them evenly

## Follow the likes table from one primary to four shards

What does splitting a table across machines fix, and what does the choice of key decide? The scenario below follows the likes table from one primary to four shards, in five steps. Step through it with Next, or press Play all.

Its numbers come from a small model that counts writes only. The app adds 24,000 likes a second in every step. The one primary runs at 95% load under them, and a replica is the same machine doing the same work. Each shard is a smaller machine that takes 10,000 likes a second, and a machine sent more than it can take fails the rest. In the third step the likes are spread evenly over the shards. From the fourth they are the busy second of the widget further down: 4,000 likes spread over 2,000 posts, and 20,000 for post 77 from 20,000 different users.

The primary and its replica both had to apply all 24,000 likes a second. Only giving each row a single owner divided them, and the division was only as even as the key. With the post id as the key, one viral post put 21,090 likes a second on one shard. With the user id the same likes came to about 6,000 a shard, and the price was a like count that asks 4 shards.

The rest of this lesson is about choosing that key. The next section explains how a key places a row, and the widget after it takes this same second of likes and lets you try four keys against three queries.

## A shard key sends each row to one place

A shard key is one or more values used to locate a row's owning shard. If likes are placed by post id, a router receiving post 77 can compute or look up its owner. Every app server must use the same placement information, including during a migration.

Hash placement transforms the key into a broadly distributed number, then assigns that number to a shard. Adjacent post ids can land on different machines. This helps distribute many distinct keys, but a range of original ids no longer corresponds to one physical range. A hash cannot divide traffic to one exceptionally popular post: its likes still have the same placement key.

Range placement assigns intervals of the original key space. A date query can visit only the intervals it overlaps. However, if each new row has a later timestamp, the newest range receives the current write stream. A broad historical query may still visit many ranges.

Directory placement records the assignment explicitly, for example tenant A belongs to shard 2. Moving a tenant changes that mapping after its data moves. The directory adds a lookup or a cached mapping, and its availability and update protocol become part of the request path.

The router may live in a client, a proxy such as Vitess VTGate, or the database. A query containing the shard key can target its owner. A query without it needs another routing aid, such as a secondary lookup index, or a fanout to the candidate shards.

## Split one busy second of likes four ways

The `likes` table has one row per like: `post_id`, `user_id` and `created_at`. Four shards each take up to 10,000 writes a second, and a normal second brings 4,000 likes spread over 2,000 posts. When post 77 goes viral and 20,000 extra likes arrive in one second, which shard key keeps every shard under its limit, and how many shards must each common query then ask?

hash(post_id)

the post

created_at

time ranges

hash(user_id)

the user who liked

hash(post_id) + suffix

the post, hot post split four ways

Post 77 goes viral: 20,000 more likes a second

Writes in the busiest second. The dashed line is what one shard can take: 10,000 writes a second.

- Shard 1hash % 4 = 0  972 /s
- Shard 2hash % 4 = 1  1,090 /s
- Shard 3hash % 4 = 2  974 /s
- Shard 4hash % 4 = 3  964 /s

| Query | Shards asked |
|---|---|
| Has user 9 liked post 77? | 1 of 4 |
| How many likes does post 77 have? | 1 of 4 |
| Every like in the last 5 minutes | 4 of 4 |

The busiest shard gets 1,090 writes a second, under its limit of 10,000.

With the viral post, `hash(post_id)` sends all 20,000 extra likes to one shard: 21,090 writes a second, 2.1 times its limit, while the other three handle about 970 each. Keying on `created_at` puts every like made now in the newest quarter, so one shard takes all 24,000 writes and three take none, viral post or not.

`hash(user_id)` spreads the load evenly, about 6,000 per shard, because 20,000 different people liked the post. In exchange, counting the likes on post 77 now asks all four shards. Splitting only the hot post four ways also gives about 6,000 per shard, and only post 77's count has to ask all four shards.

## Choose the key from your queries

List the high-volume queries and the values each request already has. In this app, checking whether a user liked a post carries both user id and post id. It can target one owner under either of those keys. Counting a post's likes carries post id; listing a user's likes carries user id. A single placement cannot keep both lists together.

Next, compare key counts with traffic. A million distinct posts can still produce skew if post 77 receives most likes today. Ordered ids create a different problem under range placement: new rows concentrate at one end even when no individual id is popular. Hashing many distinct users spreads that workload, while hashing the single viral post does not.

When both access paths matter, keep a second projection under another key. A post-keyed likes table can feed a user-keyed list through change data capture. This makes each list local, but the second copy consumes storage and can lag. A write confirmation and its immediate read need a policy for that delay, just as with replication.

## Four ways to place rows

| Scheme | Spreads writes | Range scans | Adding a shard | Used by |
|---|---|---|---|---|
| `hash(key) mod N` | many distinct keys spread statistically | ask candidate shards | moves about N/(N+1) when growing to N+1 | simple application-level sharding |
| Hash ring | many distinct keys spread statistically; hot keys remain hot | ask candidate shards | about 1/(N+1) with balanced ownership | Cassandra, Riak, ScyllaDB keyspaces without tablets |
| Range | unevenly if new keys cluster | only overlapping ranges | split and move a range | HBase, Bigtable, CockroachDB, MongoDB ranged sharding |
| Directory | as you assign keys | depends on the assignment | move single tenants | multi-tenant SaaS, Vitess lookup vindexes |

The consistent hashing lesson shows why a ring moves only the share of keys the new shard takes over.

## What gets harder after the split

A global query may contact every shard and wait for the slowest response it needs. Even aggregation requires care. If each post belongs to one shard, merging each shard's top 10 can find the global top 10. If likes for each post are split across user-keyed shards, local top lists can omit a post whose combined count is largest. The system must combine counts correctly or maintain a separate aggregated view.

A local transaction cannot atomically change rows owned by two independent databases. A transfer across shards needs a distributed transaction protocol or an application workflow with explicit recovery. Two-phase commit coordinates an atomic decision but prepared participants can retain locks while waiting for recovery. A saga commits steps separately and compensates failures, which exposes different intermediate states. Co-locating rows used in one transaction avoids this extra coordination.

A unique index on shard 2 cannot detect an equal value on shard 3. Global email uniqueness needs a common authority for that email, such as a table routed by normalized email, or database support for global constraints. Locally generated UUIDs reduce id-allocation coordination, while Snowflake-style ids require safe worker assignments. Neither choice enforces an unrelated business constraint such as unique email.

Resharding changes ownership while requests continue. A typical migration copies rows, streams later changes, validates the target, and switches routing with a controlled cutover. Writes need a single valid owner through that transition. Fixed logical shards can reduce future placement changes: 256 logical partitions on four machines can be moved among more machines without changing the key-to-partition calculation.

## Shard after the cheaper fixes

Use measurements to establish the exhausted resource: CPU, storage, write bandwidth or a contention point. A missing index or expensive query may consume capacity that a simpler change can recover. Replicas can offload reads; batching can reduce transaction overhead; archiving old rows can shrink the active dataset. Compare these options before adding distributed ownership to queries and migrations.

In a design discussion, estimate both stored bytes and peak work, then state the capacity assumption you need to test. For example, 500 million rows at 2 KB each is roughly 1 TB before indexes and replication. That count alone establishes neither the machine's write capacity nor the need to shard. Benchmark a representative write path and leave headroom for growth and recovery.

What stays true

The placement rule identifies a logical owner for each row. Replicas can copy that owner's data; queries need the placement key or another access path to locate it.

A hot key stays on one shard however many shards you add. Only splitting the key itself spreads its load.

## Shard keys that fail on the first busy day

1. Range sharding on `created_at` or an auto-increment id. The issueEvery insert lands in the newest range. In the likes example, one shard takes all 24,000 writes a second while three sit idle. The fixHash the key, or put a hashed bucket in front of the time: `(hash(user_id) % 16, created_at)`.
2. Picking the key from the table instead of the queries. The issueLikes keyed by `user_id` make "count the likes on this post" ask every shard, and that count runs on every post view. The fixKey on the column the hottest query filters on, and keep a second copy under another key for the next query.
3. Adding shards to fix one hot key. The issuePost 77 still hashes to one owner with 4 shards or 64. More machines reduce unrelated load but cannot divide the viral post's writes. The fixSplit the hot key (77#0 to 77#3) and sum on read, or absorb it before the database: a cache for reads, a buffered counter for writes.
4. Sharding with `hash(key) % N` and planning to change N later. The issueGoing from 4 to 5 shards moves about 80% of the rows while the system serves traffic. The fixUse a hash ring, or many fixed logical shards mapped onto machines, so growth moves whole slices.

## Shard keys in larger designs

### Related topics

- [Consistent hashing →](https://whitebox.ac/system-design/concepts/consistent-hashing)How to place keys so that adding a shard moves only a small share of them.
- [Replication →](https://whitebox.ac/system-design/concepts/replication)Each shard is usually a primary with its own replicas: replicas spread reads, shards spread writes.
- [Distributed transactions →](https://whitebox.ac/system-design/concepts/distributed-transactions)What to do when one action has to change rows on two shards.
- [Unique IDs →](https://whitebox.ac/system-design/concepts/unique-ids)Allocating distinct ids across writers without a central counter per record.

## Further reading

- [vitess.io Vitess: Reshard Copying data, verifying it and switching traffic during online resharding. vitess.io (opens in a new tab)](https://vitess.io/docs/reference/vreplication/reshard/)
- [mongodb.com MongoDB: Choose a shard key Cardinality, frequent values, monotonic keys and query routing. mongodb.com (opens in a new tab)](https://www.mongodb.com/docs/manual/core/sharding-choose-a-shard-key/)
- [cassandra.apache.org Apache Cassandra: Dataset partitioning Hash ownership, token ranges and replicas across physical nodes. cassandra.apache.org (opens in a new tab)](https://cassandra.apache.org/doc/latest/cassandra/architecture/dynamo.html)

Read

Previous lesson:Replication

Next lesson:Consistency models

0

## Comments

No comments yet.

Post

## On this page

1. [What sharding splits](https://whitebox.ac/system-design/concepts/sharding#problem)
2. [One primary to four shards](https://whitebox.ac/system-design/concepts/sharding#one-primary-to-shards)
3. [Routing a row](https://whitebox.ac/system-design/concepts/sharding#routing)
4. [Pick a shard key](https://whitebox.ac/system-design/concepts/sharding#simulator)
5. [Choosing the key](https://whitebox.ac/system-design/concepts/sharding#choosing)
6. [Placement schemes](https://whitebox.ac/system-design/concepts/sharding#schemes)
7. [Cross-shard work](https://whitebox.ac/system-design/concepts/sharding#cross-shard)
8. [When to shard](https://whitebox.ac/system-design/concepts/sharding#when)
9. [What stays true](https://whitebox.ac/system-design/concepts/sharding#invariant)
10. [Common mistakes](https://whitebox.ac/system-design/concepts/sharding#mistakes)
11. [Related topics and practice](https://whitebox.ac/system-design/concepts/sharding#see-also)
12. [Further reading](https://whitebox.ac/system-design/concepts/sharding#reading)
