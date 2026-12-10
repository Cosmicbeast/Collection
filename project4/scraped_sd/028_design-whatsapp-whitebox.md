# Design WhatsApp | WhiteBox

Source: https://whitebox.ac/problems/whatsapp

---

Description

Sample design

Submissions

Solvers

1

# Design WhatsApp

Hard 5

Source: PracHub

Real-Time

WebSockets

Anthropic

+1

Interviewed at **Anthropic**? Share your experience, earn coins.

Statement

Design the messaging backend for a WhatsApp-style app: 1:1 chat, group chat, delivery and read receipts, offline delivery, and end-to-end encryption.

Requirements

Functional:

- Text and media messages in 1:1 threads and groups of up to 1024 members.
- Per-recipient delivery and read receipts, aggregated per message for the sender.
- An offline recipient receives every message exactly once on reconnect, in a stable order.
- A user may link up to 4 devices, and every device receives every message.
- End-to-end encrypted: the server never holds plaintext or content keys, so it cannot inspect, dedupe by content, or re-encrypt a message.

Non-functional:

- p50 send to delivered under 150 ms in-region, p99 under 500 ms.
- No visible duplicates and no silent loss.
- Losing an entire connection gateway node must not drop or reorder messages.

Scale

- 300M DAU, about 2 linked devices each, 60M concurrent connections at peak.
- 40B messages sent per day: roughly 460k/s average, 1.4M/s peak.
- Average text envelope 1 KB (ciphertext plus routing metadata). 5% of messages carry media averaging 200 KB.
- Average fanout is 3.5 recipient devices per message, so about 1.6M delivery events/s and roughly twice that again in receipt events.
- Media retained 14 days; undelivered messages retained 30 days, then dropped.

Out of scope

Voice and video calling, status and stories, payments, spam classification, encrypted cloud backup, and client UI.

Accepted

1

/1

Acceptance

100%

Next up

Design Google Docs

Similar problem

Harder 6

Design an AI Coding Agent

Similar problem

Harder 6

Design ChatGPT's Inference Service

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
