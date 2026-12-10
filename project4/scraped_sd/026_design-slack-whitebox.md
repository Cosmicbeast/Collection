# Design Slack | WhiteBox

Source: https://whitebox.ac/problems/slack

---

Description

Sample design

Submissions

Solvers

1

# Design Slack

Hard 5

Source: Exponent

Real-Time

WebSockets

OpenAI

+1

Interviewed at **OpenAI**? Share your experience, earn coins.

Statement

Design the backend for a team chat product like Slack. Companies get a workspace with channels, people post messages and reply in threads, and everyone in a channel sees new messages live.

Requirements

Functional:

- Post messages to channels and to threads under a message, with edits and deletes.
- Deliver new messages live to every member who has the channel open, on every device.
- Show unread counts per channel, and keep history scrollable back to the start.
- Search messages in channels you belong to.

Non-functional:

- A posted message appears for online members within 500 ms at p99.
- Messages in a channel show in the same order for everyone.
- A member of one workspace never sees another workspace's messages, including in search.
- Large channels (50,000 members) must not slow down small ones.

Scale

- 20 million daily users across 500,000 workspaces, 8 million connected at peak.
- 2 billion messages a day, 25,000 per second at peak.
- Most channels have under 50 members; a few have 50,000.

Out of scope

Calls, file uploads, bots and app integrations.

Accepted

1

/1

Acceptance

100%

Next up

Design WhatsApp

Similar problem

Hard 5

Design Uber

Similar problem

Hard 5

Design Google Docs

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
