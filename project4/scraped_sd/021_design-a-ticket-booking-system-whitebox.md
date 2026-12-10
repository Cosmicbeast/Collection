# Design a Ticket Booking System | WhiteBox

Source: https://whitebox.ac/problems/ticket-booking-system

---

Description

Sample design

Submissions

Solvers

1

# Design a Ticket Booking System

Hard 5

Consistency

Real-Time

TikTok

+1

Interviewed at **TikTok**? Share your experience, earn coins.

Statement

Design the seat reservation system for a Ticketmaster style flash sale: one stadium show, 50,000 seats, and roughly 2 million people hitting the sale the second it opens.

Requirements

Functional:

- Browse a live seat map and see which seats are already taken.
- Pick specific seats or ask for best available, then receive an exclusive hold.
- Pay inside the hold window and get a confirmed ticket.
- Release the seats automatically when the user does not pay in time.

Non-functional:

- No double booking. A seat is sold at most once, including during a failover.
- An admitted user gets a hold decision in under 300 ms at p99.
- The sale stays fair and legible to the 2 million people who are waiting.
- Payment runs through a third party processor that can take 30 seconds and can fail.

Scale

- 2,000,000 users arrive over about 5 minutes, roughly 60% of them inside the first 60 seconds.
- Peak edge arrivals near 20,000 per second. Unthrottled, that is 60,000 to 100,000 API req/s.
- 50,000 seats with an 8 minute hold window, so useful hold throughput is in the hundreds per second, not the tens of thousands.
- Seat map payload is about 2 MB raw for 50,000 seats, near 300 KB compressed.
- Hold, order, and audit data for one event stays under 1 GB, so storage is not the constraint.
- Targets: p99 hold latency 300 ms, seat map staleness budget 2 seconds.

Out of scope

Ticket transfer and resale, dynamic pricing, fraud scoring, the mobile client itself, and the venue box office integration.

Accepted

1

/1

Acceptance

100%

Next up

Design Google Docs

Similar problem

Harder 6

Design WhatsApp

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
