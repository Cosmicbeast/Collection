# Design a Web Crawler | WhiteBox

Source: https://whitebox.ac/problems/web-crawler

---

Description

Sample design

Submissions

Solvers

1

# Design a Web Crawler

Normal+ 4

Source: 1point3acres

Data Pipelines

Rate Limiting

Anthropic

Interviewed at **Anthropic**? Share your experience, earn coins.

Statement

Design a web crawler that keeps a search index supplied with fresh copies of the public web.

Requirements

Functional

- Fetch pages from operator-supplied seeds and from links discovered while crawling.
- Obey robots.txt and the crawl delay directive, and never take a small origin down.
- Detect exact and near-duplicate pages so the index stores one copy of content that appears under many URLs.
- Prioritize recrawl: a news homepage matters more than a decade-old forum thread.
- Emit fetched documents to an indexing pipeline.

Non-functional

- Politeness is a hard constraint, throughput is a soft one.
- No single slow or hostile host may stall the crawl.
- A fetcher machine dying must not lose queued work.

Scale

- 20B known URLs across 250M registrable domains.
- 1B pages fetched per day: 1e9 / 86,400 is about 11.6k fetches/s average, plan for 20k/s peak.
- Median page 110 KB of HTML, about 30 KB gzipped on the wire.
- About 40 outlinks per page, so roughly 40B link events per day to deduplicate.
- Raw content storage grows about 30 TB/day.
- Default politeness: one request per host per 2 seconds, honoring an advertised crawl delay up to 30 s.
- Freshness target: a URL marked high priority is fetched within 5 minutes of becoming due, and p95 of fetched documents reach the index within 2 minutes.

Out of scope

Ranking and relevance scoring, the user-facing query path, JavaScript rendering (assume a separate headless renderer service), and the legal takedown workflow.

Accepted

1

/1

Acceptance

100%

Next up

Design an LLM Gateway

Similar problem

Hard 5

Design a GPU Scheduler for Video Generation

Similar problem

Hard 5

Design Twitter's Home Timeline

Similar problem

Normal+ 4

System design

Submit

6,117

![Profile](https://img.clerk.com/eyJ0eXBlIjoicHJveHkiLCJzcmMiOiJodHRwczovL2ltYWdlcy5jbGVyay5kZXYvb2F1dGhfZ2l0aHViL2ltZ18zSHAzRnczRmh5OUxGMDRMc09Hd2ZGTFhzd1gifQ)

Components

Board

Scale

Notes

0 components · 0 connections

#### Clients and edge

- Web client
- Mobile client
- DNS
- CDN
- Load balancer
- API gateway
- Rate limiter
- Realtime gateway

#### Compute

- Service
- Auth service
- Worker or cron
- Serverless function
- External API

#### Data

- SQL database
- NoSQL or key-value
- Cache
- Object storage
- Search index
- Data warehouse

#### Messaging

- Message queue
- Event stream
- Notification service

#### Infrastructure and groups

- Region
- VPC
- Availability zone
- Monitoring

#### Notes

- Note

Click to add, or drag onto the board.

Start the design

Add a component from the library, drag between the dots on its sides to connect, and double-click anywhere for a note.

Select

V

Hand

H

Connect

C

Note

T

Boundary

G

Undo

Ctrl Z

Redo

Ctrl Shift Z

Zoom out

-

100%

Reset to 100%

Shift 0

Zoom in

+

Fit the board

Shift 1

Download or open

The board is empty.

Feedback

Tsuki

Pro
