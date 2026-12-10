# Design Permission-Aware Enterprise Search | WhiteBox

Source: https://whitebox.ac/problems/enterprise-search

---

Description

Sample design

Submissions

Solvers

1

# Design Permission-Aware Enterprise Search

Hard 5

Source: Design Gurus

AI Products

Search

OpenAI

+1

Interviewed at **OpenAI**? Share your experience, earn coins.

Statement

Design enterprise search for an AI assistant at a large company. Employees ask questions; the assistant searches the company's documents across Google Drive, Slack, Confluence and email and answers with citations. Every employee may only get answers from documents they are allowed to open.

Requirements

Functional:

- Connect to each source and index its documents and their access lists.
- Answer a question using only documents the asking employee can access, with citations.
- Reflect permission changes: when someone loses access to a document, they stop seeing it in answers.
- Let admins exclude sources or folders.

Non-functional:

- A permission removal takes effect within 10 minutes.
- Answers start streaming within 2 seconds.
- A bug in one connector must not leak another source's private documents.

Scale

- 50,000 employees, 200 million documents, 5 TB of text.
- 1 million document changes and 200,000 permission changes a day.
- 30,000 questions a day, peaks of 20 per second.

Out of scope

The assistant's model, the chat UI, and connector authentication flows.

Accepted

1

/2

Acceptance

50%

Next up

Design an AI Coding Agent

Similar problem

Harder 6

Design Search Over a Billion Documents

Similar problem

Harder 6

Design WhatsApp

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
