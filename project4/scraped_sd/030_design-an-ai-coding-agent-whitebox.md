# Design an AI Coding Agent | WhiteBox

Source: https://whitebox.ac/problems/ai-coding-agent

---

Description

Sample design

Submissions

Solvers

1

# Design an AI Coding Agent

Harder 6

AI Products

Access Control

Streaming

Statement

Design the backend for an agentic coding assistant. A developer points it at their repository, types a task, and the system runs a model in a tool-calling loop that reads files, edits them, and runs tests until the task is done or the developer stops it.

Functional requirements

Start a session against a repo. Run the agent loop: the model emits tool calls, the backend executes them and feeds results back. Stream every step to the developer's screen as it happens. Prompt for approval before a tool that writes files, installs packages, or reaches the network. Let the developer cancel mid-run. Let the agent fan work out to subagents.

Non-functional requirements

Executed code is untrusted and must not reach your infrastructure or another customer's repo. A session survives a browser refresh. A runaway loop cannot burn unbounded money. Median time from a tool call finishing to the next model token under 2 seconds.

Scale

40,000 developers, 8,000 concurrent sessions at peak. A session averages 45 tool calls over 12 minutes and 900,000 input tokens including cache reads. Repos average 400MB. Tool output is frequently over 1MB and occasionally 200MB.

Out of scope

The editor UI, model training, and billing invoices.

Accepted

1

/1

Acceptance

100%

Next up

Design ChatGPT's Inference Service

Similar problem

Harder 6

Design Search Over a Billion Documents

Similar problem

Harder 6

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
