# Message queues: System design concepts | WhiteBox

Source: https://whitebox.ac/system-design/concepts/queues

---

System Design

19 of 63 lessons read

· 190 XP

30%

Distributed

Performance

Overview

Curriculum

1. 1  Foundations   8/8
2. 2  Data   9/11
3. 3  Messaging and streams   1/11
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

Lesson 1 of 11

# Message queues

Move slow work off the request path with a queue, visibility timeouts, retries and a dead letter queue.

1,477 words · 7 min read Key topic  Ultra Premium Useful background: [API design](https://whitebox.ac/system-design/concepts/api-design)

## How can a server answer before the work is done?

A ticket site emails each buyer a PDF of their tickets after checkout. Making the PDF and sending the email take a few seconds, too long to keep the buyer waiting on the checkout page.

So the checkout server (the *producer*) does not do the job itself. It writes a note describing the job (a *message*) and adds it to a *message queue* (a list of messages waiting for workers). Then it tells the buyer the tickets are on their way.

Other servers (the *workers*, or *consumers*) receive messages from the queue and do the jobs. Each message goes to one worker at a time, so adding workers finishes more jobs at once.

## What happens when orders arrive faster than the workers finish them?

Sometimes orders arrive faster than the workers can finish them. The extra orders (the *backlog*) wait in the queue until the workers catch up.

Suppose the site has 400 workers. Each takes 2 seconds to make an order's PDF and email it, so together they finish 200 orders a second. Orders usually arrive at 100 a second. When tickets for a big concert go on sale at 10:00, 300 orders arrive each second for one minute.

Step through the sale. Then switch to direct calls, where the checkout server calls a worker and waits for it, and step through again.

Through a queue

Direct calls

Arriving

100 a second

In the queue

0

A new order waits

0 s

**100 orders (on an arrow, 100 a second)  **busy worker **free worker

Step through it

An ordinary minute

Orders arrive at 100 a second, and the workers can finish 200. So a worker receives each order as soon as it arrives, and the queue stays empty. The checkout server waits 20 ms while the queue stores the message, not the 2 seconds the job takes. Then it tells the buyer the tickets are on their way.

1/3

The queue emptied only because the rush ended. If 300 orders had kept arriving each second, the backlog would have grown by 6,000 orders every minute. The backpressure lesson covers what to do then.

In the rush, 6,000 waiting orders meant a 30-second wait for a new order. With half as many workers, the same 6,000 orders would mean a 60-second wait. So the number of waiting messages alone does not tell you how late the jobs are. Watch how long the messages have been waiting instead.

## What if a worker crashes in the middle of a job?

A worker can crash halfway through a job. Whether the job is lost depends on a design decision: when the message is deleted from the queue.

In Amazon SQS, a widely used queue service, receiving a message does not delete it. The message stays in the queue, hidden from other workers for a set time (the *visibility timeout*). The worker deletes it once the job is done.

Suppose the visibility timeout is 30 seconds (SQS's default). Step through two crashes, one before the worker emails the tickets and one after. Then switch to deleting each message as soon as it is received.

Delete after the work

Delete on receipt

Emails sent

0

Orders lost

0

Orders emailed twice

0

Step through it

At 0 seconds, worker A receives order 1041

The message stays in the queue, hidden from other workers for 30 seconds. Worker A works from a copy of it.

1/5

Deleting after the work means every job runs at least once, and some run more than once (*at-least-once delivery*). On rare occasions, a standard SQS queue (the default type) also lets two workers receive one message when neither has crashed.

So make each job safe to run twice. For example, before it emails, a worker can check whether the order's tickets were already sent. The idempotency lesson shows how to make that check safe.

Queues differ in how they notice a crashed worker. SQS waits for the visibility timeout to run out. RabbitMQ, another widely used queue, has no visibility timeout. A RabbitMQ worker sends an *acknowledgment* when its job is done, and RabbitMQ then deletes the message. When a worker crashes, its connection to RabbitMQ closes. RabbitMQ puts the worker's unacknowledged messages back in the queue for another worker to receive.

## How long should a received message stay hidden?

The visibility timeout is a setting you choose. If it is shorter than a job, a second worker receives the message while the first is still working on it. If it is much longer than a job, a crashed worker's message stays hidden long after the crash.

Suppose an ordinary order takes 2 seconds, and a group order of 40 tickets takes 45 seconds. Follow two separate runs: a group order, and an ordinary order whose worker crashes 1 second in. Each run has its own workers A and B. B is free, so it receives the message as soon as it is visible again.

Switch between a 30-second timeout, a 50-second one, and a 10-second one that the worker extends every 5 seconds while it works (a *heartbeat*).

Switch between them

30 s

50 s

10 s, extended

A received message stays hidden for 30 seconds (SQS's default).

**message hidden **timeout extended **tickets emailed **worker crashed

Workers on the group order at once

2

Crashed order visible again

after 30 s

Crashed order emailed

at 32 s

Two workers on one order

At 30 seconds, the group order's message is visible again while worker A is still working on it. Worker B receives it and starts the order over. A emails the tickets at 45 seconds, and B emails them again at 75. B's own 30 seconds also run out, at 60, so a third worker can receive the order. The crashed order's message is visible again after 30 seconds, and B emails its tickets at 32.

A fixed timeout works when jobs take about the same time: set it a little above the slowest job. When job lengths vary, as these orders do, a heartbeat keeps one worker on each job, and a crashed job's message is visible again after one short timeout.

## What happens to a job that fails every time?

When a job fails, the worker does not delete the message, so a worker receives it again after the timeout. That helps when the failure is temporary, such as an email service that is down for a minute.

But some jobs fail every time, because of a bug or bad data. To stop the retries, you set a *receive limit*. After a message has been received that many times, the queue moves it to a second queue (the *dead-letter queue*) instead of letting a worker receive it again. There a person can look at it.

Suppose one order names a seat that was removed from the venue's map, so making its PDF fails every time. Step through it with a limit of 3 receives. Then switch the limit off.

Limit: 3 receives

No limit

Failed tries

1

Order 1044

hidden in the queue

Tickets emailed

no

Step through it

The first try fails

Worker A receives order 1044, and making the PDF fails: the seat is not on the map. A does not delete the message, so it is visible again after 30 seconds.

1/4

For a temporary failure, waiting longer after each failed try gives the problem time to clear (*backoff*). In SQS, a failed message is visible again after the same 30 seconds every time. To wait longer, a worker whose job fails can extend the message's timeout before it moves on, such as doubling it after each failure.

What stays true

If each worker deletes a message only after its job is done, a crash never loses a job. The message becomes visible again, and another worker receives it. The cost is that some jobs run more than once.

## Common mistakes

1. Setting the visibility timeout below the slowest job. The issueThe timeout is SQS's default of 30 seconds, and a group order takes 45 seconds. A second worker receives each group order while the first is still working on it, so its buyer gets the tickets at least twice. The fixSet the timeout a little above the slowest job, or keep it short and extend it while the worker works (a heartbeat).
2. Deleting the message as soon as it is received. The issueA worker crashes before it emails the tickets. No copy of the job is left, so the buyer never gets them. The fixDelete the message after the job is done, and make the job safe to run twice.
3. Running without a dead-letter queue. The issueAn order that fails every time is received every 30 seconds for 4 days, 11,520 times. Then SQS deletes it, and the buyer never gets the tickets. The fixSet a receive limit and a dead-letter queue, and an alarm for when that queue is not empty.
4. Expecting jobs to run in the order they were sent. The issueFor one buyer, the site queues "email the tickets" and then "cancel the order". Two workers receive them at the same time, and the cancellation finishes first. The tickets go out after the cancellation notice, so the buyer's newest email holds tickets for a cancelled order. The fixHave each job check the order's current state before it acts. Or use a queue that runs one order's jobs one at a time, in the order they were sent. In SQS, use a first-in-first-out (FIFO) queue, and have the checkout server set each message's group to its order ID.

## Where you'll see this

### Related topics

- [Backpressure →](https://whitebox.ac/system-design/concepts/backpressure)What to do when jobs keep arriving faster than the workers finish them.
- [Delivery semantics →](https://whitebox.ac/system-design/concepts/delivery-semantics)When to acknowledge a message, and what each choice costs when a worker crashes.
- [Idempotency keys →](https://whitebox.ac/system-design/concepts/idempotency)How to make a job safe to run twice.
- [Pub/sub and logs →](https://whitebox.ac/system-design/concepts/pub-sub)When several services each need every message, instead of one worker per message.

## Further reading

- [docs.aws.amazon.com Amazon SQS: Visibility timeout How a received message is hidden, becomes visible again, and is extended with a heartbeat. docs.aws.amazon.com (opens in a new tab)](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-visibility-timeout.html)
- [docs.aws.amazon.com Amazon SQS: Dead-letter queues The receive limit, moving messages back after a fix, and why a dead-letter queue should keep messages longer than its source queue. docs.aws.amazon.com (opens in a new tab)](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-dead-letter-queues.html)
- [docs.aws.amazon.com Amazon SQS: Using the message group ID How a FIFO queue keeps one group's messages in order while other groups run at the same time. docs.aws.amazon.com (opens in a new tab)](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/using-messagegroupid-property.html)
- [rabbitmq.com RabbitMQ: Work queues tutorial How several workers share one RabbitMQ queue and acknowledge finished jobs. rabbitmq.com (opens in a new tab)](https://www.rabbitmq.com/tutorials/tutorial-two-python)
- [builder.aws.com AWS Builders' Library: Avoiding insurmountable queue backlogs Why to watch the age of a backlog, and how to recover when a queue cannot drain. builder.aws.com (opens in a new tab)](https://builder.aws.com/content/3EuRcgkTP1MI0c7zM8W6HL3WIqA/avoiding-insurmountable-queue-backlogs)

Read

Previous lesson:Consensus and leader election

Next lesson:Backpressure

0

## Comments

No comments yet.

Post

## On this page

1. [Answering before the work](https://whitebox.ac/system-design/concepts/queues#problem)
2. [A rush of orders](https://whitebox.ac/system-design/concepts/queues#rush)
3. [Deleting after the work](https://whitebox.ac/system-design/concepts/queues#acknowledge)
4. [Choosing the timeout](https://whitebox.ac/system-design/concepts/queues#timeout)
5. [Jobs that always fail](https://whitebox.ac/system-design/concepts/queues#dead-letters)
6. [What stays true](https://whitebox.ac/system-design/concepts/queues#invariant)
7. [Common mistakes](https://whitebox.ac/system-design/concepts/queues#mistakes)
8. [Related topics and practice](https://whitebox.ac/system-design/concepts/queues#see-also)
9. [Further reading](https://whitebox.ac/system-design/concepts/queues#reading)
