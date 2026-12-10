# Design a Batched LLM Inference API | WhiteBox

Source: https://whitebox.ac/problems/batched-llm-inference-api

---

Description

Sample design

Submissions

Solvers

1

# Design a Batched LLM Inference API

Hard 5

Source: 1point3acres

LLM Serving

Queues

Anthropic

+1

Interviewed at **Anthropic**? Share your experience, earn coins.

Statement

Design the API layer in front of a pool of GPU workers that serve a language model. Each worker exposes one call, `infer(batch)`, that returns a completion for every prompt in the batch in about 100 ms, whether the batch holds 1 prompt or 32. Callers send one prompt each and must get back only their own completion.

Requirements

Functional:

- Accept single completion requests over HTTP and return each caller its own result.
- Group concurrent requests into batches of up to 32 per GPU worker.
- Honor a per-request timeout and let callers cancel.
- Record token usage per request.

Non-functional:

- Added queueing delay under 50 ms at p50 under normal load. End to end under 2 seconds at p99.
- Keep GPU utilization above 70% at peak, because the GPUs are the expensive part.
- A failed batch or a crashed worker must not lose or silently duplicate anyone's request.
- Under overload, reject early with a clear error instead of queueing forever.

Scale

- 10,000 requests per second at peak. Prompts average 1,000 tokens.
- 60 GPU workers. Each `infer` call takes about 100 ms for up to 32 prompts, so one worker tops out near 320 requests per second.
- Callers keep their HTTP connection open until their completion comes back.

Out of scope

The model, KV cache internals, training, and billing.

Accepted

1

/1

Acceptance

100%

Next up

Design Model Weight Distribution to 1,000 GPUs

Similar problem

Hard 5

Design a GPU Scheduler for Video Generation

Similar problem

Hard 5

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
