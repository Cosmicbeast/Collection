# LLD and machine coding method: System design concepts | WhiteBox

Source: https://whitebox.ac/system-design/concepts/lld-method

---

System Design

31 of 63 lessons read

· 310 XP

49%

Distributed

Performance

Overview

Curriculum

1. 1  Foundations   8/8
2. 2  Data   9/11
3. 3  Messaging and streams   9/11
4. 4  Patterns   4/12
  1. [Caching strategies](https://whitebox.ac/system-design/concepts/caching)
  2. [Design patterns for LLD](https://whitebox.ac/system-design/concepts/design-patterns)
  3. [Retries, backoff and jitter](https://whitebox.ac/system-design/concepts/retries)
  4. [LLD and machine coding method](https://whitebox.ac/system-design/concepts/lld-method)
  5. [Circuit breakers and timeouts](https://whitebox.ac/system-design/concepts/circuit-breaker)
  6. [Concurrency in LLD](https://whitebox.ac/system-design/concepts/concurrency)
  7. [Rate limiting](https://whitebox.ac/system-design/concepts/rate-limiting)
  8. [Authentication and authorization](https://whitebox.ac/system-design/concepts/auth)
  9. [Security basics](https://whitebox.ac/system-design/concepts/security)
  10. [Sagas](https://whitebox.ac/system-design/concepts/sagas)
  11. [CQRS](https://whitebox.ac/system-design/concepts/cqrs)
  12. [Event sourcing](https://whitebox.ac/system-design/concepts/event-sourcing)
5. 5  Scale and reliability   0/11
6. 6  AI systems   1/10

1. [Software & Systems](https://whitebox.ac/spaces/system-design)
2. / [Patterns](https://whitebox.ac/system-design/roadmap)

Lesson 4 of 12

# LLD and machine coding method

Go from a problem statement to entities, method signatures and a running, tested program in 90 minutes.

1,733 words · 8 min read   Ultra Premium Useful background: [Design principles](https://whitebox.ac/system-design/concepts/design-principles), [Design patterns for LLD](https://whitebox.ac/system-design/concepts/design-patterns)

## Low-level design turns a problem statement into a tested program

*Low-level design* turns a feature request into classes, method signatures and rules that a program enforces. A machine-coding round tests it under time pressure: you receive a statement such as "design a parking lot" and a fixed time, often around 90 minutes, and you are expected to finish with code that runs, handles the awkward cases and can be extended, rather than with a class diagram.

A reliable method works in six steps: clarify the requirements, choose the entities, write the method signatures, implement one flow end to end, define failure behavior and prove it with a driver and tests, then spend what time is left on extensions. Each step produces something the next step needs, and the order keeps a working program on screen from the middle of the round onward.

This lesson applies the method to a parking lot with floors, typed spots, a ticket on entry and an hourly fee on exit. The failure-behavior step uses a request receipt, the rule that lets a retried entry request return its original ticket instead of taking a second spot.

## A 90-minute plan for a machine-coding round

| Step | Time | Output for the parking lot |
|---|---|---|
| 1. Clarify requirements | 10 min | Vehicle sizes, spot types, allocation rule, pricing, behavior when full; payment integration and UI out of scope. |
| 2. Choose entities | 10 min | `ParkingLot`, `Ticket`, `Receipt` and a `PricingPolicy`; one owner for the free-spot set. |
| 3. Write signatures | 10 min | `park(request_id, plate, size, now)` returns a ticket or `None`; `exit(ticket_id, now)` returns a receipt. |
| 4. Implement one flow | 30 min | A car enters, gets the nearest free spot, leaves and pays for each started hour. |
| 5. Failure behavior, driver and tests | 20 min | Full lot, retried entry, repeated exit, unknown ticket, fee at 60 and 61 minutes. |
| 6. Extensions | 10 min | Compact cars in sedan spots, EV pricing, live free counts, two cars racing for the last spot. |

The split matters more than the exact minutes. Stopping requirement questions at ten minutes leaves time to build, and finishing one complete flow by the hour mark means every later minute improves a program that already runs. If step 4 overruns, cut extensions, not tests.

## Clarify requirements into rules you can test

A statement like "design a parking lot" hides decisions that change the code. Ask which vehicles exist and which spots each may use, how a spot is chosen, how the fee is computed, and what the lot does when it is full. Write each answer as a rule precise enough to test:

- The lot has car, bike and truck spots; a vehicle parks only in a spot of its own size.
- Entry assigns the free spot nearest the gate and issues a ticket.
- Exit charges a rate per started hour for the vehicle's size, with a minimum of one hour.
- A full lot turns the vehicle away and records nothing.
- Retrying an entry or exit request returns the original ticket or receipt.

Agree on what is out of scope, such as real payment providers, a user interface and persistence. A rule you never asked about tends to appear later as a class nobody needed; a rule you asked about becomes a test in step 5.

## Choose entities by who owns each rule, then write signatures

Pick entities by asking which object must enforce each rule. The lot owns the free spots, so the lot alone can promise that one spot never holds two vehicles. A ticket records the facts needed at exit: plate, size, spot and entry time. Pricing varies by size today and may vary by time of day tomorrow, so it sits behind a `PricingPolicy` with one method, which is the Strategy pattern applied to a real requirement.

Write the public signatures before any method body. They fix the inputs, the result and the failure result of each operation, and they let you sketch the driver immediately.

Python

from dataclasses import dataclass

2 lines

```
@dataclass(frozen=True)class Ticket:    id: str    plate: str    size: str    spot: int    entered_at: int  # minutes since opening@dataclass(frozen=True)class Receipt:    ticket_id: str    fee: intclass PricingPolicy:    def fee(self, ticket: Ticket, now: int) -> int: ...class ParkingLot:    def park(self, request_id: str, plate: str, size: str, now: int) -> Ticket | None: ...    def exit(self, ticket_id: str, now: int) -> Receipt: ...
```

Signatures first:

park

returns

None

when full, and

exit

raises for an unknown ticket.

Floors and gates can stay out of the first version. A floor matters only when a rule depends on it, such as showing free counts per floor, and adding it later changes the spot identifier rather than the operations.

## Implement entry to exit, then drive it with tests

Implement the smallest complete path: a car enters, receives the nearest free spot, leaves and pays. A min-heap per size returns the lowest-numbered free spot, which stands for the spot nearest the gate. The driver at the bottom is the test suite; each block states a situation, an action and the expected result, in the given-when-then shape.

Python

import heapq

4 lines

```
@dataclass(frozen=True)class Ticket:    id: str    plate: str    size: str    spot: int    entered_at: int  # minutes since opening@dataclass(frozen=True)class Receipt:    ticket_id: str    fee: intclass HourlyPricing:    def __init__(self, rates):        self.rates = rates  # size -> price per started hour    def fee(self, ticket, now):        hours = max(1, math.ceil((now - ticket.entered_at) / 60))        return hours * self.rates[ticket.size]class ParkingLot:    def __init__(self, spots, pricing):        self.free = {size: list(ids) for size, ids in spots.items()}        for heap in self.free.values():            heapq.heapify(heap)  # lower spot number = nearer the gate        self.pricing = pricing        self.active = {}    # ticket id -> Ticket        self.entries = {}   # entry request id -> Ticket        self.receipts = {}  # ticket id -> Receipt        self.issued = 0    def park(self, request_id, plate, size, now):        if request_id in self.entries:            return self.entries[request_id]  # retried entry: same ticket        if not self.free.get(size):            return None                      # full: nothing recorded        self.issued += 1        spot = heapq.heappop(self.free[size])        ticket = Ticket(f"T{self.issued}", plate, size, spot, now)        self.active[ticket.id] = ticket        self.entries[request_id] = ticket        return ticket    def exit(self, ticket_id, now):        if ticket_id in self.receipts:            return self.receipts[ticket_id]  # repeated exit: same receipt        ticket = self.active.pop(ticket_id, None)        if ticket is None:            raise KeyError(f"unknown ticket {ticket_id}")        heapq.heappush(self.free[ticket.size], ticket.spot)        receipt = Receipt(ticket.id, self.pricing.fee(ticket, now))        self.receipts[ticket_id] = receipt        return receiptlot = ParkingLot({"car": [2, 1], "bike": [3]}, HourlyPricing({"car": 40, "bike": 10}))# Given two free car spots, when two cars enter, they get the nearest spots first.first = lot.park("req-1", "KA01", "car", now=0)second = lot.park("req-2", "KA02", "car", now=5)assert (first.spot, second.spot) == (1, 2)# When the car spots are full, a third car is turned away and nothing is recorded.assert lot.park("req-3", "KA03", "car", now=10) is None# A retried entry request returns the ticket it already received.assert lot.park("req-1", "KA01", "car", now=12) == first# 61 minutes is two started hours; a repeated exit returns the same receipt.assert lot.exit(first.id, now=61) == Receipt("T1", 80)assert lot.exit(first.id, now=90) == Receipt("T1", 80)# The freed spot goes to the next car, and an unknown ticket is rejected.assert lot.park("req-3", "KA03", "car", now=95).spot == 1try:    lot.exit("T99", now=100)    raise AssertionError("an unknown ticket must be rejected")except KeyError:    pass
```

A complete program: one owner for the spots, a pricing strategy and a driver that checks the edge cases.

The lot changes the free heap, the active tickets and the request records inside one method call, so no caller can observe a spot that is both free and ticketed. `exit` returns a receipt, and an HTTP layer can later turn `None` into 409 or a `KeyError` into 404 without moving parking rules into a controller.

## Define failure behavior with request receipts

The awkward cases decide whether the design is correct. A gate sends a park request and the response is lost; the gate retries. If `park` only checked free capacity, the retry would issue a second ticket and occupy a second spot for one car. Recording each entry request with its ticket, and checking that record before capacity, makes the retry return the original ticket.

The order of the checks matters. Checking capacity first would turn a retry into a false "full" when the car already holds the last spot. Deleting the record when the car leaves would let a delayed retry park the same car again. A request that was turned away records nothing, so the gate may try again once a spot frees up. Exit follows the same rule: a second exit for the same ticket returns the stored receipt instead of charging again.

A real API also binds the request id to its payload. Reusing request id `req-1` for a different plate should be rejected rather than answered with the first car's ticket, and the records need a retention period at least as long as the window in which a gate may retry.

## Can a retried request take the last place twice?

One place remains, and two requests carry keys A and B. When A is retried after a lost response, does it take a second place? After A releases its place, does a late retry of A take it back, or does B get it? Compare the active reservations with the stored request receipts.

### Active reservations

None

0 of 1 spots occupied

### Successful request receipts

None

Receipts remain after release so old retries cannot book again.

Reserve A

Reserve B

Release A

Release B

One spot is available. Try reserving A twice, then B.

Reset lab

## Extend the design where the requirements change

Extensions test whether the first version put each rule in the right place. If compact cars may take a sedan spot at the compact rate when compact spots are full, allocation becomes a policy of its own: a `SpotAllocator` that tries the vehicle's size first and then a larger one. The ticket already stores the vehicle's size separately from the spot, so pricing keeps charging the compact rate without change.

EV charging billed per kWh is another `PricingPolicy`, chosen per ticket. Live free counts per floor need an observer on park and exit, or a counter the lot updates in the same method that changes the heap. Two cars racing for the last spot from two gates is a concurrency question: inside one process, a lock around `park` serializes the check and the pop; across servers, the database must claim the spot with a conditional update, as the concurrency lesson shows.

What stays true

Each spot holds at most one active ticket, and each entry or exit request produces at most one ticket or receipt however many times it is retried.

The program keeps this by giving one object, `ParkingLot`, the free spots, the active tickets and both request records, and by changing them together in one method. A deployment with several gate servers keeps the same property only if the shared store makes the spot claim and the request record one atomic write.

## What each design decision costs

| Decision | Cost | Pays off when |
|---|---|---|
| A `PricingPolicy` interface | One more class and an indirection when reading the fee. | A second pricing rule exists or is already requested. |
| Request records for retries | Memory or storage for every request inside the retry window. | Gates retry after lost responses, which networked gates do. |
| A repository interface for storage | An interface and an in-memory fake to maintain. | The statement asks for persistence or several storage backends. |
| Floors as entities | More objects and identifiers to keep consistent. | A rule, such as per-floor counts or allocation, depends on the floor. |

## Common machine-coding mistakes

1. Drawing every class before writing a flow. The issueAt the hour mark there is a diagram of twelve classes and no program that parks a car. The fixImplement one complete flow first, then add classes where a rule needs an owner.
2. Checking capacity before the request record. The issueA retried entry for the car holding the last spot is told the lot is full. The fixResolve a previously completed request before checking capacity.
3. Deleting the request record when the car leaves. The issueA delayed retry of the old entry request parks the same car again. The fixKeep request history separate from current occupancy, with an explicit retention period.
4. Testing only the happy path. The issueA lot that issues two tickets for one spot still passes the single entry-and-exit test. The fixTest a full lot, retries, repeated exit, unknown tickets and fee boundaries.
5. Assuming a method call is a database transaction. The issueTwo gate servers both see one free spot and both issue a ticket for it. The fixSpecify the atomic storage operation and verify it with concurrent integration tests.

## Related topics and practice

### Related topics

- [Design patterns for LLD →](https://whitebox.ac/system-design/concepts/design-patterns)Strategy, State and Factory Method appear once the rules are clear.
- [Concurrency in LLD →](https://whitebox.ac/system-design/concepts/concurrency)Two gates racing for the last spot need an atomic claim.
- [Idempotency keys →](https://whitebox.ac/system-design/concepts/idempotency)Bind stable request keys to durable results.

## Further reading

- [martinfowler.com Martin Fowler: Given When Then Structuring each test as a situation, an action and an expected result. martinfowler.com (opens in a new tab)](https://martinfowler.com/bliki/GivenWhenThen.html)
- [refactoring.guru Refactoring.Guru: Strategy The pattern behind replaceable pricing and allocation policies. refactoring.guru (opens in a new tab)](https://refactoring.guru/design-patterns/strategy)

Read

Previous lesson:Retries, backoff and jitter

Next lesson:Circuit breakers and timeouts

0

## Comments

No comments yet.

Post

## On this page

1. [From statement to program](https://whitebox.ac/system-design/concepts/lld-method#concept)
2. [Six steps in 90 minutes](https://whitebox.ac/system-design/concepts/lld-method#steps)
3. [Clarify requirements](https://whitebox.ac/system-design/concepts/lld-method#requirements)
4. [Entities and signatures](https://whitebox.ac/system-design/concepts/lld-method#entities)
5. [One flow, end to end](https://whitebox.ac/system-design/concepts/lld-method#flow)
6. [Define failure behavior](https://whitebox.ac/system-design/concepts/lld-method#failure-behavior)
7. [Retry against one spot](https://whitebox.ac/system-design/concepts/lld-method#lab)
8. [Extensions](https://whitebox.ac/system-design/concepts/lld-method#extensions)
9. [What stays true](https://whitebox.ac/system-design/concepts/lld-method#invariant)
10. [Costs and tradeoffs](https://whitebox.ac/system-design/concepts/lld-method#costs)
11. [Common mistakes](https://whitebox.ac/system-design/concepts/lld-method#mistakes)
12. [Related topics and practice](https://whitebox.ac/system-design/concepts/lld-method#see-also)
13. [Further reading](https://whitebox.ac/system-design/concepts/lld-method#reading)
