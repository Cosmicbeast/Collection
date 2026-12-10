# Back-of-envelope estimates: System design concepts | WhiteBox

Source: https://whitebox.ac/system-design/concepts/back-of-envelope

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

Lesson 3 of 8

# Back-of-envelope estimates

Estimate average and peak traffic, calculate storage growth, and identify what still needs measuring.

2,204 words · 10 min read Key topic  Useful background: [Latency numbers](https://whitebox.ac/system-design/concepts/latency-numbers)

## Estimate capacity from the work users perform

*Capacity estimation* translates user activity into the rates and volumes a design must support. A user count becomes useful only after you specify what those users do, how much data each operation moves and the interval over which the activity occurs. Those assumptions connect a product requirement to a server, storage or network limit.

Estimate each resource from the operations that use it: reads drive serving capacity and response bandwidth, while writes drive storage growth and replication traffic. A cache can reduce the work that reaches an origin without reducing the number of user requests, so it changes one estimate and leaves the others alone.

Suppose one million daily active users each read 20 posts and publish two posts. Assuming one request per action, the service receives 22 million requests per day, about 255 per second on average. If a stated peak factor is five, peak demand becomes about 1,273 requests per second. Neither the request rate nor the peak factor follows from the user count alone.

Assume a server sustains 1,000 requests per second for this request mix at the target latency, a figure that should come from a load test. Planning at 70% of that measured capacity gives 700 usable requests per second per server. Two servers cover the estimated peak while both are healthy. Later in the lesson, losing one server tests whether that plan also meets a failure requirement.

Input

1M daily users × (20 reads + 2 writes) per day ÷ 86,400 seconds

Output

254.6 average QPS; × 5 = 1,273.1 peak QPS; ceil(1,273.1 ÷ 700) = 2 servers

## Follow the estimate from users to servers and bytes

What does each of those numbers decide? The scenario below runs the same workload through seven steps: the average, the peak, the servers the peak needs, a server failing, and then the bytes the posts leave behind. Step through it with Next, or press Play all.

Its numbers come from this lesson’s own estimate. One million daily users each read 20 posts and publish 2, one request per action, and the peak is five times the average. A server finishes 1,000 requests a second and is planned at 70% of that. A post stores 1 KB, posts are kept for 30 days, and the database keeps three copies. A load balancer gives every server that is up an equal share, and a server past 100% load fails the requests it cannot finish. The database is given no limit here: the estimate sizes the servers and the stored bytes.

The average of 255 requests a second made one server look three quarters idle, and the peak of 1,273 overloaded it. Two servers covered that peak at 64% load each and could not cover it with one of them down; three could. None of this moved the storage figure, which followed the writes alone: 2 GB a day, 60 GB over 30 days, 180 GB in three copies.

The rest of the lesson takes these estimates one at a time: the units behind each number, the storage and bandwidth sums, and what the server count does and does not promise.

## Cancel the units before rounding the answer

*Dimensional analysis* checks a calculation by following its units. Users multiplied by requests per user per day gives requests per day. Dividing by 86,400 seconds per day gives requests per second, often called QPS. Keeping units beside intermediate values catches a missing day-to-second conversion before it becomes a machine count.

The example produces 20 million reads and two million writes per day. Their average rates are 231.5 reads per second and 23.1 writes per second, which sum to 254.6 QPS. These are day-long averages; they do not describe the arrival pattern inside the busiest minute. A batch of a million requests arriving together creates a different queue from the same count spread evenly across a day.

Quick arithmetic is useful when its precision matches the decision. Rounding 86,400 to 100,000 gives 220 QPS here, about 14% below the more precise average, and both values still lead to two servers. The rounding matters once it moves a result across a boundary. With 1.2 million users, the precise peak is about 1,528 requests per second and needs three servers at 700 each, while the rounded estimate gives 1,320 and only two.

The fivefold peak factor is a separate assumption about arrivals. Time zones, scheduled jobs and launches can produce different peaks for reads and writes. Use observations when they exist; otherwise calculate a plausible range. If doubling the assumed peak changes the design, that assumption deserves measurement before purchasing capacity.

## Conversions that make estimates quick

| Quantity | Value | Use it for |
|---|---|---|
| Seconds in a day | 86,400, about 10^5 | Daily counts to per-second rates |
| 1 million requests per day | about 12 per second | A quick sanity check on any daily figure |
| 1 billion requests per day | about 11,600 per second | Large consumer products |
| Seconds in a 30-day month | about 2.6 million | Monthly counts to per-second rates |
| Seconds in a year | about 31.5 million, about 3 × 10^7 | Yearly storage growth |
| 2^10, 2^20, 2^30, 2^40 | about 10^3, 10^6, 10^9, 10^12 (KB, MB, GB, TB) | Binary sizes to decimal arithmetic |
| One ASCII character | 1 byte in UTF-8; other scripts take 2 to 4 | Text fields such as names and URLs |
| A 64-bit integer id or timestamp | 8 bytes | Keys, foreign keys and time columns |
| A UUID | 16 bytes as binary, 36 characters as text | Choosing how to store identifiers |
| A 1 Gbps network link | 125 MB per second | Bandwidth in bytes from a link speed in bits |

Combine them by multiplying units. Two million posts a day at 1 KB each is 2 × 10^6 × 10^3 = 2 × 10^9 bytes, 2 GB a day; over a year that is about 730 GB before copies, indexes or backups.

## Change one assumption at a time

Which results does each assumption move? Double the reads per user, then the writes, then the retention period and the number of copies, and compare peak QPS, bandwidth and stored bytes.

Daily active users

Reads per person / day

Writes per person / day

Response size (KB)

New record size (KB)

Retention (days)

Total copies, including original

Measured QPS per server

Peak / average: 5×

#### Average requests / s

254.6 QPS

1,000,000 users × (20 reads + 2 writes) ÷ 86,400 s/day

231.5 read QPS + 23.1 write QPS

#### Peak requests / s

1,273.1 QPS

254.6 average QPS × 5 peak factor

#### Peak read payload

37 Mbps

1,157.4 peak reads/s × 4,000 B × 8 bits/B ÷ 1,000,000

#### Logical retained data

60 GB

2,000,000 writes/day × 1,000 B × 30 days

#### Data across all copies

180 GB

60 GB × 3 total copies

#### Servers before failure redundancy

2

Round up 1,273.1 QPS ÷ (1,000 measured QPS × 70%)

Decimal units: 1 KB = 1,000 B. One new retained record per write. Storage excludes indexes, backups and logs; bandwidth excludes protocol overhead. 70% utilisation leaves spare capacity, and failure redundancy requires a separate calculation.

Restore worked example

With the starting values, reads send about 37.0 megabits per second at peak. Writes create 2 GB of new logical data per day. Keeping 30 days needs 60 GB, and three total copies need 180 GB. Extra reads change neither storage figure because each write stores one record and reads store nothing.

Increasing peak traffic changes the serving requirement without changing the day’s stored volume. Increasing retention changes stored volume without changing incoming QPS. Those separate effects tell you whether to investigate serving capacity, bandwidth or storage.

## Count durable records separately from responses

Storage accumulates retained data over time. Assume each new post stores 1 KB, with decimal units: 1 KB is 1,000 bytes and 1 GB is one billion bytes. Two million new posts per day create 2 GB of logical records per day. Retaining 30 days gives 60 GB; three total replicas, including the original, occupy 180 GB for those records.

Logical data size and physical storage differ. Index entries, transaction logs, backups and allocated free space add bytes, while compression may reduce them. A write that updates an existing post also has different long-term storage effects from an insert. The example assumes append-only posts retained for the full period, so its formula must change if the product permits replacements or early deletion.

Bandwidth measures bytes or bits transferred per unit time. With a 4 KB response and a fivefold read peak, the calculation is 231.5 reads per second × 5 × 4,000 bytes per response × 8 bits per byte, about 37 Mbps. This counts response payload only. Request bodies and protocol overhead need separate allowances if they materially affect the link.

The measurement boundary changes which traffic to count. An edge cache can serve a reader without contacting the origin, reducing origin traffic while the edge still sends the response to the reader. Replication and backups create internal traffic that a public-response estimate omits. For a photo service, image payloads may dominate both storage and delivery, so estimating only post metadata would size the wrong resource.

## Size a cache from the hot set, not the whole dataset

A cache needs memory for the data that receives most reads, called the *hot set*, rather than for everything stored. In a social feed, most reads usually target recent posts. If readers mostly open posts from the last day, the hot set is one day of writes: two million posts. Caching the 1 KB records needs about 2 GB; caching the 4 KB rendered responses instead needs about 8 GB.

Add the cache server’s own overhead before choosing a machine. Each entry also stores its key and bookkeeping such as expiry time and eviction metadata, which matters most when values are small. If the cache is replicated for availability, multiply by the number of copies, and leave headroom so the server is not evicting hot entries during a traffic spike.

Then check what the database sees. If the cache serves 90% of the 1,157 peak reads per second, about 116 reach the database. When the cache restarts empty, all 1,157 do until it refills, so the database needs that capacity, or the application needs a limit on concurrent misses.

## Attach each estimate to the resource it describes

| Quantity | Calculation | Assumption to challenge |
|---|---|---|
| Average requests/s | Users × actions per user ÷ 86,400 | One action makes one request |
| Peak requests/s | Average requests/s × peak factor | Reads and writes peak together |
| Payload bandwidth | Peak reads/s × bytes per response × 8 | No edge offload or protocol overhead |
| Logical retained storage | Writes/day × bytes per record × retention days | Each write creates a new retained record |
| Replicated storage | Logical storage × total copies | No indexes, backups or compression |
| Cache memory | Hot items × bytes per entry × cache copies | Reads concentrate on a known subset |
| Serving machines | Round up peak QPS ÷ usable QPS per machine | A measured workload with linear scaling |

## Two servers cover the planned load; they do not survive losing one

Turn an estimate into a decision by naming the limit it tests. At the supplied per-server capacity, two servers provide 1,400 planned QPS against a peak of 1,273 QPS. That comparison supports a healthy serving-capacity claim for the modeled workload. It says little about database capacity or what happens when traffic is unevenly distributed.

If one of those two servers fails, the survivor receives more than its measured 1,000 QPS limit. To stay at or below the chosen 70% planning level after one failure, provision three servers: two survivors still provide 1,400 planned QPS. The spare capacity must already be usable if the requirement allows no interruption while a replacement starts.

The same calculation needs a larger failure unit when servers share a zone or another dependency. Three instances in one unavailable zone provide zero surviving capacity. Distributing instances helps only if the load balancer, database and other required services can also operate through the chosen failure. Availability is a property of the complete request path.

Finally, validate the per-machine number with representative payloads and a latency target. One server may handle many cache hits but far fewer expensive searches. Scaling can stop being linear when replicas contend on shared storage. Load tests should expose that limit, and observed request mix should feed back into the estimate.

What stays true

A capacity number describes one workload, unit and time interval. Change an assumption through its formula before changing the design.

## Arithmetic errors that change the architecture

1. Using all requests as newly stored records. The issueTwenty reads and two writes become 22 records per user per day, inflating storage elevenfold. The fixEstimate durable writes separately from reads and transient work.
2. Confusing MB/s with Mbps. The issueA link sized for 37 megabytes per second is eight times larger than a 37 megabit per second payload estimate. The fixWrite bytes or bits explicitly and multiply by eight when converting bytes to network bits.
3. Applying the peak multiplier to every day of stored records. The issueA short fivefold traffic peak is counted as five times the whole day’s writes. The fixUse measured daily write volume for retention and a peak rate for short-term serving capacity.
4. Sizing a cache for the whole dataset. The issueA year of posts, about 730 GB, is planned into memory although reads concentrate on the last day’s 2 GB. The fixEstimate the hot set from the read pattern, then add per-entry overhead and copies.
5. Treating spare capacity as failure redundancy. The issueThe two-server plan has headroom while both run, but the surviving server cannot handle peak traffic alone. The fixRecalculate the same peak with the required failure scenario, then test the bottleneck under that condition.

## Use the numbers to test a design

### Related topics

- [Latency numbers →](https://whitebox.ac/system-design/concepts/latency-numbers)Turn request counts into time: how long each operation takes on the critical path.
- [Load balancing →](https://whitebox.ac/system-design/concepts/load-balancing)Distribute the calculated peak across servers with different request costs.
- [Sharding →](https://whitebox.ac/system-design/concepts/sharding)Partition stored data when one machine no longer meets its capacity or throughput target.
- [Caching strategies →](https://whitebox.ac/system-design/concepts/caching)Choose what the hot set holds and how it stays fresh.

## Further reading

- [github.com The System Design Primer: powers of two A powers-of-two table, latency numbers and worked estimates in a free, community-maintained guide. github.com (opens in a new tab)](https://github.com/donnemartin/system-design-primer#powers-of-two-table)
- [sre.google Google SRE Workbook: Non-Abstract Large System Design Back-of-the-envelope calculations used to test whether a design is feasible. sre.google (opens in a new tab)](https://sre.google/workbook/non-abstract-design/)
- [sre.google Google SRE: Handling Overload Capacity, request cost and serving behavior when load exceeds resources. sre.google (opens in a new tab)](https://sre.google/sre-book/handling-overload/)

Read

Previous lesson:Latency numbers

Next lesson:API design

0

## Comments

No comments yet.

Post

## On this page

1. [Start with a workload](https://whitebox.ac/system-design/concepts/back-of-envelope#problem)
2. [Size a service step by step](https://whitebox.ac/system-design/concepts/back-of-envelope#size-the-service)
3. [Keep the units](https://whitebox.ac/system-design/concepts/back-of-envelope#units)
4. [Numbers to remember](https://whitebox.ac/system-design/concepts/back-of-envelope#handy-numbers)
5. [Change the assumptions](https://whitebox.ac/system-design/concepts/back-of-envelope#capacity-lab)
6. [Storage and bandwidth](https://whitebox.ac/system-design/concepts/back-of-envelope#storage-and-bandwidth)
7. [Size a cache](https://whitebox.ac/system-design/concepts/back-of-envelope#cache-memory)
8. [What the estimate omits](https://whitebox.ac/system-design/concepts/back-of-envelope#assumptions)
9. [Use the result](https://whitebox.ac/system-design/concepts/back-of-envelope#turn-numbers-into-design)
10. [What stays true](https://whitebox.ac/system-design/concepts/back-of-envelope#invariant)
11. [Common mistakes](https://whitebox.ac/system-design/concepts/back-of-envelope#mistakes)
12. [Related topics and practice](https://whitebox.ac/system-design/concepts/back-of-envelope#see-also)
13. [Further reading](https://whitebox.ac/system-design/concepts/back-of-envelope#reading)
