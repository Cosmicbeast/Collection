# Fan-out on write and read: System design concepts | WhiteBox

Source: https://whitebox.ac/system-design/concepts/fan-out

---

System Design

23 of 63 lessons read

· 230 XP

37%

Distributed

Performance

Overview

Curriculum

1. 1  Foundations   8/8
2. 2  Data   9/11
3. 3  Messaging and streams   5/11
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

Lesson 5 of 11

# Fan-out on write and read

Build a news feed by pushing posts to followers, pulling at read time, or mixing both for celebrities.

1,804 words · 9 min read   Ultra Premium Useful background: [Pub/sub and logs](https://whitebox.ac/system-design/concepts/pub-sub)

## Fan-out distributes one update to many destinations

*Fan-out* turns one source update into work for many recipients. In a social feed, a new post may need to appear for every follower. The design can prepare those feed entries when the author posts, assemble them when a reader opens the app, or combine the two approaches.

Imagine a photo app with a feed of recent posts from followed accounts. Asha has 300 followers. Preparing an entry for each follower costs 300 feed-list writes. Mira has 40 million followers, so the same action costs 40 million writes. At an illustrative aggregate throughput of one million entries a second, preparing Mira’s post takes at least 40 seconds, before queue delays or retries.

The feed is a join between the accounts a reader follows and those accounts’ posts, followed by ordering or ranking. Moving that join from read time to write time changes who pays for it and when. It also changes which failure is expensive: a popular author posting, or a reader following many active accounts.

Input

Mira posts; 40,000,000 followers; workers write 1,000,000 feed entries a second

Output

push: 40,000,000 writes, the last follower has it after 40 s; pull: 1 write, and each feed open reads Mira's recent posts

## Follow one app from pull to push to a hybrid

Should the work of building a feed be done when a post is written, or when a feed is opened? The scenario below takes one photo app through pull, push and a mix of the two, in five steps. Step through it with Next, or press Play all.

Its numbers come from a small model of a large app's day: a billion feed opens and 50 million ordinary posts, which is 11,574 opens and 579 posts a second. A reader follows 200 accounts, 3 of them stars, and an ordinary account has 200 followers. The post store answers 500,000 reads a second and the fan-out workers do 1,000,000 list writes a second. A fan-out job takes 1 second on an idle fleet, and longer as the fleet fills: that time divided by (1 - load). A feed open's reads are the prepared lists and the accounts' recent posts it consults, as the simulator further down counts them; fetching the posts it then shows, by id, is the same in every design and is left out.

Pull cost one write per post and 200 reads every time a feed was opened, which at a billion opens a day came to about 2.3 million reads a second. Push turned each open into 1 read and each ordinary post into 200 writes, and then one post to 40,000,000 followers held the workers for 40 seconds. The hybrid kept push for ordinary accounts and pull for stars: 4 reads an open, and a star's post is 1 write.

The next section takes the two paths apart, and the simulator after it counts the same costs for single actions and for a whole day.

## Run the join when posting or when reading

Fan-out on write, also called push, materializes the join. The app saves Asha’s post once and queues a fan-out job. Workers fetch follower IDs and add the post ID to each follower’s capped feed list. When Ravi opens the app, the feed service reads Ravi’s prepared IDs and batch-fetches the corresponding post bodies. A stored feed entry is a reference, so editing a post need not update hundreds of copies of its body.

This design spends work even for followers who never read the post. It also makes delivery asynchronous: Ravi may open the app while the fan-out job is still running. The application needs a freshness target and monitoring for fan-out delay. Persist the post before publishing its job, and make each insertion safe to retry, for example with a unique recipient-and-post key.

Fan-out on read, also called pull, stores the author’s post once without updating follower lists. When Ravi opens his feed, the service fetches recent candidates from the accounts he follows and merges them. Following 2,000 accounts creates 2,000 logical sources to consult, although batching, caching and parallel requests can reduce the number of network round trips. The aggregate work and the chance of a slow source remain higher than a single prepared-list read.

Compare costs using actual read and write behavior. Pushing a post to 300 active readers can be cheap when those readers open the app repeatedly. Pushing it to 40 million mostly inactive followers can waste substantial work. Pull avoids those unused copies but repeats candidate retrieval on each feed open. The right threshold depends on follower activity, posting frequency and the cache hit rate, rather than follower count alone.

## Post as a small account and as a star

Where does each design spend its work: when Asha posts, when Mira posts, or when Ravi opens his feed? Compare push, pull and the hybrid on the same three actions, then on a full day of traffic.

Push on write

Pull on read

Hybrid: pull stars only

Asha posts (300 followers)

Mira posts (40 million followers)

Ravi opens his feed (follows 180 accounts and 2 stars)

Post as Asha or Mira, or open Ravi's feed.

1. 
2. 
3. 
4. 
5. 
6. 
7. 
8. 
9. 
10. 
11. 
12. 
13. 
14. 
15. 
16. 
17. 
18. 
19. 
20. 
21. 
22. 
23. 
24. 
25. 
26. 
27. 
28. 
29. 
30. 
31. 
32. 
33. 
34. 
35. 
36. 
37. 
38. 
39. 
40. 
41. 
42. 
43. 
44. 
45. 
46. 
47. 
48. 
49. 
50. 
51. 
52. 
53. 
54. 
55. 
56. 
57. 
58. 
59. 
60. 
61. 
62. 
63. 
64. 
65. 
66. 
67. 
68. 
69. 
70. 
71. 
72. 
73. 
74. 
75. 
76. 
77. 
78. 
79. 
80. 
81. 
82. 
83. 
84. 
85. 
86. 
87. 
88. 
89. 
90. 
91. 
92. 
93. 
94. 
95. 
96. 
97. 
98. 
99. 
100. 

Feed inserts

·

Last follower has it after

·

Reads to build the feed

·

Pick a design, then post or open a feed. The cells show where the work lands.

| Design | Feed inserts a day | Reads a day |
|---|---|---|
| Push on write | 15 billion173,611 a second | 1 billion11,574 a second |
| Pull on read | 00 a second | 200 billion2.3 million a second |
| Hybrid: pull stars only | 10 billion115,741 a second | 4 billion46,296 a second |

The fan-out workers here write 1 million feed entries a second between them.

Ravi follows 180 ordinary accounts and 2 stars. Push makes his feed a single read, but Mira's post costs 40 million writes and 40 seconds of worker time. Pull makes every post a single write, and every feed open costs 182 reads. The hybrid pushes Asha's post (300 writes) and skips Mira's; Ravi's feed is his own list plus the recent posts of his 2 stars, 3 reads in all.

The day model has 50 million ordinary posts with 200 followers each, 500 star posts with 10 million followers each, and a billion feed opens by readers who follow 197 ordinary accounts and 3 stars on average. Push spends 15 billion feed writes to keep each open at one read. Pull saves those writes and does 200 billion reads instead, about 2.3 million a second. The hybrid cuts the writes by a third, because star posts cost no fan-out, and needs 4 reads per open: the prepared list and 3 star timelines.

## Where each design pays

|  | Push | Pull | Hybrid |
|---|---|---|---|
| Cost of a post | one write per follower | one write | one write per follower, for accounts under the threshold |
| Cost of opening a feed | one list read | one read per followed account | one list read, plus one per followed star |
| Time until followers see it | seconds; minutes for huge accounts | their next open | their next open for stars, seconds for the rest |
| Storage | a feed list per user | author post lists and the follow graph | a feed list per user |
| Worst case | a star posts | a reader follows thousands of accounts | a reader follows hundreds of stars |

## Push for most accounts, pull for the few big ones

A hybrid uses push for authors whose fan-out cost is manageable and pull for very large accounts. Suppose Ravi follows 180 ordinary accounts and two stars. His prepared feed already contains the ordinary posts. Opening it adds recent posts from the two stars, then merges and deduplicates the candidates: three sources in all, the prepared list and two star timelines.

A threshold such as 100,000 followers is a starting policy to measure. An account with frequent posts and inactive followers may be expensive below it; a quiet account with active readers may be economical above it. Changing an author between push and pull needs a transition plan. Otherwise posts already in prepared lists can appear twice, or posts published during the switch can be omitted. Deduplicate by post ID and overlap the candidate sources during migration.

Large fan-outs should be resumable batches. Record which follower ranges were scheduled, use stable job IDs and bound concurrency so one author cannot occupy every worker. Push only to recently active recipients if the product permits rebuilding an inactive user’s feed on return. Cap prepared lists to control storage, and retrieve older posts from durable source data when the user scrolls beyond them.

Feed correctness also includes deletion and access control. A queued fan-out can finish after a user unfollows or an author deletes a post. Filter candidates against the current visibility rules before rendering, and use removal events or background cleanup to reduce stale references. A cached feed ID must not grant access to content the reader is no longer allowed to see.

For a ranked feed, these paths gather candidates. A ranking model then scores the candidates at read time, potentially using newer signals than those available when the post was written. Keep candidate availability separate from ranking quality: a model cannot select a relevant post that every candidate path omitted.

What stays true

A feed must retrieve eligible candidates from every author source its policy supports. Push precomputes recipient references; pull retrieves author posts on demand; a hybrid must merge both without omissions or duplicate posts.

## Feed designs that break on popular accounts

1. Pushing a star's posts like everyone else's. The issueOne post from a 40-million-follower account occupies the fan-out workers for 40 seconds, and every ordinary post queued behind it is late as well. The fixPull accounts above a follower threshold, and split large fan-outs into batches across many workers.
2. Pulling for every reader at scale. The issueA billion feed opens a day, each reading 200 followed accounts, is 200 billion reads, about 2.3 million a second. The fixPrecompute feeds with push for ordinary accounts and keep pull for the few large ones.
3. Pushing to followers who no longer use the app. The issueIf 60% of a star's followers have not opened the app in a month, 60% of the writes for each post are never read. The fixPush only to recently active users, and rebuild a returning user's feed with a pull.
4. Copying whole posts into every feed list. The issueA post that is edited or deleted stays wrong in millions of copies, and the lists take hundreds of times more memory. The fixStore post ids in feed lists, and fetch post bodies by id from a cache when the feed opens.

## Fan-out in feeds, notifications and chat

### Related topics

- [Message queues →](https://whitebox.ac/system-design/concepts/queues)Fan-out workers drain a queue of new posts.
- [Caching strategies →](https://whitebox.ac/system-design/concepts/caching)Feed lists and stars' recent posts are served from cache.
- [Sharding →](https://whitebox.ac/system-design/concepts/sharding)Feed lists are sharded by user, and star accounts are the hot keys.
- [Pub/sub and logs →](https://whitebox.ac/system-design/concepts/pub-sub)A topic delivers one event to many subscribers, the same fan-out at the service level.
- [Real-time delivery →](https://whitebox.ac/system-design/concepts/real-time-delivery)Pushing a new post to followers who have the app open right now.

## Further reading

- [infoq.com Raffi Krikorian: Timelines at Scale A Twitter engineer’s account of its timeline architecture at QCon San Francisco 2012, including precomputed timelines and the cost of fanning out tweets. infoq.com (opens in a new tab)](https://www.infoq.com/presentations/Twitter-Timeline-Scalability/)
- [redis.io Redis: Capped lists with LTRIM The list operations behind a capped, precomputed sequence of feed IDs. redis.io (opens in a new tab)](https://redis.io/docs/latest/commands/ltrim/)
- [doi.org Silberstein et al.: Feeding Frenzy (SIGMOD 2010) The paper behind the hybrid: push or pull for each producer and consumer pair, chosen from the ratio of posting rate to reading rate. doi.org (opens in a new tab)](https://doi.org/10.1145/1807167.1807257)

Read

Previous lesson:Delivery semantics

Next lesson:Idempotency keys

0

## Comments

No comments yet.

Post

## On this page

1. [Fan-out](https://whitebox.ac/system-design/concepts/fan-out#problem)
2. [One app, three feed designs](https://whitebox.ac/system-design/concepts/fan-out#pull-push-hybrid)
3. [Push and pull](https://whitebox.ac/system-design/concepts/fan-out#push-pull)
4. [Post and read](https://whitebox.ac/system-design/concepts/fan-out#simulator)
5. [Push, pull, hybrid](https://whitebox.ac/system-design/concepts/fan-out#compare)
6. [The hybrid in practice](https://whitebox.ac/system-design/concepts/fan-out#hybrid)
7. [What stays true](https://whitebox.ac/system-design/concepts/fan-out#invariant)
8. [Common mistakes](https://whitebox.ac/system-design/concepts/fan-out#mistakes)
9. [Related topics and practice](https://whitebox.ac/system-design/concepts/fan-out#see-also)
10. [Further reading](https://whitebox.ac/system-design/concepts/fan-out#reading)
