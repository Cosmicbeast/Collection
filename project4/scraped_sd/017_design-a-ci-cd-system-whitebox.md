# Design a CI/CD System | WhiteBox

Source: https://whitebox.ac/problems/ci-cd-system

---

Description

Sample design

Submissions

Solvers

1

# Design a CI/CD System

Hard 5

Source: Fonzi

Access Control

Queues

OpenAI

+1

Interviewed at **OpenAI**? Share your experience, earn coins.

Statement

Design a CI system like GitHub Actions. When code is pushed, workflows defined in the repository run jobs on build machines, stream their logs live, and report pass or fail back on the commit.

Requirements

Functional:

- Trigger workflows on push, pull request, schedule, or manually.
- Run each workflow's jobs on fresh runners, respecting dependencies between jobs.
- Stream logs live and keep them for 90 days; store build artifacts.
- Give jobs secrets (deploy keys, tokens) without exposing them in logs or to untrusted forks.
- Report status on the commit and let users cancel or re-run.

Non-functional:

- A job starts within 30 seconds of being runnable at p95.
- One organization cannot use the whole runner fleet.
- A runner crash marks its job failed or retries it; jobs never hang forever.

Scale

- 2 million workflow runs a day, 8 million jobs; peaks after the workday starts in each timezone.
- 50,000 concurrent jobs at peak, each in its own VM.
- Logs average 2 MB per job; artifacts 200 MB per run.

Out of scope

The build tools themselves, the code review UI, and billing.

Accepted

1

/1

Acceptance

100%

Next up

Design a Payment System

Similar problem

Hard 5

Design a GPU Scheduler for Video Generation

Similar problem

Hard 5

Design Permission-Aware Enterprise Search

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
