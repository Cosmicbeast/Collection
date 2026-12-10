# Design TikTok's For You Feed | WhiteBox

Source: https://whitebox.ac/problems/tiktok-for-you-feed

---

Description

Sample design

Submissions

Solvers

1

# Design TikTok's For You Feed

Harder 6

Source: Hello Interview

Streaming

Ranking

TikTok

+1

Interviewed at **TikTok**? Share your experience, earn coins.

Statement

Design the For You feed of a short-video app. Every time a user swipes, the next video should be one they are likely to watch to the end, chosen from hundreds of millions of videos, and the feed should react to what they just watched within minutes.

Requirements

Functional:

- Serve a personalized, endless feed of short videos, a few at a time, as the user swipes.
- Learn from what the user does: watch time, replays, likes, shares, follows, and quick skips.
- Show new videos from new creators, not only what is already popular.
- Never show a video the user has already seen in the last 30 days, or one that was removed.

Non-functional:

- The next page of videos is ready within 200 ms at p99, so swiping never stalls.
- A strong signal (watching three cooking videos in a row) changes the feed within 5 minutes.
- Model updates roll out safely: a worse model can be caught and rolled back before it reaches everyone.

Scale

- 1 billion monthly users, 400 million daily; 150,000 feed requests per second at peak.
- 500 million videos available to recommend, 30 million new uploads a day.
- 50 billion interaction events a day.

Out of scope

Video upload and transcoding, ads, and content moderation.

Accepted

1

/4

Acceptance

25%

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
