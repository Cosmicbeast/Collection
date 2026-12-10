# Deployments and migrations: System design concepts | WhiteBox

Source: https://whitebox.ac/system-design/concepts/deployments

---

System Design

45 of 63 lessons read

· 450 XP

71%

Distributed

Performance

Overview

Curriculum

1. 1  Foundations   8/8
2. 2  Data   10/11
3. 3  Messaging and streams   9/11
4. 4  Patterns   9/12
5. 5  Scale and reliability   8/11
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

Lesson 8 of 11

# Deployments and migrations

Release with rolling, blue-green and canary deployments or feature flags, and change a schema by expand and contract so every running version works.

2,149 words · 10 min read   Ultra Premium Useful background: [SLOs and error budgets](https://whitebox.ac/system-design/concepts/slos), [Data modeling](https://whitebox.ac/system-design/concepts/data-modeling)

## Deployments and migrations: change a running system in steps you can undo

A *deployment strategy* decides how a new version replaces the old one while users keep sending requests, and how quickly you can go back if it is wrong. Every release is a claim that the new code works on real traffic. Strategies differ in how many users test that claim before you know the answer, called the *blast radius*, and in what undoing it costs.

Schema changes are harder, because data does not roll back. During a rolling deployment, old and new application versions run side by side against one database for minutes. A migration that renames a column breaks every old instance the moment it runs. *Expand and contract* avoids that by splitting one breaking change into several compatible steps, each of which both neighbouring versions can run against.

A concrete case: a release fails 2% of requests, and monitoring takes 10 minutes to notice. At 1,000 requests a second, shipping it to every server at once fails about 12,000 requests before rollback starts. Sending it first to 1% of traffic fails about 120. The release is equally broken in both cases; the strategy decided how many users found out.

Input

1,000 requests a second, 2% fail on the new version, 10 minutes to detect

Output

all at once: 600,000 × 2% = 12,000 failed requests; a 1% canary: 6,000 × 2% = 120

## Four ways to replace a running version

*Recreate* stops every old instance and then starts the new ones. It is simple and never runs two versions at once, at the cost of downtime during the switch, so it suits batch workers and internal tools more than services people are using.

A *rolling update* replaces instances in batches behind the load balancer. Kubernetes Deployments work this way by default, with `maxSurge` and `maxUnavailable` both at 25%: with 8 replicas, a rollout may run up to 10 pods and keeps at least 6 available while it swaps them. Rolling needs no spare environment, but both versions serve traffic until it finishes, and rolling back is another rolling update, so a bad version reaches a growing share of users while the rollout proceeds.

*Blue-green* runs the new version as a complete second environment, green, beside the live one, blue. After testing green, you switch the router or load balancer to it in one step. Rollback is switching back, which takes seconds while blue is still running. The cost is double capacity during the release, and both colors still share the database, so the schema must work for both.

A *canary* sends a small share of production traffic, such as 1%, to the new version and compares its error rate, latency and saturation with the old version before widening to 5%, 25% and 100%. Google's SRE Workbook describes evaluating the canary against a control group that runs the old version at the same time, so a traffic spike affects both groups and is not blamed on the release. Canaries limit the blast radius best, but they need metrics per version, enough traffic for the comparison to mean something, and an automatic stop when errors exceed the threshold.

## Ship the same broken release three ways

How many requests does a bad release fail before anyone can stop it? The scenario below ships the same broken version three times, as a rolling update, a blue-green switch and a canary, in seven steps. Step through it with Next, or press Play all.

Its numbers come from a small model built on the example above. The service takes 1,000 requests a second on 8 servers that finish 250 a second each. Version 2 fails 2% of the requests it serves, and the alarm fires 10 minutes after version 2 first takes traffic. A rolling update moves 2 servers every 2 minutes, a canary gets 1% of the traffic, and a change to the load balancer's routing takes 10 seconds. Failed so far counts the failed requests since that release began.

The rolling update exposed a growing share of the traffic and took 8 minutes to undo: 14,400 failed requests. The blue-green switch exposed everyone at once but went back in 10 seconds: 12,200. The canary held the bug to 1% of the traffic: 122.

All three rollbacks worked for one reason: version 1 could still run, because the release had changed no data. The rest of this lesson is about releases where that takes work: flags that separate shipping code from switching it on, and schema changes that both versions have to survive.

## Feature flags separate deploying code from releasing behavior

A *feature flag* is a runtime condition around new behavior. The code ships switched off, then the flag turns it on for staff, then for 5% of users, then for everyone. Deploying and releasing become separate decisions, and switching a flag off is a rollback that needs no deploy. Pete Hodgson's article on martinfowler.com separates release toggles, which should live for days or weeks, from experiment, operations and permission toggles that live longer. OpenFeature, a CNCF project, defines a vendor-neutral API for evaluating flags.

Flags have costs. Each one doubles the code paths that must work, flags that are never removed become configuration nobody understands, and an outage of the flag service needs a defined default. A flag also cannot protect a schema change, because both branches of the code run against the same database.

## Rollback works only while the previous version can still run

Rolling back redeploys the previous version, switches the router back or turns a flag off. It is safe only if the previous version still works with everything the new one changed: the database schema, the messages it published and the cache entries it wrote. A release that publishes a new enum value can break old consumers after a rollback, and a migration that dropped a column makes the old code fail on its first query.

Make each release compatible in both directions with its neighbours: version N+1 reads what N wrote, and N tolerates what N+1 wrote. When a change cannot meet that rule, split it into releases that can, and put the irreversible step, such as deleting data, last, after the previous version can no longer come back.

## Expand, migrate, contract: one breaking change as compatible steps

*Expand and contract*, which Danilo Sato's ParallelChange article on martinfowler.com calls expand, migrate and contract, renames `users.name` to `users.full_name` in six steps. *Expand*: add `full_name` as a nullable column, which old code ignores, then release v2, which writes both columns and still reads `name`. *Migrate*: backfill `full_name` for existing rows, then release v3, which reads `full_name` and still writes both. *Contract*: release v4, which writes only `full_name`, then drop `name` once no running version uses it.

Order matters at two points. The backfill must run after v2 is on every instance; otherwise users who sign up between the backfill and v2 have no `full_name`, and v3 shows them a blank name. The drop must wait until v4 is everywhere and you no longer need to roll back to v3, because v3 writes `name` and fails as soon as the column is gone. Until the drop, the release before the current one can always return.

The cost is time and code. A rename that one `ALTER TABLE ... RENAME COLUMN` performs in milliseconds becomes four releases over days, with dual-write code that must be deleted afterwards. Teams pay that cost because the single statement breaks every old instance still serving at that moment.

## Rename a column while the old version keeps serving

Rename `users.name` to `users.full_name` while people keep signing up. Each release rolls out while its predecessor still serves, so a step is refused if either version would fail.

Find an order that ends with only `full_name`, then see which shortcuts break: backfilling before v2, releasing v4 straight after v2, or dropping `name` early.

Add full_name

Release v2

Backfill

Release v3

Release v4

Drop name

Roll back one release

Running release

v1

Columns in users

name

1. v1 reads name and writes name.
2. v2 reads name and writes name + full_name.
3. v3 reads full_name and writes name + full_name.
4. v4 reads full_name and writes full_name.

v1 is running and every row has a name.

| id | name |
|---|---|
| 1 | Asha Rao |
| 2 | Ravi Kumar |
| 3 | Meera Das |

A release rolls out gradually, so the old and new versions serve together until it finishes. After each successful step, one person signs up through the running release.

Reset lab

The order add, v2, backfill, v3, v4, drop succeeds at every step, and the backfill copies 4 rows: the 3 original users and the one who signed up under v1 after the column was added. Backfilling first copies those same rows, but the next sign-up still runs through v1 and leaves `full_name` empty, so v3 is refused with 1 blank row. Releasing v4 straight after v2 is refused because v4 stops writing `name` while v2 instances still read it, and dropping `name` under v3 is refused because v3 still writes it.

Rolling back works one release at a time until the drop. From v4 the system returns to v3; going further back to v2 is refused, because the user who signed up under v4 has no `name`. After the drop, no rollback is possible.

## Backfill in batches and keep schema changes from blocking traffic

A *backfill* that updates 200 million rows in one statement holds locks and generates write-ahead log for the whole table, delays replicas, and can fail near the end with nothing committed. Run it in batches by primary key, for example 5,000 rows per transaction, commit each batch, record progress, and pause when replication lag rises. The `full_name IS NULL` condition makes each batch idempotent, so a restarted backfill repeats no work and never overwrites a newer value.

Schema statements take locks too. In PostgreSQL, adding a column with no default or a non-volatile default changes only the catalog and rewrites no rows, but `ALTER TABLE` still needs a brief exclusive lock. While it waits behind a long-running query, every new query on the table queues behind it. Set `lock_timeout`, which is disabled by default, so the migration fails fast and retries instead of stalling traffic. Build indexes with `CREATE INDEX CONCURRENTLY`, which cannot run inside a transaction block, and add constraints as `NOT VALID` followed by `VALIDATE CONSTRAINT`, which takes a weaker lock that still allows reads and writes during the scan.

SQL

```
-- Expand: before releasing v2SET lock_timeout = '2s';ALTER TABLE users ADD COLUMN full_name text;-- Migrate: after v2 runs everywhere, one batch per transactionUPDATE users SET full_name = nameWHERE id BETWEEN 1 AND 5000 AND full_name IS NULL;-- Enforce the new column without a long lockALTER TABLE users ADD CONSTRAINT full_name_present CHECK (full_name IS NOT NULL) NOT VALID;ALTER TABLE users VALIDATE CONSTRAINT full_name_present;-- Contract: after v4 runs everywhere and v3 cannot returnALTER TABLE users DROP COLUMN name;
```

The database side of the rename in PostgreSQL. Each block runs at a different point in the release sequence.

MySQL teams often use online schema change tools for large tables. GitHub's gh-ost copies the table in the background, follows the binary log to apply concurrent changes, and swaps the tables at the end without triggers.

What stays true

At every moment of a rollout, each version that can serve traffic, including the one you might roll back to, can read and write the schema and data as they exist, and the irreversible step comes last.

## Blast radius, rollback and cost of each strategy

| Strategy | Users exposed before detection | Rollback | Extra cost |
|---|---|---|---|
| Recreate | Everyone, after downtime | Redeploy the old version | Downtime during each switch |
| Rolling update | A growing share as batches roll | Another rolling update | Two versions serve during the rollout |
| Blue-green | Everyone, from the switch | Switch back in seconds | Double capacity while both run |
| Canary | The canary share, such as 1% | Stop routing to the canary | Metrics per version and automated analysis |
| Feature flag | The flag’s cohort | Turn the flag off, no deploy | Flag debt and doubled code paths |

## Most failed releases break a neighbouring version

1. Renaming or dropping a column in the same release that stops using it. The issueOld instances still serving during the rollout fail on every query that names the column. The fixExpand first, and contract in a later release once no running version uses the column.
2. Backfilling before the dual-write release is on every instance. The issueRows written by the old version after the backfill have no value in the new column. The fixBackfill after every instance writes both columns, and make the backfill safe to run again.
3. Running a migration without a lock timeout. The issue`ALTER TABLE` waits behind a long query, and every request touching the table queues behind it. The fixSet `lock_timeout`, retry with backoff, and build indexes concurrently.
4. Judging a canary against last week’s metrics. The issueA traffic spike or an upstream incident is blamed on the release, or hides its regression. The fixCompare the canary with a control group running the old version at the same time.
5. Leaving release flags in the code after launch. The issueOld flags combine into untested paths, and a flag service outage changes behavior. The fixGive each release flag an owner and a removal date, and define its default when the service is unreachable.

## Related topics and practice

### Related topics

- [SLOs and error budgets →](https://whitebox.ac/system-design/concepts/slos)Error budgets decide how fast a canary may widen and when releases stop.
- [Observability →](https://whitebox.ac/system-design/concepts/observability)Metrics and traces per version, which canary analysis depends on.
- [Data modeling →](https://whitebox.ac/system-design/concepts/data-modeling)The schema a migration changes, and why rows outlive releases.
- [Load balancing →](https://whitebox.ac/system-design/concepts/load-balancing)Health checks and connection draining during rolling and blue-green switches.

## Further reading

- [kubernetes.io Kubernetes: Deployments Rolling updates, `maxSurge`, `maxUnavailable` and rollback. kubernetes.io (opens in a new tab)](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/)
- [sre.google Google SRE Workbook: Canarying Releases Canary populations, control groups and evaluation. sre.google (opens in a new tab)](https://sre.google/workbook/canarying-releases/)
- [martinfowler.com Martin Fowler: BlueGreenDeployment The original description of blue-green switching. martinfowler.com (opens in a new tab)](https://martinfowler.com/bliki/BlueGreenDeployment.html)
- [martinfowler.com Danilo Sato: ParallelChange Expand, migrate and contract for breaking interface changes. martinfowler.com (opens in a new tab)](https://martinfowler.com/bliki/ParallelChange.html)
- [martinfowler.com Pete Hodgson: Feature Toggles Kinds of toggles, their lifetimes and their costs. martinfowler.com (opens in a new tab)](https://martinfowler.com/articles/feature-toggles.html)
- [postgresql.org PostgreSQL: ALTER TABLE Which forms rewrite the table and which locks each takes. postgresql.org (opens in a new tab)](https://www.postgresql.org/docs/current/sql-altertable.html)
- [postgresql.org PostgreSQL: CREATE INDEX Building indexes concurrently, and its restrictions. postgresql.org (opens in a new tab)](https://www.postgresql.org/docs/current/sql-createindex.html)
- [github.com gh-ost GitHub’s triggerless online schema migration tool for MySQL. github.com (opens in a new tab)](https://github.com/github/gh-ost)
- [openfeature.dev OpenFeature specification A vendor-neutral API for evaluating feature flags. openfeature.dev (opens in a new tab)](https://openfeature.dev/specification/)

Read

Previous lesson:SLOs and error budgets

Next lesson:Case study: URL shortener

0

## Comments

No comments yet.

Post

## On this page

1. [Change while serving](https://whitebox.ac/system-design/concepts/deployments#concept)
2. [Rolling, blue-green, canary](https://whitebox.ac/system-design/concepts/deployments#strategies)
3. [One bad release, three ways](https://whitebox.ac/system-design/concepts/deployments#one-bad-release)
4. [Feature flags](https://whitebox.ac/system-design/concepts/deployments#flags)
5. [Rolling back](https://whitebox.ac/system-design/concepts/deployments#rollback)
6. [Expand and contract](https://whitebox.ac/system-design/concepts/deployments#expand-contract)
7. [Run the migration](https://whitebox.ac/system-design/concepts/deployments#lab)
8. [Backfills and locks](https://whitebox.ac/system-design/concepts/deployments#backfill)
9. [What stays true](https://whitebox.ac/system-design/concepts/deployments#invariant)
10. [Strategies compared](https://whitebox.ac/system-design/concepts/deployments#compare)
11. [Common mistakes](https://whitebox.ac/system-design/concepts/deployments#mistakes)
12. [Related topics and practice](https://whitebox.ac/system-design/concepts/deployments#see-also)
13. [Further reading](https://whitebox.ac/system-design/concepts/deployments#reading)
