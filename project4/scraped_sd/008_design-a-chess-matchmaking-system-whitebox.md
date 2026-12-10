# Design a Chess Matchmaking System | WhiteBox

Source: https://whitebox.ac/problems/chess-matchmaking

---

Description

Sample design

Submissions

Solvers

1

# Design a Chess Matchmaking System

Normal+ 4

Real-Time

WebSockets

TikTok

+1

Interviewed at **TikTok**? Share your experience, earn coins.

Statement

Design online chess inside a big consumer app: a player taps Play, gets matched with someone near their rating within a few seconds, and plays a timed game in real time.

Requirements

Functional:

- Join a queue for a time control (1+0 bullet, 3+2 blitz, 10+0 rapid) and get an opponent near your rating.
- Play live: each move reaches the opponent fast, both clocks run, and illegal moves are rejected.
- Reconnect after a dropped connection and carry on with your clock still running.
- Ratings update after every finished game, and finished games are kept for replay.

Non-functional:

- Median time to match under 5 seconds in a busy rating range. Nobody waits more than 30 seconds without being offered a wider match.
- Move delivery under 150 ms at p99 inside a region.
- A game's result is decided exactly once, even when both clients claim a win at the same moment.
- A crashed server does not lose a game in progress.

Scale

- 3 million daily players, 300,000 online at peak, 150,000 games in progress.
- A bullet game is about 80 moves in 2 minutes. Peak move traffic is around 20,000 moves per second.
- 8 million finished games a day at about 2 KB each.

Out of scope

Cheat detection, tournaments, in-game chat, and the rest of the app.

Accepted

1

/1

Acceptance

100%

Next up

Design WhatsApp

Similar problem

Hard 5

Design Uber

Similar problem

Hard 5

Design a Ticket Booking System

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
