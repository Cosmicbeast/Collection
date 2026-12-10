# Design an LLM Gateway | WhiteBox

Source: https://whitebox.ac/problems/llm-gateway

---

Description

Sample design

Submissions

Solvers

1

# Design an LLM Gateway

Hard 5

AI Products

Rate Limiting

LLM Serving

Statement

Design an LLM gateway. Every product team in the company calls one internal endpoint instead of each provider directly, and the gateway handles routing, streaming, caching, quotas, cost accounting, and failover.

Functional requirements

Accept a chat completion request naming a logical model such as "fast" or "deep" and route it to a concrete provider model. Stream tokens back. Enforce a per-team monthly spend cap and a per-key rate limit. Attribute every token to a team and a feature. Fail over when a provider degrades. Let a team pin a specific model version.

Non-functional requirements

The gateway must add under 30ms to time to first token at p95. It must never be the reason a request fails when any provider is healthy. Spend caps must hold under concurrency, since two simultaneous requests must not both pass a check that only one had budget for. No prompt content in logs by default.

Scale

60 teams, 400 API keys, 25,000 requests per minute at peak with 40% of them streaming for over 30 seconds. Average 12,000 input and 800 output tokens. Four providers, roughly 30 concrete models. Monthly spend is in the millions of dollars.

Out of scope

Building the models, the finance system the cost data feeds, and the developer portal.

Accepted

1

/2

Acceptance

50%

Next up

Design Model Weight Distribution to 1,000 GPUs

Similar problem

Hard 5

Design Permission-Aware Enterprise Search

Similar problem

Hard 5

Design an AI Coding Agent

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
