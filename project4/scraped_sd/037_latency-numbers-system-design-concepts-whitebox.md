# Latency numbers: System design concepts | WhiteBox

Source: https://whitebox.ac/system-design/concepts/latency-numbers

---

System Design

3 of 63 lessons read

· 30 XP

5%

Distributed

Performance

Overview

Curriculum

1. 1  Foundations   3/8
  1. [How the web works](https://whitebox.ac/system-design/concepts/how-the-web-works)
  2. [Latency numbers](https://whitebox.ac/system-design/concepts/latency-numbers)
  3. [Back-of-envelope estimates](https://whitebox.ac/system-design/concepts/back-of-envelope)
  4. [API design](https://whitebox.ac/system-design/concepts/api-design)
  5. [High-level design method](https://whitebox.ac/system-design/concepts/hld-method)
  6. [Design interview formats](https://whitebox.ac/system-design/concepts/interview-formats)
  7. [Objects and classes](https://whitebox.ac/system-design/concepts/oop-basics)
  8. [Design principles](https://whitebox.ac/system-design/concepts/design-principles)
2. 2  Data   0/11
3. 3  Messaging and streams   0/11
4. 4  Patterns   0/12
5. 5  Scale and reliability   0/11
6. 6  AI systems   0/10

1. [Software & Systems](https://whitebox.ac/spaces/system-design)
2. / [Foundations](https://whitebox.ac/system-design/roadmap)

Lesson 2 of 8

# Latency numbers

Compare memory, storage and network delays, then estimate how those delays add up in a request.

2,236 words · 10 min read   Useful background: [How the web works](https://whitebox.ac/system-design/concepts/how-the-web-works)

## Latency measures elapsed time along a request’s dependencies

*Latency* is the elapsed time between a defined start and finish. For a browser request, the interval might run from sending the request to receiving a usable response. For a database query, it might run from arrival at the database to the production of result rows. These measurements cover different work, so their boundaries belong beside their values.

Elapsed time includes both execution and waiting. A request may wait for a network round trip, a free application worker or a database lock before useful computation begins. Optimizing a small function cannot remove time spent waiting elsewhere. A trace separates these intervals and shows which work depends on an earlier result.

A request’s *critical path* is the longest required chain of dependent work. Sequential intervals add along that chain. Independent operations can overlap, but the response still waits for the last required result. This dependency structure explains which optimization can reduce the user’s wait and which merely makes an already-short branch finish earlier.

Use one unit when comparing intervals. A millisecond (ms) is one thousandth of a second and equals 1,000 microseconds (µs); a microsecond equals 1,000 nanoseconds (ns). The operations a system performs span all three units, from a nanosecond for a cache reference to a hundred milliseconds or more for a message crossing an ocean, and knowing roughly where each one falls tells you which waits are worth removing.

## Latency numbers to remember

| Operation | Typical time | Where the time goes |
|---|---|---|
| L1 cache reference | about 1 ns | A few CPU cycles; the data is already on the core |
| Main memory (DRAM) reference | about 100 ns | A cache miss travels to memory chips outside the core |
| Random 4 KB read from a datacenter NVMe SSD | about 60 to 100 µs | Reading a flash page plus the storage stack; about a thousand memory references |
| Read 1 MB sequentially from an NVMe SSD | about 150 to 200 µs | Throughput-bound: current datacenter drives read 5 to 7 GB per second |
| Round trip within one datacenter | about 0.5 ms or less | Switches and the network stacks on both machines; the distance is short |
| Round trip between zones in one cloud region | single-digit ms | AWS places its availability zones up to about 100 km apart, still close enough for synchronous replication |
| Random read from a 7,200 rpm hard disk | about 5 to 10 ms | Moving the head to the track, then waiting for the sector to rotate under it (half a turn is 4.2 ms) |
| Round trip New York to London over fiber | at least 56 ms | 5,585 km each way at about 200,000 km per second, the speed of light in glass |
| Round trip California to the Netherlands | about 150 ms | Real routes are longer than the great circle and pass through many routers |

Read the table as ratios. A memory reference costs about a hundred L1 references; a random SSD read costs about a thousand memory references; a round trip across a datacenter costs several SSD reads; and a round trip between continents costs hundreds of datacenter round trips. A page that makes 20 sequential calls to a region 150 ms away spends about 3 seconds waiting before any of its own work counts.

## Latency is delay; bandwidth is volume per second

*Latency* is how long one message takes to arrive. *Bandwidth* is how much data a path can carry per second. The time to deliver a response is roughly the round-trip latency plus the payload size divided by the bandwidth. Sending 1 MB over a 1 Gbps link takes 8 ms of transmission; over a 10 Gbps link it takes 0.8 ms. Between New York and London, the 56 ms or more of propagation dominates either way.

Small requests are therefore latency-bound and large transfers bandwidth-bound. Buying a faster link speeds up a video download but leaves a chatty page that makes many small sequential calls almost unchanged. A new TCP connection adds further round trips for a large first response, because the sender increases its sending rate gradually while it learns the path’s capacity.

Distance sets a floor that no hardware removes. Light in optical fiber travels about 200,000 km per second, so every 100 km of fiber adds about 1 ms to a round trip. Reducing that cost means moving data closer to its readers, as a CDN does, or making fewer sequential round trips.

## Follow 20 lookups as the data moves away

How much does it matter where a request’s data is kept? The scenario below follows one page that needs 20 values through six steps, as its data moves from the server’s memory to a database next door and then to another continent. Step through it with Next, or press Play all.

Its times are four rows of the table: a memory reference takes 100 ns, a random SSD read 100 µs (the table’s upper figure), a round trip inside a datacenter 0.5 ms and a round trip between California and the Netherlands 150 ms. Each reply is 1 KB, and every link carries 1 Gbps until the fourth step upgrades the one between the two continents to 10 Gbps. The clock covers only the server’s wait for its data: it starts when the request reaches the server and stops when the server holds all 20 values. A value in the server’s own memory costs one memory reference. A lookup at a database costs one round trip, one SSD read and the time to send the reply, and lookups made one after another add up.

The same 20 lookups took 2 µs, 12 ms or 3 s, and the only thing that changed was where the data was kept. Ten times the bandwidth saved 144 µs. One batched call in place of 20 took the wait from 3 s to 152 ms, and a replica next to the server took it to 2.7 ms, where the SSD reads had become the larger part.

The 20 lookups ran one after another because the code asked for them that way. The next section looks at when work has to wait for earlier work and when it can overlap.

## Add dependent intervals and take the maximum of independent branches

Two operations are serial when the second starts after the first completes. A real dependency may require this order, or the program may introduce it by awaiting one independent result before starting another. In either case, the elapsed intervals add. A request with 40 ms of network travel, 5 ms of queueing, 10 ms of application work, a 25 ms database read of the user’s profile and a 60 ms call to a recommendation service takes 140 ms when all five occur in sequence.

Suppose both downstream calls need only the authenticated user identifier. They can start together after the first 55 ms. The profile read finishes at 80 ms and recommendations at 115 ms, so a response needing both completes at 115 ms. The 25 ms saving comes from overlapping the entire profile read with part of the recommendation call.

Issuing both calls together cannot remove a true data dependency. If recommendations require preferences returned by the profile call, they must wait. Concurrency can also change resource contention: more simultaneous requests may exhaust connection pools or lengthen database queues, so measure whether the downstream durations still hold under the new load.

A response contract can sometimes remove a dependency from the initial critical path. For example, a page may return the profile first and load optional recommendations afterward. That changes what the first response promises and what the user sees when recommendations fail. The choice is useful only if the partial result still serves the user’s task.

## Overlap branches, then move the slow dependency

How much does running the two independent calls in parallel save, and which branch then limits the response? The second experiment asks how one slow request among twenty moves the mean, p95 and p99.

Serial branches

Parallel branches

Fixed-duration model: one network RTT, one queue and application interval, then two required branches. No transfer, retries or contention are simulated.

Network round trip

ms

Queue delay

ms

Application work

ms

Database branch

ms

Recommendation branch

ms

Network round trip

0 to 40 ms

Queue delay

40 to 45 ms

Application work

45 to 55 ms

Database branch

55 to 80 ms

Recommendation branch

80 to 140 ms

Response time: 140 ms

Time overlapped: 0 ms

A small latency distribution

20 completed requests: nineteen take 40 ms and one takes the value below. Nearest-rank percentiles; no statistical prediction.

Slow request duration

ms

Mean

58 ms

p50

40 ms

p95

40 ms

p99

400 ms

Reset experiment

In parallel, the default request drops from 140 ms to 115 ms; raising the database read to 100 ms makes it the slower branch and the total 155 ms. For nineteen 40 ms requests and one 400 ms request, the mean is 58 ms, p50 and p95 are 40 ms, and p99 is 400 ms.

## A latency percentile describes a population of completed observations

A service receives many requests, and their latencies form a distribution. *Tail latency* describes the slower observations in that distribution, usually reported as the 99th or 99.9th percentile. Slow requests may reflect lock contention, a cold cache, garbage collection or a delayed dependency even when the ordinary request is fast. A single average cannot reveal how many callers wait through these events.

To compute a nearest-rank percentile, sort n observed durations and take the value at one-based position ceil(p × n), with p greater than zero and at most one. With 20 observations, p95 uses position 19 and p99 uses position 20. A sample containing nineteen 40 ms requests and one 400 ms request has mean 58 ms, p95 40 ms and p99 400 ms, so a p95-only dashboard would miss the slow request entirely. Other tools interpolate between positions, so compare definitions as well as labels.

The measurement population affects the result. A dashboard that records only successful completions may omit requests that time out, making an overloaded service appear faster as more slow requests fail. Keep the time window, observation count and error rate with latency summaries. Twenty observations illustrate the calculation but cannot provide a stable estimate of a production p99, which needs thousands of requests per window.

Component percentiles also cannot be added to obtain an end-to-end percentile. A database’s slowest requests may be different from a recommendation service’s slowest requests, and their correlation changes the total. Measure full request durations or inspect matched traces for individual requests. Summing durations is valid within one trace because the intervals belong to the same request and their dependency order is known.

What stays true

A response is ready only when every required result on its path has finished, so its latency is the finish time of the last required result.

In the example, the first three intervals total 55 ms. With independent branches, the profile read ends at 80 ms and recommendations at 115 ms; replying before 115 ms would omit a required result. In a larger dependency graph, each operation starts at the latest finish time among its prerequisites.

## Reduce the interval that still limits the response

In the parallel default, reducing the 25 ms profile read to 5 ms saves no response time because recommendations still finish at 115 ms. Reducing recommendations from 60 to 30 ms lowers the request to 85 ms, saving 30 ms. The slower branch can change after an optimization, so recompute the path.

Monitoring systems rarely sort every observation. They usually aggregate durations into histogram buckets or bounded summaries and estimate percentiles from those, which introduces approximation error that depends on the bucket boundaries. A reported p99 therefore needs its aggregation method and window as well as its unit.

Each latency fix has a cost elsewhere. Parallel requests reduce elapsed time at the cost of concurrent resource use. Caching reduces a dependency’s work but introduces freshness and miss behavior. Moving data to another region cuts round trips for nearby readers while adding replication and consistency work. Removing an unnecessary dependency reduces both latency and failure exposure, while returning optional data later changes the response contract.

## Timing mistakes that survive plausible arithmetic

1. Adding parallel branches as though they ran serially. The issueThe default independent calls are reported as 140 ms instead of 115 ms. The fixDraw their shared start and use the finish time of the slower required branch.
2. Reading microseconds as milliseconds. The issueA 500 microsecond operation is entered as 500 ms instead of 0.5 ms, inflating its duration by 1,000. The fixConvert to one unit before calculating.
3. Expecting more bandwidth to fix a chatty cross-region page. The issueTwenty sequential calls to a region 150 ms away still take about 3 seconds after the link is upgraded from 1 to 10 Gbps. The fixBatch the calls, run independent ones in parallel or move the data closer to the caller.
4. Using the mean as the experience of a slow user. The issueThe sample mean is 58 ms while the slowest of the 20 requests takes 400 ms. The fixInspect percentiles, request counts and failed requests over the same window.
5. Optimizing a branch that finishes before the critical branch. The issueReducing the profile read from 25 ms to 5 ms still gives 115 ms in parallel mode. The fixMeasure the critical path and confirm the end-to-end result after an optimization.

## Connect timing to workload and request behavior

### Related topics

- [How the web works →](https://whitebox.ac/system-design/concepts/how-the-web-works)Expand the network interval into DNS, connection setup and response delivery.
- [Back-of-envelope estimates →](https://whitebox.ac/system-design/concepts/back-of-envelope)Estimate request rates and bandwidth; elapsed time alone does not give serving capacity.
- [Tail latency →](https://whitebox.ac/system-design/concepts/tail-latency)Why a request that waits for many servers sees their slowest responses, and how hedging helps.

## Further reading

### Books1

- [High Performance Browser Networking: Primer on latency and bandwidth Propagation delay, the speed of light in fiber and why latency rather than bandwidth limits most web pages. (opens in a new tab)](https://hpbn.co/primer-on-latency-and-bandwidth/)

### Links3

- [colin-scott.github.io Colin Scott: Latency numbers every programmer should know An interactive version of the table Jeff Dean popularized, with a slider showing how each row changed with hardware over the years. colin-scott.github.io (opens in a new tab)](https://colin-scott.github.io/personal_website/research/interactive_latency.html)
- [sre.google Google SRE: Monitoring Distributed Systems Latency distributions and distinguishing successful request latency from failed requests. sre.google (opens in a new tab)](https://sre.google/sre-book/monitoring-distributed-systems/)
- [gist.github.com Latency numbers every programmer should know The classic table, based on Jeff Dean's talks. gist.github.com (opens in a new tab)](https://gist.github.com/jboner/2841832)

Read

Previous lesson:How the web works

Next lesson:Back-of-envelope estimates

0

## Comments

No comments yet.

Post

## On this page

1. [Time a request](https://whitebox.ac/system-design/concepts/latency-numbers#latency-basics)
2. [Orders of magnitude](https://whitebox.ac/system-design/concepts/latency-numbers#orders-of-magnitude)
3. [Latency and bandwidth](https://whitebox.ac/system-design/concepts/latency-numbers#latency-and-bandwidth)
4. [Move the data farther away](https://whitebox.ac/system-design/concepts/latency-numbers#data-distance)
5. [Serial and parallel work](https://whitebox.ac/system-design/concepts/latency-numbers#dependencies)
6. [Change the critical path](https://whitebox.ac/system-design/concepts/latency-numbers#latency-lab)
7. [Percentiles and tails](https://whitebox.ac/system-design/concepts/latency-numbers#distribution)
8. [What stays true](https://whitebox.ac/system-design/concepts/latency-numbers#invariant)
9. [Optimization tradeoffs](https://whitebox.ac/system-design/concepts/latency-numbers#costs)
10. [Common mistakes](https://whitebox.ac/system-design/concepts/latency-numbers#mistakes)
11. [Related topics and practice](https://whitebox.ac/system-design/concepts/latency-numbers#see-also)
12. [Further reading](https://whitebox.ac/system-design/concepts/latency-numbers#reading)
