# How the web works: System design concepts | WhiteBox

Source: https://whitebox.ac/system-design/concepts/how-the-web-works

---

System Design

2 of 63 lessons read

· 20 XP

3%

Distributed

Performance

Overview

Curriculum

1. 1  Foundations   2/8
  1. [How the web works](https://whitebox.ac/system-design/concepts/how-the-web-works)
  2. [Latency numbers](https://whitebox.ac/system-design/concepts/latency-numbers)
  3. [Back-of-envelope estimates](https://whitebox.ac/system-design/concepts/back-of-envelope)
  4. [API design](https://whitebox.ac/system-design/concepts/api-design)
  5. [High-level design method](https://whitebox.ac/system-design/concepts/hld-method)
  6. [Design interview formats](https://whitebox.ac/system-design/concepts/interview-formats)
  7. [Objects and classes](https://whitebox.ac/system-design/concepts/oop-basics)
  8. [Design principles](https://whitebox.ac/system-design/concepts/design-principles)
2. 2  Data   0/11
3. 3  Messaging and streams   0/11
4. 4  Patterns   0/12
5. 5  Scale and reliability   0/11
6. 6  AI systems   0/10

1. [Software & Systems](https://whitebox.ac/spaces/system-design)
2. / [Foundations](https://whitebox.ac/system-design/roadmap)

Lesson 1 of 8

# How the web works

Trace a browser request through DNS, a secure connection and HTTP, and see where time is spent.

1,926 words · 9 min read

## How a browser turns a URL into a response

A *web request* asks a server to perform an operation or return a representation, such as a product page. The browser starts with a URL, but sending that request also requires a destination address and a connection. The elapsed time you observe includes whichever preparation steps the browser still needs, followed by the server’s work and the response transfer.

Every machine reachable on the internet has an *IP address*, such as `203.0.113.10`, and each network service on that machine listens on a numbered *port*: 443 for HTTPS, 80 for plain HTTP. *TCP* turns individual packets into an ordered, reliable byte stream by numbering bytes and retransmitting anything lost. *UDP* delivers independent datagrams with no ordering or retransmission, leaving those duties to the protocol built on top of it.

A page load stacks several protocols on these pieces. DNS maps a hostname to an IP address. TCP connects to a port at that address, and TLS authenticates the server and encrypts the stream for HTTPS. HTTP describes the request and response carried over the connection. A failure in any required step can prevent the page from arriving, even when the application code is working.

Caching changes which work remains. A cached DNS answer removes lookup work. Reusing a connection removes setup work, while a fresh response already stored in the browser can avoid contacting a server at all. A request can reuse any combination of these, which is why a refresh may be faster and why one kind of cache cannot repair every failure.

Many sites terminate browser connections at a *CDN edge*: a proxy server near the user that answers from its own cache or forwards the request to the *origin*, the application servers that own the data. Consider opening `https://shop.example/products/42` for the first time, with an 80 ms round trip between the browser and the edge. DNS takes 40 ms. The TCP handshake takes one round trip (80 ms) and the TLS 1.3 handshake another (80 ms). Carrying the request to the edge and the reply back takes a third round trip plus 5 ms of work at the edge (85 ms). The edge has not cached this page yet, so before any of the reply can leave it, the edge fetches the page from the origin: that exchange, including the origin’s own work, takes 120 ms, and transferring the response body takes 20 ms.

Input

DNS 40; TCP 80; TLS 80; request to edge 80 + 5 edge work; edge to origin 120; body transfer 20 (ms)

Output

425 ms before the browser holds the complete response

## Follow the first request from URL to response

Where do the 425 ms go, and which machine is the browser talking to at each moment? The scenario below follows that first request in eight steps, from the URL to the complete response, and then sends a second request on the connection it opened. Step through it with Next, or press Play all.

Its times are the ones in the example above: a DNS lookup of 40 ms, a round trip of 80 ms between the browser and the edge, as on a phone's mobile connection, 5 ms of work at the edge, 120 ms for the edge to get the page from the origin and 20 ms to transfer the body. The request reaches the edge in half a round trip and the reply comes back in the other half, once the origin has answered. Each stage starts when the one before it ends. Setup is the DNS lookup plus the TCP and TLS handshakes, and the request and reply is everything after them. The model is HTTP/2 over TCP with a full TLS 1.3 handshake. It leaves out retries, redirects and the images, scripts and styles a page goes on to request.

Almost half of the first request, 200 of its 425 ms, went to finding the server and securing a connection before the browser had asked for anything. The three round trips to the edge took 240 ms between them, more than half the total. The second request took 225 ms because the browser kept what the first one had paid for.

The next section takes DNS, TCP and TLS one at a time. The timeline after it lets you remove each stage yourself and break one, to see what each kind of reuse saves and which failures it can hide.

## DNS, TCP and TLS: finding and securing the server

A URL separates the scheme (`https`), hostname (`shop.example`) and path (`/products/42`). The hostname identifies the service the browser needs to reach. DNS answers address queries about that name; it has no role in selecting product 42 or running the shop’s application.

The browser or operating system may already hold an unexpired answer. Otherwise a recursive resolver obtains one, using its own cache or contacting DNS servers. Each answer carries a time to live (TTL). That lifetime reduces repeated lookup work, but it also means an address change may take time to reach clients that still hold a valid old answer.

After obtaining an address, a new HTTP/2 connection first completes the TCP handshake: one round trip before any application data can flow. TLS 1.3 then establishes encryption keys and authenticates the server for the requested hostname in one more round trip; the older TLS 1.2 needed two. Certificate validation is the part that proves identity: reaching the right IP address does not establish that the peer may serve this hostname.

A later request can reuse an open connection and skip both handshakes. HTTP/2 carries many concurrent request streams on one TCP connection, but because TCP delivers one ordered byte stream, a single lost packet delays every stream behind it. HTTP/3 runs over QUIC, which is built on UDP: it combines transport and TLS 1.3 setup into one round trip and recovers each stream independently, so a lost packet delays only the stream it belonged to.

## Trace a request’s timeline

Which stages does each kind of reuse remove, and which failures can a cache hide? Compare the cold 425 ms request with a cached DNS answer, a reused connection, an edge cache hit and a fresh browser copy, then fail DNS, TLS or the origin under each.

Fresh browser response

Cached DNS answer

Reuse open connection

Fresh edge response

Dependency failure

None

Network round trip: 80 ms

1. 1Browser cache Waiting
2. 2DNS lookup Waiting
3. 3TCP connection Waiting
4. 4TLS handshake Waiting
5. 5HTTP request to edge Waiting
6. 6Origin application Waiting
7. 7Response body Waiting

Advance request

Run to result

Try a warm request

Reset

Elapsed

0 ms

Request result

Ready to send

Advance to inspect each stage. Changing a setting starts a new attempt.

Illustrative HTTP/2 over TCP, full TLS 1.3, serial stages and a small public response. No retries, validation, redirects, TLS resumption or page rendering.

At an 80 ms round trip, a cached DNS answer saves 40 ms. An open connection saves DNS plus both handshakes, 200 ms. A fresh edge response removes the 120 ms origin exchange but still needs the connection to the edge, so a cold request served from the edge takes 305 ms. A fresh browser copy needs only a local read of about 2 ms.

A cache can bypass a dependency only when it holds a usable response: a fresh entry that the response’s cache policy allows that cache to store. A miss, an expired entry that must be revalidated, or a `private` response sends the request on to the origin, so an origin outage still reaches those users.

## HTTP requests, responses and cache headers

HTTP gives the request its application meaning. A `GET /products/42` asks for a representation of a resource; a `POST /orders` asks the server to process a submission and may create an order. Headers carry information such as accepted content types, credentials and cache conditions. HTTPS protects the exchange in transit, while the application must still check which account may perform the operation.

Every response starts with a status code whose first digit gives its class. *2xx* means success, such as 200 OK or 201 Created. *3xx* redirects the client elsewhere, or with 304 Not Modified tells it to reuse its stored copy. *4xx* reports a problem with the request, such as 404 Not Found or 429 Too Many Requests. *5xx* reports a server-side failure: 502 Bad Gateway when a proxy received an invalid response from the server behind it, 503 Service Unavailable when the server cannot handle the request right now, and 504 Gateway Timeout when a proxy gave up waiting for that server.

The browser’s connection may end at a CDN edge or another reverse proxy. The edge can answer with a fresh, permitted cache entry or forward a miss to the origin, which may read a database before returning a status, headers and body. In the example, the 120 ms covers the whole edge-to-origin exchange, so adding another round trip for that same exchange would count the work twice.

Response cache directives express different promises. `private` permits the browser’s own cache to store the response but prohibits a shared cache from doing so. `no-cache` permits storage but requires successful validation with the server before each reuse. `no-store` prohibits storage. A public product description and an account balance need different policies because the harm from stale or shared data differs.

Validation can save response bytes while still requiring a network exchange. The browser keeps a representation and its entity tag (`ETag`), then sends a conditional request with `If-None-Match`. A 304 response lets it reuse the stored body. That still costs a round trip to the validating server, which is what separates it from a fresh local cache hit.

## Locate the failure before changing the application

| Observation | Likely stage to inspect | Useful evidence |
|---|---|---|
| Hostname cannot be resolved | DNS lookup | Resolver result, cached answer and its TTL |
| Connection refused, timed out or certificate error | TCP or TLS | Connection timing, port, certificate hostname and expiry |
| HTTP 502, 503 or 504 from the edge | Proxy or the origin behind it | Status, request id, edge and origin logs |
| HTTP 200 with another account’s data | Application or cache policy | Authentication, cache key and response headers |
| Fast first byte, slow page | Body transfer or browser work | Transferred bytes, subresource waterfall and main-thread work |

An HTTP error means some HTTP server answered. A DNS error can occur before your application sees a request at all. Check the browser’s network waterfall against the server trace rather than inferring the cause from the total duration.

What stays true

Each request pays for the work its current state requires. A cached address, a reusable connection and a cached response eliminate different stages.

## Assumptions that send an investigation to the wrong service

1. Treating DNS caching as page caching. The issueThe hostname resolves immediately, but the client still opens a connection and fetches the response. The fixTrack address caching, connection reuse and response caching separately.
2. Adding the full handshake cost to every HTTP/2 request. The issueThe estimate overstates latency when requests share an already open connection. The fixState whether the request uses a new or existing connection and inspect connection timing.
3. Caching a personalized response under only its URL. The issueA shared cache may return one user’s data to another user who requests the same path. The fixMark the response `private` or `no-store`, or build any permitted shared cache key from everything the response varies on.
4. Calling a received response a fully loaded page. The issueThe HTML still references scripts, images and styles, each a further request, followed by browser rendering work. The fixMeasure request latency, body transfer and page rendering separately.

## Follow the request into the rest of the system

### Related topics

- [Latency numbers →](https://whitebox.ac/system-design/concepts/latency-numbers)Put the round trips in this lesson beside memory, disk and cross-continent delays.
- [Caching strategies →](https://whitebox.ac/system-design/concepts/caching)Explore expiry, invalidation and what a stale value means.
- [Load balancing →](https://whitebox.ac/system-design/concepts/load-balancing)Choose which application server handles a request after it reaches the service.
- [CDNs and edge caching →](https://whitebox.ac/system-design/concepts/cdn)Move cacheable responses closer to readers.

## Further reading

### Books1

- [High Performance Browser Networking Ilya Grigorik’s free book: latency and bandwidth, TCP, UDP, TLS, HTTP/1.1 and HTTP/2, explained from the network up. (opens in a new tab)](https://hpbn.co/)

### Links6

- [developer.mozilla.org MDN: How browsers work From navigation and connection setup to parsing and rendering. developer.mozilla.org (opens in a new tab)](https://developer.mozilla.org/en-US/docs/Web/Performance/Guides/How_browsers_work)
- [rfc-editor.org RFC 8446: TLS 1.3, protocol overview The handshake messages behind the one-round-trip TLS step. rfc-editor.org (opens in a new tab)](https://www.rfc-editor.org/rfc/rfc8446#section-2)
- [rfc-editor.org RFC 9111: HTTP caching Freshness, validation and private versus shared caches. rfc-editor.org (opens in a new tab)](https://www.rfc-editor.org/rfc/rfc9111)
- [developer.mozilla.org MDN: An overview of HTTP Requests, responses, headers and connection reuse. developer.mozilla.org (opens in a new tab)](https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/Overview)
- [cloudflare.com Cloudflare Learning: What is DNS? Resolvers, root servers and caching, with diagrams. cloudflare.com (opens in a new tab)](https://www.cloudflare.com/learning/dns/what-is-dns/)
- [developer.mozilla.org MDN: DNS A short definition of the Domain Name System, with links to record types and resolvers. developer.mozilla.org (opens in a new tab)](https://developer.mozilla.org/en-US/docs/Glossary/DNS)

Read

Next lesson:Latency numbers

0

## Comments

No comments yet.

Post

## On this page

1. [Web requests](https://whitebox.ac/system-design/concepts/how-the-web-works#problem)
2. [One request, step by step](https://whitebox.ac/system-design/concepts/how-the-web-works#first-request)
3. [Address and connection](https://whitebox.ac/system-design/concepts/how-the-web-works#address-and-connection)
4. [Trace the request](https://whitebox.ac/system-design/concepts/how-the-web-works#request-path)
5. [Request and response](https://whitebox.ac/system-design/concepts/how-the-web-works#http-and-origin)
6. [Locate the failure](https://whitebox.ac/system-design/concepts/how-the-web-works#failure-locations)
7. [What stays true](https://whitebox.ac/system-design/concepts/how-the-web-works#invariant)
8. [Common mistakes](https://whitebox.ac/system-design/concepts/how-the-web-works#mistakes)
9. [Related topics and practice](https://whitebox.ac/system-design/concepts/how-the-web-works#see-also)
10. [Further reading](https://whitebox.ac/system-design/concepts/how-the-web-works#reading)
