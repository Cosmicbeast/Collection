# Observability: System design concepts | WhiteBox

Source: https://whitebox.ac/system-design/concepts/observability

---

System Design

43 of 63 lessons read

· 430 XP

68%

Distributed

Performance

Overview

Curriculum

1. 1  Foundations   8/8
2. 2  Data   10/11
3. 3  Messaging and streams   9/11
4. 4  Patterns   9/12
5. 5  Scale and reliability   6/11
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

Lesson 6 of 11

# Observability

Instrument a service with metrics, logs and traces, and follow one slow request across services.

1,677 words · 8 min read   Ultra Premium Useful background: [How the web works](https://whitebox.ac/system-design/concepts/how-the-web-works), [Latency numbers](https://whitebox.ac/system-design/concepts/latency-numbers)

## Observability connects a user symptom to the work that caused it

*Observability* uses recorded system behavior to explain a user outcome. Metrics summarize a population, logs record individual events, and traces connect the operations belonging to one request. A shared trace identifier lets an investigation move from an unusual duration to the dependency calls and log lines that produced it.

For slow checkout, begin by measuring request duration and outcome where the request enters the system. A CPU graph describes resource usage, but it does not say which request waited on pricing or whether the buyer completed the order. The instrumentation has to preserve the relationship between the user operation and the work it depends on.

Each signal answers a different question. A latency histogram shows how often requests are slow. A trace shows why one recorded request was slow. A log line explains a failure inside one operation. Sampling and retention decide which evidence still exists, so a missing trace is not proof that nothing failed.

## Follow a slow checkout to the part that is slow

Which signal tells you why checkout got slow? The scenario below follows the checkout service through a bad release and the search for its cause, in five steps. Step through it with Next, or press Play all.

Its numbers come from a small model built on the checkout trace this lesson takes apart later. A checkout spends 10 ms in its gateway stage, calls catalog and pricing at the same time, and renders the page in 20 ms once both have answered. Catalog takes 40 ms and pricing 120 ms. One cart in 50 carries a discount code, and for those carts pricing spends 5 ms of the 120 looking the code up in its database. There are 250 checkouts a second, and product pages add 750 catalog calls a second.

Catalog works on 100 calls at once, so it finishes 2,500 calls a second at 40 ms each. Checkout and pricing each finish 1,250 calls a second and pricing's database 2,500, so no service is busy enough for calls to queue and every call takes the time given. A checkout over 500 ms counts as slow, and the trace of 1 checkout in 100 is kept.

The dashboards showed that checkouts were slow and that catalog was the busiest service, and neither said where the 645 ms went. Making catalog twice as fast saved 20 ms of work per checkout and none of the shopper's wait, because catalog ran beside pricing and finished first. One kept trace named the slow part: a database query inside pricing.

The rest of this lesson covers the four signals to watch, histograms for a fleet-wide p99, how trace context passes from one service to the next, and how to find the critical path. The lab further down draws the same checkout as a trace whose durations you can change.

## Start with latency, traffic, errors and saturation

Google's SRE book recommends four measurements for any user-facing service, known as the *four golden signals*.

- *Latency*: how long requests take. Record successful and failed requests separately, because a fast `500` lowers the average while the user still fails.
- *Traffic*: demand on the service, such as checkout requests per second by route.
- *Errors*: the rate of failed requests, including explicit failures such as `5xx` responses, wrong content returned with a `200`, and responses slower than a promised limit.
- *Saturation*: how full the most constrained resource is, such as a connection pool, a queue or CPU. Saturation often rises before latency does.

Page a person on *symptoms* users experience, such as a rising checkout error rate or latency, and use *causes*, such as high CPU or a full disk, on dashboards for diagnosis. A symptom alert stays valid when the cause is something nobody anticipated; a cause alert can fire while users see nothing wrong.

Metric labels must stay bounded. A label such as route template or status class has a few dozen values. A user ID as a label creates one time series per user, which multiplies storage and query cost; per-request detail belongs in logs and traces.

## Histograms let a fleet compute percentiles

A service cannot store every request duration, and percentiles computed on each instance cannot be averaged into a fleet percentile. A *histogram* solves both problems by counting requests into fixed buckets. In Prometheus, each bucket is a cumulative counter such as `http_request_duration_seconds_bucket{le="0.3"}`, the number of requests that took at most 0.3 seconds. Bucket counters from many instances add up correctly.

Text

```
histogram_quantile(  0.99,  sum by (le) (rate(http_request_duration_seconds_bucket{route="/checkout"}[5m])))
```

Fleet-wide p99 checkout latency over the last five minutes, in PromQL.

The query adds per-second bucket rates across instances and then estimates the 99th percentile by interpolating linearly inside the bucket that contains it. The estimate is only as precise as the bucket boundaries, so place a boundary exactly at any latency promised in an SLO: the fraction of requests under 300 ms is then an exact count, not an estimate.

## Trace context links spans, and parents include their children

*A span* records the start, duration and attributes of one operation. Each service reads the incoming trace context, starts a child span, and forwards the context with its own span ID as the new parent. The W3C Trace Context standard carries this in a `traceparent` header:

Text

```
traceparent: 00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01
```

Version 00, a 16-byte trace ID, the 8-byte ID of the calling span, and flags where 01 means sampled.

Work passed through a queue loses this context unless the producer writes it into the message headers and the consumer reads it back. *Head-based sampling* decides at the first span whether to keep a trace and passes the decision downstream in the flags. *Tail-based sampling* decides after the trace finishes, so it can keep every slow or failed trace, at the cost of buffering all spans until then.

A parent span includes the time it spends waiting for its children, so adding the parent's duration to its children's double-counts that time. Suppose checkout has a 10 ms gateway stage, then calls catalog and pricing in parallel. Catalog takes 40 ms and pricing 120 ms, and rendering takes 20 ms after both finish. The response takes 10 + 120 + 20 = 150 ms, while the operations consume 190 ms of service time because the parallel calls both use resources.

The *critical path* is the chain of dependencies that determines completion. Making the 40 ms catalog call twice as fast saves work but leaves the 150 ms response unchanged while pricing takes 120 ms. If catalog grows to 200 ms, it becomes the critical path. In general the end-to-end time is the longest path through the request's dependency graph, and background work that continues after the response is not part of it.

## A faster catalog call can leave the page just as slow

A team optimizes the catalog endpoint after seeing many catalog calls in the logs. The checkout trace shows that pricing runs alongside catalog and finishes later. The optimization reduces resource use, but the customer still waits for pricing.

Changing two calls from sequential to parallel changes their dependency structure. It is safe only when neither needs the other’s output and the downstream services can handle the added concurrency. Traces after the deployment should show the overlap.

## Change a branch and find the new critical path

Which span decides when checkout finishes? Shorten the faster parallel call, then lengthen it past the other one, and compare end-to-end time with total service work.

Then switch to sequential calls and see how the same durations add.

Run catalog and pricing in parallel

Catalog: 40 ms

Pricing: 120 ms

Gateway

10 ms

Catalog

40 ms

Pricing

120 ms

Render

20 ms

Request duration

150 ms

Total service work

190 ms

Pricing runs from 10 to 130 ms. This span is on a critical path.

Reset lab

With catalog at 40 ms and pricing at 120 ms in parallel, checkout takes 150 ms and uses 190 ms of service time. Run sequentially, the same calls take 190 ms. With catalog at 200 ms in parallel, catalog becomes the critical path and checkout takes 230 ms.

What stays true

A request’s end-to-end latency equals the duration of its longest dependency path; spans that overlap, or nest inside a parent, add service work but not elapsed time.

## Instrumentation has a resource budget

| Signal | Useful question | Cost or limit |
|---|---|---|
| Metrics | How many requests are slow or failing? | Storage grows with label cardinality and resolution. |
| Histograms | What is the fleet p99? | One counter per bucket per label set; precision depends on bucket boundaries. |
| Traces with head sampling | Which dependency delayed this request? | Cheap, but a rare slow trace is often discarded. |
| Traces with tail sampling | Why were the slowest requests slow? | The collector must buffer every span until each trace completes. |
| Logs | What happened inside this operation? | Detailed payloads cost storage and can expose private data. |

## Evidence can be correct and still answer the wrong question

1. Adding parent and child span durations. The issueThe 150 ms checkout plus its children appears slower than the actual response. The fixUse timestamps and dependencies to account for overlapping intervals.
2. Optimizing the shorter parallel branch to reduce page latency. The issuePricing still determines the 150 ms completion time. The fixFind the critical path in traces and measure the result of the change.
3. Paging on causes instead of symptoms. The issueA CPU alert wakes the on-call engineer while users see no errors, and a new failure mode with normal CPU pages nobody. The fixPage on user-facing error rate and latency; keep resource metrics for diagnosis.
4. Using user IDs as metric labels. The issueTime series grow with the user population. The fixUse bounded labels and keep per-request detail in traces and logs.
5. Averaging per-instance p99 values. The issueThe result is a different statistic from the fleet p99, often far lower. The fixAggregate histogram buckets, then compute the percentile.

## Related topics and practice

### Related topics

- [SLOs and error budgets →](https://whitebox.ac/system-design/concepts/slos)Turn measured user outcomes into reliability targets.
- [Tail latency →](https://whitebox.ac/system-design/concepts/tail-latency)Why a slow dependency can dominate a large fan-out.
- [Latency numbers →](https://whitebox.ac/system-design/concepts/latency-numbers)How percentiles are defined and why component percentiles do not add.

## Further reading

- [sre.google Google SRE book: Monitoring Distributed Systems The four golden signals and symptom-based alerting. sre.google (opens in a new tab)](https://sre.google/sre-book/monitoring-distributed-systems/)
- [w3.org W3C Trace Context The `traceparent` and `tracestate` headers. w3.org (opens in a new tab)](https://www.w3.org/TR/trace-context/)
- [prometheus.io Prometheus: Histograms and summaries Bucket choice, aggregation and quantile error. prometheus.io (opens in a new tab)](https://prometheus.io/docs/practices/histograms/)
- [opentelemetry.io OpenTelemetry: Traces Spans, context propagation and sampling. opentelemetry.io (opens in a new tab)](https://opentelemetry.io/docs/concepts/signals/traces/)
- [opentelemetry.io OpenTelemetry: Observability primer Signals, spans and context propagation. opentelemetry.io (opens in a new tab)](https://opentelemetry.io/docs/concepts/observability-primer/)

Read

Previous lesson:Unique IDs

Next lesson:SLOs and error budgets

0

## Comments

No comments yet.

Post

## On this page

1. [Explain one request](https://whitebox.ac/system-design/concepts/observability#concept)
2. [Following a slow checkout](https://whitebox.ac/system-design/concepts/observability#slow-checkout)
3. [The four golden signals](https://whitebox.ac/system-design/concepts/observability#golden-signals)
4. [Latency histograms](https://whitebox.ac/system-design/concepts/observability#histograms)
5. [Spans and context](https://whitebox.ac/system-design/concepts/observability#mechanism)
6. [A slow checkout](https://whitebox.ac/system-design/concepts/observability#scenario)
7. [Inspect the trace](https://whitebox.ac/system-design/concepts/observability#lab)
8. [What stays true](https://whitebox.ac/system-design/concepts/observability#invariant)
9. [Costs and tradeoffs](https://whitebox.ac/system-design/concepts/observability#costs)
10. [Common mistakes](https://whitebox.ac/system-design/concepts/observability#mistakes)
11. [Related topics and practice](https://whitebox.ac/system-design/concepts/observability#see-also)
12. [Further reading](https://whitebox.ac/system-design/concepts/observability#reading)
