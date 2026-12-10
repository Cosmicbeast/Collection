# Design Model Weight Distribution to 1,000 GPUs | WhiteBox

Source: https://whitebox.ac/problems/model-weight-distribution

---

Description

Sample design

Submissions

Solvers

1

# Design Model Weight Distribution to 1,000 GPUs

Hard 5

Source: PracHub

LLM Serving

AI Infrastructure

Anthropic

Interviewed at **Anthropic**? Share your experience, earn coins.

Statement

A new 500 GB model checkpoint lands in object storage. Design how it gets onto 1,000 GPU servers across two data centers so they can all start serving it, and how the fleet moves between versions.

Requirements

Functional:

- Every target server ends with a byte-identical copy of the checkpoint on its local NVMe.
- Rollouts are versioned. A server switches from version N to N+1 only after its copy verifies, and the fleet can roll back.
- A server that restarts mid-download, or joins mid-rollout, catches up without starting over.
- Operators see progress per server and per data center.

Non-functional:

- Finish a rollout close to the network's lower bound, and say what that bound is.
- Do not hit the object store with 1,000 full reads at once.
- A corrupted or partial copy is never loaded.

Scale

- 500 GB checkpoint split into 2,000 shards of 250 MB.
- 1,000 servers, 500 per data center, each with a 100 Gbps NIC (about 12 GB/s) and NVMe that writes about 6 GB/s.
- Object store egress is capped at 200 Gbps per data center. The link between data centers is 400 Gbps.
- A new version ships about once a day, and a rollout should finish well under 30 minutes.

Out of scope

Training, the serving runtime, and model quality checks.

Accepted

1

/2

Acceptance

50%

Next up

Design ChatGPT's Inference Service

Similar problem

Harder 6

Design TikTok's For You Feed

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
