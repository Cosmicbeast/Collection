# Design a URL Shortener | WhiteBox

Source: https://whitebox.ac/problems/url-shortener

---

Description

Sample design

Submissions

Solvers

6

# Design a URL Shortener

Easy+ 2

Read-Heavy

Caching

Sharding

Statement

Design a URL shortener: it turns long links into short codes and serves the redirect at very high volume.

Requirements

Functional:

- Create a short code for a submitted URL and return the full short link.
- Redirect a visitor from the short code to the destination.
- Support user-chosen custom aliases in the same namespace as generated codes.
- Support an optional expiry date, after which the link stops resolving.
- Report per-link click analytics: total clicks, clicks over time, coarse geography, and referrer.

Non-functional:

- Redirects are the product. They stay fast and available even while the create path or the analytics pipeline is degraded.
- A code is never reused and never resolves to the wrong destination.
- Analytics may lag by a minute. Redirects may not lag at all.

Scale

- 5M new links per day, about 58 writes/sec average and 200/sec at peak.
- 2B redirects per day, about 23k reads/sec average and 70k/sec at peak, so the read to write ratio is roughly 400:1.
- Destination URLs average 120 bytes and are capped at 2KB.
- Mapping rows grow about 0.9TB per year. Click events, stored raw, grow about 400GB per day.
- Target p99 of 50ms for a redirect measured at the edge, and 200ms for link creation.
- One link can take 30% of all traffic for several hours when it lands on a large social feed.

Out of scope

Account signup and billing, the dashboard front end, QR image rendering, and malware scanning beyond a blocklist lookup.

Accepted

6

/95

Acceptance

6%

Next up

Design Search Autocomplete

Similar problem

Normal 3

Design Twitter's Home Timeline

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
