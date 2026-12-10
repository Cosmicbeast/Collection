# Idempotency keys: System design concepts | WhiteBox

Source: https://whitebox.ac/system-design/concepts/idempotency

---

System Design

24 of 63 lessons read

· 240 XP

38%

Distributed

Performance

Overview

Curriculum

1. 1  Foundations   8/8
2. 2  Data   9/11
3. 3  Messaging and streams   6/11
  1. [Message queues](https://whitebox.ac/system-design/concepts/queues)
  2. [Backpressure](https://whitebox.ac/system-design/concepts/backpressure)
  3. [Pub/sub and logs](https://whitebox.ac/system-design/concepts/pub-sub)
  4. [Delivery semantics](https://whitebox.ac/system-design/concepts/delivery-semantics)
  5. [Fan-out on write and read](https://whitebox.ac/system-design/concepts/fan-out)
  6. [Idempotency keys](https://whitebox.ac/system-design/concepts/idempotency)
  7. [Real-time delivery](https://whitebox.ac/system-design/concepts/real-time-delivery)
  8. [Transactional outbox](https://whitebox.ac/system-design/concepts/transactional-outbox)
  9. [Case study: news feed](https://whitebox.ac/system-design/concepts/news-feed)
  10. [Change data capture](https://whitebox.ac/system-design/concepts/cdc)
  11. [Stream processing](https://whitebox.ac/system-design/concepts/stream-processing)
4. 4  Patterns   0/12
5. 5  Scale and reliability   0/11
6. 6  AI systems   1/10

1. [Software & Systems](https://whitebox.ac/spaces/system-design)
2. / [Messaging and streams](https://whitebox.ac/system-design/roadmap)

Lesson 6 of 11

# Idempotency keys

Make a retried payment charge once, with a client key, a stored response and a conflict check.

1,745 words · 8 min read Key topic  Ultra Premium Useful background: [API design](https://whitebox.ac/system-design/concepts/api-design), [Delivery semantics](https://whitebox.ac/system-design/concepts/delivery-semantics)

## Idempotency keeps retries from repeating a business effect

*Idempotency* means that repeating an operation has the same intended effect as applying it once. It matters whenever a caller cannot tell whether an earlier attempt finished. An *idempotency key* identifies one logical action across repeated requests, allowing the server to recognize a retry and return the recorded outcome.

Suppose you pay ₹500 for a train ticket. The payment server accepts the request and the charge succeeds, but the reply is lost on a weak connection. The app eventually shows a timeout. From that timeout alone, it cannot distinguish a request that never arrived from a successful charge whose response never returned.

If the app's retry creates another independent payment, the customer can receive two debits. Instead, the app creates one key when the payment action starts and reuses it until that action reaches a final outcome. The server associates the key with the payment and its parameters. A retry can then find the original charge, even when the original response is gone.

Input

POST /payments amount=500, timeout, then the same POST again

Output

no key: two charges; with a key: one charge, and the retry gets the first reply

## Follow 1,000 payments over a weak network

What should the app do with a payment that timed out? The scenario below follows 1,000 ticket payments of ₹500 through a weak network and then a server crash, in six steps. Step through it with Next, or press Play all.

Its numbers come from a small model that follows each payment through its first attempt and its retry. On the weak network 20 requests never reach the server and 30 replies never reach the app, and a retry always gets through. In the last two steps the server crashes when the provider has charged 8 payments that the server has not yet saved. A customer is charged twice when the provider makes two charges for one press of Pay.

The weak network caused the same 50 timeouts each time, and only the answer to them changed. Giving up left 20 customers uncharged and 30 charged without knowing it. Sending the payments again charged those 30 twice. One key for each press of Pay let the server tell a retry from a new payment, and passing that key to the provider closed the gap that a server crash had opened for 8 more.

The rest of this lesson is the server's side of that agreement, including what it must do when two copies of one payment arrive at once, a case the scenario left out by sending its retries one at a time. The next section says which operations are safe to repeat with no key at all, and the widget after it replays a single payment one request at a time.

## Doing it twice has the same effect as doing it once

Setting a resource to a specified value can be naturally idempotent. Setting a seat’s status to booked twice leaves the same status. Subtracting ₹500 twice changes a balance by ₹1,000, so that operation needs additional protection when retried. Idempotency concerns the intended state change; a server may still add an access-log entry on each invocation.

HTTP defines safe methods such as GET, and the methods PUT and DELETE, as idempotent. A repeated DELETE may return a different status after the resource disappears while retaining the same intended effect. The method’s contract guides retry behavior, so an endpoint that charges money on GET violates the expectations clients and intermediaries use.

POST has no general idempotency guarantee in HTTP, but an application can give a particular POST endpoint one. A payment API can require a key and define how it handles matching retries, changed parameters and concurrent attempts. The client must rely on that documented contract; adding a header that the server ignores provides no protection.

Idempotency also differs from business uniqueness. Two requests with different keys can still attempt to purchase the same seat. Keep the seat-allocation constraint and payment state machine alongside request deduplication. The key identifies a retried command; the database’s business constraints determine which commands are valid.

## Lose a reply and retry

What does a retry after a lost reply do, with and without a server that checks the key? Pay ₹500 with the reply dropped, retry, then reuse the same key for ₹700, and count the charges in the server’s ledger.

Server checks the key

Drop the reply

### Client

Pay ₹500

Retry

Retry with ₹700

No payment started

### Payment server

Charges: 0

- empty

Stored keys

- Not checking keys

Reset

Without the check, every retry is a new charge. With it, the retry gets status 200 and the first charge's ID, and the ledger keeps one row. The ₹700 retry gets 422: the same key with a different body is a client bug, and replaying the ₹500 answer would hide it.

## What the server returns for each retry

| Request | Server state | Response |
|---|---|---|
| Same key, same payload | The first attempt finished | The stored response of the first attempt; no second charge |
| Same key, same payload | The first attempt is still running | 409 Conflict; retry after it completes |
| Same key, different payload | Any | 422 Unprocessable Content; no second charge |
| No key | The endpoint requires one | 400 Bad Request |

These codes come from the IETF HTTPAPI working group's Idempotency-Key header draft (draft-08, October 2026), which says a server SHOULD use them. The draft is not yet an RFC, and providers that predate it choose their own codes, so a client reads each API's documentation. The draft also asks each API to document its idempotency behavior, including how long keys are kept.

## What the server stores

Scope the key to the authenticated customer and operation. Otherwise two customers choosing the same key could interfere or expose a stored response. Bind it to the meaningful request parameters, such as booking ID, amount and currency, by storing a fingerprint of the request, such as a hash of a canonical form, or by comparing the fields explicitly.

For an effect entirely within one database, a unique key and one transaction can protect the operation. Insert the request record under that unique constraint, apply the balance or booking update, and save its result before committing. A concurrent insertion of the same key waits or fails according to the transaction rules. A crash before commit rolls back the record and effect together; a crash after commit leaves a result that a retry can retrieve.

A design that commits an in-progress record before doing the work needs more state. The record can remain after its worker dies, so give it an owner, an expiry and a recovery procedure. A retry that finds the record in progress gets 409 Conflict and tries again later; a retry whose fingerprint differs from the stored one gets 422.

An external card charge is outside the local transaction. Pass a stable key to a provider that supports idempotency, keep the provider’s operation ID, and reconcile a lost response before initiating a new charge. A local unique row alone cannot prevent a second remote charge if the first succeeds just before the process crashes. This is the same uncertainty that appears between an email send and a queue acknowledgment.

Stripe’s v1 API shows a concrete contract. Once an endpoint begins executing, Stripe saves the status code and body of the first request with a given key and returns them for every retry, including a `500` error. It compares the retry’s parameters with the original’s and returns an error when they differ. A request that fails validation, or that collides with a request still running under the same key, is not saved, so the client can retry it. Keys are at most 255 characters and can be removed once they are at least 24 hours old; a key reused after that starts a new request. Stripe’s v2 API instead retries failed or partly failed work toward completion.

Queue consumers use an event ID in place of a request key. Their processed-event marker must share a commit with the protected effect, and its scope should include the consumer when several subscribers independently handle the same event.

What stays true

Within the documented key scope and retention period, retries with matching parameters refer to one logical operation. The effect and its deduplication evidence must share an atomic commit or a destination idempotency guarantee.

A unique key coordinates duplicate requests. Durable result storage lets a later request recover the outcome; remote effects still need the provider’s own retry contract.

## Keys that still let a double charge through

1. Checking for the key, then inserting it, without a unique index. The issueTwo retries arrive 50 ms apart. Both look up the key, both find nothing, and both charge. The fixInsert the key first under a unique index. The second insert fails and that request waits or gets 409.
2. Making a new key on every retry. The issueThe server sees three different keys for one tap and charges three times. The fixCreate the key once, when the user presses Pay, and keep it until the payment has a final answer.
3. Keeping keys only in a cache, apart from the charge. The issueRedis evicts the key after 10 minutes under memory pressure. A retry that arrives 20 minutes later charges again. The fixStore local effects and their key atomically. For remote charges, use the provider’s idempotency contract and retain local evidence for the full retry and reconciliation period.
4. Matching on the key and ignoring the body. The issueA client bug reuses the key for a ₹700 payment and gets back the ₹500 receipt as if it worked. The fixStore a fingerprint of the body with the key and answer 422 when they differ.

## Idempotency keys in APIs, queues and payments

### Related topics

- [Retries, backoff and jitter →](https://whitebox.ac/system-design/concepts/retries)Retries are only safe on idempotent operations; keys make POST one of them.
- [Delivery semantics →](https://whitebox.ac/system-design/concepts/delivery-semantics)Separate repeated deliveries from the database or provider effect that deduplication protects.
- [Transactional outbox →](https://whitebox.ac/system-design/concepts/transactional-outbox)The outbox may publish an event twice, and the consumer deduplicates it with the event ID as the key.
- [API design →](https://whitebox.ac/system-design/concepts/api-design)Status codes 409 and 422 and the method semantics this lesson relies on.

## Further reading

- [datatracker.ietf.org IETF draft: The Idempotency-Key HTTP header field The header, request fingerprints, expiry policy and the 400, 409 and 422 error cases. datatracker.ietf.org (opens in a new tab)](https://datatracker.ietf.org/doc/draft-ietf-httpapi-idempotency-key-header/)
- [docs.stripe.com Stripe API: Idempotent requests Saved responses, parameter checks, the 24-hour pruning rule and the v1 and v2 differences. docs.stripe.com (opens in a new tab)](https://docs.stripe.com/api/idempotent_requests)
- [rfc-editor.org RFC 9110: Idempotent methods The HTTP definition of an idempotent method and when automated retries are appropriate. rfc-editor.org (opens in a new tab)](https://www.rfc-editor.org/rfc/rfc9110.html#name-idempotent-methods)
- [brandur.org Brandur Leach: Implementing Stripe-like idempotency keys in Postgres A worked design for stored outcomes, recovery points and operations that cross system boundaries. brandur.org (opens in a new tab)](https://brandur.org/idempotency-keys)

Read

Previous lesson:Fan-out on write and read

Next lesson:Real-time delivery

0

## Comments

No comments yet.

Post

## On this page

1. [Idempotency keys](https://whitebox.ac/system-design/concepts/idempotency#problem)
2. [1,000 payments, 50 timeouts](https://whitebox.ac/system-design/concepts/idempotency#weak-network)
3. [Idempotent operations](https://whitebox.ac/system-design/concepts/idempotency#idempotent)
4. [Retry a payment](https://whitebox.ac/system-design/concepts/idempotency#payments)
5. [Retry outcomes](https://whitebox.ac/system-design/concepts/idempotency#responses)
6. [On the server](https://whitebox.ac/system-design/concepts/idempotency#server)
7. [What stays true](https://whitebox.ac/system-design/concepts/idempotency#invariant)
8. [Common mistakes](https://whitebox.ac/system-design/concepts/idempotency#mistakes)
9. [Related topics and practice](https://whitebox.ac/system-design/concepts/idempotency#see-also)
10. [Further reading](https://whitebox.ac/system-design/concepts/idempotency#reading)
