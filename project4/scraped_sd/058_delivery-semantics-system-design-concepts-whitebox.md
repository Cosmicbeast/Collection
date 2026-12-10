# Delivery semantics: System design concepts | WhiteBox

Source: https://whitebox.ac/system-design/concepts/delivery-semantics

---

System Design

22 of 63 lessons read

· 220 XP

35%

Distributed

Performance

Overview

Curriculum

1. 1  Foundations   8/8
2. 2  Data   9/11
3. 3  Messaging and streams   4/11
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

Lesson 4 of 11

# Delivery semantics

Trace a worker crash before and after acknowledgement to explain lost messages, duplicate delivery and retry-safe effects.

2,224 words · 10 min read   Ultra Premium Useful background: [Message queues](https://whitebox.ac/system-design/concepts/queues)

## Delivery semantics describe what survives a failed attempt

*Delivery semantics* describe whether a message can be lost or repeated across a specified boundary. At-most-once delivery accepts possible loss to avoid replay. At-least-once delivery retries unfinished deliveries and permits repetition. A business effect can commit once even when its message arrives repeatedly, but that requires coordination at the place where the effect is stored.

Consider an order that earns 10 loyalty credits. The broker delivers evt-42, the worker adds 10 to the customer’s balance, and the database commits. Before acknowledging the message, the worker crashes. The broker still has an unfinished delivery, so its replacement receives evt-42. Without a duplicate check, that worker adds another 10 credits.

The database now contains 20 credits for one order. Moving the acknowledgment before the balance update creates a different failure: a crash after acknowledgment can leave the customer with zero credits and no queued event. The two components need a shared durable fact that a replay can inspect: this event’s effect has already committed.

Input

evt-42 adds 10 credits; commit succeeds; worker crashes before ACK

Output

The broker delivers evt-42 twice. An unprotected handler adds 20 credits; an atomic deduplication transaction adds 10.

## Follow 100 orders through a worker crash

Where should the acknowledgment go, and what does each choice cost when the worker crashes? The scenario below sends the same 100 orders through the same crash four times, each time with the worker's steps in a different order. It has five steps. Step through it with Next, or press Play all.

Its numbers come from a small model that follows the events one by one. Each order earns 10 credits. The worker takes 100 events at a time and acknowledges them with one acknowledgment, and the crash always comes after 60 orders, halfway through the next. An order is lost when its credits are never added, and doubled when they are added twice.

Moving the acknowledgment only chose which failure to have: before the work, 40 orders were lost; after it, 60 were credited twice. The broker cannot do better, because it never sees the database. The repair had to happen there, and it worked only once the event ID and the credits shared one commit. As two writes, the same crash still lost 1 order in 100.

The scenario looked at the worker's acknowledgment and crashed a whole batch at one moment. The next two sections turn to the publisher's side: the confirmation a broker gives a publisher, and what a broker does about a publisher's retries. The timeline after them moves the crash across a single event.

## A publisher confirmation covers a different hop

A producer and a consumer face separate uncertainty. A publisher confirmation reports that the broker accepted a publication under its configured durability rules. A consumer acknowledgment reports that a delivery has been handled. The producer can receive its confirmation while the loyalty worker is offline and the credit update is still waiting.

If a publication succeeds but its confirmation is lost, the producer may publish again. If an update succeeds but its consumer acknowledgment is lost, the broker may deliver again. Assign evt-42 when the original business event is created and preserve it across both kinds of retry. Assigning a new ID to each publication makes those copies indistinguishable from new orders.

These guarantees start once the broker has stored the message durably, and at-least-once assumes the worker eventually recovers. It cannot complete work after a permanent outage, an expired retention window or an operator’s deliberate discard. State those limits with the guarantee: “the broker redelivers until acknowledgment, within 14 days of retention” is a contract a caller can plan around, while “every job finishes” is not.

In a queue, an acknowledgment removes the message. Kafka instead stores a committed position in a retained partition log. A consumer that commits past evt-42 before adding the credits can skip the update on restart; a consumer that commits afterward can replay it. The representation differs, but the gap between the business commit and the progress commit remains.

## Brokers can drop a producer’s retried sends

Some brokers remove the duplicates that a producer’s own retries create. A Kafka producer with idempotence enabled, the default in current releases together with `acks=all`, receives a producer ID from the broker and numbers each message it sends to a partition. When a retry carries a sequence number the partition has already written, the broker discards it. The guarantee covers one producer session: if the application itself sends the record again, or the process restarts and gets a new producer ID, the broker sees a new message. A `transactional.id` extends recovery across restarts of the same logical producer.

Amazon SQS FIFO queues offer the same protection through a message deduplication ID, or a SHA-256 hash of the body when content-based deduplication is enabled. A send that repeats an ID within the 5-minute deduplication interval is accepted but not enqueued again. AWS calls this exactly-once processing, but it covers the queue’s contents. A consumer that fails to delete a message before its visibility timeout ends still receives it again.

Both mechanisms make the broker’s log or queue free of producer duplicates. Neither knows whether the consumer’s database update committed, so the consumer still needs the deduplication transaction below.

## Move the crash across the acknowledgment

Where must the acknowledgment sit to avoid both lost and doubled credits? Crash the worker before and after the effect under three policies: acknowledge before work, acknowledge after work, and acknowledge after an atomic deduplication transaction.

ACK before work

ACK after work

ACK after atomic dedup

Crash the worker

Before the effect

After the effect

Immediately after ACK

No crash

One durable message, evt-42, adds 10 credits. The dedup record and credit update share one database transaction. Changing a policy restarts the trace.

### Broker

evt-42

Waiting for delivery

### Worker

Running

Deliveries: 0

### Database

0

Credit balance

Deliveries

0

Committed effects

0

Dedup record

No record

Step 1 of 9

The broker holds evt-42. No credits have been added.

Previous event

Next event

Restart trace

A late acknowledgment with a crash after the effect produces two deliveries and two effects, adding 20 credits. Atomic deduplication still produces two deliveries, but the replay finds evt-42 in the ledger and leaves the balance at 10.

An early acknowledgment followed immediately by a crash produces one delivery and zero effects. The broker has already removed the message, so restarting the worker cannot recover the update.

## Name the effect you are protecting

| Policy | Commit order | Crash exposure | Example use |
|---|---|---|---|
| At most once | ACK, then effect | A crash can lose the effect; this policy does not replay it. | Disposable live telemetry where missing a sample is acceptable. |
| At least once | Effect, then ACK | A crash after commit can repeat the effect. | Jobs with idempotent handlers and durable retry state. |
| Effectively once in one database | Dedup record + effect in one transaction, then ACK | Replay repeats delivery but skips the committed update. | The loyalty-credit ledger in this lesson. |
| Exactly-once processing in a transaction boundary | Output and consumed position commit together | The guarantee ends at the participating stores. | A Kafka transaction writing Kafka output and input offsets. |

A handler can run twice while its database effect commits once. Say which observation you mean when you use “once”: delivery, handler invocation, database update or an external API call.

## The dedup record must commit with the update

Give the original event a stable ID and keep that ID on every retry. For a multi-subscriber system, a unique key such as `(consumer_name, event_id)` lets the loyalty worker and the analytics worker process the same event independently.

SQL

```
with db.transaction() as tx:    inserted = tx.execute(        "INSERT INTO processed_events (consumer_name, event_id) "        "VALUES (:consumer, :event_id) "        "ON CONFLICT DO NOTHING RETURNING event_id",        consumer="loyalty", event_id="evt-42",    ).fetchone()    if inserted is not None:        changed = tx.execute(            "UPDATE loyalty_accounts SET credits = credits + 10 "            "WHERE account_id = :account", account=7,        ).rowcount        if changed != 1:            raise MissingAccount()  # Rolls back both writes.# The transaction context commits only on success.broker.ack(message)
```

Application pseudocode with a transaction context that rolls back on exceptions. A unique constraint on (consumer_name, event_id) makes a duplicate INSERT return no row, so the guarded UPDATE is skipped.

The unique key makes the database arbitrate concurrent copies. If two workers insert the same consumer and event ID, at most one transaction can keep that row. The worker whose insert returns no row skips the balance update. If the winning transaction aborts, its marker and balance change both disappear, leaving a later retry able to perform the work.

If the insert and update are separate commits, recording the ID first can lose the credits after a crash, and updating the balance first can duplicate them. Checking for the ID with an ordinary read before inserting leaves a race that only the unique constraint closes.

A failed update rolls back the inserted dedup record too. Keep dedup records for the whole replay period: deleting evt-42 while it can still be redelivered makes an old event look new.

## An email API is outside that database transaction

A local transaction protects effects stored in that transaction’s database. It cannot roll back an email provider’s successful send or a payment provider’s successful charge. Keeping the SQL transaction open during an HTTP call still leaves two independent commit boundaries, and it holds database resources while the remote call waits.

For an external effect, persist the intent and use the destination’s idempotency contract when available. The loyalty service could commit an email outbox row with the balance change, then let a relay send it with a stable operation key. If the provider accepts that key for the entire retry period, the relay can retry a lost response without requesting a second email. Without such support, record the uncertain result and resolve it by reconciliation or a domain-specific tolerance for duplicates.

Kafka transactions cover a particular consume-transform-produce path. A transaction can include output records and the input offsets they correspond to; downstream consumers using read_committed do not consume aborted output. This coordinates participating Kafka records, but the same transaction does not include an unrelated loyalty database or bank API.

Duplicate detection also has a storage cost. The loyalty worker retains one processed-event marker per protected event and needs an expiry policy tied to the longest possible replay. If markers expire after a day but operators can replay last month’s events, a valid old event can earn credits again. Align retention, replay tools and the business ledger before deleting the evidence.

## Webhooks deliver at least once over HTTP

A *webhook* is an event pushed to your HTTP endpoint by another service, such as a payment provider reporting that a charge succeeded. The provider treats any response other than 2xx, including a timeout, as a failed delivery and retries; Stripe retries a live-mode event for up to three days with exponential backoff. Webhooks are therefore at-least-once, and the receiving endpoint plays the consumer’s role from this lesson.

- *Verify the signature first.* The provider signs the raw request body and a timestamp with a shared secret, for Stripe an HMAC-SHA256 in the `Stripe-Signature` header. Verify against the unparsed body, reject old timestamps to block replays, and compare signatures in constant time. Without this check, anyone who finds the URL can mark orders as paid.
- *Record the event durably, then return 2xx quickly.* Insert the event into a table or queue and respond. Doing the business work before responding risks a timeout, which makes the provider resend an event you are still processing.
- *Deduplicate on the event ID.* Store processed event IDs, such as Stripe’s event `id` or the `webhook-id` header in the Standard Webhooks specification, under a unique constraint, in the same transaction as the effect.
- *Do not depend on order.* Stripe does not guarantee that events arrive in the order they were created. Use the event as a signal and fetch the object’s current state from the provider’s API when the order matters.

What stays true

Acknowledge only after the required durable effect commits. For a replay to skip that effect safely, its stable event ID and the effect must share an atomic commit or an equivalent destination guarantee.

## Acknowledgment and deduplication mistakes

1. Treating a publisher confirmation as successful processing. The issueThe producer reports a completed loyalty update even though the message is still waiting for a worker. The fixTrack consumer completion separately when the caller needs the business result.
2. Saving the dedup marker in a separate transaction. The issueA crash after the marker commits makes a replay skip credits that were never added. The fixCommit the marker and the protected database update together.
3. Generating a fresh event ID on retry. The issueEvery retry passes the unique-key check and adds another 10 credits. The fixKeep the event ID stable across publication retries and consumer redeliveries.
4. Relying on SQS FIFO deduplication to protect the consumer. The issueA worker updates the balance, then misses its visibility timeout; the same message is received again and the credits are added twice. The fixTreat broker deduplication as protection for sends only, and deduplicate the effect in the consumer’s database.
5. Processing a webhook fully before returning 2xx. The issueFulfillment takes 40 seconds, the provider times out and resends, and a second worker starts fulfilling the same order. The fixVerify, record the event under a unique event ID, return 2xx, and process from your own queue.
6. Calling an email or payment API inside a database transaction and assuming it shares the commit. The issueThe remote effect can succeed even if the local transaction later rolls back. The fixUse the remote system’s idempotency contract or record an explicit uncertain outcome for reconciliation.

## Delivery guarantees in queues, APIs and outboxes

### Related topics

- [Message queues →](https://whitebox.ac/system-design/concepts/queues)Visibility timeouts control when unfinished work becomes available again.
- [Idempotency keys →](https://whitebox.ac/system-design/concepts/idempotency)A stable request key also protects retried synchronous writes.
- [Transactional outbox →](https://whitebox.ac/system-design/concepts/transactional-outbox)Commit an event’s publication intent with the business update.

## Further reading

- [rabbitmq.com RabbitMQ: Consumer acknowledgements and publisher confirms The separate publisher and consumer boundaries, manual acknowledgments and connection-loss redelivery. rabbitmq.com (opens in a new tab)](https://www.rabbitmq.com/docs/confirms)
- [kafka.apache.org Apache Kafka: Message delivery semantics Offset commit order, the idempotent producer, Kafka transactions and coordination with external stores. kafka.apache.org (opens in a new tab)](https://kafka.apache.org/44/design/design/#message-delivery-semantics)
- [docs.aws.amazon.com Amazon SQS: Exactly-once processing Deduplication IDs, content-based deduplication and the 5-minute interval. docs.aws.amazon.com (opens in a new tab)](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/FIFO-queues-exactly-once-processing.html)
- [docs.stripe.com Stripe: Receive events in your webhook endpoint Signature verification, quick 2xx responses, retries, duplicate events and ordering. docs.stripe.com (opens in a new tab)](https://docs.stripe.com/webhooks)
- [standardwebhooks.com Standard Webhooks A shared specification for webhook IDs, timestamps and signatures across providers. standardwebhooks.com (opens in a new tab)](https://www.standardwebhooks.com/)

Read

Previous lesson:Pub/sub and logs

Next lesson:Fan-out on write and read

0

## Comments

No comments yet.

Post

## On this page

1. [Delivery semantics](https://whitebox.ac/system-design/concepts/delivery-semantics#problem)
2. [A crash in a batch of 100](https://whitebox.ac/system-design/concepts/delivery-semantics#batch-crash)
3. [Two acknowledgments](https://whitebox.ac/system-design/concepts/delivery-semantics#boundaries)
4. [Broker-side deduplication](https://whitebox.ac/system-design/concepts/delivery-semantics#producer-dedup)
5. [Crash and replay](https://whitebox.ac/system-design/concepts/delivery-semantics#delivery-lab)
6. [Compare guarantees](https://whitebox.ac/system-design/concepts/delivery-semantics#guarantees)
7. [Atomic deduplication](https://whitebox.ac/system-design/concepts/delivery-semantics#transaction)
8. [External effects](https://whitebox.ac/system-design/concepts/delivery-semantics#external)
9. [Receiving webhooks](https://whitebox.ac/system-design/concepts/delivery-semantics#webhooks)
10. [What stays true](https://whitebox.ac/system-design/concepts/delivery-semantics#invariant)
11. [Common mistakes](https://whitebox.ac/system-design/concepts/delivery-semantics#mistakes)
12. [Related topics and practice](https://whitebox.ac/system-design/concepts/delivery-semantics#see-also)
13. [Further reading](https://whitebox.ac/system-design/concepts/delivery-semantics#reading)
