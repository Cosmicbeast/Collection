# Choosing SQL or NoSQL: System design concepts | WhiteBox

Source: https://whitebox.ac/system-design/concepts/sql-vs-nosql

---

System Design

18 of 63 lessons read

· 180 XP

29%

Distributed

Performance

Overview

Curriculum

1. 1  Foundations   8/8
2. 2  Data   9/11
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

Lesson 9 of 11

# Choosing SQL or NoSQL

Choose among relational, document, key-value, wide-column and graph databases from the access patterns, transactions and scaling a workload needs.

2,220 words · 10 min read   Ultra Premium Useful background: [Data modeling](https://whitebox.ac/system-design/concepts/data-modeling), [Transactions and isolation](https://whitebox.ac/system-design/concepts/transactions), [Sharding](https://whitebox.ac/system-design/concepts/sharding), [Consistency models](https://whitebox.ac/system-design/concepts/consistency-models)

## Choosing a database means choosing what it makes cheap

"SQL or NoSQL" is shorthand for a more useful question: *which data model and storage design serve this workload's access patterns, transactions and scale*. A relational database stores tables and lets any query join them. NoSQL is a family of different models, namely documents, key-value items, wide-column partitions and graphs. Each one makes certain operations cheap by arranging the data for them in advance, and makes others expensive or unavailable.

Two workloads show the range. A payments ledger moves money between accounts: every transfer must debit one row and credit another atomically, auditors ask new questions every quarter, and the data fits on one large server. A chat service stores billions of messages that are almost always read as "the latest 50 messages in channel c9", written at a very high rate and never joined with anything. The first is a relational workload. The second is the workload wide-column stores were built for; Discord, for example, partitions its messages by channel and a fixed time window.

Most applications look more like the ledger than the chat log. The relational model has absorbed many ideas from its competitors, such as JSON columns, and Stonebraker and Pavlo's 2024 review of six decades of data models concludes that it remains the dominant choice. A NoSQL store is the better choice when a specific access pattern, write rate or data shape gives it a concrete advantage, and a design should name that pattern.

Input

ledger: atomic transfers, new audit queries each quarter; chat: "latest 50 in a channel", very high write rate, no joins

Output

ledger in a relational database; chat history in a wide-column store partitioned by (channel, time bucket)

## Five data models and what each makes cheap

| Model | Examples | Unit of storage | Cheap | Expensive |
|---|---|---|---|---|
| Relational | PostgreSQL, MySQL | Rows in tables, linked by keys | Joins, ad hoc queries, constraints, multi-row transactions | Write throughput beyond one primary, without sharding or a distributed SQL system |
| Document | MongoDB | A nested JSON-like document, up to 16 MiB | Reading or replacing one whole aggregate; fields that vary between records | Facts shared by many documents; queries that cut across documents |
| Key-value | DynamoDB, Redis | An item found by its key; DynamoDB adds a sort key within a partition | Single-key reads and writes at high volume; ordered reads within one partition | Any question the key design did not anticipate |
| Wide-column | Cassandra, ScyllaDB, Bigtable | Rows grouped into partitions and sorted by clustering columns | High write rates; reading a slice of one partition in order | Joins, aggregates across partitions, transactions across partitions |
| Graph | Neo4j | Nodes and relationships, both with properties | Multi-hop and variable-length traversals | Scans and totals over the whole dataset |

The relational and document rows are close relatives in practice: PostgreSQL stores and indexes JSON in `jsonb` columns, and MongoDB runs multi-document transactions. The larger differences come from how each system partitions data across machines and what it guarantees across partitions, which the sections below follow through.

## List the reads and writes before choosing

Start from a written list of operations with their rates and latency targets: load an order with its lines, 2,000 a second, under 20 ms; show a customer's newest orders, 5,000 a second; total units sold per product per month, a few times a day; place an order and reserve its stock atomically, 500 a second. For each operation, note the key it starts from and the data it must return.

A relational schema is designed around entities, so an operation added later can usually be served with a new query and an index. Key-value and wide-column schemas are designed around the operations themselves. AWS's DynamoDB guidance says not to design the schema until you know the questions it must answer, and Cassandra's documentation describes its data modeling as query-driven. In those stores, an item or partition is laid out so that one question is answered by one read, and a second question that needs a different key or order gets a second table or index, written alongside the first.

The decision usually follows from that list. If it is short, stable and dominated by lookups on a known key at high volume, a partitioned store fits. If it is long, changes every quarter, or needs joins and totals over the same data, a relational database fits, and its frequent operations can stay fast with the right indexes.

## Run four shop operations against five data models

How does each model serve the same four operations, and how many machines does each one reach? Choose a cell to see the operation in that product's own language, then compare the rows: which model has no poor fit, and which operation does only one model serve well?

| Model | Newest orders | Monthly sales | Checkout | Fraud ring |
|---|---|---|---|---|
| RelationalPostgreSQL | **Fits | **Fits | **Fits | **Extra work |
| DocumentMongoDB | **Fits | **Extra work | **Extra work | **Poor fit |
| Key-valueDynamoDB | **Fits | **Poor fit | **Extra work | **Poor fit |
| Wide-columnCassandra | **Fits | **Poor fit | **Poor fit | **Poor fit |
| GraphNeo4j | **Extra work | **Extra work | **Fits | **Fits |

Relational · PostgreSQL

#### Units sold per product in October

Fit

Fits

Reaches

One primary server

```
SELECT l.product_id, sum(l.qty)
FROM order_lines l JOIN orders o ON o.id = l.order_id
WHERE o.created_at >= '2026-10-01'
  AND o.created_at < '2026-11-01'
GROUP BY l.product_id;
```

One query scans October's order lines on one server. Running it on a read replica keeps the report away from checkout traffic.

The document, key-value and wide-column stores split their data into 4 partitions by customer id. The relational and graph stores each write to one primary.

A customer's newest orders is the pattern every partitioned store is designed for: the partition key routes the query to one partition, and the sort key or clustering column returns rows already in order. The monthly sales report reverses the picture. Partitioned by customer, the document store must ask all four shards, and the key-value and wide-column stores need a full scan or a second structure written with every order. Checkout must change three records together; the relational and graph stores run one transaction on one primary, DynamoDB needs a separate transaction call with its own limits, and Cassandra's compare-and-set stops at one partition. The fraud-ring traversal is the one operation where the graph store is clearly ahead. Only the relational row has no poor fit, which is why it is the usual default.

## What each model guarantees about transactions and reads

Relational databases run multi-statement ACID transactions with configurable isolation, and enforce constraints such as foreign keys, unique indexes and checks on every write. A transfer that debits one account and credits another commits both changes or neither, and a `CHECK (balance >= 0)` constraint rejects an overdraft whichever code path attempted it.

NoSQL systems scope their guarantees to the unit they partition by. A write to one MongoDB document, one DynamoDB item or one Cassandra partition is atomic. Beyond that unit the products differ: MongoDB has supported multi-document transactions since version 4.0 on replica sets and 4.2 on sharded clusters; DynamoDB's `TransactWriteItems` changes up to 100 items atomically within one region; Cassandra's lightweight transactions perform a compare-and-set inside one partition using Paxos, and its released versions offer no general transaction across partitions.

Reads have their own settings. DynamoDB reads are eventually consistent unless a request asks for a strongly consistent read, and its global secondary indexes are always eventually consistent. Cassandra lets each request choose a consistency level such as ONE or QUORUM; writing and reading at QUORUM makes the two sets of replicas overlap, so the read sees the latest acknowledged write. Each choice trades latency and availability for freshness, as the consistency models lesson explains.

When a design needs a rule that spans many records, such as stock that must never go negative under concurrent orders or a ledger that must balance, a store without cross-record transactions moves that work into the application as conditional writes, sagas with compensations or reconciliation jobs. Count that work as part of the cost of the choice.

## How each model grows past one machine

One relational primary with read replicas serves a large share of applications for a long time. Replicas take read traffic, and the primary handles writes, as the replication lesson describes. Writes are what eventually outgrow one machine. Past that point the relational options are sharding in the application, as the sharding lesson describes, or a *distributed SQL* database such as Google Spanner or CockroachDB, which partitions tables across machines while keeping SQL and transactions and pays for transactions that span partitions with coordination between machines.

Key-value and wide-column stores partition from the start. Two papers describe the two lineages: Amazon's Dynamo (2007) spreads keys over a hash ring of replicas with tunable quorums, and Google's Bigtable (2006) splits sorted rows into ranges served by many machines. Adding machines adds capacity for workloads whose operations each touch one partition. An operation that touches many partitions pays for every one it touches, and a hot key still lands on one partition however many machines the cluster has.

Discord's message store shows both sides. Messages are partitioned by channel and a fixed time window, so reading a channel's recent history touches one partition. In 2022 Discord moved from Cassandra to ScyllaDB, a Cassandra-compatible database, and reported shrinking the cluster from 177 nodes to 72, with p99 read latency falling from between 40 and 125 ms to 15 ms. The same partitioning meant that a very busy channel concentrated its reads on a few partitions, which Discord handled with an intermediate data service that coalesces concurrent requests for the same rows into one database query.

## Example workloads and a store that fits each

| Workload | Deciding requirement | Fitting choice |
|---|---|---|
| Payments ledger | Atomic multi-row transfers, constraints and new audit queries | Relational |
| Product catalog with varied attributes | Each product read and written as a unit; fields differ by category | A document store, or relational with a jsonb column |
| Sessions and shopping carts | Get and put by one key at high volume, with expiry | Key-value, such as Redis or DynamoDB |
| Chat history or sensor readings | Append-heavy, read as the newest slice of one channel or device | Wide-column, partitioned by channel or device plus a time bucket |
| Fraud rings and recommendations | Variable-depth traversals over relationships | A graph database beside the relational system of record |
| Live leaderboard | Rank and score updates held in memory | Redis sorted sets, rebuilt from durable scores |
| Product search | Ranked text matching | A search engine fed from the database |

Several stores in one product is common, and each added store is another system to run, back up and keep consistent with the others. Every choice above names the requirement that decided it; when no requirement points elsewhere, the default is one relational database.

What stays true

An operation is cheap only when the data it needs is stored together and in the order it is read; every other operation pays for a scan, a scatter-gather, a second copy or application code.

Relational databases let indexes and joins provide that arrangement after the schema exists. Partitioned stores require it up front, in the choice of partition and sort keys, which is why their schemas follow the list of operations.

## Database choices that fail later

1. Choose a NoSQL store because it scales. The issueA team puts a 50 GB order database in a wide-column store, then rebuilds checkout as a saga and writes a nightly job for every new report. The fixStart from the operations and their rates, and partition only the parts that a measured workload requires.
2. Design key-value tables like relational ones. The issueOrders and customers in separate DynamoDB tables need two round trips for every order page and a full Scan for the admin search. The fixLay items out for the known queries, choosing partition keys, sort keys and indexes per access pattern.
3. Assume a secondary index is as fresh as its table. The issueA seller saves a product, and an immediate query through a DynamoDB global secondary index still returns the old category. The fixRead the base table when freshness matters, or design the flow to tolerate index lag.
4. Partition by a key that one entity dominates. The issueA channel with a million members concentrates its reads on one partition, which saturates while the rest of the cluster sits idle. The fixAdd a time bucket or another component to the partition key, and coalesce or cache reads of hot partitions.
5. Store relationships in documents and traverse them in the application. The issueA three-hop fraud check becomes three dependent rounds of queries across shards, each waiting for the previous one. The fixUse a graph database, or a relational recursive query, for traversal-heavy features.

## Data models across the roadmap

### Related topics

- [Data modeling →](https://whitebox.ac/system-design/concepts/data-modeling)Entities, relationships and the first relational or document decision.
- [Transactions and isolation →](https://whitebox.ac/system-design/concepts/transactions)Isolation levels and the anomalies a single-primary database prevents.
- [Sharding →](https://whitebox.ac/system-design/concepts/sharding)Partition keys, hot keys and queries that cross shards.
- [Consistency models →](https://whitebox.ac/system-design/concepts/consistency-models)Which values a read may return under each consistency setting.
- [Replication →](https://whitebox.ac/system-design/concepts/replication)Leader, multi-leader and leaderless replication behind these stores.
- [Full-text search →](https://whitebox.ac/system-design/concepts/search)When ranked text search belongs in a dedicated engine.

## Further reading

- [db.cs.cmu.edu Stonebraker and Pavlo: What Goes Around Comes Around... And Around... (2024) A review of data models since the 1960s, and why the relational model keeps absorbing its rivals. db.cs.cmu.edu (opens in a new tab)](https://db.cs.cmu.edu/papers/2024/whatgoesaround-sigmodrec2024.pdf)
- [docs.aws.amazon.com Amazon DynamoDB: NoSQL design Designing tables from known access patterns, with partition and sort keys. docs.aws.amazon.com (opens in a new tab)](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/bp-general-nosql-design.html)
- [docs.aws.amazon.com Amazon DynamoDB: Transactions TransactWriteItems, its limits and its conflict handling. docs.aws.amazon.com (opens in a new tab)](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/transaction-apis.html)
- [mongodb.com MongoDB: Data modeling Embedding versus referencing, and storing data that is read together in one document. mongodb.com (opens in a new tab)](https://www.mongodb.com/docs/manual/data-modeling/)
- [mongodb.com MongoDB: Transactions Multi-document transactions on replica sets and sharded clusters. mongodb.com (opens in a new tab)](https://www.mongodb.com/docs/manual/core/transactions/)
- [cassandra.apache.org Apache Cassandra: Data modeling Query-driven modeling with partition keys and clustering columns. cassandra.apache.org (opens in a new tab)](https://cassandra.apache.org/doc/latest/cassandra/developing/data-modeling/intro.html)
- [neo4j.com Neo4j Cypher Manual: Variable-length patterns Quantified relationships for traversals of a bounded number of hops. neo4j.com (opens in a new tab)](https://neo4j.com/docs/cypher-manual/current/patterns/variable-length-patterns/)
- [allthingsdistributed.com DeCandia et al.: Dynamo (SOSP 2007) The partitioned, replicated key-value design behind many NoSQL stores. allthingsdistributed.com (opens in a new tab)](https://www.allthingsdistributed.com/files/amazon-dynamo-sosp2007.pdf)
- [usenix.org Chang et al.: Bigtable (OSDI 2006) Sorted rows split into tablets, the origin of the wide-column model. usenix.org (opens in a new tab)](https://www.usenix.org/conference/osdi-06/bigtable-distributed-storage-system-structured-data)
- [discord.com Discord: How Discord stores trillions of messages Partitioning by channel and time window, hot partitions, and the move to ScyllaDB. discord.com (opens in a new tab)](https://discord.com/blog/how-discord-stores-trillions-of-messages)
- [postgresql.org PostgreSQL: JSON types Document-shaped data in jsonb columns, with GIN indexing. postgresql.org (opens in a new tab)](https://www.postgresql.org/docs/current/datatype-json.html)

Read

Previous lesson:Consistency models

Next lesson:Distributed transactions

0

## Comments

No comments yet.

Post

## On this page

1. [Data models](https://whitebox.ac/system-design/concepts/sql-vs-nosql#concept)
2. [Five data models](https://whitebox.ac/system-design/concepts/sql-vs-nosql#models)
3. [Start from access patterns](https://whitebox.ac/system-design/concepts/sql-vs-nosql#access-patterns)
4. [Compare the models](https://whitebox.ac/system-design/concepts/sql-vs-nosql#lab)
5. [Transactions and reads](https://whitebox.ac/system-design/concepts/sql-vs-nosql#consistency)
6. [Scaling and partitioning](https://whitebox.ac/system-design/concepts/sql-vs-nosql#scaling)
7. [Worked choices](https://whitebox.ac/system-design/concepts/sql-vs-nosql#choices)
8. [What stays true](https://whitebox.ac/system-design/concepts/sql-vs-nosql#invariant)
9. [Common mistakes](https://whitebox.ac/system-design/concepts/sql-vs-nosql#mistakes)
10. [Related topics and practice](https://whitebox.ac/system-design/concepts/sql-vs-nosql#see-also)
11. [Further reading](https://whitebox.ac/system-design/concepts/sql-vs-nosql#reading)
