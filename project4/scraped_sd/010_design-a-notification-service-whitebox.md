# Design a Notification Service | WhiteBox

Source: https://whitebox.ac/problems/notification-service

---

Description

Sample design

Submissions

Solvers

1

# Design a Notification Service

Normal+ 4

Consistency

Real-Time

TikTok

+1

Interviewed at **TikTok**? Share your experience, earn coins.

Statement

Design the notification system for a large consumer app. Other services ask it to tell a user something (a new follower, a message, a price drop), and it delivers by push notification, email, or SMS according to the user's preferences.

Requirements

Functional:

- Accept notification requests from internal services, for one user or for a large audience.
- Respect each user's preferences per type and channel, and quiet hours in their timezone.
- Deliver through push (APNs and FCM), email, and SMS providers.
- Group bursts ("12 people liked your post") instead of sending 12 notifications.
- Track delivery and opens.

Non-functional:

- A single user notification is delivered within 10 seconds at p99.
- Never send the same notification twice, even when a caller retries.
- A slow or failing provider does not delay the other channels.
- A broadcast to 50 million users finishes within 1 hour without hurting single sends.

Scale

- 200 million users, 1 billion notifications a day.
- Peaks of 50,000 per second, plus a few large broadcasts a day.

Out of scope

Choosing what to notify about, message copy, and provider account setup.

Accepted

1

/1

Acceptance

100%

Next up

Design WhatsApp

Similar problem

Hard 5

Design a Ticket Booking System

Similar problem

Hard 5

Design Slack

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
