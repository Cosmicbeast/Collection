# Caching strategies: System design concepts | WhiteBox

Source: https://whitebox.ac/system-design/concepts/caching

---

System Design

28 of 63 lessons read

· 280 XP

44%

Distributed

Performance

Overview

Curriculum

1. 1  Foundations   8/8
2. 2  Data   9/11
3. 3  Messaging and streams   9/11
4. 4  Patterns   1/12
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

Lesson 1 of 12

# Caching strategies

Choose cache-aside, write-through or write-back, pick an eviction policy, and invalidate without serving stale data forever.

1,920 words · 9 min read Key topic  Ultra Premium Useful background: [How the web works](https://whitebox.ac/system-design/concepts/how-the-web-works), [Latency numbers](https://whitebox.ac/system-design/concepts/latency-numbers)  Cheat sheet

## A cache trades freshness for speed

A *cache* stores a reusable copy of data or a computed result so later requests can avoid repeating expensive work. A cache hit returns the stored copy; a miss fetches or computes a replacement. For a database-backed cache, the database remains the authority, and the cache may evict entries to make room.

Consider a product page receiving 5,000 price reads a second during a sale. If a shared cache serves 95% of those reads, the database receives about 250 reads a second instead of 5,000. This estimate assumes each miss causes one database query; simultaneous misses and retries can add more work.

The price then changes from ₹999 to ₹799 in the database. Readers can keep receiving ₹999 from a cached copy until it expires or is invalidated. The design must specify how a write changes that copy and how long a stale price is acceptable. Checkout should validate the authoritative price under its own business rules.

Input

5,000 reads/s, 95% served from the cache

Output

250 database reads/s, and a price change that some users miss

## Follow the price reads through a sale

What does the cache change for the database, and what happens when the cache is empty? The scenario below follows the product page from an ordinary day into the sale, in five steps. Step through it with Next, or press Play all.

Its numbers come from a small model. The database finishes 1,000 reads a second and takes 1 ms for one while idle; the cache answers in half a millisecond and the application adds 2 ms. Each part slows as it fills: its time is its idle time divided by (1 - load). A part past 100% load turns away what it cannot finish, and the reads it keeps wait behind a full queue. Latency is the mean over the reads that are answered.

The cache barely changed how long a read takes. It took 95% of the reads away from the database, which is why 5,000 reads a second fit behind a database that finishes 1,000. The same arithmetic runs in reverse: when the cache came back empty, the reads returned to the database and it turned most of them away, as it had with no cache at all. A replica kept a warm copy ready for that moment.

The scenario held the prices still. The rest of this lesson is about what happens when they change: how a write reaches the cached copy, and how long a reader may see the old price.

## Cache write strategies

With cache-aside, the application checks the cache first. On a miss it reads the database, stores a copy, and returns the result. A time to live (TTL) sets how long that stored entry can be reused. The write policies below determine how updates reach the database and the cached copy.

| Strategy | A write | Strength | Risk |
|---|---|---|---|
| Cache-aside | updates the database, then deletes the cache entry | simple, the cache holds only what was read | a short window of stale reads; the first read after a write is slow |
| Write-through | persists the database change and updates the cached entry before returning | subsequent cache reads can use the updated entry | two systems can partially fail or receive concurrent updates out of order |
| Write-back | accepts a cache update and persists it to the database later | database writes can be batched | unflushed writes need durable protection or can be lost |

Read-through moves miss loading into the cache layer instead of application code. It still needs a freshness policy. Write-through also needs a failure protocol: two network writes do not become atomic because they share one method name. If the database commits and the cache update fails, the application must invalidate, retry safely or route around the stale entry.

## Read, write, wait and crash

What does a reader see after a price change under each write policy, and which policy loses a write when the cache crashes? The price starts at ₹100 in the database, and cached entries live for 30 seconds.

Cache-aside

Write-through

Write-back

Delete on write

Update on write

Do nothing on write

### Cache

empty

TTL 30 s

### Database

₹100

t = 0 s

Read

Write ₹120

Wait 10 s

Crash the cache

Reads

0

Hits

0

Stale reads

0

Lost writes

0

Reset

Deleting on write makes the next read miss and fetch the new price. Doing nothing on write leaves the old price in the cache until its TTL expires. Write-back acknowledges the write before the database has it, so a crash before the flush loses the change unless the cache keeps a durable log to replay.

## Why a write deletes the entry

Updating the cache on a write sounds fresher than deleting, but two writers can race. Writer A sets the database to ₹799 and writer B sets it to ₹849 a moment later. B updates the cache to ₹849, then A's cache update, delayed by a garbage collection pause, sets it to ₹799. The database says ₹849 and the cache says ₹799 until the TTL.

Deleting avoids an older writer overwriting the cache with its old value. If both invalidations arrive, the last delete leaves the entry absent. However, a reader can still refill it incorrectly: it misses and reads ₹999, pauses while a writer commits ₹799 and deletes the entry, then resumes and caches ₹999.

A lease or version token can prevent that late fill. The cache issues a token on the miss, and invalidation makes that token unusable. A reader holding the old token can no longer populate the entry. Facebook's memcache paper describes this approach. A simpler design can accept the stale window and expire the entry, but it must match the product's freshness requirement.

What stays true

A TTL bounds an entry's lifetime from insertion or refresh. It does not prove that the source value was current when the entry was filled.

For a mutable price, expiration provides recovery when invalidation fails. A delayed reader or lagging replica can insert an old value later and start a new TTL, so the stale window after a database write can exceed one TTL. Stronger freshness needs version checks, coordinated invalidation or an authoritative read.

## When a hot key expires

The sale-price entry expires at noon. Before the first database query completes, 100 requests observe the same miss and each starts a query. This burst is a cache stampede. A high average hit rate can hide these short bursts, so database capacity must include the refill path.

Single-flight loading lets one request fetch the price while other requests wait for its result. Across multiple app processes, that requires shared coordination or a cache-side lease; a lock inside one process only combines that process's requests. Give the refill a deadline so a failed loader cannot block waiting readers indefinitely.

Random TTL jitter spreads expiration across different keys created together. It does not combine requests for one hot key, so use it alongside single-flight loading. Refreshing a popular key early can also reduce misses. Serving the old value during refresh is another option when the product permits bounded stale data.

Expiration differs from eviction. A cache under memory pressure can evict a still-fresh entry, so a cold start or node failure may cause a much larger miss burst. Bound fallback concurrency and test the database load with an empty cache; the normal hit rate cannot establish that recovery capacity.

Lookups for data that does not exist need a policy too. If clients repeatedly request a deleted product id, every request misses the cache and reaches the database. *Negative caching* stores the “not found” result under that key with a short TTL, so the misses stop until the entry expires or a create invalidates it.

## Eviction: choosing what to drop when memory is full

A cache holds less than the database behind it, so when memory fills it must choose an entry to remove. An *eviction policy* predicts which entry is least likely to be read again. *Least recently used (LRU)* removes the entry whose last read is oldest, betting that recent reads predict future ones. *Least frequently used (LFU)* removes the entry read least often, which protects a steadily popular key that happens not to have been read in the last few seconds.

An exact LRU cache combines a hash map with a doubly linked list. The map finds a key’s list node in constant time; every read moves that node to the front of the list, and an insert into a full cache removes the node at the back. Both operations stay O(1), which is why “design an LRU cache” is a common machine-coding and LLD question. LRU has a known weakness: one scan over many cold keys, such as a nightly report, pushes the entire hot set out of the cache. LFU resists that scan because a single read barely raises a key’s count.

Production caches approximate these policies to save memory. Redis does not keep a linked list of every key: under its LRU policies it samples a few keys at random (`maxmemory-samples`, 5 by default) and evicts the one idle longest, keeping a pool of good candidates between evictions. Its LFU policies keep a small probabilistic counter per key that decays over time, so a key that was popular yesterday can still be evicted today. The `allkeys-*` policies may evict any key, the `volatile-*` policies only keys with a TTL, and `noeviction` evicts nothing and instead rejects commands that would add data once the memory limit is reached.

## Cache bugs that reach users

1. Cache-aside with delete on write and no TTL. The issueOne delete fails during a Redis failover and ₹999 stays in the cache with no end date. The fixExpire mutable prices and retry failed invalidations; check stale refills before claiming a strict freshness bound.
2. Updating the entry on write instead of deleting it. The issueTwo price changes 2 ms apart finish in the wrong order and the cache keeps ₹799 while the database has ₹849. The fixInvalidate after commit, or use versions so an older cache update cannot replace a newer one.
3. A cache key that leaves out part of the request. The issueThe key `profile:page` without the user id serves Priya's profile to the next user who opens the page. The fixPut every input that changes the response in the key: user id, locale, version.
4. Write-back for data you cannot lose. The issueA price update to ₹120 is acknowledged from the cache, and the cache node restarts before flushing it: the database still says ₹100 and the change is gone. The fixUse write-back when loss is acceptable, or add a durable log and replay protocol before acknowledging the write.
5. Storing cached data and durable data in one instance with an all-keys eviction policy. The issueA Redis instance holds both cached pages and login sessions; under memory pressure `allkeys-lru` evicts active sessions and signs users out. The fixRun a separate instance for data that must not be evicted, or use a `volatile-*` policy so only keys with a TTL can be evicted.

## Caches in larger designs

### Related topics

- [CDNs and edge caching →](https://whitebox.ac/system-design/concepts/cdn)The same TTL and invalidation rules, with the cache in hundreds of cities.
- [Consistent hashing →](https://whitebox.ac/system-design/concepts/consistent-hashing)How a cache cluster spreads keys and survives adding a node.
- [Replication →](https://whitebox.ac/system-design/concepts/replication)Replica lag can make a cache refill stale even after invalidation.
- [CQRS →](https://whitebox.ac/system-design/concepts/cqrs)A separately maintained read model has its own update and rebuild rules.

## Further reading

- [builder.aws.com AWS Builders’ Library: Caching challenges and strategies Local versus external caches, cold starts, negative caching and cache-induced outages, from Amazon’s operating experience. builder.aws.com (opens in a new tab)](https://builder.aws.com/content/3K9TeXp6strMiJ4vhakpRD7BQWO/caching-challenges-and-strategies)
- [redis.io Redis: Key eviction Every eviction policy, the sampled LRU approximation and the LFU counter. redis.io (opens in a new tab)](https://redis.io/docs/latest/develop/reference/eviction/)
- [usenix.org Scaling Memcache at Facebook NSDI 2013: leases, stale sets and thundering herds. usenix.org (opens in a new tab)](https://www.usenix.org/system/files/conference/nsdi13/nsdi13-final170_update.pdf)

Read

Previous lesson:Stream processing

Next lesson:Design patterns for LLD

0

## Comments

No comments yet.

Post

## On this page

1. [Caches and freshness](https://whitebox.ac/system-design/concepts/caching#problem)
2. [A cache through a sale](https://whitebox.ac/system-design/concepts/caching#through-a-sale)
3. [Write strategies](https://whitebox.ac/system-design/concepts/caching#strategies)
4. [Try the strategies](https://whitebox.ac/system-design/concepts/caching#cache-widget)
5. [Delete on write](https://whitebox.ac/system-design/concepts/caching#delete)
6. [What stays true](https://whitebox.ac/system-design/concepts/caching#invariant)
7. [Stampedes](https://whitebox.ac/system-design/concepts/caching#stampede)
8. [Eviction policies](https://whitebox.ac/system-design/concepts/caching#eviction)
9. [Common mistakes](https://whitebox.ac/system-design/concepts/caching#mistakes)
10. [Related topics and practice](https://whitebox.ac/system-design/concepts/caching#see-also)
11. [Further reading](https://whitebox.ac/system-design/concepts/caching#reading)
