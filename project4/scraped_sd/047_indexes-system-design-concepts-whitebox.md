# Indexes: System design concepts | WhiteBox

Source: https://whitebox.ac/system-design/concepts/indexes

---

System Design

11 of 63 lessons read

· 110 XP

17%

Distributed

Performance

Overview

Curriculum

1. 1  Foundations   8/8
2. 2  Data   2/11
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

Lesson 2 of 11

# Indexes

Read a query plan, pick a composite index column order, and know what an index costs on every write.

1,460 words · 7 min read Key topic  Ultra Premium Useful background: [Data modeling](https://whitebox.ac/system-design/concepts/data-modeling)

## How does a database find a few rows in a big table?

An *index* is a sorted copy of one or more columns of a table. Each entry in it also holds where its row is. Because the copy is sorted, the database can jump to the entries it needs and read only their rows.

This lesson follows the online shop from the Data modeling lesson. Its order history page shows one customer's newest orders, and it slows down as the shop grows.

## What does an index save?

Suppose the shop has taken 12 orders so far, from four customers over six days. The history page asks for customer 42's 3 newest orders.

Every table already has an index on its primary key, `id`. That index finds one order by its id. The primary key's index doesn't help the history page, which looks orders up by customer.

Without an index on `customer_id`, the database reads every row of the table. The database keeps customer 42's orders, sorts them by date and returns the newest 3.

Suppose the shop adds an index on `(customer_id, created_at)`, which this lesson calls the history index. Its entries are sorted by customer, then by date within each customer. Step through both.

Rows read

12

Rows returned

3

Sorted after reading

yes

**read and returned **read, then dropped **a match, not read **entry to its row

Step through it

Without the history index, read every row

The database reads all 12 rows, in the order they were placed. Customer 42 placed 4 of them. The database sorts those 4 by date and returns the newest 3.

1/3

Creating the history index takes one statement:

SQL

```
CREATE INDEX ON orders (customer_id, created_at);
```

Suppose the shop grows to 50,000,000 orders: 500,000 customers with 100 orders each, placed 50,000 a day for 1,000 days. Each customer orders about once every 10 days. The rest of the lesson calls this the model with 50,000,000 orders.

In the model with 50,000,000 orders, the page reads all 50,000,000 rows without the history index, and 3 entries and 3 rows with it. The database also has to find the end of customer 42's entries, and the next section shows how.

## How does it find customer 42's entries?

Most databases store an index as a *B-tree*, a tree of pages. A page is a fixed-size block of the database's file: 8 KB in PostgreSQL. The database reads a page at a time: to read one entry, it reads that entry's whole page.

The bottom pages, called leaves, hold the entries in sorted order. An entry's *key* is what the index sorts by: here its customer and day, such as 42, day 1. Each page above the leaves holds the first key of each page below it, with a pointer to that page.

A search starts at the top page, the root, and follows one pointer per level down to a leaf. Suppose each leaf of this small index holds two entries, and each page above holds up to three keys, each with a pointer. Step through the search for customer 42's newest orders, at the end of customer 42's entries.

Pages read

1

Entries read

0

Levels

3

**page read **entry read **row the entry points to **pointer followed

Step through it

Start at the root

The root page holds the first key of each page below it: 42, day 1 and 57, day 5. The end of customer 42's entries comes before 57, day 5. So the search follows the first pointer.

1/5

## Which columns should an index start with?

Here are three queries the shop could run, with the condition each one gives the database:

- customer 42's 3 newest orders: `customer_id = 42`, newest first;
- every order since day 5: `created_at >= day 5`;
- customer 42's orders since day 3: `customer_id = 42` and `created_at >= day 3`.

An index on more than one column is a *composite index*. Which one to create is a design decision. The order of its columns matters most. The database reads an index in runs of entries that sit next to each other, called a *range*.

Switch between three indexes, and step through the three queries.

(customer_id)

(customer_id, created_at)

(created_at, customer_id)

Query

customer_id = 42

, newest first, 3 orders

Entries read

4 of 12

Rows read

4

Sorted after reading

yes

**read and returned **read, then dropped **a match, not read **entry to its row

Switch and step through it

Customer 42's 3 newest orders

This index finds customer 42's 4 entries together. The index has no `created_at` column, so it can't tell which orders are newest. The database reads all 4 rows and sorts them by date to keep the newest 3. In the model with 50,000,000 orders and 100 per customer, that is 100 rows read and sorted on every visit.

1/3

An index reads a range only through the columns it starts with. Put the columns a query compares with `=` first. After them, put the column it compares with `>` or `<`, or sorts by.

`(customer_id, created_at)` serves both queries about one customer. A query on dates alone needs an index that starts with `created_at`.

The join table from the Data modeling lesson follows the same rule. The index on its primary key, `(product_id, category_id)`, finds a product's categories. Finding a category's products needs a second index that starts with `category_id`.

## What does each index cost?

An index is a copy of some of the table's columns, so writing a row also writes to the index. Each new order writes its row, then one entry in every index.

Suppose the orders table also has `status` and `total_cents` columns. Someone adds ten more indexes on these columns and the others, in case a query needs one: twelve in all. The shop's pages run two queries: finding one order by its `id`, and the history page. Switch between three sets of indexes.

Primary key only

Plus the history index

Twelve indexes

Indexes

1

Writes for one order

2

Indexes in use

1 of 1

**a row or entry the order writes **read by the history page **read by no query

Switch and step through it

Place one order

The new order writes its row, and one entry in the primary key's index: 2 writes.

1/2

Each index also takes disk space, and room in memory that the table's own pages could use. So add an index for a query the application runs.

Drop an index that no query reads, unless it enforces a rule. A *unique index* stops two rows from having the same value, even when no query reads it.

## How do you see what the database did?

Put `EXPLAIN ANALYZE` before a query to see its plan. PostgreSQL runs the query and prints each step it took, with the rows that step passed on. Suppose the orders table holds the model's 50,000,000 orders, without the history index:

SQL

```
EXPLAIN (ANALYZE, COSTS OFF, TIMING OFF, SUMMARY OFF)SELECT id, created_at, total_centsFROM ordersWHERE customer_id = 42ORDER BY created_at DESCLIMIT 3;
```

COSTS OFF, TIMING OFF and SUMMARY OFF leave out the planner's estimates and the timings, which change from machine to machine.

Text

```
Limit (actual rows=3.00 loops=1)  Buffers: shared hit=13684 read=402983  ->  Sort (actual rows=3.00 loops=1)        Sort Key: created_at DESC        Sort Method: top-N heapsort  Memory: 25kB        Buffers: shared hit=13684 read=402983        ->  Seq Scan on orders (actual rows=100.00 loops=1)              Filter: (customer_id = 42)              Rows Removed by Filter: 49999900              Buffers: shared hit=13684 read=402983
```

Without the history index.

- Each step marked `->` passes its rows up to the step above it.
- `Seq Scan on orders`: PostgreSQL read the whole table, row by row.
- `Rows Removed by Filter`: in the model with 50,000,000 orders and 100 per customer, PostgreSQL kept customer 42's 100 rows and threw the rest away.
- `Sort`: PostgreSQL then sorted those 100 by date to keep the newest 3.
- `Buffers`: the pages PostgreSQL read, found in its own memory (`hit`) or fetched from the operating system (`read`). Together that is 416,667 pages: the whole table, in the model with 50,000,000 orders.

On a big table, PostgreSQL often splits a scan across several processes. The plan then shows `Parallel Seq Scan` under a `Gather` step, and its row counts are averages per process. That is why PostgreSQL prints rows with two decimals, as in `rows=3.00`. The plan above ran in one process.

Here is the same query with the history index:

Text

```
Limit (actual rows=3.00 loops=1)  Buffers: shared hit=7  ->  Index Scan Backward using orders_customer_id_created_at_idx on orders (actual rows=3.00 loops=1)        Index Cond: (customer_id = 42)        Index Searches: 1        Buffers: shared hit=7
```

With the index on (customer_id, created_at).

- `Index Scan Backward`: PostgreSQL read the index from the end of customer 42's entries, newest first.
- `Index Cond`: the condition that told it where to start.
- `Index Searches: 1`: PostgreSQL went down the tree once.
- `Buffers: shared hit=7`: 7 pages, one for each of the index's 4 levels and one for each of the 3 rows.
- No `Sort` step: the entries came out in date order already.

What stays true

An index finds rows quickly only through the columns it starts with. Put the columns a query compares with `=` first, then the one it reads a range of or sorts by. Every index adds a write to every insert.

## Common mistakes

1. One index per column instead of one index on both. The issueWith separate indexes on `customer_id` and `created_at`, the history page uses the index on `customer_id`. In the model with 50,000,000 orders and 100 per customer, the page reads all 100 of customer 42's rows and sorts them on every visit. The fixCreate one index with the `=` column first: `(customer_id, created_at)`.
2. Putting the range column first. The issueIn the model with 50,000,000 orders and 50,000 a day, `(created_at, customer_id)` reads 1,500,000 entries to find customer 42's 3 orders from the last 30 days. The fixPut the `=` columns first and the range column last.
3. Wrapping the indexed column in a function. The issue`WHERE date(created_at) = '2026-10-25'` compares the function's result, which the index on `created_at` doesn't hold. So the database can't use the index to find that day. The fixCompare the column itself: `created_at >= '2026-10-25' AND created_at < '2026-10-26'`.
4. Indexing every column in case a query needs it. The issueWith twelve indexes, each new order makes 13 writes, and ten of the indexes serve no query. The fixIndex the queries the application runs. Keep an index only if `EXPLAIN` shows a query using it.

## Where you'll see this

### Related topics

- [Data modeling →](https://whitebox.ac/system-design/concepts/data-modeling)The join table whose two directions need two indexes.
- [Storage engines →](https://whitebox.ac/system-design/concepts/storage-engines)How the pages under a B-tree are written, and the log-structured alternative.
- [Full-text search →](https://whitebox.ac/system-design/concepts/search)An inverted index finds words inside text, which a B-tree on the column cannot.
- [Sharding →](https://whitebox.ac/system-design/concepts/sharding)The step after indexing, when one machine cannot hold the rows or the writes.

## Further reading

- [postgresql.org PostgreSQL: Using EXPLAIN How to read a plan: its steps, the rows each passes on, filters and pages. postgresql.org (opens in a new tab)](https://www.postgresql.org/docs/current/using-explain.html)
- [postgresql.org PostgreSQL: Multicolumn indexes Why the columns an index starts with decide which queries it serves. postgresql.org (opens in a new tab)](https://www.postgresql.org/docs/current/indexes-multicolumn.html)
- [use-the-index-luke.com Use The Index, Luke A free guide to indexes and query plans for developers. use-the-index-luke.com (opens in a new tab)](https://use-the-index-luke.com/)

Read

Previous lesson:Data modeling

Next lesson:Transactions and isolation

0

## Comments

No comments yet.

Post

## On this page

1. [What an index does](https://whitebox.ac/system-design/concepts/indexes#problem)
2. [A sorted copy](https://whitebox.ac/system-design/concepts/indexes#sorted-copy)
3. [Inside a B-tree](https://whitebox.ac/system-design/concepts/indexes#b-tree)
4. [Column order](https://whitebox.ac/system-design/concepts/indexes#column-order)
5. [The cost of an index](https://whitebox.ac/system-design/concepts/indexes#write-cost)
6. [Reading a query plan](https://whitebox.ac/system-design/concepts/indexes#query-plan)
7. [What stays true](https://whitebox.ac/system-design/concepts/indexes#invariant)
8. [Common mistakes](https://whitebox.ac/system-design/concepts/indexes#mistakes)
9. [Related topics and practice](https://whitebox.ac/system-design/concepts/indexes#see-also)
10. [Further reading](https://whitebox.ac/system-design/concepts/indexes#reading)
