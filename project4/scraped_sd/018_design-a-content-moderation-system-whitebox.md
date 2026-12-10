# Design a Content Moderation System | WhiteBox

Source: https://whitebox.ac/problems/content-moderation-system

---

Description

Sample design

Submissions

Solvers

1

# Design a Content Moderation System

Hard 5

Source: PracHub

Ranking

AI Infrastructure

TikTok

Interviewed at **TikTok**? Share your experience, earn coins.

Statement

Design the content moderation system for a short-video app. Every uploaded video, comment and profile has to be checked against the platform's policies, harmful content must come down fast, and creators who are wrongly flagged need a way to appeal.

Requirements

Functional:

- Check every new video, comment and profile against policies (violence, nudity, hate, spam, minors' safety).
- Automatically remove clear violations, and send unclear ones to human reviewers.
- Let users report content, and let creators appeal a decision.
- Re-check old content when a policy or a model changes.

Non-functional:

- A video is checked before it reaches more than a handful of viewers; the riskiest categories within seconds of upload.
- Human reviewers see the most urgent items first: high reach and high severity before everything else.
- Every decision is recorded and explainable for appeals and audits.
- Reviewer tools protect reviewers' wellbeing (blurring, limits on exposure).

Scale

- 30 million new videos and 1 billion new comments a day.
- 5% of videos are borderline and need a second look; 20,000 human reviewers in many languages.
- Policies change monthly.

Out of scope

Training the classifiers themselves, legal takedown requests, and the upload pipeline.

Accepted

1

/1

Acceptance

100%

Next up

Design TikTok's For You Feed

Similar problem

Harder 6

Design Model Weight Distribution to 1,000 GPUs

Similar problem

Hard 5

Design a GPU Scheduler for Video Generation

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
