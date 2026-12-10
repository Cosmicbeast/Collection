# Load balancing: System design concepts | WhiteBox

Source: https://whitebox.ac/system-design/concepts/load-balancing

---

System Design

37 of 63 lessons read

· 370 XP

59%

Distributed

Performance

Overview

Curriculum

1. 1  Foundations   8/8
2. 2  Data   9/11
3. 3  Messaging and streams   9/11
4. 4  Patterns   9/12
5. 5  Scale and reliability   1/11
  1. [Load balancing](https://whitebox.ac/system-design/concepts/load-balancing)
  2. [CDNs and edge caching](https://whitebox.ac/system-design/concepts/cdn)
  3. [File and media storage](https://whitebox.ac/system-design/concepts/file-storage)
  4. [Consistent hashing](https://whitebox.ac/system-design/concepts/consistent-hashing)
  5. [Unique IDs](https://whitebox.ac/system-design/concepts/unique-ids)
  6. [Observability](https://whitebox.ac/system-design/concepts/observability)
  7. [SLOs and error budgets](https://whitebox.ac/system-design/concepts/slos)
  8. [Deployments and migrations](https://whitebox.ac/system-design/concepts/deployments)
  9. [Case study: URL shortener](https://whitebox.ac/system-design/concepts/url-shortener)
  10. [Tail latency](https://whitebox.ac/system-design/concepts/tail-latency)
  11. [Multi-region and disaster recovery](https://whitebox.ac/system-design/concepts/multi-region)
6. 6  AI systems   1/10

1. [Software & Systems](https://whitebox.ac/spaces/system-design)
2. / [Scale and reliability](https://whitebox.ac/system-design/roadmap)

Lesson 1 of 11

# Load balancing

Spread requests over stateless servers with round robin, least connections or hashing, and health checks.

2,446 words · 11 min read Key topic  Ultra Premium Useful background: [How the web works](https://whitebox.ac/system-design/concepts/how-the-web-works), [Back-of-envelope estimates](https://whitebox.ac/system-design/concepts/back-of-envelope)

## Load balancing assigns incoming work to available servers

*Load balancing* distributes incoming work across a pool of servers. A balancer needs a set of eligible destinations and a policy for choosing the next one. Equal request counts can still create unequal load because requests and server capacities differ.

Consider a checkout API with four servers. Most calls are short, while invoice generation occupies a server much longer. Round robin sends each server every fourth request without considering unfinished work. If several invoice requests land close together on one server, later requests wait behind them while another server may have spare capacity.

A server can also slow down without disappearing: a noisy neighbor or a degraded disk increases its service time. Continuing to send it a quarter of all requests can grow its queue even when the pool’s total capacity appears adequate. A policy using active work can steer around it, but that policy is only as useful as the load signal available to the balancer.

These effects show up in the slowest requests long before they move the average. The examples below therefore compare policies by the median and by *p99*, the latency that 99% of requests meet or beat; the latency numbers lesson defines percentiles in full.

Input

4 servers, mixed request durations, round robin

Output

median 20 ms, p99 780 ms; with one server 3 times slower, p99 16 s

## Follow one server until it needs a balancer

Why put a balancer in front of servers at all? The scenario below follows one checkout service through nine steps, from a single server to a balanced pool. Step through it with Next, or press Play all.

Its numbers come from a small model. Each user sends one request every 20 seconds. A small server finishes 500 requests a second and costs $100 a month, and one request takes 20 ms on an idle server. Latency is the mean at the slowest server still answering, and it follows the single-queue curve: service time divided by (1 - load). A server past 100% load turns away what it cannot finish, and the requests it keeps wait behind a full queue.

Scaling up cured the launch-day overload and left one machine whose crash failed every request. The pool survived a crash only once the balancer stopped sending to the dead server: without health checks a third of the requests still failed.

When server C ran at half speed, equal shares overloaded it while the pool could finish 1,250 requests a second and was sent 900. Sharing by how busy each server is brought all three to 72% load. The rest of this lesson takes those two decisions in turn: which servers are eligible, and which of them gets the next request.

## Layer 4, layer 7, and the client

A layer 4 balancer assigns transport flows, such as TCP connections, without needing to interpret HTTP requests. The same flow remains associated with a backend while it is active. The balancer can forward protocols without parsing their application messages; the connection is the unit of distribution. A long-lived HTTP/2 or gRPC connection can carry many requests, so equal connection counts need not mean equal application work.

A layer 7 balancer understands an application protocol such as HTTP and can select a backend for each request or stream. It can route API and image paths to different pools, enforce request policy and observe response outcomes. Protocol parsing and proxying require resources, and the proxy needs sufficient capacity and redundant instances so it does not become the pool’s bottleneck.

The distinction affects deployment behavior. Adding a backend to a layer 4 pool does not move existing long-lived connections onto it. Request-level balancing or a client that opens connections to several backends can use the new capacity sooner. Controlled connection rotation can help redistribution, but reconnecting every client simultaneously creates another burst.

Client-side balancing puts destination selection in the caller. The client obtains backend addresses through discovery and picks among them, as a gRPC client can. It may remove a separate proxy hop, while transferring discovery, health and policy updates into each caller. A service-mesh sidecar implements a related policy in a local proxy, with its own discovery and health behavior.

Choose the layer from the work you need to distribute and observe. A WebSocket connection remains tied to its destination after establishment even behind an HTTP-aware proxy. Scaling that workload involves connection placement, migration or reconnection behavior, in addition to ordinary per-request balancing.

## DNS, anycast and redundant balancers

Clients first have to reach a balancer, and the balancer must not become the single point of failure it was meant to remove. *DNS* is the outer layer: the authoritative name server returns the addresses of one or more balancer sites, often choosing by the location of the asking resolver. The server sees the resolver rather than the user, resolvers cache answers for the record’s TTL (and some ignore it), and clients pick among the returned addresses fairly arbitrarily, so DNS steers traffic coarsely and changes take effect slowly.

*Anycast* announces the same IP address from several sites through BGP, and the network delivers each packet to the nearest one in routing terms. A failed site stops announcing the address and its traffic moves to the next site without any DNS change.

Inside one site, a *virtual IP* (VIP) is shared by several balancer machines rather than bound to one. Routers spread incoming packets across those machines, for example with equal-cost multipath routing, so losing one machine removes only its share. Because a connection’s packets can arrive at different balancer machines, each machine must send the same connection to the same backend. Google’s design tracks connections and falls back to consistent hashing of the connection, so every machine computes the same backend without sharing state. A smaller deployment often runs an active and a standby balancer that take over the VIP from each other.

## Run 1,200 requests through four servers

Which policy keeps the tail low when request costs differ, when one server slows down, and when load data is old? A request arrives every 15 ms and each server works through its own queue one request at a time. Run each algorithm on the healthy pool first.

Then make server 4 three times slower and compare again. Last, make load reports up to 500 ms old, so the balancer picks from a snapshot of queue lengths instead of live numbers, as happens when many balancers share load data.

Round robin

Random

Least connections

Best of two random

Server 4 runs 3× slower

Load reports are up to 500 ms old

- Server 1  1 queued 300 served
- Server 2  0 queued 300 served
- Server 3  0 queued 300 served
- Server 4  0 queued 300 served

0 s18 s

Median latency

·

p99 latency

·

Slowest request

·

Longest queue

·

Play

Skip to end

Reset

t = 0.0 s

1200 requests arrive, one every 15 ms. Most take 20 ms; one in twenty takes 300 ms. Press Play.

With four healthy servers, round robin and random both reach a p99 near 780 ms. Least connections cuts it to 315 ms and best of two random to 365 ms, because both steer around a server that is stuck behind a 300 ms request.

With server 4 slow, round robin's p99 climbs to 16 seconds: the slow server is sent twice the work it can finish, and its queue grows for the whole run. Least connections holds p99 at 550 ms by sending server 4 only 108 of the 1,200 requests.

With stale reports, least connections herds. For half a second every request goes to whichever server looked emptiest in the last snapshot, and its p99 rises from 315 ms to 1,540 ms. Best of two random compares a different random pair for each request, so a stale snapshot sends the burst to several servers instead of one, and its p99 rises only to 670 ms.

## Two random choices still work when load data is old

A least-loaded policy requires a definition of load. Active request count can work when requests have similar costs. Active connection count is a weaker proxy when one HTTP/2 connection carries many streams or many connections are idle. Queue length, recent response time and server-reported utilization each reveal a different part of the workload and have different reporting delays.

With one balancer, its own outstanding-request counters can provide immediate feedback about the traffic it sent. With ten balancers, each sees only its own contribution unless servers report a combined view. If all ten choose the same server from an old report that says it is empty, they can concentrate the next burst there before a new report reflects the change.

The power-of-two-choices policy samples two eligible servers and chooses the less loaded one according to its signal. Sampling limits how many callers respond identically to the same stale observation: different requests compare different pairs. It also avoids scanning the full pool on every selection. Envoy’s least-request policy uses this technique for equally weighted hosts.

The classic result explains why two choices are enough. Send n requests to n servers, each to a server chosen uniformly at random, and the busiest server ends up with about log n / log log n requests. Let each request pick the less loaded of two random servers instead, and the maximum drops to about log log n / log 2, an exponential improvement (Azar, Broder, Karlin and Upfal; Mitzenmacher). A third choice only divides by log 3 instead of log 2, so most of the gain comes from the second sample. The 1,200-request run above shows the same pattern: two choices come close to full least connections and degrade far less when load data is stale.

Weights, locality and affinity can change the objective. Prefer a larger server in proportion to capacity, avoid unnecessary cross-zone traffic when local capacity is available, or use a stable key for cache locality. Each restriction reduces the destinations available to spread a hot workload. A single popular cache key can remain overloaded even when the rest of the pool is idle.

## Which algorithm, when

| Algorithm | Load data | Weak spot | Fits |
|---|---|---|---|
| Round robin | none | uneven request costs; a slow server keeps its full share | equal servers and similar requests |
| Weighted round robin | static weights | weights go stale when a server degrades | servers of different sizes |
| Random | none beyond destination eligibility | uneven short-term assignment | simple independent selection across eligible hosts |
| Least connections | current, per server | herds when load data is shared or old | one balancer, uneven or long requests |
| Best of two random | current or slightly stale | a little worse than perfect least connections | many balancers, client-side balancing |
| Consistent hash of a key | none | a hot key pins its load to one server | cache locality: the same key reaches the same server |

## Health checks, draining and slow start

Destination eligibility and destination selection are separate decisions. An active health check periodically tests a backend. Passive outlier detection observes actual request results and can eject a host that produces unusual failures. An endpoint can answer a shallow health check while real invoice generation fails, so combine signals that represent the service behavior you need.

Check design needs care around shared dependencies. If every checkout server marks itself unready because the same database is slow, the balancer may remove the whole pool without finding a healthier destination. A process-liveness check, startup readiness and an admission decision answer different questions. Define each check’s purpose and the system’s behavior when every backend reports unhealthy.

Many balancers deliberately *fail open* when too few hosts look healthy, because a mass health-check failure is more likely a bad check than a dead fleet. Envoy has a panic threshold, 50% by default: when fewer than half the hosts in a cluster are healthy, it ignores health status and balances across all hosts, or across none if so configured. An AWS Application Load Balancer whose target group contains only unhealthy targets routes requests to all of them. Know which behavior your balancer has, because it decides whether a bad health check causes an outage or is ignored. Shared dependency failures still need timeouts and admission limits within the application.

Introduce capacity gradually when a new backend has cold caches or expensive initialization. Slow start can ramp its weight over a configured interval. When removing a backend, draining stops new work while allowing active requests or connections time to finish. Bound the drain period and define how long-lived streams are closed so a deploy does not wait indefinitely.

A load balancer cannot create capacity when every eligible server is saturated. At that point, queue limits, rejection and client backoff determine whether the pool recovers. Retrying a slow request on another backend can increase total work and is safe only under the operation’s retry and idempotency contract.

What stays true

A balancer assigns work using its eligible pool and available load signals. Evaluate the policy against request costs, connection behavior and report delay, then bound overload when no destination has spare capacity.

## Balancer settings that cause outages

1. Health checks that call the database. The issueThe database slows down for 20 seconds and every server fails `/healthz`. A balancer that does not fail open removes all of them, so the whole service goes down. The fixSeparate liveness from readiness and dependency admission, and know the all-unhealthy behavior: Envoy’s panic threshold and an ALB both fail open and keep sending traffic.
2. Balancing HTTP/2 or gRPC at layer 4. The issueEach client opens one long-lived connection, so a server that took the first ten clients keeps all their requests, even after ten new servers join. The fixBalance each request at layer 7 or in the client, and cap connection age so clients reconnect and spread out.
3. Sticky sessions that keep state in server memory. The issueA deploy restarts server 2 and every user pinned to it loses their cart. Pinned users also cannot be moved off a server that runs hot. The fixKeep session state in a shared store such as Redis, so any server can take any request.
4. Least connections across many balancers with slow, shared load data. The issueIn the widget, p99 rises from 315 ms to 1,540 ms once the load picture is half a second old. The fixUse best of two random choices, or let each balancer count only its own live connections.

## Related topics and practice

### Related topics

- [Consistent hashing →](https://whitebox.ac/system-design/concepts/consistent-hashing)The algorithm to use when the same key must keep reaching the same server.
- [Latency numbers →](https://whitebox.ac/system-design/concepts/latency-numbers)How p50 and p99 are computed, and why a mean hides the slow requests.
- [Tail latency →](https://whitebox.ac/system-design/concepts/tail-latency)Why balancing choices show up in p99 latency more than in the average.
- [Circuit breakers and timeouts →](https://whitebox.ac/system-design/concepts/circuit-breaker)Ejecting an unhealthy server is a circuit breaker for one host.

## Further reading

- [sre.google Google SRE book: Load Balancing at the Frontend DNS load balancing and its limits, virtual IPs and consistent hashing of connections. sre.google (opens in a new tab)](https://sre.google/sre-book/load-balancing-frontend/)
- [sre.google Google SRE book: Load Balancing in the Datacenter Subsetting, weighted least-requests and the problems each one solves. sre.google (opens in a new tab)](https://sre.google/sre-book/load-balancing-datacenter/)
- [eecs.harvard.edu Mitzenmacher: The Power of Two Choices in Randomized Load Balancing The analysis behind best of two random. eecs.harvard.edu (opens in a new tab)](https://www.eecs.harvard.edu/~michaelm/postscripts/tpds2001.pdf)
- [envoyproxy.io Envoy: Supported load balancers Round robin, least request with two choices, ring hash and Maglev in one production proxy. envoyproxy.io (opens in a new tab)](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/upstream/load_balancing/load_balancers)

Read

Previous lesson:Event sourcing

Next lesson:CDNs and edge caching

0

## Comments

No comments yet.

Post

## On this page

1. [The problem](https://whitebox.ac/system-design/concepts/load-balancing#problem)
2. [One server to a pool](https://whitebox.ac/system-design/concepts/load-balancing#one-to-pool)
3. [Where it sits](https://whitebox.ac/system-design/concepts/load-balancing#layers)
4. [Reaching the balancer](https://whitebox.ac/system-design/concepts/load-balancing#front-end)
5. [Balance four servers](https://whitebox.ac/system-design/concepts/load-balancing#simulator)
6. [Why two choices work](https://whitebox.ac/system-design/concepts/load-balancing#two-choices)
7. [Algorithms compared](https://whitebox.ac/system-design/concepts/load-balancing#algorithms)
8. [Health checks](https://whitebox.ac/system-design/concepts/load-balancing#health)
9. [What stays true](https://whitebox.ac/system-design/concepts/load-balancing#invariant)
10. [Common mistakes](https://whitebox.ac/system-design/concepts/load-balancing#mistakes)
11. [Related topics and practice](https://whitebox.ac/system-design/concepts/load-balancing#see-also)
12. [Further reading](https://whitebox.ac/system-design/concepts/load-balancing#reading)
