# Case study: URL shortener: System design concepts | WhiteBox

Source: https://whitebox.ac/system-design/concepts/url-shortener

---

System Design

46 of 63 lessons read

· 460 XP

73%

Distributed

Performance

Overview

Curriculum

1. 1  Foundations   8/8
2. 2  Data   10/11
3. 3  Messaging and streams   9/11
4. 4  Patterns   9/12
5. 5  Scale and reliability   9/11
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

Lesson 9 of 11

# Case study: URL shortener

Design a URL shortener from requirements and estimates to code generation, a cached redirect path and click counts kept off the request path.

2,604 words · 12 min read   Ultra Premium Useful background: [Unique IDs](https://whitebox.ac/system-design/concepts/unique-ids), [High-level design method](https://whitebox.ac/system-design/concepts/hld-method), [Caching strategies](https://whitebox.ac/system-design/concepts/caching)

## Case study: a URL shortener

A *URL shortener* maps a short code such as `short.example/k3Xp9Qz` to a long URL and redirects every visit. It is a small product with a distinct shape: few writes, many reads, a key space that must not run out, and a redirect where every millisecond is visible to the person who clicked. This case study works through it in the order of the high-level design method: requirements, estimates, API, data model, the request paths, then the deep dives where the real choices are made.

The central decision is *how to generate codes*: draw them at random and check for collisions, or hand out numbers from a counter and encode them in base 62. The cache, the database and the analytics pipeline follow from the read volume and from that one choice.

Input

1M new links a day, 100 redirects per link, kept 5 years

Output

1.825 billion links, about 913 GB; peak about 5,800 redirects a second; 7 base-62 characters leave 99.95% of codes unused

## Pin down what must work and how well

Functional requirements: a signed-in user creates a short link for a long URL, optionally with a custom alias and an expiry date; anyone who opens the short link is redirected to the long URL; the owner sees click counts. Editing a link's destination, link previews and team accounts are out of scope for this pass.

Non-functional requirements shape the design. Redirects must be fast, for example 50 ms at the 99th percentile measured at the service, and highly available, because a broken short link printed on a poster cannot be fixed. Codes should be short, ideally 7 characters, and should not be guessable in sequence. Click counts may lag by a minute. Creating links can be slower and less available than redirecting, because the two paths serve different people.

Write the read-to-write ratio down early. A shared link is created once and clicked many times; this design assumes 100 redirects for every link created, and the estimates below show how the conclusions move if that ratio is 10 or 1,000.

## Estimate traffic, storage and the key space

Assume 1 million new links a day, 100 redirects per link and 5 years of retention. Creation averages 1,000,000 ÷ 86,400 ≈ 11.6 links a second, about 58 at a peak of five times the average. Redirects average 100 million a day, about 1,157 a second, with a peak near 5,800. A few service instances handle that rate, so the challenge is latency and availability rather than throughput.

Five years hold 1,000,000 × 365 × 5 = 1.825 billion links. At about 500 bytes each, including the long URL, metadata and index entries, that is about 913 GB: one large database node with replicas, or a few shards. Seven base-62 characters give 62^7 ≈ 3.52 trillion codes, so after five years about 0.05% are used. Six characters give 56.8 billion codes, 3.2% used after five years, which still works for random codes but leaves little room for ten times the growth.

Size the cache for recent links, on the assumption, to be checked against real traffic, that clicks concentrate in the days after a link is shared. A week of new links is 7 million entries, about 3.5 GB, which fits in one cache node's memory with room for replicas.

## Change the assumptions and see which conclusions move

Which assumption changes the design? Raise new links to 10 million a day with 6-character codes, then try 7. Then return to 1 million links a day and move the read ratio from 10 to 1,000.

New links per day

1M

Redirects per new link: 100

Years kept: 5

Code length

7 characters

Links stored

1.83B

Codes of length 7

3.52T

Chance a random code is taken

0.0518%

Peak redirects a second

5,787

Peak new links a second

58

Link storage

913 GB

Cache for a week of new links

3.5 GB

Random codes rarely collide at this length; one existence check per insert is enough.

Assumes 500 bytes a link including indexes, a peak of five times the daily average, and that links created in the last week take most clicks.

Reset lab

At 10 million links a day for five years, 6-character codes are 32% used, so a random code is taken about one time in three and each new link needs about 1.47 tries on average; 7 characters bring the chance back under 1%. At 1 million links a day, the redirect peak follows the read ratio, from about 580 a second at a ratio of 10 to about 58,000 at 1,000, while storage depends only on how many links are kept.

## Two endpoints, and the redirect status is a design decision

HTTP

```
POST /v1/linksAuthorization: Bearer <access token>Idempotency-Key: 6f1c2e8a-0d4b-4a7e-9d61-3c2b7f0e5a91Content-Type: application/json{"url": "https://example.com/guides/system-design?ref=newsletter", "alias": null, "expires_at": null}HTTP/1.1 201 Created{"code": "k3Xp9Qz", "short_url": "https://short.example/k3Xp9Qz"}GET /k3Xp9QzHTTP/1.1 302 FoundLocation: https://example.com/guides/system-design?ref=newsletter
```

Creating a link and following it.

Creation is an authenticated `POST` with an idempotency key, so a client that retries after a timeout receives the same code instead of a second link. Validate the destination: only `http` and `https`, a length limit such as 2,048 characters, and a check against malware and phishing lists, because a service that hides destinations attracts abuse. Custom aliases go into the same table and rely on the same uniqueness constraint.

The redirect status decides who sees repeat clicks. RFC 9110 lists `301 Moved Permanently` and `308 Permanent Redirect` among the responses a cache may store by default, so a browser can remember the destination and skip your service on later visits. That saves load and loses those clicks from analytics. `302 Found` and `307 Temporary Redirect` are stored only when response headers allow it, so every click reaches the service. Use `302` when click counts or destination changes matter, and `301` when neither does. `307` and `308` also guarantee that the request method is preserved, which matters only for requests other than `GET`.

## One table keyed by code, and a separate stream of clicks

The core table is a key-value lookup: `links(code PRIMARY KEY, long_url, owner_id, created_at, expires_at)`, plus an index on `owner_id` for each owner's list of links. Every redirect is a point read by primary key, which any relational database or key-value store serves well, with no joins on the hot path. At 1.8 billion rows the table fits on one PostgreSQL node with replicas. Sharding later by a hash of `code` spreads reads and writes evenly, because codes carry no useful order.

Clicks do not belong in that table. Incrementing a counter column on every redirect turns a read-heavy path into a write-heavy one and creates a hot row for every viral link. Instead, the redirect service appends a click event such as `{code, time, referrer, country}` to a queue or log, and a consumer aggregates counts per link per minute into a separate store. A minute of delay meets the requirement, and a slow analytics pipeline can no longer slow down redirects.

## Build the redirect path one part at a time

What does each part of this design buy, and what breaks without it? The scenario below starts with both paths on one database and adds the cache, the replica and the click queue, in seven steps. Step through it with Next, or press Play all.

It runs at the daily peak from the estimates, 5,800 redirects and 58 new links a second, and its numbers come from a small model. A database finishes 10,000 lookups a second and takes 1 ms for one while idle, about one round trip inside the datacenter, and a write costs it as much as five lookups. It slows as it fills: its time is its idle time divided by (1 - load). A database at or past 100% load turns away what it cannot finish, and the requests it keeps wait behind a full queue. A cache read takes half a millisecond and finds the link for nine redirects in ten, which is an assumption about how far clicks concentrate on recent links. The redirect service adds 2 ms. The services, the cache and the queue are given room to spare, so only the databases fill up, and the model leaves out the work a replica does to apply the primary's writes. Redirect time is the mean over the redirects that are answered.

The cache took nine lookups in ten off the database, whose load fell from 61% to 9%, while a redirect went only from 5 ms to 3 ms. The replica took the rest of the reads, so a failed primary stopped new links and no redirects. One counter column undid both: with a write on every redirect the primary was sent 5,858 writes a second, 65.9% of redirects failed, and every redirect depended on the primary again.

The click queue moved those writes to a place where they can wait a minute. The next section names the two request paths this leaves, with two details the drawing skipped: a load balancer in front of the redirect instances, and the API service writing each new link into the cache, because a replica can be a moment behind the primary.

## Two request paths with different priorities

The *create path* runs through an API service that authenticates the user, validates the URL, obtains a code, inserts the row and returns the short URL. It can tolerate tens of milliseconds and brief unavailability. The *redirect path* runs through stateless redirect instances behind a load balancer: look the code up in the cache, fall back to a database replica on a miss, fill the cache, check the link's expiry, append a click event and return the redirect. It must be fast, and it must keep working while the create path, the analytics pipeline or the primary database is down.

Separating the paths lets each scale and fail on its own. Redirect instances hold no state, so more can be added behind the load balancer as traffic grows. Reads go to replicas, so replication lag means a link created a moment ago may be missing on a replica; the create path writes the new mapping into the cache so the first click, often seconds later, finds it. Every cache entry stores `expires_at` with the long URL, its TTL is never longer than the time left before that expiry, and the redirect service checks `expires_at` on hits as well as misses, so an expired link stops working at its expiry rather than at an unrelated cache timeout.

## Follow a link through creation and a redirect

What does each component contribute, and what happens to a redirect when it is slow or missing?

Create a link

Follow a link

1. 1Client
2. 2API service
3. 3Code allocator
4. 4Links database
5. 5Cache
6. 6Client

Step 1 of 6

### Client

The signed-in user sends `POST /v1/links` with the long URL and an `Idempotency-Key` header.

Explained in [API design →](https://whitebox.ac/system-design/concepts/api-design)

Previous

Next

## Deep dive: random codes or counter ranges

*Random codes* draw 7 characters from the 62-character alphabet with a cryptographically secure generator and insert under a uniqueness constraint; on a conflict, they draw again. The chance that a new code is already taken equals the share of the space in use, 0.05% after five years in this design, so retries are rare and need no coordination. Codes reveal nothing about volume or order. The cost is a uniqueness check on every insert, which the primary key provides, and retries that grow as the space fills.

*Counter ranges* give each API instance a block of numbers, for example 1,000 at a time, reserved with one atomic update on a counter row or in a coordination service, and encode each number in base 62. There are no collisions, and the code length grows slowly: 6 characters last until about 56.8 billion links. Sequential numbers make codes guessable, though: from `k3Xp9Qz` anyone can try `k3Xp9R0` and find someone else's link. Scramble the number with a keyed permutation, such as a small block cipher over the number range, so codes stay unique without looking sequential. A crashed instance loses the rest of its block, which leaves gaps but no duplicates.

Python

```
ALPHABET = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"def encode(number):    if number == 0:        return ALPHABET[0]    digits = []    while number:        number, remainder = divmod(number, 62)        digits.append(ALPHABET[remainder])    return "".join(reversed(digits))assert encode(61) == "z" and encode(62) == "10"assert len(encode(62**6 - 1)) == 6 and len(encode(62**6)) == 7
```

Base 62 encoding of a counter value. The checks show where codes grow from 6 to 7 characters.

Hashing the long URL, for example taking 7 base-62 characters of its SHA-256, maps the same URL to the same code, but different URLs can still collide and need the same check, and two users shortening one URL would share a code and its analytics unless the owner is part of the hash input. Most designs choose random codes for simplicity or counter ranges for guaranteed uniqueness; the Unique IDs lesson covers the allocation mechanics.

## Deep dive: a viral link, a cold cache and a failed database

A common follow-up asks what happens when one link takes 30% of traffic. At the peak of about 5,800 redirects a second, that is about 1,700 a second for one code. One cache node handles that rate, but in a cache sharded by key, one shard takes all of it. Keep a small in-process cache of the hottest codes in each redirect instance, with a TTL of a few seconds that is also capped at the link's expiry, so the hot link is served from memory without a network hop and the shared cache sees about one request per instance per TTL. A CDN can also cache the redirect itself if you accept counting those clicks from CDN logs instead of in the service.

A cold cache after a restart sends every redirect to the database at once. Request coalescing, where concurrent misses for the same code wait for a single database read, and a gradual warm-up keep the replicas from being overloaded. If the primary database fails, redirects continue from replicas and the cache while link creation pauses, which matches the requirement that redirects matter more. For a regional outage, replicate links to a second region; a link does not change after creation, so asynchronous replication can lose at most the newest links, which their creators can make again.

What stays true

A code maps to exactly one long URL for as long as the link exists, and serving a redirect depends only on the cache and a database replica, never on the create path or the analytics pipeline.

## The decisions and what each one costs

| Decision | Choice here | Cost | Alternative |
|---|---|---|---|
| Code generation | Random 7 characters with a uniqueness check | A check on every insert; retries as the space fills | Counter ranges: no collisions, but codes need scrambling |
| Redirect status | `302`, so every click reaches the service | More load than cacheable `301` responses | `301`: fewer requests, repeat clicks unseen |
| Click counting | Events to a queue, aggregated per minute | Counts lag by about a minute | A counter column: exact, with a hot row per viral link |
| Read path | Cache, then a database replica | A new link can miss on a lagging replica | Read the primary: fresher, scales less |
| Storage | One relational table, sharded by code hash when needed | Resharding work when it outgrows a node | A key-value store from the start |

## The usual mistakes put writes on the read path

1. Counting clicks with `UPDATE links SET clicks = clicks + 1` during the redirect. The issueA viral link becomes one hot row, and redirects slow down with the database’s write load. The fixAppend click events and aggregate them asynchronously.
2. Returning `301` and expecting complete analytics. The issueBrowsers cache the redirect, so repeat clicks never reach the service. The fixReturn `302` when every click must be seen.
3. Using a plain counter as the code. The issueCodes are sequential, so anyone can enumerate other users’ links. The fixUse random codes, or scramble the counter with a keyed permutation.
4. Choosing 6-character codes without checking growth. The issueAt 10 million links a day, a third of new random codes collide within five years. The fixChoose the length from the estimate with headroom, or use counter ranges.
5. Redirecting to any URL without validation. The issueThe service hides phishing and malware links, and its domain lands on blocklists. The fixAllow only `http` and `https`, check reputation lists, and let people report links.

## Related topics and practice

### Related topics

- [High-level design method →](https://whitebox.ac/system-design/concepts/hld-method)The order this case study follows, from requirements to failure cases.
- [Back-of-envelope estimates →](https://whitebox.ac/system-design/concepts/back-of-envelope)The arithmetic behind the traffic and storage estimates.
- [Unique IDs →](https://whitebox.ac/system-design/concepts/unique-ids)Counter blocks, random identifiers and what each costs.
- [Caching strategies →](https://whitebox.ac/system-design/concepts/caching)Cache-aside reads, TTLs and request coalescing on the redirect path.
- [CDNs and edge caching →](https://whitebox.ac/system-design/concepts/cdn)Caching redirects at the edge, and what that does to click counts.

## Further reading

- [rfc-editor.org RFC 9110: Redirection 3xx What `301`, `302`, `307` and `308` mean, including method handling. rfc-editor.org (opens in a new tab)](https://www.rfc-editor.org/rfc/rfc9110#name-redirection-3xx)
- [rfc-editor.org RFC 9111: HTTP Caching When a cache may store a response that has no explicit lifetime. rfc-editor.org (opens in a new tab)](https://www.rfc-editor.org/rfc/rfc9111)
- [github.com System Design Primer: Pastebin and Bit.ly A community-written solution to compare with this one. github.com (opens in a new tab)](https://github.com/donnemartin/system-design-primer/blob/master/solutions/system_design/pastebin/README.md)

Read

Previous lesson:Deployments and migrations

Next lesson:Tail latency

0

## Comments

No comments yet.

Post

## On this page

1. [The design question](https://whitebox.ac/system-design/concepts/url-shortener#concept)
2. [Requirements](https://whitebox.ac/system-design/concepts/url-shortener#requirements)
3. [Estimates](https://whitebox.ac/system-design/concepts/url-shortener#estimates)
4. [Size the system](https://whitebox.ac/system-design/concepts/url-shortener#estimate)
5. [API](https://whitebox.ac/system-design/concepts/url-shortener#api)
6. [Data model](https://whitebox.ac/system-design/concepts/url-shortener#data-model)
7. [Build the design](https://whitebox.ac/system-design/concepts/url-shortener#build-up)
8. [High-level design](https://whitebox.ac/system-design/concepts/url-shortener#high-level)
9. [Follow both paths](https://whitebox.ac/system-design/concepts/url-shortener#paths)
10. [Generating codes](https://whitebox.ac/system-design/concepts/url-shortener#codes)
11. [Hot links and failures](https://whitebox.ac/system-design/concepts/url-shortener#hot-links)
12. [What stays true](https://whitebox.ac/system-design/concepts/url-shortener#invariant)
13. [Tradeoffs](https://whitebox.ac/system-design/concepts/url-shortener#tradeoffs)
14. [Common mistakes](https://whitebox.ac/system-design/concepts/url-shortener#mistakes)
15. [Related topics and practice](https://whitebox.ac/system-design/concepts/url-shortener#see-also)
16. [Further reading](https://whitebox.ac/system-design/concepts/url-shortener#reading)
