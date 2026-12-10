# CDNs and edge caching: System design concepts | WhiteBox

Source: https://whitebox.ac/system-design/concepts/cdn

---

System Design

38 of 63 lessons read

· 380 XP

60%

Distributed

Performance

Overview

Curriculum

1. 1  Foundations   8/8
2. 2  Data   9/11
3. 3  Messaging and streams   9/11
4. 4  Patterns   9/12
5. 5  Scale and reliability   2/11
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

Lesson 2 of 11

# CDNs and edge caching

Serve static and cacheable responses from the edge, with cache keys, TTLs and purges.

2,176 words · 10 min read   Ultra Premium Useful background: [Caching strategies](https://whitebox.ac/system-design/concepts/caching), [How the web works](https://whitebox.ac/system-design/concepts/how-the-web-works)

## A CDN serves reusable responses near the reader

*A content delivery network* (CDN) serves reusable responses from shared edge locations. The origin produces a response and its headers say whether a shared cache may store it and for how long. A later matching request can use that stored copy without reaching the origin, which reduces origin load and usually shortens the network path to the reader.

Reuse requires a precise definition of matching. The same path can return an English page, a Japanese page or private account content. The *cache key* decides which requests share a stored response, and the response policy decides when reuse is allowed. A fresh hit can still be wrong if its key identifies the wrong language or the wrong user.

Correctness therefore comes before hit rate. Adding key dimensions creates more distinct entries and more misses, but merging variants that should differ returns incorrect bytes. Define which representations may be shared and how long each stays fresh, then measure how well the cache absorbs the traffic.

## Follow a guide site through a launch and an outage

What does an edge change for the origin, and what decides how much of the traffic it can take? The scenario below follows a guide site through a launch and an origin outage, in seven steps. Step through it with Next, or press Play all.

Its numbers come from a small model. The origin finishes 1,000 requests a second and one request takes it 20 ms of work while idle. It slows as it fills: its time is its idle time divided by (1 - load). Past 100% load it turns away what it cannot finish, and the requests it keeps wait behind a full queue. The round trip to the origin adds 150 ms, and the round trip to the edge takes 20 ms. When the origin is down it refuses every connection, so an attempt to reach it fails after one round trip. Of every 100 requests, 5 are for account pages, which no shared cache may store, and 95 are spread evenly over the 1,000 pages of the guide. A quarter of the readers want Japanese.

The edge fetches an entry from the origin once and reuses it for 300 seconds, so an entry that is asked for n times in that span is served from the edge n times out of n + 1. The model treats the CDN as one edge location that honors `Vary`, with readers' browsers sending 500 different `Accept-Language` values, each equally often. Latency is the mean over the requests that are answered.

The edge took 94.9% of the launch away from the origin, and the cache key decided whether it could do that and still serve the right page. With only the path in the key, 37.5% of guide pages came back in the wrong language. With a request header in the key, 1,000 pages became 500,000 entries and the origin was overloaded again. A URL for each language gave 2,000 entries and no wrong pages.

The outage showed the other half of the policy, how long a copy may be used. The rest of this lesson covers how a reader reaches an edge, how keys and freshness are written in HTTP headers, and how an edge protects the origin when a popular entry expires. The lab further down zooms into the wrong hit of step 3.

## DNS steering and anycast send a reader to a nearby edge

Before any cache lookup, the reader's request has to reach an edge location. CDNs do this in two common ways, often together.

With *DNS steering*, the CDN's authoritative DNS server answers each lookup with the address of an edge it chooses for that resolver. The server sees the recursive resolver's address rather than the reader's, so a reader using a distant public resolver can be sent to a distant edge; the EDNS Client Subnet extension lets a resolver pass part of the reader's address to improve the choice. Answers are cached for their TTL, so steering changes take effect gradually.

With *anycast*, many edge locations announce the same IP prefix through BGP, and ordinary internet routing delivers each packet to the location that is closest in routing terms. No DNS answer has to change when a location fails: it stops announcing the prefix and traffic shifts to the next closest site. Routing distance is not always geographic distance, so measured latency still matters.

Many CDNs also add a second cache tier, often called an origin shield or tiered cache. An edge that misses asks a regional parent cache before the origin, so a popular object costs the origin one fetch per parent rather than one per edge location.

## Match the representation, then check its age

On each request, the edge computes the cache key, usually the scheme, host, path and query string, and looks for a stored response. A fresh matching entry answers immediately. A missing entry needs an origin fetch. A stale entry with a validator can be *revalidated*: the edge sends the stored ETag in an `If-None-Match` header, and if the content has not changed the origin answers `304 Not Modified` with no body, which renews the stored copy cheaply.

`Cache-Control` carries the freshness contract. `max-age` sets freshness for any cache, and `s-maxage` overrides it for shared caches such as a CDN, so a page can stay five minutes at the edge and one minute in the browser. Under RFC 9111, though, `s-maxage` also means that a shared cache must revalidate a stale copy before reusing it, which rules out the stale directives below; the `CDN-Cache-Control` header (RFC 9213) gives CDN caches their own lifetime without that rule. `no-cache` permits storage but requires revalidation before every reuse, and `no-store` forbids storage. `private` allows only the reader's own browser to store the response, which is the correct marking for account pages and anything personalized.

The `Vary` response header lists request headers that select between representations. `Vary: Accept-Language` tells a cache to store separate copies per `Accept-Language` value. Browsers send many distinct values for that header, so the cache fragments into near-duplicate entries, and CDN support differs: Cloudflare, for example, does not use `Vary` values in caching decisions by default apart from `Accept-Encoding` and explicitly configured cases. Distinct URLs such as `/en/guide` and `/ja/guide` put the language into the key on every CDN.

Updating the origin leaves an existing fresh copy usable until it expires or a purge removes it. A versioned URL, such as a content hash in `app.3f9c.js`, gives new bytes a new key, so old and new assets can coexist during a rollout and the file can carry a one-year lifetime. Purges must cover every stored variant of the key, and purging the edge does not remove a copy already held in a reader's browser.

## Collapsed misses and stale responses keep load off the origin

When a popular entry expires, thousands of readers can miss at the same moment. *Request collapsing* lets the first miss for a key fetch from the origin while the other requests for the same key wait for that response instead of each sending their own fetch. nginx provides this as `proxy_cache_lock`, and many CDNs collapse requests for cacheable content automatically.

RFC 5861 adds two `Cache-Control` extensions. `stale-while-revalidate=30` lets a cache serve a stale response for up to 30 seconds after expiry while it revalidates in the background, so readers never wait on the refresh. `stale-if-error=86400` lets a cache serve a stale response for up to a day when the origin returns an error such as a `5xx`, which turns an origin outage into slightly old pages rather than failures for cached content.

Both extensions trade freshness for availability, so they suit pages where a slightly old copy is acceptable. They do not help with content that was never cached, and providers apply them with their own conditions, so check the provider's documentation for the exact behavior.

## One path can identify two different pages

A guide at `/guide` returns English or Japanese depending on the reader. Both readers reach the same edge location, and the origin starts at version 1. If the key contains only the path, the first English request fills the entry. A Japanese request then receives the English body from a fresh cache hit.

Adding the language to the key fixes that representation error. Freshness is a separate question: publishing version 2 still leaves version 1 cached until its TTL expires or the matching key is purged. Purging only the Japanese entry cannot refresh the English one.

## Observe a wrong hit, an expiry and a targeted purge

Can a fresh hit return the wrong page? Read English, then Japanese, with the path-only key; then include the language in the key and repeat.

Then publish version 2 and compare what each language returns before the TTL expires, after it expires, and after you purge one language entry.

Include language in the cache key

Freshness lifetime

30 s

Request English

Request Japanese

Publish origin version

Advance 10 seconds

Edge clock

0 s

Origin version

v1

Hits / requests

0 / 0

No stored entries. Request a page to fill the cache.

Publishing leaves stored entries intact. Purging one key affects only that key. The model has one edge and no browser cache.

Reset lab

With the path-only key, the Japanese read is a hit that returns `en:v1`: fresh and wrong. With the language in the key, the same read misses and stores `ja:v1` under `/guide:ja`. After publishing, both entries keep serving version 1 until each expires or is purged, and purging `/guide:ja` leaves the English entry on version 1.

## Three responses, three cache policies

HTTP

```
HTTP/1.1 200 OKContent-Type: text/javascriptCache-Control: public, max-age=31536000, immutableHTTP/1.1 200 OKContent-Type: text/htmlCache-Control: public, max-age=60CDN-Cache-Control: max-age=300, stale-while-revalidate=30, stale-if-error=86400ETag: "guide-en-v2"HTTP/1.1 200 OKContent-Type: text/htmlCache-Control: private, no-store
```

Headers for

/assets/app.3f9c.js

,

/en/guide

and

/account

.

The hashed script never changes under its URL, so a one-year lifetime is safe and `immutable` tells browsers not to revalidate it. The guide stays one minute in browsers, which read only `Cache-Control`, and five minutes at the edge, which reads `CDN-Cache-Control` instead; after that the edge can keep serving it for 30 seconds while it revalidates with the ETag, and for a day if the origin fails. The account page belongs to one reader, so no cache may store it.

Under RFC 9111, `s-maxage` implies `proxy-revalidate`, so a shared cache ignores both stale directives on a response that carries it: written as `s-maxage=300, stale-while-revalidate=30, stale-if-error=86400`, the guide would fail at the edge as soon as its five minutes ran out. `CDN-Cache-Control` sets the edge lifetime without that rule, and Cloudflare, for one, reads it.

What stays true

A shared cache hit is correct only when its key identifies the requested representation and its freshness policy permits serving the stored response.

The first condition prevents the language mix-up. The second controls how long a previously correct copy may be served. Neither condition substitutes for the other.

## Each cache choice moves cost between origin, freshness and storage

| Choice | Cost | Consequence |
|---|---|---|
| More key dimensions | More entries filled independently | Lower hit rate and more origin fetches per page. |
| Short TTL or broad purge | More revalidations and refills | A popular expiry can send a refill burst to the origin. |
| Long TTL without versioned URLs | Updates wait for expiry or a purge | Readers see old content after a release. |
| Versioned asset URLs | A build step and retained old files | Long lifetimes without serving old bytes under a new release. |
| stale-while-revalidate or stale-if-error | Readers can receive older content | Fewer waits on refresh and fewer errors during an origin outage. |
| Origin shield | One more cache hop on a miss | Fewer origin fetches for content popular across many edges. |

## Fresh cache entries can still be wrong

1. Keying a translated page only by path. The issueEnglish fills `/guide` and a Japanese reader gets English on a hit. The fixUse distinct URLs per language, or configure the CDN to include the language in the key.
2. Relying on `Vary` to separate representations at the CDN. The issueThe CDN ignores the header and serves one language to everyone, or fragments the cache by every `Accept-Language` string. The fixCheck the provider’s `Vary` support and prefer explicit URLs or configured key fields.
3. Assuming publication invalidates existing copies. The issueOrigin version 2 is live while an edge still serves fresh version 1. The fixUse versioned URLs or a purge process covering each relevant key.
4. Caching a personalized response as public. The issueOne reader’s account page is served to the next reader of the same URL. The fixMark personalized responses `private` or `no-store` and verify the effective CDN rules.
5. Treating `no-cache` as a ban on storage. The issueA stored response remains present and is revalidated before reuse. The fixUse `no-store` when storage is forbidden.

## Related topics and practice

### Related topics

- [Caching strategies →](https://whitebox.ac/system-design/concepts/caching)Application caches face the same invalidation and refill problems.
- [How the web works →](https://whitebox.ac/system-design/concepts/how-the-web-works)Where DNS, TLS and the edge sit in a browser request.
- [File and media storage →](https://whitebox.ac/system-design/concepts/file-storage)Uploads, processing and the private bucket a CDN serves media from.
- [Load balancing →](https://whitebox.ac/system-design/concepts/load-balancing)What happens behind the edge when a request reaches the origin.

## Further reading

- [developer.mozilla.org MDN: HTTP caching Freshness, validation, shared and private caches. developer.mozilla.org (opens in a new tab)](https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/Caching)
- [developer.mozilla.org MDN: Vary How a response names the request headers that select it. developer.mozilla.org (opens in a new tab)](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Vary)
- [rfc-editor.org RFC 9111: HTTP Caching The standard that defines cache keys, freshness and directives. rfc-editor.org (opens in a new tab)](https://www.rfc-editor.org/rfc/rfc9111.html)
- [rfc-editor.org RFC 5861: stale-while-revalidate and stale-if-error The two extensions for serving stale content. rfc-editor.org (opens in a new tab)](https://www.rfc-editor.org/rfc/rfc5861.html)
- [developers.cloudflare.com Cloudflare: Origin Cache Control One provider’s handling of these directives, including `Vary`. developers.cloudflare.com (opens in a new tab)](https://developers.cloudflare.com/cache/concepts/cache-control/)

Read

Previous lesson:Load balancing

Next lesson:File and media storage

0

## Comments

No comments yet.

Post

## On this page

1. [An edge copy](https://whitebox.ac/system-design/concepts/cdn#concept)
2. [A guide behind an edge](https://whitebox.ac/system-design/concepts/cdn#behind-an-edge)
3. [Reaching an edge](https://whitebox.ac/system-design/concepts/cdn#routing)
4. [Keys and freshness](https://whitebox.ac/system-design/concepts/cdn#mechanism)
5. [Protecting the origin](https://whitebox.ac/system-design/concepts/cdn#origin-protection)
6. [A translated guide](https://whitebox.ac/system-design/concepts/cdn#scenario)
7. [Operate the edge](https://whitebox.ac/system-design/concepts/cdn#lab)
8. [Write the headers](https://whitebox.ac/system-design/concepts/cdn#code)
9. [What stays true](https://whitebox.ac/system-design/concepts/cdn#invariant)
10. [Costs and tradeoffs](https://whitebox.ac/system-design/concepts/cdn#costs)
11. [Common mistakes](https://whitebox.ac/system-design/concepts/cdn#mistakes)
12. [Related topics and practice](https://whitebox.ac/system-design/concepts/cdn#see-also)
13. [Further reading](https://whitebox.ac/system-design/concepts/cdn#reading)
