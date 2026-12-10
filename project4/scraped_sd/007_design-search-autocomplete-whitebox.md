# Design Search Autocomplete | WhiteBox

Source: https://whitebox.ac/problems/search-autocomplete

---

Description

Sample design

Submissions

Solvers

1

# Design Search Autocomplete

Normal 3

Search

Read-Heavy

Caching

Statement

Design search autocomplete for a large shopping site. As a user types into the search box, the top 10 suggested queries appear under it, updated on every keystroke.

Requirements

Functional:

- Return the top 10 suggestions for the typed prefix, ranked by popularity.
- Reflect trending searches within an hour (a viral product should show up fast).
- Support the site's 12 languages.
- Remove offensive or blocked suggestions immediately when policy asks.

Non-functional:

- Suggestions under 50 ms at p99, measured at the server.
- Handle every keystroke of every user at peak.
- Stay up when the ranking pipeline is down, with slightly stale suggestions.

Scale

- 100 million daily users; peak 300,000 keystroke requests per second.
- 50 million distinct past queries; prefixes up to 30 characters.

Out of scope

The search results page, spell correction, and personalization.

Accepted

1

/1

Acceptance

100%

Next up

Design a RAG Assistant

Similar problem

Normal+ 4

Design Twitter's Home Timeline

Similar problem

Normal+ 4

Design Netflix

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
