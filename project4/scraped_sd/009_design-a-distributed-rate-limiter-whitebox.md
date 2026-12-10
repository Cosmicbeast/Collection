# Design a Distributed Rate Limiter | WhiteBox

Source: https://whitebox.ac/problems/distributed-rate-limiter

---

Description

Sample design

Submissions

Solvers

1

# Design a Distributed Rate Limiter

Normal+ 4

Source: PracHub

Consistency

Rate Limiting

Anthropic

+1

Interviewed at **Anthropic**? Share your experience, earn coins.

Statement

Design the rate limiter for a public API that runs on hundreds of servers in three regions. Each API key gets limits like 1,000 requests per minute and 100,000 tokens per minute, and the limit has to hold across every server, not per server.

Requirements

Functional:

- Enforce per-key limits on requests per minute and tokens per minute. Different plans have different limits.
- Tell callers how much they have left and when to retry (headers and a 429 with Retry-After).
- Let support raise or lower a key's limit and have it apply within a minute.
- Count tokens after the response, since output length is not known up front.

Non-functional:

- The check adds under 2 ms at p99 to a request.
- A key cannot get more than about 10% over its limit by spreading traffic across servers or regions.
- If the limiter's store is down, the API keeps serving rather than failing every request.

Scale

- 500 API servers across 3 regions, 200,000 requests per second at peak.
- 2 million active keys; the top 100 keys send 40% of traffic.
- Token counts per request range from 100 to 200,000.

Out of scope

Billing, abuse detection, and the API's own business logic.

Accepted

1

/2

Acceptance

50%

Next up

Design a Payment System

Similar problem

Hard 5

Design a Distributed Key-Value Store

Similar problem

Harder 6

Design a Web Crawler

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
