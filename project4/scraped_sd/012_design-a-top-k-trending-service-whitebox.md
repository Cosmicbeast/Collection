# Design a Top K Trending Service | WhiteBox

Source: https://whitebox.ac/problems/top-k-trending

---

Description

Sample design

Submissions

Solvers

1

# Design a Top K Trending Service

Normal+ 4

Data Pipelines

Streaming

TikTok

+1

Interviewed at **TikTok**? Share your experience, earn coins.

Statement

Design the service behind a "trending now" widget: the ten most searched terms right now over the last 5 minutes, the last hour, and the last 24 hours, for a global search engine.

Requirements

Functional: publish a ranked top ten per window; expose one global list plus a per country list; show the count next to each term and how its rank moved since the previous publish; keep 7 days of published lists for debugging.

Non-functional: the 5 minute list may lag real time by at most 10 seconds; ranking must be correct for the head, meaning two terms whose volumes differ by more than 1 percent are never swapped, and displayed counts are within 1 percent of truth; read p99 under 100 ms; the pipeline must survive an aggregator node loss without republishing a wrong list.

Scale

400M daily active users, about 6 searches each, so 2.4B search events per day: roughly 28k events/s average and 83k/s at peak. An event is about 120 bytes on the wire (normalized term, event time, country, device class, salted user hash). Roughly 250M distinct terms per day, dominated by a near unique long tail. The widget renders about 50k times/s, but there are only 3 windows times 250 countries of distinct answers. Retain raw events 7 days.

Out of scope

Search itself (indexing, ranking, autocomplete), fighting query spam in the search corpus, personalization of the list per user, and the front end.

Accepted

1

/1

Acceptance

100%

Next up

Design TikTok's For You Feed

Similar problem

Harder 6

Design a Web Crawler

Similar problem

Normal+ 4

Design Netflix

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
