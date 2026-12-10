# Data modeling: System design concepts | WhiteBox

Source: https://whitebox.ac/system-design/concepts/data-modeling

---

System Design

10 of 63 lessons read

· 100 XP

16%

Distributed

Performance

Overview

Curriculum

1. 1  Foundations   8/8
2. 2  Data   1/11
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

Lesson 1 of 11

# Data modeling

Link rows with primary and foreign keys, decide which row stores each fact, and choose when to copy a value or embed a list.

1,407 words · 7 min read   Ultra Premium Useful background: [API design](https://whitebox.ac/system-design/concepts/api-design)

## What should each record in a database hold?

Before you create a table or a collection, you decide which records the application keeps, what each field means and how records point to each other. That is *data modeling*. A good model stores each fact once, in the record it describes. It copies a value only for a stated reason. It lets the database reject records that make no sense, such as an order for a customer who doesn't exist.

This lesson follows one online shop that sells kitchenware. Its database holds customers, their orders, the products in each order and the categories the shop sorts products into.

## How do records point to each other?

Each row has a *primary key*: a value (or a set of values) that no other row in its table has. It is usually a number the database assigns when it creates the row. The number means nothing else, so it never has to change. A customer keeps key 42 after changing their name. A row points to another row by storing that row's primary key in a column of its own, a *foreign key*. The table can also declare that column a foreign key (a foreign key constraint). The database then rejects any value that matches no row.

Which table stores the key depends on how many rows are on each side. A customer places many orders, but each order has one customer (one-to-many), so each order stores its customer's key. A product can be in many categories, and a category holds many products (many-to-many). A product row can't name all its categories in one key column, and a category row can't name all its products. So a *join table* stores one row for each pair. Step through both.

Customers

2

Orders

3

Orders of customer 42

2

**primary key **foreign key: another row's primary key **rejected by the database

Step through it

Each order stores its customer's key

Customer 42 has placed orders 1 and 3. Customer 57 has placed order 2. Each order row stores its customer's key in `customer_id`. The arrow points to the customer row with that key. Placing an order adds a row to `orders` and doesn't change the customer's row.

1/4

## Which row should store each fact?

Suppose the shop sells a blue mug for $10.00, and a customer orders one. Later, the shop renames the mug and raises its price. The order page rebuilds the receipt from the database each time the customer opens it. What should the receipt show?

Which fact each value records is a design decision. This shop decides:

- A cart shows today's name and price, facts about the product. A cart item stores only the product's key and looks them up.
- A receipt shows the name and price the customer agreed to, facts about the order. The order line (one row per product in an order) stores them.

The order line copies them from the product when the order is placed, and nothing changes them afterwards. That copy is called a *snapshot*. It starts equal to the product's values, but it is a different fact.

Each fact is then stored once, in the row it describes. That is called *normalization*. Switch between three ways to store the order line, and step through.

Key only

Key and price

Key, price and name

Order 1's receipt

Blue mug, $10.00

Agreed for order 1

Blue mug, $10.00

Receipts that are right

1 of 1

**primary key **foreign key **snapshot **written by the edit **not what the customer agreed to

Switch and step through it

Order 1 is placed

The order line stores two keys: `order_id` 1 and `product_id` 1. The receipt looks up the name and the price by the mug's key: Blue mug, $10.00.

1/3

Name each snapshot column for when it was copied, like `price_at_purchase`. The name tells the next developer not to update it when the product changes. The line keeps the product's key too, for returns and sales reports.

To take the snapshot, copy the values from `products` in the statement that adds the order line:

SQL

```
INSERT INTO order_lines  (order_id, product_id,   name_at_purchase, price_at_purchase)SELECT 1 AS order_id, id, name, priceFROM productsWHERE id = 1;
```

The SELECT reads the mug's row as it is now. The INSERT stores its name and price in order 1's line.

## When is it worth copying a value?

Suppose cart 7 holds the mug and the teapot. Each cart item stores a product's key, not its name. To show the cart, the database reads its two items. Then it looks up each item's product by key, to get the name. In all, it reads four rows.

You can decide to copy each product's name into its cart items. Then showing the cart reads only the two items. Storing the same fact in more than one row, to save reads, is called *denormalization*.

A snapshot never changes, but this copy must always match the product. Suppose the mug is also in two other carts. When the mug is renamed, all three copies must change too.

The rename and the copies can be written in one transaction (a group of writes that take effect together, or not at all). Or a background job (a program that runs apart from page requests) can update the copies later. Switch between looking the name up and these two ways of updating copies, and step through.

Look up the name

Copy, same transaction

Copy, updated by a job

Rows read for cart 7

4

Lookups by key

2

Copies of the mug's name

0

**primary key **foreign key **copied value **read **written **copy not updated yet

Switch and step through it

Show cart 7

The page reads cart 7's 2 items. Then it looks up the 2 products by key, to get their names. That is 4 rows.

1/3

Start without copies. A lookup by primary key is one of the cheapest reads a database makes. Copy a value only when both of these are true:

- Pages read the value far more often than it changes.
- You have measured that the lookups make those pages too slow.

## When should one record hold others inside it?

So far, each order is a row of its own that stores its customer's key. A document database, such as MongoDB or DynamoDB, stores each record as a document: nested data, like JSON. A customer's document can then hold the customer's orders inside it. That is called *embedding*.

The other choice is a *reference*: each order is a document of its own that stores its customer's key. Which to use is a design decision.

Suppose the shop kept its customers in DynamoDB instead. DynamoDB calls a document an item. An item can't grow past 400 KB. Each customer's item holds a 1 KB profile, and each order takes 2 KB.

DynamoDB charges each read and write for the whole item, even to read or change one field. A write costs one write unit per KB of the item. Switch between the two designs and step through.

Orders inside the customer

Orders on their own

Read to show the name

5 KB

Write units for order 2

5

Orders saved

2 of 2

**read to show the name **written for the newest order **rejected: over the size limit

Switch and step through it

Order 2

Customer 42's item holds the 1 KB profile and two orders of 2 KB each: 5 KB. Showing the customer's name reads all 5 KB. Adding order 2 cost 5 write units.

1/3

So embed a list that stays short and is read together with the record that holds it, like an order's lines. When a list keeps growing, like a customer's orders, store each entry as its own document.

MongoDB allows a bigger document, up to 16 MB. That is room for about 8,000 of these orders. But showing the customer's name would still read every one of them.

What stays true

Each fact is stored in the row it describes. Other rows that need it store that row's key and look it up. A copy kept to save reads must change whenever the original does.

## Common mistakes

1. Building old receipts from the product row. The issueAfter the mug goes from $10.00 to $12.00, order 1's receipt shows $12.00 for a $10.00 purchase. The fixStore the agreed name and price in the order line, as a snapshot taken when the order is placed.
2. Storing a many-to-many relationship as a list in one column. The issueWith `category_ids = '1,2'` in each product row, the database can't check the keys inside the string. A deleted category's key stays in the lists. The fixUse a join table: one row per pair, with a foreign key to each side.
3. Embedding a list that grows without limit. The issueWith 2 KB orders, a customer's 200th order would make their DynamoDB item 401 KB. The write fails. The fixStore each order as its own record that holds the customer's key.
4. Copying a value without deciding how the copies are updated. The issueNothing updates the copies. After the rename, the product page shows Ocean mug, but all three carts that hold the mug still show Blue mug. The fixLook the value up by its key. If you copy it, update every copy in the same transaction as the rename, or with a background job.

## Where you'll see this

### Related topics

- [Indexes →](https://whitebox.ac/system-design/concepts/indexes)How the database finds rows by a column other than the primary key, such as every product in one category.
- [Transactions and isolation →](https://whitebox.ac/system-design/concepts/transactions)Keep several rows correct together when requests overlap.
- [Choosing SQL or NoSQL →](https://whitebox.ac/system-design/concepts/sql-vs-nosql)Which data model and database fit a workload's reads, writes and scale.
- [Event sourcing →](https://whitebox.ac/system-design/concepts/event-sourcing)Store every change as an event instead of overwriting the current row.

## Further reading

- [postgresql.org PostgreSQL: Constraints Primary keys, foreign keys and unique constraints, and the rows each one rejects. postgresql.org (opens in a new tab)](https://www.postgresql.org/docs/current/ddl-constraints.html)
- [mongodb.com MongoDB: Embedded data in your schema When to embed related data in one document, and the 16 MB limit on a document. mongodb.com (opens in a new tab)](https://www.mongodb.com/docs/manual/data-modeling/embedding/)
- [docs.aws.amazon.com Amazon DynamoDB: Constraints The 400 KB maximum item size, among the other limits a key design has to fit. docs.aws.amazon.com (opens in a new tab)](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/Constraints.html)
- [docs.aws.amazon.com Amazon DynamoDB: Read and write operations Reads and writes are billed by the size of the whole item. docs.aws.amazon.com (opens in a new tab)](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/read-write-operations.html)
- [docs.aws.amazon.com Amazon DynamoDB: Projection expressions A read returns only the attributes it names, but it is billed by the whole item's size. docs.aws.amazon.com (opens in a new tab)](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/Expressions.ProjectionExpressions.html)

Read

Previous lesson:Design principles

Next lesson:Indexes

0

## Comments

No comments yet.

Post

## On this page

1. [A shop's records](https://whitebox.ac/system-design/concepts/data-modeling#concept)
2. [Keys and relationships](https://whitebox.ac/system-design/concepts/data-modeling#keys)
3. [Reference or snapshot](https://whitebox.ac/system-design/concepts/data-modeling#owners)
4. [Copies for speed](https://whitebox.ac/system-design/concepts/data-modeling#copies)
5. [Embed or reference](https://whitebox.ac/system-design/concepts/data-modeling#documents)
6. [What stays true](https://whitebox.ac/system-design/concepts/data-modeling#invariant)
7. [Common mistakes](https://whitebox.ac/system-design/concepts/data-modeling#mistakes)
8. [Related topics and practice](https://whitebox.ac/system-design/concepts/data-modeling#see-also)
9. [Further reading](https://whitebox.ac/system-design/concepts/data-modeling#reading)
