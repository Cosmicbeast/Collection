# SLOs and error budgets: System design concepts | WhiteBox

Source: https://whitebox.ac/system-design/concepts/slos

---

System Design

44 of 63 lessons read

· 440 XP

70%

Distributed

Performance

Overview

Curriculum

1. 1  Foundations   8/8
2. 2  Data   10/11
3. 3  Messaging and streams   9/11
4. 4  Patterns   9/12
5. 5  Scale and reliability   7/11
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

Lesson 7 of 11

# SLOs and error budgets

Measure successful requests, set a reliability target, and use its error budget to guide release decisions.

1,570 words · 7 min read   Ultra Premium Useful background: [Observability](https://whitebox.ac/system-design/concepts/observability)

## An SLO sets an acceptable fraction of good user outcomes

*A service-level objective* (SLO) is a target for a measured user outcome over a stated window. Its *service-level indicator* (SLI) supplies the measurement, usually as good events divided by eligible events. For checkout, a good event can be an eligible request that succeeds within 500 ms, and the objective can be 99.9% good over 30 days.

An SLO differs from a *service-level agreement* (SLA). An SLA is a contract with customers that attaches consequences, such as service credits, to missing a level. An SLO is the team's own target, normally stricter than any SLA, so the team acts before the contract is at risk.

The definition of good must match the promised operation. A checkout that returns HTTP 200 without placing the order is a failure if the objective measures successful checkout. Eligible traffic needs a definition too: excluding a request changes the denominator and can improve the percentage without improving anything for users.

Latency fits the same structure. Rather than averaging durations, a latency SLI counts the fraction of requests faster than a threshold: “99% of checkout requests complete within 500 ms” means a request slower than 500 ms is a bad event. Availability and latency can share one combined good-event definition or have separate objectives.

## Follow an error budget through two bad releases

What does a bad release look like in the numbers a team watches, and which of those numbers notices it in time? The scenario below follows the checkout service through two bad releases, in six steps. Step through it with Next, or press Play all.

Its numbers come from a small model. The objective is 99.9% good requests over 30 days. Traffic is constant at 1,000,000 requests per 30 days, about 1,389 an hour, so the error budget is 1,000 bad requests, and an incident two weeks ago has already used 500 of them. A release fails a fixed share of requests from the moment it goes out. The burn rate is that share divided by the 0.1% the objective allows, and an alert rule fires once the burn averaged over each of its windows is above its threshold.

The monthly SLI never showed the problem. It stayed above the 99.9% target while the budget drained, and reached 99.90% only when nothing was left. The burn rate was 5 from the first hour: the three-day rule opened a ticket after 14.4 hours with 400 of the budget left, and when the next release burned at 100, the one-hour rule paged after 8.6 minutes with 2% of the budget spent.

The rest of this lesson builds those pieces: how the budget and the burn rate are computed, why each alert rule pairs a long window with a short one, and how a written policy turns the budget that is left into a decision about what ships.

## The error budget converts the objective into allowed bad events

*The error budget* is the amount of bad service the objective permits. At 99.9%, the allowed bad fraction is 0.1%. One million eligible requests allow 1,000 bad requests; after 500 failures, 500 remain and the SLI is 99.95%, still meeting the target.

*Burn rate* compares a recent bad fraction with that allowance. A recent 0.5% error rate burns a 0.1% allowance at five times the sustainable rate. A burn rate of 1 spends the whole budget in exactly one window, so a burn rate of 5 spends a 30-day budget in 6 days, and the remaining half in 3 days. A healthy-looking monthly percentage can coexist with an incident that is spending the remaining budget quickly.

The units must stay consistent. A request-based budget counts failed events, so ten minutes of failure at peak traffic consumes more budget than ten minutes overnight, and the budget does not convert directly into outage minutes. A time-based objective counts bad minutes under its own definition instead.

## Alert when the burn rate would spend a meaningful share of the budget

Alerting on every bad request is noisy, and alerting when the budget is gone is too late. The Google SRE Workbook instead alerts when the burn rate over a window would spend a chosen share of a 30-day budget. A burn rate of 14.4 sustained for one hour spends 14.4 / 720 = 2% of the budget; a burn rate of 6 for six hours spends 5%; a burn rate of 1 for three days spends 10%.

- Page when the burn rate exceeds 14.4 over the last hour and over the last 5 minutes.
- Page when it exceeds 6 over the last 6 hours and over the last 30 minutes.
- Open a ticket when it exceeds 1 over the last 3 days and over the last 6 hours.

The long window makes the alert significant; the short window, one twelfth of the long one, confirms the problem is still happening, so the alert stops soon after a fix. For a 99.9% objective, a burn rate of 14.4 is a 1.44% error rate. At very low traffic, a handful of failures can cross these thresholds, so low-volume services often add synthetic requests or longer windows.

The budget guides releases through a written *error budget policy* agreed in advance. The workbook's example halts changes other than urgent fixes and security fixes while the service is over its budget for the preceding four weeks, and requires a postmortem when one incident consumes more than 20% of the budget. Without such a policy, a missed objective has no effect on what ships.

## A monthly percentage can hide a fast-moving failure

A service has one million requests and 500 failures in its 30-day window. A new release raises the error rate to 0.5%. The monthly SLI still exceeds 99.9%, but at this burn rate of 5 the remaining budget lasts 72 hours under constant traffic.

Neither page rule fires, because 5 is below 6. If the earlier failures fall outside the last three days, the three-day average burn reaches 1 after about 14.4 hours, so the ticket rule opens a ticket with roughly 58 hours of budget left. Under the example policy, the team would roll the release back or fix it before the budget runs out, because exhaustion would freeze other releases.

## Change the target without changing the service

How does the same failure count look under a stricter target? Start at 99.9% with 500 bad events and a 0.5% recent error rate, then raise the objective to 99.99%.

Then set recent errors to zero and raise accumulated bad events past the allowance.

Good-request objective

99.9%

Bad events in window: 500

Recent bad-event rate: 0.50%

Fixed denominator: 1,000,000 eligible requests over 30 days.

Window SLI

99.950%

Allowed bad events

1000

Remaining bad events

500

Recent burn rate

5.0×

About 72.0 hours until the remaining budget is exhausted at this rate.

The estimate assumes uniform traffic and a fixed 30-day volume. It does not model rolling-window expiry or an alerting policy.

Reset lab

At 99.9% the allowance is 1,000 bad events, 500 remain and the burn rate is 5. At 99.99% the allowance is 100, the same 500 failures overspend it by 400, and the burn rate is 50. A quiet recent period stops new burn but does not remove failures already inside the window.

## A fast-burn page rule in Prometheus

YAML

```
- alert: CheckoutErrorBudgetFastBurn  expr: |    (      sum(rate(checkout_requests_total{outcome="bad"}[1h]))        / sum(rate(checkout_requests_total[1h])) > (14.4 * 0.001)    )    and    (      sum(rate(checkout_requests_total{outcome="bad"}[5m]))        / sum(rate(checkout_requests_total[5m])) > (14.4 * 0.001)    )  labels:    severity: page
```

A Prometheus alerting rule for a 99.9% objective, following the SRE Workbook’s first row.

Each side computes the bad fraction over one window, and `14.4 * 0.001` is the burn-rate threshold times the allowed bad fraction. The counter must classify each eligible request once as good or bad, with the same rules the SLI uses; the six-hour page and the three-day ticket are copies of this rule with their own windows and thresholds.

What stays true

Every eligible event is counted once as good or bad, and the SLI, the error budget and every burn-rate alert divide by that same eligible population.

## A tighter target changes engineering work

| Choice | Benefit | Cost or limit |
|---|---|---|
| Stricter objective | Smaller permitted bad fraction | Less room for incidents and risky changes; more redundancy to pay for. |
| Measuring at the load balancer or client | Counts failures the application never sees | More instrumentation, and client data arrives late or incomplete. |
| Fast-burn page | Catches severe incidents within minutes | Pages on short severe spikes; needs enough traffic to be stable. |
| Slow-burn ticket | Catches small sustained regressions | Fires hours after the regression starts. |
| Separate latency objective | Slow responses count against the budget | Needs histogram buckets at the threshold. |

## Changing the calculation can conceal the incident

1. Counting only requests that reach the application. The issueA failed edge or router keeps failing requests out of the measured denominator. The fixMeasure at a boundary that represents the user promise and document missing coverage.
2. Reporting only the monthly SLI during an incident. The issue99.95% still meets the target while the current error rate burns budget at 5 times the allowance. The fixAlert on burn rate over short and long windows.
3. Calling a request-based allowance a number of downtime minutes. The issueTen minutes at peak traffic consumes far more requests than ten minutes overnight. The fixKeep event-based and time-based objectives explicit.
4. Raising the target without revising the budget policy. The issueThe same failures overspend a ten-times-smaller budget and every release freezes. The fixTie the target to a user need and to an agreed engineering response.

## Related topics and practice

### Related topics

- [Observability →](https://whitebox.ac/system-design/concepts/observability)Collect the measurements behind an SLI.
- [Tail latency →](https://whitebox.ac/system-design/concepts/tail-latency)Why a latency objective is set on a high percentile.
- [Multi-region and disaster recovery →](https://whitebox.ac/system-design/concepts/multi-region)Recovery targets that sit alongside the reliability objective.

## Further reading

- [sre.google Google SRE book: Service Level Objectives Indicators, objectives and agreements. sre.google (opens in a new tab)](https://sre.google/sre-book/service-level-objectives/)
- [sre.google Google SRE Workbook: Alerting on SLOs Burn rates and multiwindow alert rules. sre.google (opens in a new tab)](https://sre.google/workbook/alerting-on-slos/)
- [sre.google Google SRE Workbook: Example error budget policy How an exhausted budget changes release decisions. sre.google (opens in a new tab)](https://sre.google/workbook/error-budget-policy/)
- [sre.google Google SRE workbook: Implementing SLOs Request-based indicators, error budgets and agreed reliability policies. sre.google (opens in a new tab)](https://sre.google/workbook/implementing-slos/)

Read

Previous lesson:Observability

Next lesson:Deployments and migrations

0

## Comments

No comments yet.

Post

## On this page

1. [A measurable target](https://whitebox.ac/system-design/concepts/slos#concept)
2. [A budget through releases](https://whitebox.ac/system-design/concepts/slos#two-bad-releases)
3. [Budget and burn](https://whitebox.ac/system-design/concepts/slos#mechanism)
4. [Burn-rate alerts](https://whitebox.ac/system-design/concepts/slos#alerting)
5. [A rollout incident](https://whitebox.ac/system-design/concepts/slos#scenario)
6. [Spend the budget](https://whitebox.ac/system-design/concepts/slos#lab)
7. [Write the alert](https://whitebox.ac/system-design/concepts/slos#code)
8. [What stays true](https://whitebox.ac/system-design/concepts/slos#invariant)
9. [Costs and tradeoffs](https://whitebox.ac/system-design/concepts/slos#costs)
10. [Common mistakes](https://whitebox.ac/system-design/concepts/slos#mistakes)
11. [Related topics and practice](https://whitebox.ac/system-design/concepts/slos#see-also)
12. [Further reading](https://whitebox.ac/system-design/concepts/slos#reading)
