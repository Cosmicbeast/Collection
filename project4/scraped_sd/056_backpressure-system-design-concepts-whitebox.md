# Backpressure: System design concepts | WhiteBox

Source: https://whitebox.ac/system-design/concepts/backpressure

---

System Design

20 of 63 lessons read

· 200 XP

32%

Distributed

Performance

Overview

Curriculum

1. 1  Foundations   8/8
2. 2  Data   9/11
3. 3  Messaging and streams   2/11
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

Lesson 2 of 11

# Backpressure

Decide what happens when a producer outruns its consumer: buffer, block, drop or shed load.

1,120 words · 5 min read   Useful background: [Message queues](https://whitebox.ac/system-design/concepts/queues)

## What happens when work keeps arriving faster than it can be done?

An application writes a line for each request it serves, and sends each line to a small program on the same machine (the *log shipper*). The shipper passes the lines on to a search service, which indexes them so engineers can search them.

Lines the shipper has not sent yet wait in its memory (its *buffer*). The application fills the buffer (the *producer*), and the search service empties it (the *consumer*).

A buffer can hold a short burst of lines. The problem is an *overload* that does not end: lines keep arriving faster than the shipper can send them.

*Backpressure* is how a slow step in a program makes the step before it slow down. Without it, or a rule that throws work away, the work waiting between the two steps grows until the program runs out of memory.

## What happens when the overload does not end?

A buffer fills at the rate lines arrive minus the rate they leave. After a burst, it empties again. During an overload that does not end, it fills until memory runs out.

Suppose each line is 500 bytes and the search service indexes 20,000 lines a second. One day the application starts sending 30,000 lines a second, and it keeps sending that fast. The shipper has 2 GB of memory for lines it has not sent.

Step through the overload. Then switch to 20 GB of memory and step through it again.

2 GB of memory

20 GB of memory

The shipper keeps every line it has not sent, in 2 GB of memory.

In memory

0 lines

A new line waits

0 s

Lines lost

0

**10,000 lines a second (on an arrow) **100,000 lines of memory (50 MB)

Step through it

The overload starts

The application sends 30,000 lines a second, and the search service indexes 20,000. The other 10,000 lines a second wait in the shipper's memory.

1/3

More memory moved the crash from 400 seconds to 4,000. It also let the wait for a new line grow to 2,000 seconds, over half an hour, instead of 200. The shipper still crashes, only later.

Adding memory only delays the crash. So the buffer needs a limit, and a rule for what happens when it reaches that limit.

## What should happen when the buffer is full?

How many lines the buffer may hold (its *bound*) is a design decision. So is what happens to a line that arrives when the buffer is full.

There are three common answers: make the producer wait (*block*), throw away the new line (*drop newest*), or throw away the oldest line (*drop oldest*). With no bound, the buffer grows until memory runs out, as in the overload above.

Suppose time moves in equal steps (*ticks*). Each tick, the application tries to send 3 lines and the search service takes the 2 oldest, the same ratio as 30,000 to 20,000.

The buffer has room for 8 lines. Switch between no bound and the three rules, and step through each.

No bound

Block

Drop newest

Drop oldest

The buffer takes every line until its 40 lines of memory run out.

In the buffer

3

Memory used

3 of 40

Oldest line taken had waited

none taken yet

**line sent this tick **line the service has taken

Step through it

Tick 1

The application sends lines 1, 2 and 3, and all 3 go into the empty buffer. From the next tick on, the search service takes the 2 oldest lines each tick.

1/4

Which rule fits depends on what the data is for. Block suits work that must not be lost, from a producer that can wait, such as a program copying a file.

Drop newest suits requests to a web service. A server refuses the requests it has no room for (*load shedding*), so the requests it accepted still finish on time. Drop oldest suits data where a newer value replaces an older one, such as a driver's position on a map.

## How does the application find out that the buffer is full?

Suppose the shipper has three parts and two buffers. Its reader takes each line the application sends and puts it in a small read buffer. Its parser takes each line from the read buffer and puts it in a send list. Its sender sends the lines in the send list to the search service.

A bound only helps if the step that fills the buffer waits when the buffer is full. Switch between a send list with no bound and one that holds at most 500,000 lines (25 seconds of indexing).

Send list with no bound

Send list with a bound

The read buffer has a bound, but the send list does not, so the parser always has room.

Application sends

30,000 a second

In the send list

0 lines

Lines lost

0

**10,000 lines a second (on an arrow) **100,000 lines of memory (50 MB)

Step through it

The overload starts

The application sends 30,000 lines a second. The reader moves them into the read buffer, and the parser moves them on into the send list. The sender sends 20,000 a second to the search service.

1/3

The wait has to pass back through every buffer between the application and the search service, including ones inside the libraries you use. If any buffer between them has no bound, lines collect there, and the application never slows down.

Making the application wait is a design decision, and it has a cost. Each request now waits for its log line, so the application serves a third fewer requests. Many log shippers drop lines instead.

A server can also refuse a request instead of making it wait. It replies 503 (Service Unavailable), and the client tries again later.

What stays true

A buffer can only hold a burst. When work keeps arriving faster than it leaves, the producer has to slow down, work has to be thrown away on purpose, or the consumer has to get faster.

## Common mistakes

1. Making the buffer bigger to fix an overload. The issueWith 20 GB instead of 2 GB, the shipper runs out of memory after 4,000 seconds instead of 400. By then a new line waits over half an hour to be indexed. The fixBound the buffer and choose what happens when it is full. If the application will keep sending 30,000 lines a second, make the search service faster.
2. Alerting on how many lines are waiting. The issue1,000 waiting lines are a 0.1-second wait for a service that indexes 10,000 a second, and a 100-second wait for one that indexes 10. The fixAlert on how long the oldest line has waited.
3. Retrying a refused request at once. The issueClients that retry the moment they are refused add their retries to the new requests, while the server is already behind. The fixWait longer after each refusal, with some randomness added (backoff with jitter), and cap the number of retries.

## Where you'll see this

### Related topics

- [Message queues →](https://whitebox.ac/system-design/concepts/queues)A queue holds a burst. This lesson is about the overload that does not end.
- [Rate limiting →](https://whitebox.ac/system-design/concepts/rate-limiting)A rate limiter refuses work per client, before it reaches the buffer.
- [Retries, backoff and jitter →](https://whitebox.ac/system-design/concepts/retries)Backoff is how a client slows down after it is refused.
- [Circuit breakers and timeouts →](https://whitebox.ac/system-design/concepts/circuit-breaker)A breaker stops calling a dependency after too many calls fail or time out.

## Further reading

- [nodejs.org Node.js: Backpressuring in streams What a stream does when the reader is slower than the writer. nodejs.org (opens in a new tab)](https://nodejs.org/en/learn/modules/backpressuring-in-streams)
- [reactive-streams.org Reactive Streams A standard in which the consumer asks for as many items as it can take. reactive-streams.org (opens in a new tab)](https://www.reactive-streams.org/)
- [ferd.ca Fred Hebert: Queues don't fix overload Why a bigger queue only delays the failure, and where to slow down or refuse work instead. ferd.ca (opens in a new tab)](https://ferd.ca/queues-don-t-fix-overload.html)
- [builder.aws.com AWS Builders' Library: Using load shedding to avoid overload Refusing extra requests quickly, so a server keeps finishing the ones it accepted. builder.aws.com (opens in a new tab)](https://builder.aws.com/content/3Eun1EEyX6p2e3VYNyRLSJzLuMV/using-load-shedding-to-avoid-overload)
- [builder.aws.com AWS Builders' Library: Avoiding insurmountable queue backlogs Measuring a backlog by its age, and recovering from one that cannot drain. builder.aws.com (opens in a new tab)](https://builder.aws.com/content/3EuRcgkTP1MI0c7zM8W6HL3WIqA/avoiding-insurmountable-queue-backlogs)

Read

Previous lesson:Message queues

Next lesson:Pub/sub and logs

0

## Comments

No comments yet.

Post

## On this page

1. [Work that keeps coming](https://whitebox.ac/system-design/concepts/backpressure#problem)
2. [An overload that never ends](https://whitebox.ac/system-design/concepts/backpressure#overload)
3. [When the buffer is full](https://whitebox.ac/system-design/concepts/backpressure#rules)
4. [Reaching the application](https://whitebox.ac/system-design/concepts/backpressure#signal)
5. [What stays true](https://whitebox.ac/system-design/concepts/backpressure#invariant)
6. [Common mistakes](https://whitebox.ac/system-design/concepts/backpressure#mistakes)
7. [Related topics and practice](https://whitebox.ac/system-design/concepts/backpressure#see-also)
8. [Further reading](https://whitebox.ac/system-design/concepts/backpressure#reading)
