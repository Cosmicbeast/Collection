# Design a Payment System | WhiteBox

Source: https://whitebox.ac/problems/payment-system

---

Description

Sample design

Submissions

Solvers

1

# Design a Payment System

Hard 5

Source: Exponent

Consistency

Platform

OpenAI

Interviewed at **OpenAI**? Share your experience, earn coins.

Statement

Design the payments service for a subscription and usage-billing product. Customers pay with cards through an external payment processor. The service charges them, records every movement of money, and stays correct when networks fail halfway through.

Requirements

Functional:

- Charge a customer for a subscription renewal or a usage invoice.
- Refund all or part of a charge.
- Show a customer their payment history and current balance.
- Handle processor webhooks for asynchronous outcomes such as successes, failures, and disputes.

Non-functional:

- Never charge a customer twice for the same invoice, even when a request is retried after a timeout.
- Never lose a successful charge: if the processor took the money, our records must show it.
- Money records are append-only and auditable.
- The checkout call returns in under 2 seconds at p95, though the processor sometimes takes 30.

Scale

- 5 million paying customers.
- 3 million charges on the first of the month, most within a few hours; 200,000 on an average day.
- Webhooks arrive at up to 1,000 per second, sometimes out of order and sometimes more than once.

Out of scope

Tax calculation, invoicing PDFs, and fraud scoring.

Accepted

1

/1

Acceptance

100%

Next up

Design a Distributed Key-Value Store

Similar problem

Harder 6

Design a Ticket Booking System

Similar problem

Hard 5

Design Dropbox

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
