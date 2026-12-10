# Design a GPU Scheduler for Video Generation | WhiteBox

Source: https://whitebox.ac/problems/gpu-scheduler-video-generation

---

Description

Sample design

Submissions

Solvers

1

# Design a GPU Scheduler for Video Generation

Hard 5

Source: PracHub

Rate Limiting

Queues

OpenAI

+1

Interviewed at **OpenAI**? Share your experience, earn coins.

Statement

Design the job scheduler for a text-to-video product. Users submit a prompt, a GPU job renders a clip over a few minutes, and the user gets the video when it is done. GPUs are scarce, so the scheduler decides who runs next.

Requirements

Functional:

- Submit a generation job and get a job id; see its place in line and progress; download the result.
- Paid plans get priority; free users still get served.
- One customer submitting 1,000 jobs must not lock everyone else out.
- Cancel a queued or running job.

Non-functional:

- GPUs stay busy: no GPU idles while there is work it can run.
- A GPU node crash loses at most the progress of the jobs on it, and those jobs restart automatically.
- Users see an honest estimated wait time.

Scale

- 2,000 GPUs in 3 clusters. A job takes 1 to 8 GPUs for 2 to 10 minutes.
- 400,000 jobs a day; at peak, 30,000 jobs waiting.
- Results are video files of 20 to 200 MB.

Out of scope

The video model, safety review of prompts and outputs, and billing.

Accepted

1

/1

Acceptance

100%

Next up

Design an LLM Gateway

Similar problem

Hard 5

Design Model Weight Distribution to 1,000 GPUs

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
