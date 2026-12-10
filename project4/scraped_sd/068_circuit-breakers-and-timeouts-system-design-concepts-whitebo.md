# Circuit breakers and timeouts: System design concepts | WhiteBox

Source: https://whitebox.ac/system-design/concepts/circuit-breaker

---

System Design

32 of 63 lessons read

· 320 XP

51%

Distributed

Performance

Overview

Curriculum

1. 1  Foundations   8/8
2. 2  Data   9/11
3. 3  Messaging and streams   9/11
4. 4  Patterns   5/12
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

Lesson 5 of 12

# Circuit breakers and timeouts

Stop calling a failing dependency, fail fast, and probe it before sending traffic back.

1,797 words · 8 min read   Ultra Premium Useful background: [Retries, backoff and jitter](https://whitebox.ac/system-design/concepts/retries)

## A circuit breaker pauses calls to a failing dependency

*A circuit breaker* tracks recent dependency outcomes and temporarily rejects new calls when failures cross a threshold. It protects the caller’s limited capacity while the dependency is unavailable. After a cooldown, a small number of trial calls test whether normal traffic can resume.

Consider a checkout service accepting 40 payment attempts a second. Its provider stops responding, and each attempt waits for a 2-second timeout. At that arrival rate and duration, about 80 provider calls can be in flight once the system reaches steady state. A caller pool with 50 slots fills first, making later work wait or be refused even if it uses a healthy part of checkout.

Timeouts bound each individual attempt, but each newly arriving request can occupy another slot for the same two seconds. A breaker uses the failures already observed to reject later attempts immediately. That leaves capacity for activities such as reading an order or showing the cart, provided those activities do not share an independently exhausted resource.

The rejection must preserve the payment’s actual state. A request rejected before calling the provider can report temporary unavailability. A timed-out payment already sent to the provider may need a pending state and reconciliation. The breaker’s local decision cannot establish whether a remote charge succeeded.

Input

40 calls/s × 2 s wait = about 80 in flight; caller pool has 50 workers

Output

The pool saturates. A timeout bounds each call; an open breaker prevents new calls from occupying the pool.

## Follow checkout through a provider outage

What does one failing dependency cost the rest of a service? The scenario below follows the checkout service above through a provider outage in five steps: with no breaker, with one, and through recovery. Step through it with Next, or press Play all.

Its numbers come from a small model. Checkout takes 40 payment attempts and 200 page views a second and has 50 workers. A request holds one worker until it is answered: 20 ms for a page view, 500 ms for a payment the provider answers, the 2-second timeout for one it does not answer, and about 1 ms for one the breaker rejects. Workers busy is arrivals a second times seconds held, and a request that finds no free worker is refused. The breaker follows the policy in the table below: 3 failures in a row open it, it stays open for 5 seconds, and 2 successful probes close it.

With the provider down, payments wanted 80 workers of a pool of 50, and 40.5% of page views were refused although nothing they use had failed. Opening the breaker did not save a single payment. It freed the pool, down to 4 busy workers, and it told each shopper at once what a timeout would have told them 2 seconds later.

Recovery was the second decision. Closing the breaker when its timer ran out would have let the whole flood back in to find out whether the provider had recovered. The half-open probe found out with one call every 7 seconds. The table below sets out the three states, and the widget after it lets you drive the breaker by hand.

## Opening stops traffic; half-open tests recovery

| State | Admission | Transition |
|---|---|---|
| Closed | Calls reach the provider. | Three consecutive failures open it; a success resets the count. |
| Open | Calls fail locally without reaching the provider. | After 5 seconds, permit a recovery probe. |
| Half-open | One probe can be in flight at a time. | Two successful probes close it; one failed probe opens it again. |

Production breakers usually trip on a failure rate rather than a run of consecutive failures. Resilience4j, for example, defaults to opening at a 50% failure rate over the last 100 calls, only once at least 100 calls have been recorded, and waits 60 seconds before going half-open. It can also count calls slower than a threshold as failures. Check the admission and recovery rules of the library you use rather than assuming these three states behave identically everywhere.

## When does a failing provider receive traffic again?

Keep Timeout or failure selected. Send and complete three requests to open the circuit, then send a fourth. Dependency calls should stay at three while Locally rejected increases.

Advance five seconds, send one probe and send again before completing it. The second call is rejected because the probe slot is occupied. Choose Success, complete the probe, then send and complete a second successful probe to close the circuit.

Failures before opening

3

Cooldown (seconds)

5

Successful probes to close

2

Changing a setting restarts the simulation. This model counts consecutive failures and admits one half-open probe at a time.

### Closed

Normal calls can reach the dependency.

### Open

New calls fail locally during the cooldown.

### Half-open

Only a trial call can test recovery.

Simulated time

0 s

Consecutive failures

0 / 3

Dependency calls

0

Locally rejected

0

Normal calls can reach the dependency.

Timeout or failure

Success

No request is in flight.

Send request

Complete request

Advance 1 second

Reset simulation

Send and complete failing requests until the threshold opens the circuit.

Waiting five seconds makes a trial call eligible; it does not demonstrate recovery. The circuit remains half-open until the configured probes succeed. A failed probe starts a new cooldown at the time of that failure.

## Bound the first failing calls too

The first failed calls still need deadlines. A breaker measures completed outcomes; indefinitely hanging calls may fill the caller’s pool before it has failures to count. Bound connection establishment, the provider response and any queued wait using the client library’s actual timeout behavior. A socket-read timeout alone may leave other phases unbounded.

Suppose checkout has 1,500 ms left in its total deadline. One 600 ms provider attempt, a 100 ms backoff and another 600 ms attempt consume 1,300 ms. Only 200 ms remain for other work and returning the result. Before the second attempt, check the remaining time and whether its result can still be useful. Keep the payment’s original idempotency key on that attempt.

A client stopping its wait does not prove that the provider stopped processing. If the charge completes just after timeout, treating the order as definitively unpaid and submitting a fresh charge can duplicate payment. Retrieve the provider operation’s status when supported and keep unresolved outcomes pending until reconciliation establishes the result.

Policy composition affects what the breaker observes. With retries outside the breaker, each attempt requests admission and can contribute a provider failure. With retries inside, several provider attempts may become one final outcome in the breaker’s window. Neither arrangement removes the attempts’ cost. Choose the intended accounting and record provider-attempt metrics separately from logical checkout requests.

## Measure failures that indicate an unhealthy dependency

Count outcomes that indicate a dependency problem. A card decline is a completed business response, so it should not by itself open the provider’s breaker. Connection errors, timeouts and server errors can count. Rate-limit responses may need a different policy if only one account or endpoint has exhausted its quota.

A consecutive-failure rule, like the three-failure policy above, is simple to reason about but misses an alternating failure-success pattern: every success resets the count. A rolling failure-rate policy can detect persistent partial failure instead. A count-based window keeps recent calls; a time-based window keeps outcomes over an interval. Both need enough samples to avoid treating one unlucky call like a sustained outage.

Traffic determines detection time. At 40 calls a second, a minimum of 20 observations can arrive quickly. At one call a minute, reaching that minimum takes much longer, and a short time window may never contain enough calls. Select thresholds from acceptable detection delay and false rejection risk, then test intermittent errors and slow successful calls as well as complete outages.

Cooldown controls how often the caller tests recovery. A longer cooldown reduces trial traffic while delaying discovery that the provider is healthy again. A shorter one does the reverse. With many caller instances, add randomness or otherwise limit simultaneous probes. One permitted probe per process can still mean hundreds of probes at the provider.

Keep the open-until timestamp stable while rejecting ordinary calls. Extending it after every local rejection can prevent a busy caller from ever testing a recovered provider. A failed recovery probe starts a new cooldown because it provides fresh evidence of failure; a rejection provides no new provider evidence.

## Give each dependency an appropriate boundary

Scope a breaker to failures that should share an admission decision. A failed tax service should not open the payment provider’s breaker. Separate provider endpoints or tenants when their failures are independent, but avoid partitions with too little traffic to establish a useful failure rate. The boundary follows the failure behavior you need to isolate.

Local state belongs to one caller process. If 20 checkout instances each allow one half-open probe, the provider can receive 20 probes. Sharing breaker state can coordinate them, but the shared store then needs its own availability and latency policy. Begin by measuring whether local protection and bounded probes are sufficient before adding that dependency.

A bulkhead caps the workers or connections that one dependency can occupy, including before a breaker opens. A breaker’s window of 100 observations is a measurement setting and does not limit concurrent calls. Give the payment provider a bounded connection or execution pool so an initial wave of slow attempts cannot consume every resource checkout needs.

Fallback behavior follows the operation’s meaning. A catalog can sometimes show a timestamped cached description. A payment must remain unavailable, pending or confirmed according to the actual outcome. Returning a fabricated success would make local availability metrics look better while corrupting orders.

Measure open duration, probe outcomes and locally rejected calls alongside provider errors. A falling provider error count can mean the provider recovered, or simply that the open circuit stopped sending traffic. Successful probes distinguish those cases and justify gradually restoring admission.

What stays true

While the circuit is open, rejected calls do not reach the dependency or extend its cooldown. After cooldown, bounded probes must demonstrate recovery before normal admission resumes.

## Protection that fails under an outage

1. Closing the circuit as soon as a timer expires. The issueFull traffic returns to a provider that is still failing and fills the caller’s pool again. The fixMove to half-open and require successful probes before restoring normal admission.
2. Resetting the open deadline on every rejected call. The issueSteady caller traffic keeps moving the deadline forward, so the provider is never probed. The fixSet the deadline when the breaker opens; locally rejected calls leave it unchanged.
3. Counting business rejections as infrastructure failures. The issueSeveral declined cards open the breaker even though the provider is responding normally. The fixClassify results and count only the failures the breaker is meant to detect.
4. Using a breaker without request timeouts or pool isolation. The issueCalls already in flight can consume the pool before enough failures arrive to trip the breaker. The fixBound each attempt and cap the capacity dedicated to the dependency.

## Related topics and practice

### Related topics

- [Retries, backoff and jitter →](https://whitebox.ac/system-design/concepts/retries)Backoff and budgets limit the work added by failed attempts.
- [Idempotency keys →](https://whitebox.ac/system-design/concepts/idempotency)A timed-out payment can still have succeeded remotely.
- [Backpressure →](https://whitebox.ac/system-design/concepts/backpressure)Bound the work retained while a dependency is unavailable.

## Further reading

- [learn.microsoft.com Microsoft Azure: Circuit Breaker pattern State transitions, recovery checks and operation-specific fallback choices. learn.microsoft.com (opens in a new tab)](https://learn.microsoft.com/en-us/azure/architecture/patterns/circuit-breaker)
- [resilience4j.readme.io Resilience4j: CircuitBreaker Sliding windows, minimum samples, exception classification and the separate bulkhead role. resilience4j.readme.io (opens in a new tab)](https://resilience4j.readme.io/docs/circuitbreaker)
- [learn.microsoft.com Microsoft Azure: Bulkhead pattern Separate pools per dependency so one slow provider cannot exhaust the caller. learn.microsoft.com (opens in a new tab)](https://learn.microsoft.com/en-us/azure/architecture/patterns/bulkhead)
- [docs.aws.amazon.com AWS: Circuit breaker pattern Failure isolation and keeping the open expiration stable under concurrent calls. docs.aws.amazon.com (opens in a new tab)](https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/circuit-breaker.html)
- [martinfowler.com Martin Fowler: CircuitBreaker The pattern with a short state diagram. martinfowler.com (opens in a new tab)](https://martinfowler.com/bliki/CircuitBreaker.html)

Read

Previous lesson:LLD and machine coding method

Next lesson:Concurrency in LLD

0

## Comments

No comments yet.

Post

## On this page

1. [Pausing a failing dependency](https://whitebox.ac/system-design/concepts/circuit-breaker#problem)
2. [Checkout through an outage](https://whitebox.ac/system-design/concepts/circuit-breaker#through-an-outage)
3. [Three states](https://whitebox.ac/system-design/concepts/circuit-breaker#states)
4. [Trip and recover](https://whitebox.ac/system-design/concepts/circuit-breaker#breaker-lab)
5. [Set the deadlines](https://whitebox.ac/system-design/concepts/circuit-breaker#timeouts)
6. [Choose the policy](https://whitebox.ac/system-design/concepts/circuit-breaker#thresholds)
7. [Scope and fallback](https://whitebox.ac/system-design/concepts/circuit-breaker#isolation)
8. [What stays true](https://whitebox.ac/system-design/concepts/circuit-breaker#invariant)
9. [Common mistakes](https://whitebox.ac/system-design/concepts/circuit-breaker#mistakes)
10. [Related topics and practice](https://whitebox.ac/system-design/concepts/circuit-breaker#see-also)
11. [Further reading](https://whitebox.ac/system-design/concepts/circuit-breaker#reading)
