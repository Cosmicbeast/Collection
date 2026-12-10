# Transactional outbox: System design concepts | WhiteBox

Source: https://whitebox.ac/system-design/concepts/transactional-outbox

---

System Design

26 of 63 lessons read

· 260 XP

41%

Distributed

Performance

Overview

Curriculum

1. 1  Foundations   8/8
2. 2  Data   9/11
3. 3  Messaging and streams   8/11
  1. [Message queues](https://whitebox.ac/system-design/concepts/queues)
  2. [Backpressure](https://whitebox.ac/system-design/concepts/backpressure)
  3. [Pub/sub and logs](https://whitebox.ac/system-design/concepts/pub-sub)
  4. [Delivery semantics](https://whitebox.ac/system-design/concepts/delivery-semantics)
  5. [Fan-out on write and read](https://whitebox.ac/system-design/concepts/fan-out)
  6. [Idempotency keys](https://whitebox.ac/system-design/concepts/idempotency)
  7. [Real-time delivery](https://whitebox.ac/system-design/concepts/real-time-delivery)
  8. [Transactional outbox](https://whitebox.ac/system-design/concepts/transactional-outbox)
  9. [Case study: news feed](https://whitebox.ac/system-design/concepts/news-feed)
  10. [Change data capture](https://whitebox.ac/system-design/concepts/cdc)
  11. [Stream processing](https://whitebox.ac/system-design/concepts/stream-processing)
4. 4  Patterns   0/12
5. 5  Scale and reliability   0/11
6. 6  AI systems   1/10

1. [Software & Systems](https://whitebox.ac/spaces/system-design)
2. / [Messaging and streams](https://whitebox.ac/system-design/roadmap)

Lesson 8 of 11

# Transactional outbox

Save a row and publish its event without losing either, by writing the event in the same transaction.

1,724 words · 8 min read Key topic  Ultra Premium Useful background: [Transactions and isolation](https://whitebox.ac/system-design/concepts/transactions), [Idempotency keys](https://whitebox.ac/system-design/concepts/idempotency)

## A transactional outbox saves the change and its publication intent together

*A transactional outbox* is a durable record of an event written in the same database transaction as the business change it describes. A separate relay publishes that record to a broker. This makes an unpublished event recoverable after the application stops, without requiring the database and broker to share a transaction.

A food-delivery app illustrates the need. It saves an order in Postgres and publishes OrderPlaced to Kafka. The restaurant tablet and rider-assignment service use that event to begin their work. If the app commits order 42 and restarts before publication, the database contains an accepted order while those consumers receive no event.

These are two independent writes. Reversing them can publish an event for an order whose transaction later rolls back. The outbox moves both the order and its event intent into Postgres’s commit boundary. After a successful commit, the relay has a row to retry until publication succeeds, even if the original request process has disappeared.

Input

1. COMMIT order 42 2. (process restarts) 3. publish OrderPlaced 42 never runs

Output

order 42 is saved; downstream services receive no event

## Follow 1,000 orders through two crashes

How can a service save an order and publish its event without ever ending up with only one of them? The scenario below sends 1,000 orders through an app crash and then a relay crash, in six steps. Step through it with Next, or press Play all.

Its numbers come from a small model that follows each order. The app crash always catches 5 orders between its two writes. The relay looks at the outbox table every 200 ms and reads 100 rows at a time, and its crash comes after it has published one batch and before it has marked those rows sent. A consumer that saves event IDs skips an ID it already has.

With two separate writes the crash left 5 orders without an event or 5 events without an order, and which of the two depended only on the write that came first. The outbox closed that window by making the event a row in the same transaction as the order. What it could not remove was repetition: the relay published 100 events twice, and the tickets came out right only once the consumer saved each event ID with its own write.

The rest of this lesson takes those pieces apart. The next section explains why no ordering of the two writes works, and the sequence after it steps a single order through both designs one message at a time.

## Swapping the two writes moves the bug

Publishing first leaves a phantom-event risk. Kafka can accept OrderPlaced while Postgres later rejects the order because a constraint fails. The restaurant may act on an order the application never committed. Publishing during an open Postgres transaction has the same problem: rolling that transaction back cannot retract an independently accepted Kafka record.

Publishing after commit leaves a missing-event risk. A process can stop between the two operations, or a publication request can fail while the order remains committed. Adding a retry loop inside the request does not cover a process that never runs again. Recovery needs durable evidence of what remains to publish.

A transaction protocol that includes both resources can coordinate supported participants, but it couples their availability and requires compatible transaction support. Kafka transactions coordinate Kafka records and offsets; they do not automatically include an arbitrary Postgres transaction. The outbox instead accepts asynchronous publication and the possibility of duplicates in exchange for one local atomic commit.

That trade affects the API. “Order accepted” can mean its state and event intent are durable while the restaurant has not yet received it. Expose a later restaurant-confirmed state when the product needs that acknowledgment. Monitor the age of unpublished outbox rows, because a stopped relay preserves correctness evidence while still delaying the customer’s order.

## Crash both designs at their worst moment

Which design still delivers the event when a process dies at the worst moment? Step a dual write and an outbox through the same order, with and without crashes, and compare orders saved, events published and emails sent.

Dual write

Outbox

Crash at the worst moment

App

Database

Broker

Email

1. 1INSERT order 42, COMMIT

Orders in the database

#42

Events on the broker

·

Emails sent

·

← Previous

Next step →

Reset

Step 1 of 3

INSERT order 42, COMMIT

With the crash, dual write ends with one order and no event. The outbox run survives two crashes: the app dies after its commit and the relay dies after publishing. The event is published twice, and the consumer records one email effect by deduplicating its event ID. A real external send also needs the destination guarantee discussed below.

## Write the event as a row, publish it later

Add an `outbox` table. The request writes the order and the event row in the same transaction, so they commit together or not at all.

SQL

```
BEGIN;INSERT INTO orders (id, user_id, total) VALUES (42, 7, 349);INSERT INTO outbox (id, topic, key, payload)  VALUES ('evt-42', 'orders', '42', '{"type": "OrderPlaced", "order_id": 42}');COMMIT;
```

One transaction. If it rolls back, neither the order nor the event exists.

A separate relay reads committed, unsent rows and publishes them. It marks a row sent only after the broker confirms acceptance. If the relay crashes after acceptance and before marking, it publishes the same row again on recovery. Keep the event ID stable so each consumer can recognize that replay.

The transaction proves that a committed order has a publication intent. Eventual publication also requires a functioning relay, recoverable failures and retained outbox data. It does not prove that the restaurant acted on the event. For a database-backed consumer, commit its processed-event marker with its own effect; an external email send still needs a provider idempotency contract or reconciliation.

What stays true

When the order transaction commits, its outbox event intent commits with it. A rollback commits neither. Publication and consumer handling happen later and can repeat, so preserve stable event IDs and protect each downstream effect.

## Three parts you can build in different ways

### Polling relay

SQL

```
SELECT id, topic, key, payload FROM outboxWHERE sent_at IS NULLORDER BY created_at LIMIT 100FOR UPDATE SKIP LOCKED;
```

Example`every 200 ms: read up to 100 rows, publish, set sent_at`

A polling relay periodically claims a bounded batch. SKIP LOCKED allows other relay transactions to work on different unlocked rows. Row locks last only until the database transaction ends, so a relay that publishes after releasing them needs a durable claim or lease. Holding the transaction through publication keeps ownership simple but holds locks during network waits.

Preserving per-order event order requires coordination beyond this work-sharing query. Two relays can claim adjacent events for order 42 and publish them in reverse order. Serialize relay ownership by order key, or use an ordered capture path and preserve that ordering through publication. A polling interval also adds delay and database read load.

### Log tailing (CDC)

Python

```
outbox INSERT in the WAL  -> Debezium outbox router  -> Kafka topic "orders", key 42
```

Example`a connector publishes committed changes after reading the transaction log`

Change data capture reads committed database changes from the transaction log and turns outbox inserts into messages. Debezium’s outbox event router does this for a table with `aggregatetype`, `aggregateid` and `payload` columns: it routes each row to a topic named after its aggregate type and uses the aggregate ID as the message key. Events leave in commit order with no polling query, and a connector restart can publish some events twice.

In PostgreSQL the connector reads through a logical replication slot, and the slot keeps every WAL segment the connector has not yet confirmed. A stalled or deleted connector therefore makes WAL accumulate until the source disk fills. Setting `max_slot_wal_keep_size` caps that retention, but a slot that exceeds the cap loses WAL it needs, becomes unusable, and the connector must take a new snapshot. Alert on retained WAL per slot and drop slots whose connector is gone.

Use the order ID as the message key to place one order’s events on the same Kafka partition. This preserves publication order within that partition; it cannot repair events that an earlier stage already published in the wrong order.

### Inbox on the consumer

SQL

```
BEGIN;INSERT INTO processed (consumer, event_id)VALUES ('tickets', 'evt-42')ON CONFLICT DO NOTHINGRETURNING event_id;-- a row came back: first delivery, apply the effectUPDATE tickets SET printed = true WHERE order_id = 42;COMMIT;-- no row came back: already handled, skip the UPDATE
```

Example`the second evt-42 inserts nothing, returns no row and skips the update`

The consumer records the event ID in the same transaction as its protected database update. `ON CONFLICT DO NOTHING RETURNING` tells the handler whether this delivery inserted the marker: a returned row means first delivery, and no row means the event was already handled, so the handler commits without the update and acknowledges. A transaction failure rolls back both records so a later delivery can try again.

Scope the unique key by consumer when several handlers independently process the same event. Keep markers for the replay horizon, and treat a malformed event as unresolved work rather than repeatedly blocking every later event.

## Ways an outbox still loses or garbles events

1. Publishing to the broker inside the transaction, before `COMMIT`. The issueThe broker accepts evt-42, then `COMMIT` fails on a constraint. Every consumer acts on an order that does not exist. The fixOnly write the outbox row inside the transaction. Publish after the commit, from the relay.
2. Publishing rows in parallel with no ordering. The issueOrder 42 is placed and then canceled within a second. Two relay threads race, and `OrderCancelled` reaches the restaurant before `OrderPlaced`. The fixSerialize each order’s relay path or use an ordered capture design, then use the order ID as the broker partition key. A key preserves the order it receives; it cannot repair reversed publication.
3. Consumers that assume each event arrives once. The issueAfter a relay restart, evt-42 arrives twice and the restaurant prints two tickets for one order. The fixRecord processed event IDs in the consumer's database, in the same transaction as the effect.
4. Never deleting sent rows. The issueAt 2 million orders a day the table gains 60 million rows a month, and backups and vacuum slow down with it. The fixDelete or drop partitions of rows sent more than a few days ago.

## The outbox in larger designs

### Related topics

- [Idempotency keys →](https://whitebox.ac/system-design/concepts/idempotency)The consumer side of the outbox: a repeated event ID must not repeat the effect.
- [Delivery semantics →](https://whitebox.ac/system-design/concepts/delivery-semantics)Distinguish durable publication intent, repeated delivery and the downstream effect that commits once.
- [Change data capture →](https://whitebox.ac/system-design/concepts/cdc)Log tailing turns the outbox table into a stream without polling.
- [Sagas →](https://whitebox.ac/system-design/concepts/sagas)Each saga step commits its state and its next command together, which is an outbox.

## Further reading

- [microservices.io microservices.io: Transactional outbox The pattern page, with the polling and log-tailing relays. microservices.io (opens in a new tab)](https://microservices.io/patterns/data/transactional-outbox.html)
- [docs.aws.amazon.com AWS: Transactional outbox pattern Database commit boundaries, duplicate messages and ordered notifications. docs.aws.amazon.com (opens in a new tab)](https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/transactional-outbox.html)
- [debezium.io Debezium: Outbox event router The log-tailing relay: the outbox table columns, topic routing and message keys. debezium.io (opens in a new tab)](https://debezium.io/documentation/reference/stable/transformations/outbox-event-router.html)
- [postgresql.org PostgreSQL: Replication settings max_slot_wal_keep_size, the cap on WAL a replication slot may keep. postgresql.org (opens in a new tab)](https://www.postgresql.org/docs/current/runtime-config-replication.html)

Read

Previous lesson:Real-time delivery

Next lesson:Case study: news feed

0

## Comments

No comments yet.

Post

## On this page

1. [Transactional outbox](https://whitebox.ac/system-design/concepts/transactional-outbox#problem)
2. [1,000 orders, two crashes](https://whitebox.ac/system-design/concepts/transactional-outbox#orders-two-crashes)
3. [Why reordering fails](https://whitebox.ac/system-design/concepts/transactional-outbox#why-not)
4. [Step through it](https://whitebox.ac/system-design/concepts/transactional-outbox#sequence)
5. [How the outbox works](https://whitebox.ac/system-design/concepts/transactional-outbox#how)
6. [What stays true](https://whitebox.ac/system-design/concepts/transactional-outbox#invariant)
7. [Relay designs](https://whitebox.ac/system-design/concepts/transactional-outbox#relays)
8. [Common mistakes](https://whitebox.ac/system-design/concepts/transactional-outbox#mistakes)
9. [Related topics and practice](https://whitebox.ac/system-design/concepts/transactional-outbox#see-also)
10. [Further reading](https://whitebox.ac/system-design/concepts/transactional-outbox#reading)
