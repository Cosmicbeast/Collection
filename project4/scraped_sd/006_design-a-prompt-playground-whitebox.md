# Design a Prompt Playground | WhiteBox

Source: https://whitebox.ac/problems/prompt-playground

---

Description

Sample design

Submissions

Solvers

2

# Design a Prompt Playground

Normal 3

Source: 1point3acres

AI Products

Streaming

Anthropic

+1

Interviewed at **Anthropic**? Share your experience, earn coins.

Statement

Design a collaborative prompt playground for an AI company's developer console. A user writes a prompt (system message, user message, and variables), picks a model and its settings, runs it, and compares outputs across prompt versions and models. Teammates can work on the same prompt.

Requirements

Functional:

- Create and edit prompts with variables. Every save makes a new immutable version with an author.
- Run a version against one or more models and settings, and stream the output into the page.
- Compare runs side by side with token counts, latency, and cost.
- Share a prompt with a team. Two people editing at once must not overwrite each other without knowing.
- Run a version over a test set of up to 200 rows and see the results as a table.

Non-functional:

- First token on screen in under 1 second for interactive runs, model permitting.
- Runs bill to the team's API key and respect its rate limits and spend caps.
- Prompt contents stay private to the team and never show up in logs.

Scale

- 2 million monthly users, 150,000 daily.
- 3 million interactive runs a day, peaking at 120 per second. Test-set runs add 20 million model calls a day.
- Prompts average 3 KB, outputs 2 KB. Version history is kept forever.

Out of scope

The models, the billing system, and exporting prompts as code.

Accepted

2

/14

Acceptance

14%

Next up

Design Uber

Similar problem

Hard 5

Design an AI Coding Agent

Similar problem

Harder 6

Design a RAG Assistant

Similar problem

Normal+ 4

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
