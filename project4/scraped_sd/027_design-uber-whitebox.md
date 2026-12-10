# Design Uber | WhiteBox

Source: https://whitebox.ac/problems/uber

---

Description

Sample design

Submissions

Solvers

1

# Design Uber

Hard 5

Streaming

Real-Time

WebSockets

Statement

Design the ride matching backbone for a ride hailing service: drivers stream their location while online, a rider requests a ride, the system picks a nearby driver, and both sides watch the trip until dropoff.

Requirements

Functional:

- Drivers publish a location fix every few seconds while online.
- A rider requests a ride from a pickup point and gets either a matched driver or a clear "no supply" answer.
- The chosen driver is offered the trip and can accept or decline; a decline or a timeout re-matches the rider.
- Rider and driver both see live position and an updated arrival estimate until the trip ends.
- Completed trips are durable: route, timestamps, and the inputs a fare would be computed from.

Non-functional:

- p95 from ride request to driver offer under 2 seconds, p99 under 5.
- A driver is never on two active trips at once.
- The rider's map is never more than 5 seconds stale.
- Losing an occasional location sample is acceptable; losing trip state is not.

Scale

- 8M rider DAU, 900k drivers online at peak, 25M trips per day.
- Location ingest: 900k drivers on a 4 second interval, about 225k writes/sec, 120 byte payloads.
- Ride requests: about 290/sec average, 900/sec at peak.
- 400k concurrent trips at peak, each pushing one position update per second to the rider.
- Trip records about 2 KB each, so roughly 50 GB/day of durable trip data.

Out of scope

Payments and driver payouts, surge pricing, fraud review, driver onboarding, and the map routing engine itself (treat routing and travel time as an external service you call).

Accepted

1

/1

Acceptance

100%

Next up

Design WhatsApp

Similar problem

Hard 5

Design Google Docs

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
