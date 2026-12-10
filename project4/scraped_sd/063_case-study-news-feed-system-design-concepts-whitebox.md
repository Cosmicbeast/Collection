# Case study: news feed: System design concepts | WhiteBox

Source: https://whitebox.ac/system-design/concepts/news-feed

---

System Design

27 of 63 lessons read

· 270 XP

43%

Distributed

Performance

Overview

Curriculum

1. 1  Foundations   8/8
2. 2  Data   9/11
3. 3  Messaging and streams   9/11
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

Lesson 9 of 11

# Case study: news feed

Design a photo feed from requirements and estimates to direct media uploads, hybrid fan-out for large accounts, cursor pagination and async counts.

2,156 words · 10 min read   Ultra Premium Useful background: [Fan-out on write and read](https://whitebox.ac/system-design/concepts/fan-out), [High-level design method](https://whitebox.ac/system-design/concepts/hld-method), [Caching strategies](https://whitebox.ac/system-design/concepts/caching)

## Case study: a photo news feed

A *news feed* shows each user recent posts from the accounts they follow. Storing posts is easy; *assembling the feed* is the hard part. A user who follows 300 accounts expects one fast request to return the right 20 posts out of thousands, and an author with 40 million followers must not stall the system each time they post. This case study designs an Instagram-style photo feed: requirements, estimates, API, data model, the two request paths, and deep dives on fan-out, ranking and counters.

The core decision is *when the feed is computed*: when a post is written (fan-out on write), when the feed is read (fan-out on read), or a hybrid that pushes posts from ordinary accounts and pulls posts from very large ones. The Fan-out lesson explains that mechanism with a simulator; here the numbers of a whole product decide it.

Input

100M daily users, 10 feed opens and 0.1 posts each a day, 200 followers per post

Output

about 58,000 feed reads a second at peak; pushing every post means about 23,000 feed insertions a second on average

## Decide what the feed promises

Functional requirements: users post photos with captions, follow and unfollow accounts, open a home feed of posts from followed accounts newest first with pagination, and like and comment, with counts shown on each post. Stories, search, direct messages and ads are out of scope.

Non-functional requirements: the feed opens within 200 ms at the 99th percentile, not counting image downloads. A new post reaches followers' feeds within a few seconds, and within a minute for the largest accounts. Feeds may be eventually consistent, so a like count a few seconds old is acceptable, but an acknowledged post or photo must never be lost. Reads dominate, because people scroll far more often than they post.

## Estimate reads, fan-out work and storage

Assume 100 million daily active users who open the feed 10 times a day and post 0.1 times a day on average, so 10 million posts a day. Feed reads average 1 billion ÷ 86,400 ≈ 11,600 a second, about 58,000 at a peak of five times the average. Posts average about 116 a second. If an average post reaches 200 followers, pushing every post means 2 billion feed insertions a day, about 23,000 a second on average.

Photos dominate storage. At 10 million photos a day, a 2 MB original plus resized versions totalling about 500 KB comes to 25 TB a day, about 9 PB a year before replication, so images go to object storage and are served through a CDN, never through the application servers. Post metadata at 1 KB each is 10 GB a day. A precomputed feed of 500 entries, each a post ID and its author ID at 8 bytes apiece, is 8 KB per user, about 800 GB for 100 million users, which fits in a sharded in-memory cache.

## Upload media directly, then create the post

HTTP

```
POST /v1/media/uploads  201 {"upload_id": "u_81", "upload_url": "https://media.example/u_81?signature=..."}PUT https://media.example/u_81?signature=...   (photo bytes go straight to object storage)POST /v1/posts  {"upload_id": "u_81", "caption": "Sunset at Marine Drive"}  201 {"post_id": "1850000000000000001"}GET /v1/feed?limit=20&cursor=eyJ0IjoxNzYxNjQ0ODAwfQ  200 {"posts": [...], "next_cursor": "eyJ0IjoxNzYxNjQwMDAwfQ"}PUT /v1/posts/1850000000000000001/likes/me  204
```

The publish and read endpoints, with status codes.

The client uploads the photo straight to object storage with a short-lived signed URL, so image bytes never pass through the API servers, and then creates the post that references the upload. The feed uses *cursor pagination*: the cursor encodes the position of the last post returned, so new posts arriving at the top do not shift the next page the way `OFFSET` would. Post IDs are 64-bit and time-ordered, and they travel as strings because JavaScript cannot represent such integers exactly. A like is a `PUT` of the caller's own like, so repeating it changes nothing.

## Posts by author, the follow graph twice, and feeds as ID pairs

Posts: `posts(post_id, author_id, caption, media_keys, created_at)`, sharded by `author_id` so each author's recent posts sit together for the pull path. The follow graph `follows(follower_id, followee_id, created_at)` is stored twice, once keyed by follower to answer whom a user follows and once keyed by followee to answer who follows an author, because the read path needs the first and fan-out needs the second. Each user's precomputed feed is a list of `(post_id, author_id)` entries in a cache such as Redis, newest first and trimmed to the latest 500. The author ID is there for routing: when a post is missing from the post cache, the feed service knows which `posts` shard holds it without a lookup table or a query to every shard.

Counts live apart from posts. Likes go to `likes(post_id, user_id)` with that pair as the primary key, which makes a repeated like a no-op. The displayed count comes from a counter that is updated asynchronously and split across several keys for popular posts, because a viral post can receive thousands of likes a second.

## Build the feed from the estimates, one decision at a time

How do the estimates turn into parts? The scenario below builds the feed in seven steps, first for a product a hundredth of the size and then for the 100 million daily users of the estimates. Step through it with Next, or press Play all.

Its numbers come from a small model on top of the estimates: 10 feed opens and 0.1 posts per user a day, and 200 followers for an average post. A reader follows 300 accounts, 3 of them very large. The posts database finishes 500,000 timeline lookups a second, the feed cache 1,000,000 reads and insertions, and the fan-out workers 200,000 insertions, first come first served. Reads per open counts the reads that assemble the list of post IDs; turning the top 20 into posts is one more batched read in every design. Fan-out wait is how long a new post waits behind insertions already queued. App bytes are feed pages of 20 posts at 1 KB each, plus photos of 2 MB each while they pass through the app servers.

Building feeds on read cost 300 lookups for each open, which the posts database could finish for 1 million daily users and not for 100 million. Pushing cut an open to 1 read and moved the work to the posts, where one post to 40 million followers held the workers for 3.3 min. The hybrid kept the push for ordinary accounts and charged each open 3 more reads. Taking the photos off the app servers halved the bytes they carry.

The next section names the two paths this ends with and adds what the drawing left out: the event log between the posts database and the workers, the post cache that turns IDs into posts, and the CDN that serves the images.

## A publish path and a read path that scale separately

On the *publish path*, the client uploads the photo to object storage, and the post service writes the post row and, in the same transaction, an outbox row. A relay publishes `post_created` to a log. Fan-out workers read the author's followers in pages of 1,000 and add the post ID and author ID to each follower's cached feed list, while a media pipeline creates resized versions behind the CDN.

On the *read path*, the feed service reads the user's cached list of post and author IDs, merges in recent posts from the few very large accounts they follow, turns the top 20 entries into posts with one batched read from the post cache, reads any misses from their authors' shards, attaches like and comment counts, and returns image URLs that point at the CDN. Each part scales with its own load: fan-out workers with posting volume, the feed cache with users, the CDN with image traffic.

## Follow a post from upload to a follower’s feed

Which component does the work on each path, and which ones can fall behind without the user noticing?

Publish a photo

Open the feed

1. 1Client
2. 2Post service
3. 3Event log
4. 4Fan-out workers
5. 5Feed cache
6. 6Media pipeline

Step 1 of 6

### Client

Asks for an upload URL, then sends the photo bytes straight to object storage with that short-lived signed URL.

Previous

Next

## Deep dive: large accounts decide the fan-out strategy

Pure push makes reads cheap: one cache lookup per feed open, which a sharded cache handles easily at 58,000 a second. It makes writes depend on follower count. An author with 40 million followers creates 40 million insertions per post, minutes of worker time during which followers see the post at different moments, and most of those insertions go to people who will not open the app that day. Pure pull makes posting one write but turns every feed open into a merge across all followed accounts.

The hybrid sets a threshold, for example 1 million followers. Posts from accounts below it are pushed; posts from accounts above it stay in the author's own timeline and are merged at read time. A typical reader follows only a few accounts above the threshold, so the read path adds a handful of lookups. Twitter described this shape in its 2012 talk Timelines at Scale: about 300,000 timeline reads a second against roughly 5,000 new tweets a second on average, with home timelines held as lists in Redis.

Inactive users change the arithmetic. Skip fan-out to accounts that have not opened the app in, say, 30 days, and rebuild their feed with a pull when they return. That removes many insertions without affecting anyone who reads.

## Deep dive: ranking, counters and deleted posts

A reverse-chronological feed needs only timestamps. A *ranked feed* scores the candidates, the recent posts from the pushed list and the large-account merge, with a model of how likely this reader is to engage, then returns the top 20. Ranking reorders the same candidates, so the fan-out design still decides what can appear. It adds a scoring service and features such as the author's recent engagement to the read path, within a budget of tens of milliseconds.

Counters are a write hot spot. Updating one row for every like serializes all of a viral post's likes behind that row's lock, so throughput is limited by commit latency. Record each like as its own row for correctness, then maintain the displayed count by aggregating like events every few seconds, or by splitting the counter into several keys that are summed on read. The count a reader sees may be a few seconds old, which the requirements allow; the like itself is never lost.

Deletes and blocks travel the same paths in reverse. A deleted post remains in other users' cached lists as an ID, so hydration must drop IDs whose post no longer exists or that this reader may no longer see, rather than relying on every cached list being cleaned.

What stays true

An acknowledged post is never lost, and each feed is the reader’s pushed list merged with the recent posts of the large accounts they follow, filtered by what the reader may still see.

## The decisions and what each one costs

| Decision | Choice here | Cost | Alternative |
|---|---|---|---|
| Feed assembly | Hybrid: push below 1 million followers, pull above | Two code paths and a threshold to tune | Pure push: simpler, but large posts stall the workers |
| Feed storage | Trimmed lists of post and author IDs in a sharded cache | Rebuilding feeds after the cache is lost | Compute each feed on read: no cache, slower opens |
| Images | Direct upload to object storage, served by a CDN | Signed URLs and a media pipeline | Upload through the API: simpler, saturates servers |
| Counts | Asynchronous aggregation of like events | Counts lag by seconds | A synchronous counter: exact, a hot row per viral post |
| Pagination | An opaque cursor | No jumping to page N | `OFFSET`: skips or repeats posts as new ones arrive |

## Feed designs fail at the extremes of the follow graph

1. Fanning out every post to every follower. The issueOne post from a very large account queues tens of millions of insertions and delays everyone else’s posts. The fixPull posts from accounts above a follower threshold at read time.
2. Paginating the feed with `OFFSET`. The issueNew posts at the top shift the pages, so the reader sees duplicates or misses posts. The fixUse a cursor that encodes the last returned position.
3. Sending photo uploads through the API servers. The issueLarge uploads hold the connections and bandwidth that feed reads need. The fixUpload straight to object storage with short-lived signed URLs, and serve images through a CDN.
4. Updating a like counter row synchronously on every like. The issueA viral post serializes thousands of writes on one row. The fixStore likes as rows and aggregate counts asynchronously or across split counters.
5. Trusting cached feed lists after deletes and blocks. The issueA deleted post or a blocked author still appears from a stale list. The fixFilter IDs during hydration against current posts and the reader’s blocks.

## Related topics and practice

### Related topics

- [Fan-out on write and read →](https://whitebox.ac/system-design/concepts/fan-out)Push, pull and hybrid feeds, simulated post by post.
- [High-level design method →](https://whitebox.ac/system-design/concepts/hld-method)The order this case study follows, from requirements to failure cases.
- [Transactional outbox →](https://whitebox.ac/system-design/concepts/transactional-outbox)Saving a post and its event together, so no post misses its fan-out.
- [Caching strategies →](https://whitebox.ac/system-design/concepts/caching)Feed lists and the post cache, and what happens when they are lost.
- [CDNs and edge caching →](https://whitebox.ac/system-design/concepts/cdn)Long-lived, content-addressed image URLs at the edge.

## Further reading

- [infoq.com Timelines at Scale (QCon 2012) Twitter’s talk on fan-out, Redis timelines and large accounts. infoq.com (opens in a new tab)](https://www.infoq.com/presentations/Twitter-Timeline-Scalability/)
- [usenix.org TAO: Facebook’s distributed data store for the social graph How Facebook serves social-graph reads at very high rates, USENIX ATC 2013. usenix.org (opens in a new tab)](https://www.usenix.org/conference/atc13/technical-sessions/presentation/bronson)

Read

Previous lesson:Transactional outbox

Next lesson:Change data capture

0

## Comments

No comments yet.

Post

## On this page

1. [The design question](https://whitebox.ac/system-design/concepts/news-feed#concept)
2. [Requirements](https://whitebox.ac/system-design/concepts/news-feed#requirements)
3. [Estimates](https://whitebox.ac/system-design/concepts/news-feed#estimates)
4. [API](https://whitebox.ac/system-design/concepts/news-feed#api)
5. [Data model](https://whitebox.ac/system-design/concepts/news-feed#data-model)
6. [Build the design](https://whitebox.ac/system-design/concepts/news-feed#build-up)
7. [High-level design](https://whitebox.ac/system-design/concepts/news-feed#high-level)
8. [Follow both paths](https://whitebox.ac/system-design/concepts/news-feed#paths)
9. [Push, pull or hybrid](https://whitebox.ac/system-design/concepts/news-feed#fan-out)
10. [Ranking and counters](https://whitebox.ac/system-design/concepts/news-feed#ranking)
11. [What stays true](https://whitebox.ac/system-design/concepts/news-feed#invariant)
12. [Tradeoffs](https://whitebox.ac/system-design/concepts/news-feed#tradeoffs)
13. [Common mistakes](https://whitebox.ac/system-design/concepts/news-feed#mistakes)
14. [Related topics and practice](https://whitebox.ac/system-design/concepts/news-feed#see-also)
15. [Further reading](https://whitebox.ac/system-design/concepts/news-feed#reading)
