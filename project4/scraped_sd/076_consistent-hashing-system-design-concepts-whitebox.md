# Consistent hashing: System design concepts | WhiteBox

Source: https://whitebox.ac/system-design/concepts/consistent-hashing

---

System Design

41 of 63 lessons read

· 410 XP

65%

Distributed

Performance

Overview

Curriculum

1. 1  Foundations   8/8
2. 2  Data   10/11
3. 3  Messaging and streams   9/11
4. 4  Patterns   9/12
5. 5  Scale and reliability   4/11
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

Lesson 4 of 11

# Consistent hashing

Place keys on a hash ring so adding or removing a server moves only a small share of them.

1,979 words · 9 min read Key topic  Ultra Premium Useful background: [Sharding](https://whitebox.ac/system-design/concepts/sharding), [Load balancing](https://whitebox.ac/system-design/concepts/load-balancing)

## Consistent hashing limits remapping when servers change

*Consistent hashing* assigns keys to servers so a membership change alters only part of the assignment. When a server joins, it receives a share of the keys and the other keys retain their owners. This limits the amount of data to migrate or refill as a cluster grows. Karger and colleagues introduced it in 1997 to spread web caching load across a changing set of cache servers.

Consider four cache servers holding user profiles, with each key routed by `hash(key) % 4`. Adding a fifth changes the divisor to 5. A key keeps its numbered server only when its hash has the same remainder under both divisors. Among 20 consecutive hash values, just four do, so about 80% of uniformly distributed keys change owners.

A cache lookup at a new owner misses until that owner fills the entry. The database can receive a burst of refill traffic just as the cluster expands to handle more load. With balanced consistent hashing, the new fifth server takes about 20% of keys, and keys outside that share keep their existing cache entries.

Input

hash(key) % 4 → hash(key) % 5

Output

about 80% of keys change server; on a hash ring, about 20%

## Follow a cache cluster as a server joins and crashes

What does a change of servers cost a cache cluster, and how much of that cost comes from the rule that places the keys? The scenario below follows the profile cache from the example above as a server joins and a server crashes, first with `hash(key) % n` and then on a hash ring, in six steps. Step through it with Next, or press Play all.

Its numbers come from a small model. Readers ask for 100,000 profiles a second at peak and a tenth of that at night. A cache server finishes 30,000 reads a second and the database 40,000. A read finds its key 95% of the time when the key is on the server the application asks. A key that has just moved to another server misses, and each step shows the moment right after the change, before any moved key has been read back from the database. Hashes are spread evenly, and on the ring every server owns an equal share of the keys. A read takes 2 ms in the application, 1 ms at an idle cache server and 10 ms at an idle database. Each part slows as it fills, to its idle time divided by (1 - load). A part past 100% load turns away what it cannot finish, and the reads it keeps wait behind a full queue, so the latency tile reads queue full. Otherwise latency is the mean over the reads that are answered.

With `hash(key) % n`, adding a server and losing one each moved 80% of the keys. At peak the database was asked for 81,000 reads a second, twice what it can finish, and 41% of reads failed. The same change at a tenth of the traffic went through, but a crash does not wait for a quiet hour.

On the ring the same two events each moved 20% of the keys: the ones the new server took, and the ones the lost server held. The database had a fifth of the cache to refill instead of four fifths, 24,000 reads a second, and it had room for that. The next section explains the rule that keeps every other key in place, and the widget after it lets you watch single keys move.

## Put servers and keys on the same circle

Imagine the hash output range as a circle, with the largest value followed by zero. Hash each server's stable name to a position and hash each profile key into the same range. The key belongs to the first server at or clockwise after its position, wrapping through zero when needed. Every client can compute the same owner from the same hash function and membership list.

When server E joins, it takes the interval after its preceding server up to E itself. Those keys previously belonged to the next server clockwise. Keys outside that interval keep their owners because their first clockwise server has not changed. Removing E transfers its interval to the next server and leaves the remaining assignments intact.

An implementation usually stores sorted server positions and finds the first position at or after the key with binary search. With V positions, that costs O(log V) per lookup and O(V) routing metadata. The diagram's clockwise walk describes the ownership rule; a client does not need to inspect each point in order.

## Add and remove servers

How many keys move when a server joins, and how evenly do they spread? Twenty keys sit on a ring with servers A to D. Add server E and compare the keys that move on the ring with the count for `hash % n`, then remove a server.

Then give each server 8 points on the ring and compare the spread.

Add server E

1 point per server

8 points per server

- Server A3×
- Server B1×
- Server C13×
- Server D3×

Moved on the ring

·

Would move with hash % n

·

Reset

With one point per server, C owns 13 of the 20 keys, because its point happens to follow a long empty arc. With 8 points per server the split becomes 7, 4, 4 and 5. Adding E then moves 5 keys, all of them onto E, while `hash % n` would move 17.

## Virtual nodes spread each server’s share

One random position can give a server a much larger interval than its neighbors. Assigning several positions to each physical server creates virtual nodes. Each server then owns several smaller intervals, reducing imbalance across a large sample of independently hashed keys. The tiny set of 20 keys in the widget can still be uneven.

When a physical server leaves, its intervals can pass to several surviving servers. This distributes refill or migration work more widely. A larger machine can receive more positions as a capacity weight. More positions also increase routing metadata and maintenance work, so their count is a design parameter to measure.

Even equal key counts can hide unequal load. One celebrity profile may receive more reads than thousands of other profiles combined, and the ring still assigns that key to one owner. Replicating hot cached values or adding a small per-process cache can spread those reads. Splitting a writable counter across keys requires a separate aggregation policy.

What stays true

Changing one server's membership changes ownership only on the intervals it gains or gives up. With balanced ownership, adding a server to N servers moves about 1/(N+1) of keys.

## Other ways to get the same property

| Scheme | How a key picks a server | Used for |
|---|---|---|
| Ring with virtual nodes | first point clockwise from the key | Cassandra, memcached client libraries such as ketama |
| Rendezvous (highest random weight) | the server with the largest hash(key, server) | small clusters, CDN selection |
| Jump consistent hash | a short loop over the bucket count, no stored ring | sharded storage where servers are numbered 0 to n - 1 |
| Maglev hashing | a precomputed lookup table | software load balancers |

Rendezvous hashing compares a score for every server on each lookup and needs no ring. Jump hash needs no stored table at all, but only for servers numbered 0 to n - 1, and shrinking the count can only remove the highest-numbered server. Rings and rendezvous hashing accept arbitrary server names.

## Remapping names the owner; the data still has to move

Remapping only names the new owner of a key. It does not move any data or coordinate the writes that happen during the move, and that part depends on what the servers hold.

A *cache* needs no transfer: the new owner misses on each moved key and refills it from the database. The cost is a burst of database reads when a server joins or leaves. The share of moved keys sets the size of that burst, and refills are often rate limited or warmed in advance.

A *database* must copy the moved range to the new owner while it keeps accepting writes. A typical sequence streams a snapshot of the range, then the changes made since the snapshot, then briefly pauses writes to that range, applies the last changes and switches ownership. Clients that still route by the old membership must be redirected or retried. Replicas also need care: a key stored on the next three virtual nodes clockwise may land on only one or two physical machines, so replica placement skips virtual nodes belonging to a machine already chosen.

Production systems have also moved away from the plain ring. The Dynamo paper itself describes moving from random tokens to equal-sized partitions assigned to nodes, because random tokens made bootstrapping a new node and archiving the data slow. Amazon DynamoDB, the later managed service, splits each table into partitions that each hold a contiguous range of hashed keys and splits partitions as they grow. Cassandra still uses token rings, but since version 4.0 its default is 16 tokens per node, down from 256, chosen by an allocator rather than at random.

## Cap each server at a multiple of the average

A ring balances the number of keys, not the load per key. *Consistent hashing with bounded loads* (Mirrokni, Thorup and Zadimoghaddam) adds a capacity to every server: at most (1 + ε) times the average load. A key, or a client connection, walks clockwise from its position as usual but skips any server that is already full. A small ε gives an even spread and moves more keys when membership changes; a large ε moves fewer keys and tolerates more imbalance.

Vimeo implemented this in HAProxy to route video requests to cache servers and reported cache bandwidth falling by a factor of about eight, and Google uses it in Cloud Pub/Sub. It suits workloads where a few keys are popular enough to overload their ring owner.

## Consistent hashing mistakes in practice

1. One point per server. The issueIn the widget, server C owns 13 of 20 keys while B owns 1. The fixUse many virtual nodes per server, and check the spread with real key samples.
2. Expecting the ring to balance traffic. The issueA celebrity's profile key takes 30% of all reads, and every one of them goes to the single server that owns it. The fixFind hot keys and replicate them, add a small local cache in the app, or split the key with suffixes.
3. Clients with different server lists. The issueOne app server has learned that E joined and another has not. They send the same key to different caches, so updates land in one and reads come from the other. The fixVersion membership and define how clients using an older version redirect, retry or complete a request during the change.
4. Keeping each key on one server in a storage system. The issueServer D's disk fails and the keys only it held are gone. The fixStore each key on the next few distinct servers clockwise, as Dynamo does with its preference list.

## Related topics and practice

### Related topics

- [Sharding →](https://whitebox.ac/system-design/concepts/sharding)A ring limits placement changes; online migration handles the moved data and concurrent writes.
- [Caching strategies →](https://whitebox.ac/system-design/concepts/caching)Cache clusters use a ring so that one new node costs a fraction of the hit rate.
- [Load balancing →](https://whitebox.ac/system-design/concepts/load-balancing)Hash-based balancing keeps a user on the same backend, and Maglev does it with a table.
- [Replication →](https://whitebox.ac/system-design/concepts/replication)Ring successors are where Dynamo-style stores put a key's replicas.

## Further reading

- [cs.princeton.edu Karger et al.: Consistent Hashing and Random Trees STOC 1997: the paper that introduced consistent hashing for web caches. cs.princeton.edu (opens in a new tab)](https://www.cs.princeton.edu/courses/archive/fall09/cos518/papers/chash.pdf)
- [allthingsdistributed.com Dynamo: Amazon's highly available key-value store SOSP 2007: rings, virtual nodes and preference lists. allthingsdistributed.com (opens in a new tab)](https://www.allthingsdistributed.com/files/amazon-dynamo-sosp2007.pdf)
- [arxiv.org A fast, minimal memory, consistent hash algorithm Lamping and Veach on jump consistent hash. arxiv.org (opens in a new tab)](https://arxiv.org/abs/1406.2294)
- [research.google Google Research: Consistent hashing with bounded loads The capacity-capped ring, with the Vimeo and Pub/Sub deployments. research.google (opens in a new tab)](https://research.google/blog/consistent-hashing-with-bounded-loads/)
- [cassandra.apache.org Apache Cassandra: Token rings and virtual nodes Physical ownership, virtual nodes and the operational cost of more tokens. cassandra.apache.org (opens in a new tab)](https://cassandra.apache.org/doc/latest/cassandra/architecture/dynamo.html)

Read

Previous lesson:File and media storage

Next lesson:Unique IDs

0

## Comments

No comments yet.

Post

## On this page

1. [The problem](https://whitebox.ac/system-design/concepts/consistent-hashing#problem)
2. [A server joins and crashes](https://whitebox.ac/system-design/concepts/consistent-hashing#join-and-crash)
3. [The ring](https://whitebox.ac/system-design/concepts/consistent-hashing#ring)
4. [Try the ring](https://whitebox.ac/system-design/concepts/consistent-hashing#ring-widget)
5. [Virtual nodes](https://whitebox.ac/system-design/concepts/consistent-hashing#virtual-nodes)
6. [What stays true](https://whitebox.ac/system-design/concepts/consistent-hashing#invariant)
7. [Variants](https://whitebox.ac/system-design/concepts/consistent-hashing#variants)
8. [Moving the data](https://whitebox.ac/system-design/concepts/consistent-hashing#data-movement)
9. [Bounded loads](https://whitebox.ac/system-design/concepts/consistent-hashing#bounded-loads)
10. [Common mistakes](https://whitebox.ac/system-design/concepts/consistent-hashing#mistakes)
11. [Related topics and practice](https://whitebox.ac/system-design/concepts/consistent-hashing#see-also)
12. [Further reading](https://whitebox.ac/system-design/concepts/consistent-hashing#reading)
