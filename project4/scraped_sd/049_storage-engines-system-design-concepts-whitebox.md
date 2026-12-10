# Storage engines: System design concepts | WhiteBox

Source: https://whitebox.ac/system-design/concepts/storage-engines

---

System Design

13 of 63 lessons read

· 130 XP

21%

Distributed

Performance

Overview

Curriculum

1. 1  Foundations   8/8
2. 2  Data   4/11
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

Lesson 4 of 11

# Storage engines

Compare how B-trees and LSM trees store updates, and why databases use a write-ahead log.

1,903 words · 9 min read   Ultra Premium Useful background: [Indexes](https://whitebox.ac/system-design/concepts/indexes), [Latency numbers](https://whitebox.ac/system-design/concepts/latency-numbers)

## Storage engines: B-trees and LSM trees

A *storage engine* turns database reads and writes into operations on memory and disk. It chooses how records are arranged, how updates become durable, and how a lookup finds the current value. Two common arrangements are a B-tree, which maintains sorted pages, and a log-structured merge tree (LSM tree), which builds sorted files and merges them later.

Consider a metrics service ingesting 200,000 points a second from 5,000 servers. Keys arrive in random order. In a page-based B-tree, inserts change leaf pages throughout the index. The engine buffers these changes, but a working set larger than memory requires disk reads and later page writes. Many updates to one cached page can share that cost.

An LSM engine first records a write in a log and in a sorted in-memory structure called a memtable. When the memtable fills, the engine writes its entries out as an immutable sorted file, often called an SSTable (sorted string table). This turns random incoming keys into sequential output. A delete cannot change an immutable file, so it writes a marker called a *tombstone* that hides older versions of the key. A read must find the newest version among memory and files; to avoid opening every file, each file carries a *Bloom filter*, a compact bit array that answers either “definitely not in this file” or “possibly in this file”. Background compaction merges files and removes obsolete versions. The batching helps ingestion, but that later merge work still consumes disk bandwidth.

Input

200,000 small writes a second in random key order

Output

B-tree: random page reads and rewrites in place; LSM tree: sequential appends now, merges later

## B-trees update pages in place

A B-tree keeps keys sorted in pages, with internal pages directing a search to the leaf containing its key. PostgreSQL uses 8 KB pages by default, and InnoDB commonly uses 16 KB. An insert modifies a buffered leaf; if there is no room, a split creates another page and updates the parent. High fanout keeps trees shallow, and range scans continue through neighboring leaves after locating the first key.

The buffered page may reach disk long after the transaction commits. Write-ahead logging makes that safe: the engine flushes the log describing a change before flushing the changed data page. After a crash, recovery can redo changes whose pages had not reached disk. PostgreSQL also logs a full-page image on the first modification after a checkpoint when full-page writes are enabled, protecting recovery from partially written pages.

For the metrics service, the relevant cost is the amount of log and page traffic per ingested point. A single small update can cause much larger writes, but several changes to the same cached page can share one flush. Measure the working set and update pattern before estimating disk traffic from row size alone.

## Follow the metrics service's writes to disk

What does each engine ask of the disk when the metrics service runs at full speed? The scenario below follows its write path from a B-tree to an LSM tree, in five steps. Step through it with Next, or press Play all.

Its numbers come from a small model that counts the bytes written to disk each second. A point is 250 bytes, and its record in the write-ahead log is the same size. The B-tree table is far bigger than memory, so each insert also writes back one 8 KB page of 8,192 bytes. The LSM tree writes each point once more when its 64 MB memtable is flushed, and in this example compaction writes it 8 more times. Amplification is the bytes written to disk for each byte of new data. The model leaves out what the disk reads, the pages a B-tree reads in and the files compaction merges, and the full-page images PostgreSQL adds to its log, so both engines need more of the disk than it shows. A disk asked to write more than it can falls behind, and the engine then keeps up with the share of the points the disk can write.

The B-tree fell behind because random keys turned each 250-byte point into an 8 KB page write, so ten times the servers meant ten times the pages. The LSM tree sorted the points in memory and only ever wrote in order, and the same 200,000 points a second needed 500 MB a second where the B-tree asked for 1.7 GB. Its price came later, as compaction: four fifths of its disk writes, enough to halve what the service could keep on a disk sized for the ingest alone.

The widget below runs the same write path on twelve writes, small enough to follow each flush, read and merge one entry at a time.

## Write, flush, read and compact

The memtable holds four keys before it becomes an immutable sorted file. After twelve writes that update ada three times and delete ben, how many files does each read have to open, and what does compaction change about reads and about the total data written?

Key

ada

ben

cho

dev

eli

fay

Write ada = Pune

Delete ada

Read ada

Compact files

Load 12 sample writes

#### Memtable, in memory, 4 keys

- empty

Each write is appended to a log on disk first, so a crash cannot lose what the memtable held.

#### Sorted files on disk (0), newest first

1. No files yet. The memtable is flushed when it holds 4 keys.

Entries you wrote

0

Entries written to disk

0

Write amplification

·

Files read by last read

·

Write a few keys, or load the sample writes, then read a key that was updated.

Reset

The twelve writes make three files. Reading ada opens only the newest file, which holds her latest value, Delhi. Reading ben skips file 3, whose Bloom filter rules ben out, then opens file 2 and finds a tombstone: ben was deleted, even though file 1 still holds his old row. Before compaction, *write amplification*, the entries written to disk divided by the entries the application wrote, is 2.0, because each write went once to the log and once into a file.

Compaction merges the three files into one, keeps the newest version of each key and drops the tombstone. It rewrites 5 entries and raises write amplification to about 2.4. Real engines measure amplification in bytes, including encoding and compression, and may rewrite data through several levels, so the ratio depends on the compaction policy and the workload.

Dropping ben's tombstone is safe here because the merge included every older file. An engine that compacts only some files must keep a tombstone while an older file or an open snapshot could still hold the deleted value; removing it too early makes the deleted value visible again.

## What LSM trees pay in reads, space and compaction

A point read checks the memtable and candidate files for the newest visible version. A Bloom filter can reject a file that lacks the key without reading its data blocks. It can produce false positives, causing an unnecessary read, but a correctly maintained filter cannot reject a key present in that file. Range scans have more work: they merge ordered streams from overlapping files and discard superseded versions.

Updates leave old versions behind, and deletes add tombstones. Until compaction can safely remove them, these consume space and add work to scans. A queue stored as rows can create a particularly expensive pattern: repeatedly scanning its front must skip deleted jobs. Partitioning jobs by time and retiring whole old partitions can reduce that work.

Leveled compaction limits overlap within each level after level zero. This reduces the candidate files for a lookup, at the cost of rewriting overlapping data as files move between levels. Tiered compaction merges similarly sized runs and can reduce write work, but leaves more runs for reads and needs space for both inputs and merge output. The best policy for the metrics service depends on whether sustained ingestion, point lookups or scans consume its budget.

## The trade in one table

|  | B-tree | LSM tree |
|---|---|---|
| A write | modify a buffered page; flush its WAL before flushing the changed page | append to the WAL and the memtable; flush sorted files later |
| Write amplification | log records and flushed pages; buffered updates can share page writes | log, flush and repeated compaction output; policy and workload determine the ratio |
| A point read | one search path, with cached pages avoiding disk reads | memtable and candidate files; filters reject files without the key |
| A range scan | walk neighboring leaves | merge every overlapping file |
| Space | pages left partly empty after splits | old versions and tombstones until compaction |
| Background work | flushing dirty pages; vacuum in Postgres | compaction, which competes with queries for disk |
| Used by | Postgres, MySQL InnoDB, SQL Server, SQLite | RocksDB, Cassandra, ScyllaDB, LevelDB, Bigtable |
| Fits | read-heavy work, range scans, in-place updates | write-heavy ingest: metrics, logs, events, messages |

SQL databases run on both kinds of engine. CockroachDB runs SQL on Pebble, an LSM engine; TiDB stores its data in TiKV, which is built on RocksDB; and MySQL can run on MyRocks. The storage engine sets the write and read costs, whatever query language sits on top.

## Row stores and column stores

B-trees and LSM trees both describe how an engine stores rows. Analytical databases change a different axis: a *column store* keeps each column's values together instead of each row's. A query such as the average order total per day over a billion orders reads two columns rather than every field of every row, and a column of similar values, such as dates or statuses, compresses far better than mixed rows.

Single-row inserts and updates cost more in a column store, because one row touches every column, so these systems load data in batches. Transactional databases such as PostgreSQL and MySQL store rows; warehouses such as Amazon Redshift, Google BigQuery and ClickHouse, and file formats such as Apache Parquet, store columns. Many designs keep both: the row store serves the application, and changes flow into a column store for reporting.

What stays true

An acknowledged durable write must remain recoverable from the log or installed data files. The engine can reclaim old recovery data only after a safe replacement is durable.

## Workloads that fight their storage engine

1. Using an LSM table as a work queue. The issueCompleted jobs leave tombstones. A scan from the queue's old front can inspect many deleted entries while compaction falls behind, increasing latency. The fixUse a real queue, or partition by time so that whole old partitions are dropped instead of deleting rows one by one.
2. Sizing disks for ingest and forgetting compaction. The issueIf 50 MB/s of logical ingest causes 500 MB/s of total engine writes, sizing the disk for 50 MB/s leaves too little bandwidth. Compaction falls behind and candidate files accumulate. The fixSize disk bandwidth for ingest times write amplification, and alert on pending compaction bytes.
3. Random primary keys in a B-tree table. The issueWith UUIDv4 keys every insert lands on a random leaf page. Once the index outgrows memory, inserts read pages from disk and pages split all over the tree. The fixConsider time-ordered keys to improve page locality, then measure contention on the newest pages and the effect on shard placement.
4. Turning off fsync to speed up writes. The issueAfter a power failure, acknowledged writes can be missing and the persisted database can be corrupt because the required ordering of durable writes was not maintained. The fixKeep fsync on and batch commits instead: group commit shares one flush among many writes.

## Storage engines in larger designs

### Related topics

- [Indexes →](https://whitebox.ac/system-design/concepts/indexes)How a B-tree index finds rows, and why column order matters.
- [Replication →](https://whitebox.ac/system-design/concepts/replication)Followers apply the leader's write-ahead log.
- [Change data capture →](https://whitebox.ac/system-design/concepts/cdc)Change data capture streams the same log out to other systems.

## Further reading

- [github.com RocksDB wiki: Overview How the write-ahead log, memtable and sorted tables form an LSM engine. github.com (opens in a new tab)](https://github.com/facebook/rocksdb/wiki/RocksDB-Overview)
- [github.com RocksDB wiki: Leveled compaction How levels are sized and picked for compaction, and what it costs in writes. github.com (opens in a new tab)](https://github.com/facebook/rocksdb/wiki/Leveled-Compaction)
- [postgresql.org PostgreSQL docs: Write-Ahead Logging Why the log comes first, in two pages. postgresql.org (opens in a new tab)](https://www.postgresql.org/docs/current/wal-intro.html)

Read

Previous lesson:Transactions and isolation

Next lesson:Full-text search

0

## Comments

No comments yet.

Post

## On this page

1. [Storage engines](https://whitebox.ac/system-design/concepts/storage-engines#problem)
2. [The B-tree side](https://whitebox.ac/system-design/concepts/storage-engines#b-tree)
3. [From a B-tree to an LSM](https://whitebox.ac/system-design/concepts/storage-engines#write-path)
4. [Build an LSM tree](https://whitebox.ac/system-design/concepts/storage-engines#simulator)
5. [Where LSM trees pay](https://whitebox.ac/system-design/concepts/storage-engines#costs)
6. [B-tree or LSM tree](https://whitebox.ac/system-design/concepts/storage-engines#compare)
7. [Row and column stores](https://whitebox.ac/system-design/concepts/storage-engines#row-column)
8. [What stays true](https://whitebox.ac/system-design/concepts/storage-engines#invariant)
9. [Common mistakes](https://whitebox.ac/system-design/concepts/storage-engines#mistakes)
10. [Related topics and practice](https://whitebox.ac/system-design/concepts/storage-engines#see-also)
11. [Further reading](https://whitebox.ac/system-design/concepts/storage-engines#reading)
