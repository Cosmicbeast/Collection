# Design Search Over a Billion Documents | WhiteBox

Source: https://whitebox.ac/problems/search-billion-documents

---

Description

Sample design

Submissions

Solvers

2

# Design Search Over a Billion Documents

Harder 6

Source: LinkJob

AI Products

Search

Anthropic

+1

Interviewed at **Anthropic**? Share your experience, earn coins.

Statement

Design a search product over one billion documents that answers questions in plain language. A user types a question; the system finds the most relevant documents and has a language model write an answer that cites them.

Requirements

Functional:

- Index one billion documents of about 5 KB each, with updates and deletes flowing in all day.
- Retrieve the top documents for a query using both keyword and semantic (embedding) matching.
- Generate a short answer with citations to the retrieved documents, streamed to the user.
- Show the ranked document list even if answer generation is slow or fails.

Non-functional:

- 10,000 queries per second at peak.
- Retrieval under 300 ms at p99; first answer token under 1.5 seconds.
- A new or changed document is searchable within 5 minutes.
- No single shard or popular query can take the whole system down.

Scale

- 1 billion documents, about 5 TB of text; embeddings at 768 dimensions.
- 50 million document updates a day.
- The model needs about 1 GPU per 20 concurrent answers.

Out of scope

Crawling, ranking model training, and the UI.

Accepted

2

/8

Acceptance

25%

Next up

Design TikTok's For You Feed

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
