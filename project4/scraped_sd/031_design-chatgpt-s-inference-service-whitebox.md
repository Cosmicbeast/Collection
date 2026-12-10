# Design ChatGPT's Inference Service | WhiteBox

Source: https://whitebox.ac/problems/chatgpt-inference-service

---

Description

Sample design

Submissions

Solvers

1

# Design ChatGPT's Inference Service

Harder 6

Streaming

LLM Serving

OpenAI

+1

Interviewed at **OpenAI**? Share your experience, earn coins.

Statement

Design the serving system for a chat product built on an open-weights model that you host yourself on your own GPUs. Users type a message and watch the reply stream in, token by token.

Requirements

Functional:

- Accept a conversation (the previous messages plus a new one) and stream the reply back token by token.
- Support two model sizes, a fast small model for free users and a large model for paid users.
- Let a user stop a reply mid-stream.
- Enforce per-user rate limits that differ by plan.

Non-functional:

- Time to first token under 800 ms at p95 for the small model.
- At least 30 tokens per second per stream once a reply starts.
- Keep expensive GPUs busy: aim for high batch occupancy without breaking the latency targets.
- One GPU node failing must not drop more than the replies it was generating.

Scale

- 1 million daily users, 40,000 concurrent streams at peak.
- Conversations average 3,000 tokens of context, replies 400 tokens.
- The large model needs 8 GPUs per replica; the small model fits on 1 GPU.
- Long system prompts are shared by every conversation.

Out of scope

Training, safety classifiers, and the chat UI.

Accepted

1

/1

Acceptance

100%

Next up

Design TikTok's For You Feed

Similar problem

Harder 6

Design Google Docs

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
