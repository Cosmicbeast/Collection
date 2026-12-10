# Pub/sub and logs: System design concepts | WhiteBox

Source: https://whitebox.ac/system-design/concepts/pub-sub

---

System Design

21 of 63 lessons read

· 210 XP

33%

Distributed

Performance

Overview

Curriculum

1. 1  Foundations   8/8
2. 2  Data   9/11
3. 3  Messaging and streams   3/11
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

Lesson 3 of 11

# Pub/sub and logs

See which orders each service receives from a queue, a topic or a log, and how several copies of one service share its orders.

2,778 words · 13 min read   Ultra Premium Useful background: [Message queues](https://whitebox.ac/system-design/concepts/queues)

## How does one order reach every service that needs the order?

A shop's website is built from several programs, called *services*, that each do one job. One of those services, the order service, saves each new order.

Two other services, called search and analytics, need every order. Search makes each order findable for the shop staff, and analytics adds each order to a sales report.

The order service could send each order straight to search and to analytics. The problem is that the order service would then need a list of every service that wants orders. Each time the shop adds a service, someone would have to change the order service. The order service would also wait for each service to confirm that the service got the order. So one slow or broken service would make every customer wait longer to place an order.

Instead, the order service sends each order once to a separate program, called a *broker*. Sending an order to the broker is called *publishing* the order. Each item a broker passes on is called a *message*. In this lesson, each message is one order.

A service that wants the orders signs up with the broker. Signing up is called *subscribing*. The service then reads the orders from the broker. Passing orders this way is called *publish/subscribe*, or *pub/sub*.

In pub/sub, the order service is the *publisher*, and each service that subscribes is a *subscriber*. The order service waits only for the broker to accept each order, not for any subscriber. The publisher and the subscribers are *decoupled*: they work through the broker and don't need to know about each other. So the shop can add a new subscriber without changing the order service.

## Which orders does each service receive?

Suppose the order service publishes 13 orders, numbered 1 to 13. The order service publishes orders 1 to 6 while search and analytics are both running. Orders 7 to 10 are published while analytics is down (not running).

Then analytics is back. Next, the shop adds a recommender, a service that suggests products based on what customers bought. After that, the order service publishes orders 11 to 13.

Which orders each service gets depends on what the broker keeps the orders in. A broker can keep orders in a queue, a topic or a log. Choosing one of these is a design decision.

A *queue* gives each order to only one of the services reading from the queue. Once that service has handled the order, the service tells the queue, and the queue deletes the order. Telling the queue that an order is handled is called *acknowledging* the order.

A *topic* keeps a separate queue for each service that subscribes. The topic copies each order into every one of those queues. Each of those queues works like the queue above, but only one service reads from each queue. Copying one order into many queues is called *fan-out*.

A *log* keeps each order in a list, even after every service has read that order. Apache Kafka, a widely used broker, keeps orders in logs.

For each service, the log remembers a place in the list, called the service's *position*: the next order that service will read. After handling orders, each service saves its new position in the log. A new service chooses where in the list to start: at the oldest order, or at the next order to be published. A service can also move its position back and read orders again. Reading orders again this way is called *replaying* those orders.

Pick a queue, a topic or a log with the buttons above the drawing. Then step through the orders, and watch which orders each service receives.

Queue

Topic

Log

A queue gives each order to only one of the services reading from the queue. Once that service acknowledges the order, the queue deletes the order.

Search received

3 of 6 orders

Analytics received

3 of 6 orders

Recommender received

0 (starts later)

**new in this step **from an earlier step **not received yet: still in the broker **will not arrive

Step through it

Orders 1 to 6

Search and analytics read the same queue. In this example, the queue hands orders to search and analytics in turn. So search gets orders 1, 3 and 5, and analytics gets 2, 4 and 6. Handing out orders in turn is called round-robin. The problem is that the shop staff can't find orders 2, 4 and 6, and the sales report misses orders 1, 3 and 5.

1/4

Only the topic and the log gave search and analytics every order. A queue suits work that should be done once for each order, such as emailing the buyer a receipt. Several copies of the program that sends receipts can read one queue, and only one copy sends each receipt. A program that reads from a broker, such as a subscriber, is called a *consumer*. Consumers that share one queue, so that each order goes to only one consumer, are called *competing consumers*.

A topic copies an order only into the queues that exist when the order is published. The recommender subscribed after order 10 was published, so the recommender never received orders 1 to 10. The problem is that the recommender suggests products from what customers bought. Without orders 1 to 10, the recommender misses those purchases.

A log keeps each order whether or not any service has read that order. So a new service can read old orders, and a service can replay orders, as the recommender did in the last log step. For example, suppose a bug made a service handle some orders wrongly. Once the bug is fixed, the service can replay those orders.

How long a log keeps each order is called the log's *retention*, such as 7 days. The log deletes each order once the order is older than the retention, even if a service has not read that order yet. Keeping every order forever would fill the broker's disks. Choosing the retention is a design decision: a longer retention uses more disk space, and a shorter one gives a service that is down less time to come back. Many queues have a retention too. So an order can also be deleted from a topic's queue before that queue's service comes back.

Real products don't all use the names "queue", "topic" and "log" the way this lesson does. Amazon's cloud offers a topic service, Amazon SNS, and a queue service, Amazon SQS. What this lesson calls a topic is an SNS topic that copies each order into an SQS queue for each service. An SQS queue keeps each order for 4 days by default.

RabbitMQ is another widely used broker. In RabbitMQ, orders first arrive at a part called an exchange. A fanout exchange copies each order into a queue for each service. So what this lesson calls a topic is a fanout exchange with a queue for each service. A RabbitMQ queue keeps each order until a service acknowledges that order, unless a time limit is set.

Kafka calls each log a topic, and each position an *offset*. Saving a position is called *committing* the offset.

## How do several copies of one service share its orders?

Suppose search gets more orders than one copy of the search program can handle. So search runs several copies of the search program at once. Each copy is called a *worker*. Each order should still reach search, but only one search worker should handle each order.

So far, each service had one position in one list. A position is one place in the list, and the log counts every order before that place as handled. But several workers can finish handling orders out of sequence. For example, suppose one search worker has handled order 2 while another is still handling order 1. No single position can record that order 2 is handled but order 1 is not. So several workers of one service can't share one position. A queue doesn't have this problem, because the queue deletes each order separately once that order is acknowledged.

To let several workers of one service read at the same time, a log is split into parts, called *partitions*. Each partition is a separate list with its own positions. The order service puts each order into one of the partitions, and a later section shows how. Kafka numbers partitions from 0. In this example, the same 13 orders are split into two partitions: the 6 even-numbered ones in partition 0 and the 7 odd-numbered ones in partition 1.

The workers of one service form a *consumer group* by giving the broker the same group name. The log keeps a separate position for each group in each partition. Within a group, the broker gives each partition to only one worker, so only that worker moves the group's position in that partition. Each group reads all the partitions.

When a worker joins or leaves a group, the broker shares out the group's partitions again, as evenly as the broker can. Sharing out the partitions again is called a *rebalance*.

Step through one, two and three search workers, and watch which partitions each worker reads. The last step shows what happens when two services share a group.

Within a consumer group, the broker gives each partition to only one worker. Each group reads all the partitions.

Search reads

13 of 13 orders

Analytics reads

13 of 13 orders

Each worker in the search group reads

13 orders

Step through it

One search worker

Search and analytics each have their own group with one worker. The two workers are called search 1 and analytics 1. Each worker reads both partitions: 6 + 7 = 13 orders.

1/4

In a consumer group, each partition goes to only one worker. So a group never has more workers reading orders than the log has partitions. Choosing the number of partitions is a design decision, because that number limits how many workers can share one service's orders. But the broker keeps separate files for each partition, and each partition uses memory. So the log needs only as many partitions as the most workers one service will ever run. More partitions add cost without making any service faster.

## In what sequence are orders handled?

Within each partition, a worker handles the orders one by one, oldest first. But nothing makes a worker on one partition wait for a worker on another. Each worker works at its own speed.

Suppose the log holds only orders 1 to 4 so far, split as before: even-numbered orders in partition 0 and odd-numbered ones in partition 1. Customer 11 (the customer whose ID is 11) placed orders 2 and 3. Analytics labels the first order it handles from each customer as that customer's first purchase, expecting each customer's orders in sequence.

Suppose also that analytics runs two workers, so analytics 1 handles partition 0 and analytics 2 handles partition 1. In this example, analytics 1 takes 5 seconds to handle an order, and analytics 2 takes 2 seconds.

Step through orders 1 to 4, and watch the sequence the orders are handled in.

Within a partition, a worker handles the orders oldest first. Nothing makes a worker on one partition wait for a worker on another, so their orders can finish in any sequence.

**not handled yet**being handled**handled**wrongly labelled as customer 11's first purchase**placed by customer 11

Finished so far, first to last

none yet

Labelled as customer 11's first purchase

none yet

Step through it

At the start

Analytics 1 starts on order 2, the oldest order in partition 0. Analytics 2 starts on order 1, the oldest order in partition 1.

1/5

So orders in different partitions can be handled in any sequence. To keep one customer's orders in sequence, all of that customer's orders have to go to the same partition.

## How does the order service choose an order's partition?

The order service picks each order's partition from one part of the order, called the order's *key*, such as the order number or the customer's ID. A key can be text, such as an email address. So a calculation called a *hash function* first turns the key into a number, and always turns the same key into the same number. The partition number is the remainder after dividing that number by the number of partitions. Choosing partitions this way is called *hash partitioning*.

A real hash function scrambles the key, so keys spread across the partitions about evenly. In this example, the hash function leaves the number unchanged, so the remainders are easy to check.

Suppose the log holds only orders 1 to 6 so far. Customer 11 placed orders 2 and 3, and customer 12 placed orders 1, 4, 5 and 6. Then suppose the shop adds a third partition, so that a third worker can help.

Pick the order number or the customer's ID as the key with the buttons above the drawing. Then step through adding the third partition.

Key: order number

Key: customer's ID

Each order goes to the partition numbered by the remainder of its key's hash divided by the number of partitions. In this example, the hash is the key itself. Adding a partition moves no order already in the log.

**published in this step**published in an earlier step**placed by customer 11

Partitions

2

Customer 11's orders are in

partitions 0 and 1

Step through it

Two partitions

The key is the order number. Dividing an order number by 2 leaves 0 for an even number and 1 for an odd one, the split the earlier figures used. So customer 11's orders 2 and 3 go to different partitions.

1/2

With the customer's ID as the key, adding a partition sends a customer's new orders to a different partition from the customer's earlier orders. So choose the number of partitions before the log is in use.

## What if one customer places far more orders than the others?

With the customer's ID as the key, a customer who places far more orders than the others makes one partition much busier than the rest. A partition that is much busier than the rest is called a *hot partition*.

Start again from two partitions, with the customer's ID as the key. This time customer 12 places orders 1 and 4 to 12, and customer 11 places only orders 2 and 3.

Since 12 ÷ 2 leaves 0, all of customer 12's orders go to partition 0. Order 1 and orders 4 to 12 are 1 + 9 = 10 orders, so partition 0 holds 10 of the 12 orders.

Step through one, two and three analytics workers, and watch how many orders each worker reads.

Within a consumer group, the broker gives each partition to only one worker.

Workers in the analytics group

1

Orders the busiest worker reads

12 of 12

Step through it

One analytics worker

Analytics 1 reads both partitions: 10 + 2 = 12 orders.

1/3

Choosing the key is a design decision. The customer's ID keeps each customer's orders in sequence, but a busy customer makes a hot partition. The order number spreads orders about evenly across the partitions, so no partition is hot. But one customer's orders can land in different partitions, as orders 2 and 3 did.

Another fix for a hot partition is to give a busy customer's orders a few keys, such as the customer's ID followed by a number from 0 to 3. That spreads the customer's orders over up to 4 partitions, but those orders are no longer kept in sequence. Adding a number to a key this way is called *key salting*.

What stays true

One consumer group's reading never changes what another group gets. Within a group, each partition is read by only one worker.

## Common mistakes

1. Letting two services read from one queue. The issueEach order goes to only one of the two services. With the queue in the first figure, search received orders 1, 3 and 5, and analytics received 2, 4 and 6. So the sales report was missing orders 1, 3 and 5. The fixGive each service its own copy of the orders. With a topic, each service gets its own queue. With a log, each service gets its own consumer group.
2. Giving two services the same group name. The issueThe broker splits the partitions between the two services. In the last step of the second figure, search read only the 6 even-numbered orders and analytics only the 7 odd-numbered ones. The fixGive each service its own group. Share a group only among workers of the same service.
3. Running more workers in one group than the log has partitions. The issueWith 2 partitions, a third search worker gets no partition and reads nothing. You pay to run that worker, and search gets no faster. The fixGive the log at least as many partitions as the most workers one service will ever run.
4. Keeping orders for less time than a service might be down. The issueWith 7 days of retention, a service that is down for 8 days never receives the orders published on the service's first day down. When the service comes back, those orders are more than 8 − 1 = 7 days old, which is past the retention. So the log has already deleted those orders. By default, Kafka also forgets a service's position once the service has been down for 7 days. That time limit is a separate setting from retention. The service then starts again like a new one. By default, a new service starts at the next order to be published, as the log steps showed. So the service also skips the orders published in the service's last 8 − 1 = 7 days down, even though the log still keeps those orders. The fixKeep orders longer than the longest time a service might be down. In Kafka, also keep each service's position that long. How far a service has fallen behind is called its *consumer lag*. One measure of consumer lag is the age of the service's oldest unread order. For example, warn the team when that order is 1 day old. The log deletes that order once the order is older than 7 days, so the team then has 7 − 1 = 6 days to fix the service.

## Where you'll see this

### Related topics

- [Message queues →](https://whitebox.ac/system-design/concepts/queues)A queue gives each order to only one of the programs reading from the queue. Pub/sub is for services that each need every order.
- [Delivery semantics →](https://whitebox.ac/system-design/concepts/delivery-semantics)If a service crashes, the moment the service last saved its position decides whether the service skips an order or handles that order twice.
- [Fan-out on write and read →](https://whitebox.ac/system-design/concepts/fan-out)A social app copies each new post into every follower's feed, much as a topic copies each order into every service's queue.
- [Stream processing →](https://whitebox.ac/system-design/concepts/stream-processing)A stream processor is a service that reads a log and keeps totals up to date as orders arrive, such as sales per minute.

## Further reading

- [kafka.apache.org Apache Kafka: Introduction Partitions, keys and retention in Kafka's topics. kafka.apache.org (opens in a new tab)](https://kafka.apache.org/intro/)
- [docs.confluent.io Confluent: Kafka consumer design Consumer groups, and the positions Kafka calls offsets. docs.confluent.io (opens in a new tab)](https://docs.confluent.io/kafka/design/consumer-design.html)
- [docs.aws.amazon.com Amazon SNS: Fanout to Amazon SQS queues Copies each message into one SQS queue per subscriber. docs.aws.amazon.com (opens in a new tab)](https://docs.aws.amazon.com/sns/latest/dg/sns-sqs-as-subscriber.html)
- [rabbitmq.com RabbitMQ: AMQP 0-9-1 model explained A fanout exchange copies each message into every queue linked to that exchange. rabbitmq.com (opens in a new tab)](https://www.rabbitmq.com/tutorials/amqp-concepts)
- [kafka.apache.org Apache Kafka: Design How Kafka splits a log and tracks each position. kafka.apache.org (opens in a new tab)](https://kafka.apache.org/44/design/design/)

Read

Previous lesson:Backpressure

Next lesson:Delivery semantics

0

## Comments

No comments yet.

Post

## On this page

1. [One order, many services](https://whitebox.ac/system-design/concepts/pub-sub#problem)
2. [What each service receives](https://whitebox.ac/system-design/concepts/pub-sub#designs)
3. [Copies of one service](https://whitebox.ac/system-design/concepts/pub-sub#groups)
4. [Handling sequence](https://whitebox.ac/system-design/concepts/pub-sub#sequence)
5. [Choosing a partition](https://whitebox.ac/system-design/concepts/pub-sub#keys)
6. [Busy partitions](https://whitebox.ac/system-design/concepts/pub-sub#hot)
7. [What stays true](https://whitebox.ac/system-design/concepts/pub-sub#invariant)
8. [Common mistakes](https://whitebox.ac/system-design/concepts/pub-sub#mistakes)
9. [Related topics](https://whitebox.ac/system-design/concepts/pub-sub#see-also)
10. [Further reading](https://whitebox.ac/system-design/concepts/pub-sub#reading)
