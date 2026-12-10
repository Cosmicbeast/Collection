# Design Twitter's Home Timeline | WhiteBox

Source: https://whitebox.ac/problems/twitter-home-timeline

---

Description

Sample design

Submissions

Solvers

1

# Design Twitter's Home Timeline

Normal+ 4

Fan-out

Caching

Social & Feeds

Statement

Design the home timeline for a Twitter/X-style social network.

Requirements

Functional:

- Users follow and unfollow other accounts.
- Users publish short text posts, optionally with one attached image.
- Users open a home timeline of recent posts from the accounts they follow, newest first, paginated.
- A post from a normal account should reach its followers' timelines within a few seconds.

Non-functional:

- Timeline read latency p99 under 200 ms server side.
- 99.95 percent availability on the read path. A slightly stale timeline beats an error.
- Ordering is strictly reverse chronological. There is no ranking model yet.

Scale

- 300M registered accounts, 150M daily actives.
- 45M posts per day, about 520 writes/sec average and 1.6k/sec at peak.
- 1.2B timeline reads per day, about 14k reads/sec average and 40k/sec at peak.
- The median account follows 200 others. The largest accounts are followed by 10M to 100M people.
- Text payload averages 300 bytes. Roughly 10 percent of posts carry a 500 KB image.
- Growth of about 8 TB per year in post rows and 800 TB per year in media.

Out of scope

Direct messages, notifications, search, trending topics, ads, moderation tooling, and ML ranking.

Accepted

1

/1

Acceptance

100%

Next up

Design WhatsApp

Similar problem

Hard 5

Design Slack

Similar problem

Hard 5

Design Uber

Similar problem

Hard 5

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
