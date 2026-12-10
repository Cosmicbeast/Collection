# Retries, backoff and jitter: System design concepts | WhiteBox

Source: https://whitebox.ac/system-design/concepts/retries

---

System Design

30 of 63 lessons read

· 300 XP

48%

Distributed

Performance

Overview

Curriculum

1. 1  Foundations   8/8
2. 2  Data   9/11
3. 3  Messaging and streams   9/11
4. 4  Patterns   3/12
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

Lesson 3 of 12

# Retries, backoff and jitter

Retry failed calls with exponential backoff and jitter, under a retry budget, without causing a retry storm.

1,924 words · 9 min read   Ultra Premium Useful background: [API design](https://whitebox.ac/system-design/concepts/api-design), [Idempotency keys](https://whitebox.ac/system-design/concepts/idempotency)

## Retries recover from temporary failures by repeating an operation

*A retry* repeats an operation after an attempt fails or its outcome becomes unknown. It helps when the failure is temporary and the operation can be repeated safely. Each attempt also consumes capacity, so a retry policy must bound how much extra work callers create while a dependency is failing.

Consider a payment service that loses 1,000 open requests during a load-balancer restart. If every client waits exactly 100 ms and retries together, all 1,000 requests return alongside new traffic. The original interruption may already be over, yet the replacement burst can exceed service capacity and create another round of failures.

The retry policy needs to answer separate questions. Can the same operation safely run again? Is this failure likely to clear? How long should the next attempt wait, and can it still finish before the caller’s deadline? Finally, how much retry traffic can the service tolerate across all callers? Backoff, jitter and a retry budget address different parts of those questions.

Input

1,000 requests fail at once; every client retries after 100 ms, up to 4 times; the service finishes 150 calls per 100 ms

Output

1,100 to 1,241 calls per 100 ms for four rounds in a row; 1,003 requests fail for good

## Follow payments through a fault and an outage

When does a retry rescue a request, and when does it only add load? The scenario below follows payments through a gateway and a payment service to a database, in eight steps: first a faulty network link, then a lost database node. Step through it with Next, or press Play all.

Its numbers come from a small model. Apps start 1,000 payments a second, and each payment needs one database call to succeed. The database finishes 1,500 calls a second and refuses the rest. Refusing is not free: each refused call costs it a tenth of the work of a finished one, the same cost the simulator further down uses. A failed call is tried again until it succeeds or its tries run out, and each step shows where the traffic settles. Calls sent counts first tries and retries together, and a payment fails when its last try fails.

Three tries turned a fault that failed 5% of payments into one that failed 1 in 8,000, for 53 more calls a second. The same three tries turned an outage that would have failed 27.5% of payments into one that failed 40.3%. Three layers of them failed every payment, and kept failing after the database was repaired. A retry helps when failures are few and do not depend on load. When the failure is overload, a retry is more load.

A budget keeps the first result and caps the second. Under it, the faulty link would still fail only 1 payment in 8,000: its retries need 53 tokens a second, and the first tries that succeed earn 95. In the outage the budget held retries to 67 a second, and the same outage failed 28.2% of payments and ended when the node came back.

The scenario held each failure steady. The rest of this lesson builds that policy in order: which failures deserve another try and at which layer, how long to wait, and how to cap the total. The simulator further down looks at the first four seconds after 1,000 requests fail together, where the timing of the retries decides the peak.

## Retry only what can succeed, at one layer

Classify the failure using the operation’s contract. A connection interruption or 503 can be temporary. A 429 asks the caller to respect a rate limit, including Retry-After when supplied. A malformed request will continue to fail until its parameters change. Authentication failures require a credential or session recovery path before another attempt.

A timeout is an unknown outcome. A payment may have succeeded before its response disappeared. Retry it only with the same idempotency key and the provider’s documented behavior. For a database deadlock, retry the transaction that was rolled back, including the reads that informed its writes. Repeating just the final statement can reuse assumptions that no longer hold.

Choose one layer to own retries for a dependency call. If the app makes three attempts, its gateway makes three attempts per call and the service makes three database attempts per gateway call, one user action can produce 27 database attempts. Five such layers can produce 243. Count attempts, including the original, when evaluating this multiplication.

The retry owner needs enough context to recognize temporary errors and operation safety. An SDK can handle a connection reset with a provider key; an application may need to reconcile a business operation whose result is uncertain. Layers above should propagate deadlines and avoid wrapping an already retried call with another independent attempt budget.

Respect server guidance, then add appropriate randomness without retrying earlier than a required wait. A Retry-After value can be a number of seconds or an HTTP date. Stop when the remaining deadline cannot cover the delay and another useful attempt, even if a per-call attempt counter still has room.

## 1,000 requests fail at the same moment

Which policy brings load back under capacity soonest, and how many requests does each one lose for good? Go through the four policies in order and compare the peak, the requests that failed and the time load falls back under capacity.

Retry at once

Exponential backoff

Backoff with full jitter

Jitter and a retry budget

At 0 s a load balancer restart fails 1,000 requests at the same moment. New calls keep arriving at 100 per 100 ms, the service finishes 150 per 100 ms, and each request gets 5 tries.

new calls

retries, red when over capacity

what the service finishes per 100 ms

Peak calls per 100 ms

1,241

Calls sent in 4 s

9,455

Requests that failed

1,003

Back under capacity at

1.0 s

Every client retries 100 ms later, all at the same time, four times in a row. The service sees 8.3 times its capacity, finishes almost nothing for half a second, and 1,003 requests run out of tries.

Retrying at once, which the simulator schedules on the next 100 ms tick, keeps the service at 7 to 8 times its capacity for four rounds. It finishes only 40 to 55 calls a round, and 1,003 requests fail. Exponential backoff waits longer each time, but every client that failed at time 0 waits exactly as long as the others. The herd returns as one spike at 0.2 s, 0.6 s, 1.4 s and 3.0 s, each over 900 calls, and 786 requests still fail.

Full jitter waits a random time between zero and the same ceiling. The herd spreads across the window, the peak falls to 733, and only 137 requests fail. The budget refuses most retries outright: load stays at capacity, and 900 requests fail without another try.

## How long to wait before retry n

With a base of 100 ms and a cap of 10 seconds:

| Policy | Wait before retry n | Retries 1 to 4 | Weak spot |
|---|---|---|---|
| Immediate | 0 | 0, 0, 0, 0 | every client hammers in step |
| Constant | base | 100 ms each | no relief as the outage drags on |
| Exponential | min(cap, base × 2ⁿ) | 200, 400, 800, 1,600 ms | clients that failed together retry together |
| Full jitter | random(0, min(cap, base × 2ⁿ)) | random, up to 200, 400, 800, 1,600 ms | some retries still come quickly |
| Decorrelated jitter | min(cap, random(base, previous × 3)) | random, growing from the last wait | harder to predict and test |

Backoff alone delays every client by the same amount; jitter spreads the clients across the wait. In the simulations on the AWS Architecture Blog, full jitter did less total work than backoff without jitter, and less than "equal jitter", which keeps half of each wait fixed. The AWS SDKs' standard retry mode, their documented default, uses exponential backoff with full jitter, makes 3 attempts in total by default and spends tokens from a client-side retry quota, so retries stop when too many recent calls have failed.

## Limit retries for the whole system

Backoff increases the interval between attempts. Jitter makes those intervals differ across callers. Neither puts a strict limit on the number of clients retrying during a large outage. A per-call allowance of four retries permits five attempts for every failed request, so aggregate traffic can multiply when most requests fail.

A retry budget limits additional attempts across a caller population or process. One design uses a token bucket: successful original calls replenish a fraction of a token and each retry spends one. Initial tokens permit a short recovery burst; a maximum capacity prevents unlimited accumulated credit. With 0.1 token earned per successful original call, the sustained retry allowance is one per ten such successes once initial credit is exhausted.

Different libraries replenish and spend quota differently, so the exact accounting belongs in the policy. A budget intentionally refuses some work that might succeed on another attempt. During overload, that refusal can protect capacity for original requests and allow recovery. During an isolated transient failure, available tokens let the call recover without consuming its full deadline.

Choose the per-attempt timeout from the dependency's measured latency rather than a round number. Amazon's Builders' Library describes picking an acceptable rate of false timeouts, such as 0.1%, and setting the timeout at the matching percentile of the downstream latency, p99.9 in that case. A timeout set at the p99 abandons about one call in a hundred that would have succeeded, and each of those becomes a retry.

Combine a per-attempt timeout with an end-to-end deadline. The timeout stops one attempt from holding resources indefinitely; the deadline bounds the whole user operation, including backoff. If only 100 ms remain and a useful provider call takes 300 ms, launching it adds work after the user can benefit. Cancellation should propagate where supported, while payment reconciliation must still handle a remote operation that completed after local cancellation.

Observe original requests, attempts, retry successes and exhausted budgets separately. A high eventual success rate can hide a large increase in provider traffic. Compare recovery time and downstream load during fault tests.

What stays true

A retry must be safe for the operation and fit within its remaining deadline. Limit additional attempts across callers so recovery traffic does not exceed the capacity reserved for it.

## Retry code that makes outages worse

1. Retrying a non-idempotent call after a timeout. The issueA charge request times out after the bank processed it, and the retry charges the customer a second time. The fixSend an idempotency key with every retried write, and have the server return the stored result for a key it has seen.
2. Retrying at every layer. The issueThree attempts at each of three layers turn one failing database call into 27 during an outage, while the database is already overloaded. The fixRetry at one layer; above it, fail fast and pass the error up.
3. Backoff without jitter. The issueIn the 1,000-request outage above, the herd comes back as four synchronized spikes of 900 to 1,100 calls, and 786 requests fail. The same backoff with full jitter fails 137. The fixRandomize each wait with full or decorrelated jitter, and cap the total number of retries with a budget.
4. Retrying permanent request errors without changing the request. The issueA client sends a request that fails with `400` for a bad field five times (one call and four retries), which multiplies error traffic and log volume by five for a request that can never succeed. The fixClassify failures using the API contract. Retry temporary failures under a deadline, and repair invalid parameters or authentication before a new attempt.

## Related topics and practice

### Related topics

- [Idempotency keys →](https://whitebox.ac/system-design/concepts/idempotency)What makes a retried write safe: a key and a stored response.
- [Circuit breakers and timeouts →](https://whitebox.ac/system-design/concepts/circuit-breaker)Stops retrying a dependency that is clearly down, and probes it before sending traffic back.
- [Backpressure →](https://whitebox.ac/system-design/concepts/backpressure)A `503` with `Retry-After` is the server asking clients to slow down.
- [Rate limiting →](https://whitebox.ac/system-design/concepts/rate-limiting)A 429 requires a bounded retry policy that respects the server’s rate-limit guidance.

## Further reading

- [builder.aws.com AWS Builders' Library: Timeouts, retries and backoff with jitter How Amazon sets timeouts from latency percentiles and limits retries with a token bucket. builder.aws.com (opens in a new tab)](https://builder.aws.com/content/3EumjoZascWd1oZiEgL8ORlv3qE/timeouts-retries-and-backoff-with-jitter)
- [aws.amazon.com AWS Architecture Blog: Exponential Backoff And Jitter Simulations comparing no jitter, full, equal and decorrelated jitter. aws.amazon.com (opens in a new tab)](https://aws.amazon.com/blogs/architecture/exponential-backoff-and-jitter/)
- [sre.google Google SRE book: Handling Overload Per-client retry budgets, deadlines and load shedding. sre.google (opens in a new tab)](https://sre.google/sre-book/handling-overload/)

Read

Previous lesson:Design patterns for LLD

Next lesson:LLD and machine coding method

0

## Comments

No comments yet.

Post

## On this page

1. [Retrying temporary failures](https://whitebox.ac/system-design/concepts/retries#problem)
2. [Retries through an outage](https://whitebox.ac/system-design/concepts/retries#through-an-outage)
3. [What to retry](https://whitebox.ac/system-design/concepts/retries#what)
4. [Watch a retry storm](https://whitebox.ac/system-design/concepts/retries#simulator)
5. [Backoff formulas](https://whitebox.ac/system-design/concepts/retries#formulas)
6. [Budgets and deadlines](https://whitebox.ac/system-design/concepts/retries#budgets)
7. [What stays true](https://whitebox.ac/system-design/concepts/retries#invariant)
8. [Common mistakes](https://whitebox.ac/system-design/concepts/retries#mistakes)
9. [Related topics and practice](https://whitebox.ac/system-design/concepts/retries#see-also)
10. [Further reading](https://whitebox.ac/system-design/concepts/retries#reading)
