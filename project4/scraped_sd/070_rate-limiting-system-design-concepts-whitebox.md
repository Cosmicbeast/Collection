# Rate limiting: System design concepts | WhiteBox

Source: https://whitebox.ac/system-design/concepts/rate-limiting

---

System Design

34 of 63 lessons read

· 340 XP

54%

Distributed

Performance

Overview

Curriculum

1. 1  Foundations   8/8
2. 2  Data   9/11
3. 3  Messaging and streams   9/11
4. 4  Patterns   7/12
  1. [Caching strategies](https://whitebox.ac/system-design/concepts/caching)
  2. [Design patterns for LLD](https://whitebox.ac/system-design/concepts/design-patterns)
  3. [Retries, backoff and jitter](https://whitebox.ac/system-design/concepts/retries)
  4. [LLD and machine coding method](https://whitebox.ac/system-design/concepts/lld-method)
  5. [Circuit breakers and timeouts](https://whitebox.ac/system-design/concepts/circuit-breaker)
  6. [Concurrency in LLD](https://whitebox.ac/system-design/concepts/concurrency)
  7. [Rate limiting](https://whitebox.ac/system-design/concepts/rate-limiting)
  8. [Authentication and authorization](https://whitebox.ac/system-design/concepts/auth)
  9. [Security basics](https://whitebox.ac/system-design/concepts/security)
  10. [Sagas](https://whitebox.ac/system-design/concepts/sagas)
  11. [CQRS](https://whitebox.ac/system-design/concepts/cqrs)
  12. [Event sourcing](https://whitebox.ac/system-design/concepts/event-sourcing)
5. 5  Scale and reliability   0/11
6. 6  AI systems   1/10

1. [Software & Systems](https://whitebox.ac/spaces/system-design)
2. / [Patterns](https://whitebox.ac/system-design/roadmap)

Lesson 7 of 12

# Rate limiting

Limit each client with a token bucket or a sliding window, and pick where the limiter runs.

1,927 words · 9 min read Key topic  Ultra Premium Useful background: [API design](https://whitebox.ac/system-design/concepts/api-design), [Back-of-envelope estimates](https://whitebox.ac/system-design/concepts/back-of-envelope)

## A rate limiter bounds admitted work over time

*A rate limiter* controls how much work an identity may start during a period. It gives an API a way to allocate capacity among clients and reject excess requests before they reach expensive code. The limit may count requests or charge different amounts for operations with different costs.

Suppose an API can finish 2,000 ordinary requests a second. One customer’s script sends 1,500 a second, leaving much less capacity for other customers. A limit of 100 requests a second per API key bounds that script’s admitted rate. Excess requests receive 429 Too Many Requests, with retry guidance when the API can provide it.

A per-key limit does not protect aggregate capacity by itself. Many clients can each remain below 100 and collectively exceed 2,000. Expensive searches can also consume more resources than ordinary reads. Combine fair per-client quotas with endpoint or global admission limits, and keep enough headroom for the workload those limits actually admit.

Input

limit 5 per 10 s; 5 requests at 9.0 s, 5 more at 10.0 s

Output

a fixed window allows all 10 in one second; a sliding window allows 5

## Follow one script against a shared API

Who pays when one client sends too much, and where should the limit be counted? The scenario below follows the API from the example above through one customer's script, in seven steps. Step through it with Next, or press Play all.

Its numbers come from a small model. 40 customers send 30 requests a second each, and the API finishes 2,000 a second. A request takes 20 ms at an idle API, the gateway adds 1 ms, and a check against a shared store adds 1 ms more. The API slows as it fills: its time is its idle time divided by (1 - load). Past 100% load it turns away what it cannot finish, and the requests it keeps wait behind a full queue, so the latency tile reads queue full. A token bucket under a steady flood admits what it gains each second, 100 here. When the gateway runs as several instances, each key's requests are spread evenly over them. Latency is the mean for the requests the API answers.

With no limit, one script cost the other customers 25.9% of their requests. A bucket for each key at the gateway brought that to 0% and turned the script's excess into 1,400 rejections a second that never reached the API. The limit held only while it was counted in one place: ten instances counting separately admitted 1,000 a second for one key.

The shared store made the count exact, and it made the limiter something every request depends on. When the store failed, refusing every request took the API down with it, and a small local allowance did not. The next section goes through those choices one at a time: whose requests to count, where to reject them, and what to do when the count cannot be read. The two widgets after it show how a token bucket and a sliding window decide on a single request.

## Who to limit, and where

Choose the identity whose usage the policy should govern. An authenticated account or API key can represent a customer. An IP address is useful as an abuse backstop, but a college network can place thousands of users behind one public address, while one attacker can use many addresses. Decide whether unauthenticated and authenticated requests need separate layers.

Place rejection before expensive processing, commonly in a gateway or server middleware. For the running API, rejecting a search after its database query has finished cannot protect query capacity. Define which actions consume quota, including rejected validations or idempotent retries, and charge weighted costs when one request can create substantially more work than another.

Multiple gateway instances need coordinated accounting when the quota is global. With independent limits of 100, ten instances can admit 1,000 requests a second for one key. A shared store such as Redis can perform an atomic check-and-update: `INCR` with an expiry counts a fixed window in one command, and a Lua script runs a token-bucket calculation as one uninterrupted step. Separate reads and writes race: two servers can both observe one remaining permit and both admit a request.

Coordination adds a network call and a failure dependency. Local quotas or leased batches of permits reduce that cost but need a documented approximation or overshoot bound, especially when instances join or leave. Use a consistent time source for shared calculations and expire inactive client records to control memory.

Choose store-failure behavior by endpoint. A public read endpoint might permit a small local fallback allowance when Redis fails. A costly operation may need to reject until its quota can be checked. Fail-open admits traffic without the shared guard; fail-closed can make the limiter’s outage an API outage. Test the selected behavior instead of leaving it to a timeout default.

Tell clients where they stand. A 429 with `Retry-After` says when to try again. The IETF draft for RateLimit header fields (draft 11, May 2026) adds `RateLimit-Policy: "default";q=100;w=10` to describe a quota of 100 requests per 10 seconds and `RateLimit: "default";r=50;t=30` to report 50 remaining requests and 30 seconds until the quota resets. It is still a draft, and many APIs send their own `X-RateLimit-*` headers instead.

Rate and concurrency are different controls. At 100 admitted requests a second, a 10-second downstream stall can accumulate about 1,000 active requests. A concurrency limiter caps that in-flight work even when the rate limit is respected. Use bounded queues and deadlines alongside both controls.

## A token bucket

The bucket holds up to 5 tokens and gains 1 token a second. Each request takes a token; with no token left, the request gets 429. Send a burst of 5, then one more. Wait a second and send again.

5.0 of 5 tokens, refilling 1 a second

Send 1 request

Send 5 at once

Wait 0.5 s

Wait 1 s

t = 0.0 s

| Time | Result |
|---|---|
| No requests yet |

Reset

The initial five requests pass because the bucket has five tokens. The next is rejected. Once the burst empties it, one second earns one new token. Capacity controls how much saved allowance a client can spend at once; the refill rate controls the sustained allowance. A client that has been idle cannot save more than the capacity.

A lazy implementation stores the remaining tokens and the last update time. On a request at time now, it adds rate × elapsed time, caps the total at capacity, then spends the request cost if enough tokens remain. Perform that calculation atomically when several servers share a bucket. Fractional tokens or a fixed-point representation avoid losing sub-second refill progress.

A token bucket with capacity five and refill one per second deliberately permits five requests at once. It does not enforce at most one request in every one-second interval. Choose a sliding-window contract when the requirement imposes a strict ceiling on every trailing interval.

What stays true

Over any stretch of t seconds, a token bucket accepts at most capacity + rate × t requests.

Capacity sets the largest burst, the rate sets the long-run average, and the two are separate settings.

## A sliding window, next to a fixed one

The limit is 5 requests in any 10 seconds. Each request shows two verdicts: a fixed window that resets at 0 s, 10 s, 20 s, and a sliding window that looks back exactly 10 seconds from now.

Wait until just before a boundary, send 5, wait a second, and send 5 more.

0 s

10 s

20 s

now

Shaded: the last 10 s, where at most 5 requests may pass. Dashed lines: fixed window boundaries. Green dots passed the sliding window; red squares were rejected.

Send 1 request

Send 5 at once

Wait 1 s

Go to 1 s before a boundary

t = 0.0 s

| Time | Fixed window | Sliding window |
|---|---|---|
| No requests yet |

Reset

The fixed window resets at the boundary and accepts the second five, allowing ten requests within about one second. The sliding window still includes the first five because they are less than ten seconds old, so it rejects the second group. This boundary burst follows directly from resetting counts at calendar-aligned intervals.

An exact sliding log removes timestamps outside the last ten seconds, counts the remaining accepted requests and appends the new timestamp only if capacity remains. Its per-client memory grows with the permitted request volume. The expiry, count and append must be one atomic decision under concurrency.

A sliding-window counter keeps the previous and current interval counts, then weights the previous count by the fraction of its interval that still overlaps. This is an estimate: it cannot know whether those older requests arrived near the start or the end. Use it when the quota permits approximation, and document the possible estimation error.

## Rate-limiting algorithms compared

The sections above covered the token bucket, the fixed window, the exact sliding log and the sliding-window counter that approximates it. The fifth common algorithm, the leaky bucket, puts requests into a bounded queue that drains at a fixed rate, like water leaking from a hole in a bucket. Its output is smooth, which suits a downstream system that cannot absorb bursts, but each request waits its turn and a full queue rejects new arrivals.

| Algorithm | State per client | Bursts | Accuracy |
|---|---|---|---|
| Token bucket | token balance and update time | up to capacity, then refills | bounded burst plus sustained rate |
| Leaky-bucket shaper | a bounded queue or scheduling timestamps | waits for scheduled output | smooths admitted work; adds latency |
| Fixed window counter | count and window identifier | up to twice the limit near a boundary | exact within each fixed interval |
| Sliding window log | timestamps of accepted requests | up to the trailing-window limit | exact for the chosen interval; memory grows with quota |
| Sliding window counter | counts for adjacent windows | depends on the estimated overlap | cheap approximation; can over- or under-estimate |

The algorithm’s guarantee must match the published quota. A strict five requests in any ten seconds differs from a bucket that permits a burst of five plus one new token each second. Leaky-bucket terminology also covers different implementations: a shaper queues work for steady release, while a meter can reject instead of queueing. State the behavior your API actually provides.

## Limiters that limit the wrong thing

1. A fixed window for a strict limit. The issueThe example: 10 requests pass within one second against a limit of 5 per 10 seconds. The fixUse an exact sliding window for a strict trailing-window limit. Use a token bucket when the contract permits a burst plus a sustained refill rate.
2. Read, add one, write back in Redis from several gateway servers. The issueTwo servers both read a count of 99 for a limit of 100, both allow the request, and both write 100. The fixUse an atomic increment, or a Lua script that checks and updates in one step.
3. Limiting only by IP address. The issueThree thousand students on one college network share a public IP, and one student's script gets all of them blocked. The fixKey the limit by API key or user id, and keep IP limits loose.
4. Rejecting without telling the client when to come back. The issueClients that get a bare 429 or a 500 retry at once, and the limiter spends its time rejecting retries. The fixReturn 429 with `Retry-After`, and have clients back off with jitter.

## Related topics and practice

### Related topics

- [Backpressure →](https://whitebox.ac/system-design/concepts/backpressure)Rejecting with 429 is load shedding decided per client.
- [Retries, backoff and jitter →](https://whitebox.ac/system-design/concepts/retries)What a well-behaved client does with a 429 and `Retry-After`.
- [Circuit breakers and timeouts →](https://whitebox.ac/system-design/concepts/circuit-breaker)The same fail-fast idea, pointed at a dependency instead of a client.
- [API design →](https://whitebox.ac/system-design/concepts/api-design)Status codes and headers a limiter returns.

## Further reading

- [stripe.com Stripe: Scaling your API with rate limiters A primary account of request-rate, concurrency and other admission controls serving different purposes. stripe.com (opens in a new tab)](https://stripe.com/blog/rate-limiters)
- [blog.cloudflare.com Cloudflare: Counting things at scale A primary engineering explanation of fixed-window boundary bursts and an approximate sliding-window counter. blog.cloudflare.com (opens in a new tab)](https://blog.cloudflare.com/counting-things-a-lot-of-different-things/)
- [rfc-editor.org RFC 6585: 429 Too Many Requests The HTTP status definition and optional Retry-After guidance; it does not prescribe a counting algorithm. rfc-editor.org (opens in a new tab)](https://www.rfc-editor.org/rfc/rfc6585.html#section-4)
- [datatracker.ietf.org IETF draft: RateLimit header fields for HTTP The proposed RateLimit-Policy and RateLimit headers for advertising quotas; still an Internet-Draft. datatracker.ietf.org (opens in a new tab)](https://datatracker.ietf.org/doc/draft-ietf-httpapi-ratelimit-headers/)

Read

Previous lesson:Concurrency in LLD

Next lesson:Authentication and authorization

0

## Comments

No comments yet.

Post

## On this page

1. [Admission limits per client](https://whitebox.ac/system-design/concepts/rate-limiting#problem)
2. [One script against an API](https://whitebox.ac/system-design/concepts/rate-limiting#one-script)
3. [Where it runs](https://whitebox.ac/system-design/concepts/rate-limiting#where)
4. [Token bucket](https://whitebox.ac/system-design/concepts/rate-limiting#bucket)
5. [What stays true](https://whitebox.ac/system-design/concepts/rate-limiting#invariant)
6. [Sliding window](https://whitebox.ac/system-design/concepts/rate-limiting#window)
7. [Comparison](https://whitebox.ac/system-design/concepts/rate-limiting#algorithms)
8. [Common mistakes](https://whitebox.ac/system-design/concepts/rate-limiting#mistakes)
9. [Related topics and practice](https://whitebox.ac/system-design/concepts/rate-limiting#see-also)
10. [Further reading](https://whitebox.ac/system-design/concepts/rate-limiting#reading)
