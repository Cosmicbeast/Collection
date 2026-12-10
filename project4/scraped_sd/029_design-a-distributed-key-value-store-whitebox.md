# Design a Distributed Key-Value Store | WhiteBox

Source: https://whitebox.ac/problems/distributed-key-value-store

---

Description

Sample design

Submissions

Solvers

1

# Design a Distributed Key-Value Store

Harder 6

Consistency

Sharding

TikTok

+1

Interviewed at **TikTok**? Share your experience, earn coins.

Statement

Design a distributed key-value store that other teams use as their database. Clients put and get values by key; the store spreads data across many machines and keeps working when some of them fail.

Requirements

Functional:

- `put(key, value)`, `get(key)`, and `delete(key)`, with values up to 1 MB.
- Let each client choose consistency per request: fast and possibly stale, or strongly consistent.
- Add and remove machines without downtime.

Non-functional:

- Single digit millisecond latency at p99 for gets and puts within a region.
- Survive the loss of any one machine, and of a whole availability zone, without losing acknowledged writes.
- Keep working for writes during a network partition, with a clear rule for resolving conflicts.

Scale

- 100 TB of data, 1 KB average value.
- 2 million reads and 500,000 writes per second at peak.
- 300 storage nodes in 3 availability zones.

Out of scope

Secondary indexes, transactions across keys, and cross-region replication.

Accepted

1

/1

Acceptance

100%

Next up

Design Google Docs

Similar problem

Harder 6

Design Search Over a Billion Documents

Similar problem

Harder 6

Design an AI Coding Agent

Similar problem

Harder 6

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
