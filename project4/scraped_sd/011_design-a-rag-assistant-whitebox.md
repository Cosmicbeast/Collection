# Design a RAG Assistant | WhiteBox

Source: https://whitebox.ac/problems/rag-assistant

---

Description

Sample design

Submissions

Solvers

1

# Design a RAG Assistant

Normal+ 4

AI Products

Search

Access Control

Statement

Design a retrieval-augmented assistant over a large enterprise's internal documents. An employee asks a question in natural language and gets an answer grounded in documents they are allowed to see, with citations they can click.

Functional requirements

Ingest documents from wikis, ticket systems, and file shares. Answer a question with a streamed response and inline citations. Never surface content the asker lacks permission to read. Reflect an edited or newly restricted document quickly. Let a user follow up in the same conversation.

Non-functional requirements

A permission change must take effect within 60 seconds; this is a security requirement, not a freshness nicety. A content edit should be answerable within 5 minutes. p95 time to first token under 3 seconds. The answer must be traceable to the exact passages that produced it.

Scale

50 million documents averaging 8KB, growing by 400,000 per day. 120,000 employees, 90,000 questions per day with a sharp weekday-morning peak of 12 questions per second. A document averages 6 chunks, so roughly 300 million vectors. Permission groups per document average 14, and a group can hold 20,000 people.

Out of scope

The chat UI, model fine-tuning, and connector authentication to each source system.

Accepted

1

/1

Acceptance

100%

Next up

Design Permission-Aware Enterprise Search

Similar problem

Hard 5

Design an AI Coding Agent

Similar problem

Harder 6

Design Search Over a Billion Documents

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
