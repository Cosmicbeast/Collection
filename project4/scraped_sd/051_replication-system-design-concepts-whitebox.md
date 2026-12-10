# Replication: System design concepts | WhiteBox

Source: https://whitebox.ac/system-design/concepts/replication

---

System Design

15 of 63 lessons read

· 150 XP

24%

Distributed

Performance

Overview

Curriculum

1. 1  Foundations   8/8
2. 2  Data   6/11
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

Lesson 6 of 11

# Replication

See replication lag, fix the read-your-writes bug it causes, and compare multi-leader and leaderless replication, quorums and conflict resolution.

2,553 words · 12 min read Key topic  Ultra Premium Useful background: [Storage engines](https://whitebox.ac/system-design/concepts/storage-engines)

## Replication and replication lag

*Replication* keeps copies of the same database on multiple machines. A copy can answer reads near a user or replace a failed machine. Keeping those copies current takes time, so two successful requests can observe different versions of the same row.

You change your display name from Asha to Meera and press Save. The page reloads and still says Asha. A later reload says Meera. The app saved to the leader, the database accepting writes, but read from a follower that had not applied the change. The delay between the leader and that readable copy is *replication lag*.

Input

write name = "Meera" to the leader; read from a follower 3 s behind

Output

the page shows "Asha" for 3 more seconds

## Follow a database from one copy to three

Why would the app read from a follower at all, and what else does that delay cost? The scenario below follows a profile service from one database to a leader with two followers, and then through the loss of the leader, in seven steps. Step through it with Next, or press Play all.

Its numbers come from a small model. Each copy of the database finishes 5,000 requests a second, reads or writes alike, and a copy sent more than that fails the rest. Users send 200 writes a second throughout. Every save is followed half a second later by a read of the saved page, and that read is stale when it reaches a copy that has not applied the save yet. Stale reads counts those reads, and Writes lost counts the writes the service confirmed and no longer has. A follower that keeps up is a tenth of a second behind; from the fourth step the followers have the lags of the widget further down, 1 second and 3. In this model a follower applies each change as soon as it arrives, so its lag is also the changes it has not received.

The followers took the reads off the leader, and from then on every copy except the leader was a little in the past. That gap cost twice. While everything was running, 200 reads a second missed the reader's own save, until the application sent those reads to a copy that had the write. When the leader crashed, the same gap decided what was lost: the 200 writes that had not reached Follower 1.

The rest of this lesson takes the two halves in turn: what a leader can wait for before it confirms a write, and how a read can be routed to a copy that is recent enough.

## One copy takes writes, the others follow

In leader-follower replication, the leader orders writes and records changes in a log. Followers receive the records and replay them to build their own copies. Physical replication, such as PostgreSQL streaming replication, sends write-ahead log records; logical replication sends changes at a higher level, such as inserted rows. Either way, receiving a change and making it visible to queries are separate steps.

With asynchronous replication, a normally durable commit can return after the leader flushes its own log, without waiting for a follower. If the leader becomes unavailable before a follower receives a confirmed write, promoting that follower can lose the write. If the original leader recovers with its disk intact, its local copy may still contain it.

Synchronous replication waits for a configured acknowledgment from one or more followers. That acknowledgment might mean received, flushed to durable storage, or applied and visible to reads. PostgreSQL distinguishes these with remote_write, on and remote_apply. Waiting for a durable copy protects against more failures; waiting for replay also prevents that acknowledged follower from serving the old name in a new query. Each additional wait adds latency, and commits can block when the required followers are unavailable.

## Save a name and read it back

Follower 1 applies the leader's log 1 second late and Follower 2 applies it 3 seconds late. What does a user who just saved a new name see on each reload when reads go to any follower, and what changes when each read must reach a copy that has applied that user's last write?

Any follower

Read your writes

- Leader takes every write Asha log 1 of 1
- Follower 1 1 s behind Asha log 1 of 1
- Follower 2 3 s behind Asha log 1 of 1

Save name "Meera"

Reload profile

Wait 1 s

t = 0 s

Reset

With any-follower routing, the first reload after a save shows the old name. One second later Follower 1 has the write and Follower 2 does not, so alternating reloads switch between the new name and the old one: the page goes back in time. Read-your-writes routing skips any copy behind your last write and falls back to the leader, so you see your own change every time.

## The guarantees users notice

| Guarantee | The bug without it | A common fix |
|---|---|---|
| Read your writes | you save and see the old value | read from a copy that has applied your write position, or from the leader |
| Monotonic reads | a comment count reads 12, then an older version says 11 | require each read to reach the last position the user observed |
| Consistent prefix | you see a reply before the message it answers | preserve the dependency order when applying and reading related writes |

Read-your-writes protects the changes this user made. Monotonic reads protect versions this user has already seen, including changes made by other people. Consistent-prefix reads preserve the order of dependent changes. Readers can satisfy these guarantees while still missing newer writes made elsewhere.

## Two ways to read your own writes

One approach sends a user's reads to the leader for a fixed interval after a write. This reduces stale reads when lag stays below that interval, but elapsed time cannot prove that a follower has caught up. A stalled follower may remain behind after the timer expires. For a strict guarantee, keep the leader route until there is evidence that another copy contains the write.

A position-based approach records a replication position at or after the committed write. Before serving the next read, the router checks that a follower has replayed at least that position. PostgreSQL exposes replay progress through `pg_last_wal_replay_lsn()`. If no follower qualifies, the application can wait within a deadline or read from the current leader.

The read must start a fresh snapshot after the replay check; an already-open repeatable-read transaction can still see its older snapshot. Failover also changes the routing problem: position tokens need the correct cluster history, and a new leader must contain the promised write. A log position alone cannot recover a write lost during an unsafe promotion.

## Multi-leader replication and write conflicts

Single-leader replication sends every write to one node, so a user far from it pays a long round trip, and a failed leader stops writes until a follower is promoted. *Multi-leader* replication lets several nodes accept writes, typically one leader per region, and each leader forwards its changes asynchronously to the others. A user in Singapore writes to the Singapore leader at local latency, and an outage in one region leaves the others writing. Offline-capable apps work the same way: a phone that edits a calendar while offline acts as a leader whose changes replicate when it reconnects.

The cost is *write conflicts*. If one user renames a document to Plan A in Singapore while a colleague renames it to Plan B in Frankfurt, both leaders commit locally and discover the disagreement only when the changes cross. Neither write saw the other, so there is no true order to recover. The system needs a resolution rule, and every replica must apply the same rule so that all copies converge.

*Last write wins* (LWW) attaches a timestamp to each write and keeps the highest. It converges, but it discards the other write silently, and with clock skew the discarded write can be the one that happened later in real time. Cassandra resolves concurrent writes to each column this way. The alternatives keep information. A store can keep concurrent versions as siblings and let the application merge them, as Amazon's Dynamo did for shopping carts, accepting that a deleted item can reappear after a merge. Data types with defined merges, such as counters and sets built as conflict-free replicated data types (CRDTs), combine concurrent updates automatically.

Telling a conflict apart from an ordinary overwrite needs causal metadata. A *version vector* keeps one counter per replica, and each replica increments its own counter when it accepts a write. If every counter in version X is at least the matching counter in Y, X has seen Y and may replace it; if each has a counter the other lacks, the two are concurrent and must be resolved. Many designs avoid conflicts altogether by giving each record a home region that accepts all of its writes.

## Leaderless replication and quorums

*Leaderless* replication, described in Amazon's 2007 Dynamo paper and used by Cassandra and Riak, has no leader at all. A write goes to all N replicas of a key, and the coordinating node reports success once W of them acknowledge it. A read asks R replicas and returns the newest version among their answers, judged by version metadata or timestamp. There is no failover: a slow or failed replica is simply one of the N that did not answer.

Choosing W + R > N makes every read set overlap every write set in at least one replica. With N = 3, W = 2 and R = 2, the configuration the Dynamo paper reports as common, any two replicas that acknowledged a write and any two that answer a read share at least one node, so a completed write is visible to a later read. Each operation waits only for the fastest W or R replicas, so one slow replica adds no latency. Lowering W or R makes that operation faster and removes the overlap: with W = 1, a write succeeds as soon as one replica stores it.

Replicas that missed a write catch up in three ways. With *read repair*, a coordinator that sees a stale version during a read writes the newer version back to the stale replica. With *anti-entropy*, a background process compares replicas, using Merkle trees over key ranges in Dynamo, and copies missing data. With *hinted handoff*, a write meant for a replica that is down goes to another healthy node together with a hint naming the intended owner, and that node delivers it when the owner recovers. Hinted handoff keeps writes available through failures, but this *sloppy quorum* counts acknowledgments from nodes outside the key's home replicas, so W + R > N no longer guarantees that a read reaches a replica holding the write.

## Why W + R > N does not make reads linearizable

Overlap is weaker than linearizability. Suppose N = 3 and a write of the value 2 has so far reached one replica. Reader A's quorum includes that replica and returns 2. Reader B starts after A has finished, reaches the other two replicas and returns the old value 1. The new value appeared and then disappeared, which a linearizable register forbids. A read can close this gap by writing the newest value it saw back to a quorum before returning, at the price of a write round on every read.

Other cases break the guarantee as well. A write that reached fewer than W replicas is reported as failed but is not rolled back where it landed, so later reads may or may not return it. Under last write wins, a write stamped by a clock running behind can be discarded although it happened later. Sloppy quorums remove the overlap entirely. When an operation needs linearizability, such as claiming a unique username, leaderless stores provide it through a separate mechanism: Cassandra's lightweight transactions run a Paxos consensus round to perform a compare-and-set within one partition.

## Single-leader, multi-leader and leaderless compared

| Topology | Who accepts writes | Conflicts | When a node fails | Examples |
|---|---|---|---|---|
| Single leader | One leader per data set | None between replicas; the leader orders all writes | Writes stop until a follower is promoted | PostgreSQL and MySQL replication, MongoDB replica sets |
| Multi-leader | One leader per region or device | Concurrent writes conflict and need a resolution rule | Other regions keep accepting writes | Cross-region active-active deployments, offline-first apps |
| Leaderless | Any replica; success after W acknowledgments | Resolved by timestamps, siblings or merges | Reads and writes continue while W and R replicas answer | Dynamo, Cassandra, Riak |

Data that needs one authoritative order per record, such as balances, bookings and unique names, usually has a single leader per record or per shard. Multi-leader and leaderless designs suit data whose concurrent updates have a safe merge.

What stays true

Within one leader history, a follower can expose only changes it has applied. A routing guarantee must check the history and replay position required by the read.

Without a leader there is no single history to check. A leaderless read is only as fresh as the replicas it reaches, so quorum overlap, repair and conflict resolution together decide what a client can see.

## Replication bugs that reach users

1. Reading a user's own data from any follower right after they save it. The issueThe opening problem: the profile reloads with the old name, and users press Save again. The fixRoute reads after a write by the write's log position, or to the leader.
2. Round-robin reads across followers with different lag. The issueA user refreshes and the unread count goes 4, 3, 4 as reads alternate between copies. The fixKeep reads on a follower while it advances, and carry the last observed position when routing to a replacement.
3. A fixed "leader for 1 second after a write" rule. The issueA long analytics query on a follower pushes its lag to 10 seconds, and the 1-second rule serves stale data for the other 9. The fixFor read-your-writes, check the committed write position. Use lag thresholds to control freshness for other reads.
4. Resolving every concurrent write with last write wins. The issueTwo regions update the same cart within one second; the write stamped by the faster clock silently discards the other customer action. The fixDetect concurrency with version vectors and merge, use a CRDT, or give each record one home region that accepts its writes.
5. Promoting an asynchronous follower without checking how far behind it is. The issueThe leader dies, the follower that was 2 seconds behind becomes leader, and orders confirmed in those 2 seconds vanish. The fixDefine the acknowledgment and failover policy together, promote a copy containing acknowledged writes, and fence the old leader.

## Copies of data in larger designs

### Related topics

- [Consistency models →](https://whitebox.ac/system-design/concepts/consistency-models)The contracts from eventual to linearizable, and what CAP and PACELC say about them.
- [Sharding →](https://whitebox.ac/system-design/concepts/sharding)Each shard is usually replicated too, so every shard has its own leader and lag.
- [Consensus and leader election →](https://whitebox.ac/system-design/concepts/consensus)How replicas agree on a new leader without ending up with two.
- [Caching strategies →](https://whitebox.ac/system-design/concepts/caching)A cache is another copy that lags behind the database, with a TTL instead of a log.

## Further reading

- [postgresql.org PostgreSQL docs: synchronous_commit The difference between remote receipt, durable flush and query-visible replay. postgresql.org (opens in a new tab)](https://www.postgresql.org/docs/current/runtime-config-wal.html#GUC-SYNCHRONOUS-COMMIT)
- [postgresql.org PostgreSQL docs: Recovery information functions The functions exposing a standby's received and replayed WAL positions. postgresql.org (opens in a new tab)](https://www.postgresql.org/docs/current/functions-admin.html#FUNCTIONS-RECOVERY-CONTROL)
- [postgresql.org PostgreSQL docs: Logical replication Publishing row changes, rather than physical WAL, to subscribers. postgresql.org (opens in a new tab)](https://www.postgresql.org/docs/current/logical-replication.html)
- [allthingsdistributed.com DeCandia et al.: Dynamo, Amazon's highly available key-value store N, R and W quorums, sloppy quorums, hinted handoff, read repair and vector clocks. allthingsdistributed.com (opens in a new tab)](https://www.allthingsdistributed.com/files/amazon-dynamo-sosp2007.pdf)
- [cassandra.apache.org Apache Cassandra: Dynamo architecture Tunable consistency levels and per-column last-write-wins resolution. cassandra.apache.org (opens in a new tab)](https://cassandra.apache.org/doc/latest/cassandra/architecture/dynamo.html)

Read

Previous lesson:Full-text search

Next lesson:Sharding

0

## Comments

No comments yet.

Post

## On this page

1. [Replication and lag](https://whitebox.ac/system-design/concepts/replication#problem)
2. [A leader and two followers](https://whitebox.ac/system-design/concepts/replication#one-to-three-copies)
3. [Leaders and followers](https://whitebox.ac/system-design/concepts/replication#leader)
4. [Watch the lag](https://whitebox.ac/system-design/concepts/replication#replicas)
5. [Three guarantees](https://whitebox.ac/system-design/concepts/replication#guarantees)
6. [Reading your own writes](https://whitebox.ac/system-design/concepts/replication#implement)
7. [Multi-leader replication](https://whitebox.ac/system-design/concepts/replication#multi-leader)
8. [Leaderless quorums](https://whitebox.ac/system-design/concepts/replication#leaderless)
9. [Quorum limits](https://whitebox.ac/system-design/concepts/replication#quorum-limits)
10. [Three topologies](https://whitebox.ac/system-design/concepts/replication#topologies)
11. [What stays true](https://whitebox.ac/system-design/concepts/replication#invariant)
12. [Common mistakes](https://whitebox.ac/system-design/concepts/replication#mistakes)
13. [Related topics and practice](https://whitebox.ac/system-design/concepts/replication#see-also)
14. [Further reading](https://whitebox.ac/system-design/concepts/replication#reading)
