# Design patterns for LLD: System design concepts | WhiteBox

Source: https://whitebox.ac/system-design/concepts/design-patterns

---

System Design

29 of 63 lessons read

· 290 XP

46%

Distributed

Performance

Overview

Curriculum

1. 1  Foundations   8/8
2. 2  Data   9/11
3. 3  Messaging and streams   9/11
4. 4  Patterns   2/12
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

Lesson 2 of 12

# Design patterns for LLD

Use Strategy, Factory, Builder, Observer, State, Command, Decorator and Adapter where machine coding needs them.

1,912 words · 9 min read   Ultra Premium Useful background: [Objects and classes](https://whitebox.ac/system-design/concepts/oop-basics), [Design principles](https://whitebox.ac/system-design/concepts/design-principles)

## A design pattern gives a recurring collaboration a name

*A design pattern* names a recurring way to divide responsibilities among objects or functions. It describes the participants and their calls: where an algorithm can vary, who owns a lifecycle, how other code learns about a change, or how an object gets built. A pattern earns its place when that division makes a concrete requirement easier to implement, change and test.

Machine-coding problems lean on eight of the classic Gang of Four patterns: Strategy, State and Observer for behavior that varies or reacts; Factory Method and Builder for creating objects; Command for requests that must be queued or undone; Decorator for adding behavior around an object; and Adapter for fitting a third-party interface to your own. This lesson works through the first three on one checkout, then gives each of the other five its intent and a typical machine-coding use.

Checkout shows three different kinds of variation. Shipping fees can use interchangeable algorithms, which is the Strategy collaboration. An order accepts different commands while draft, paid or shipped, which is a state machine and can use the State pattern. Email can listen for successful transitions through Observer without becoming part of the transition logic. Changing the fee function should not mark the order paid, and removing an email listener should not permit shipping a draft order, so each pattern protects a separate boundary.

## Strategy, State and Observer in one checkout

| Pattern | Intent | Owner and call in checkout | What can change |
|---|---|---|---|
| Strategy | Make a family of algorithms interchangeable behind one interface. | Checkout calls the selected shipping function. | Standard and express compute different fees through one signature. |
| State | Let an object change its behavior when its internal state changes. | The order delegates pay and ship to its current state. | The same command can be valid in one phase and rejected in another. |
| Observer | Notify every subscribed dependent when an object changes. | After a valid transition, the order calls each listener. | Email can subscribe or unsubscribe without changing the transition. |

A two-branch conditional can express a small state machine clearly, and a plain function is already a strategy in Python. Separate classes become useful when each variant carries substantial behavior of its own. Start with the smallest representation that keeps illegal transitions visible, and introduce the pattern when the requirement grows into it.

## Apply the three patterns to an order lifecycle

An order begins in draft. Standard shipping quotes 5 units and express quotes 12 through the same operation. Payment changes draft to paid, and shipping changes paid to shipped. A command outside that transition table is rejected before any state or notification count changes.

The selected shipping algorithm supplies a quote, while the order owns its lifecycle. A real checkout records the accepted quote before charging. Otherwise changing the fee algorithm tomorrow could alter the amount displayed for an order paid today. Separating the two responsibilities makes this historical boundary explicit.

An Observer listener runs after a successful transition in this local example. If the listener raises an exception, the publisher needs a policy for isolating that failure or reporting it. Reliable email adds another boundary: a process can crash after updating the order and before invoking the listener. A transactional outbox and durable worker can cover that interval; registering a callback cannot.

## Does a strategy or a listener ever change the lifecycle?

Choose express and compare the fee. Try shipping before payment, then pay and ship. Reset, unsubscribe the email observer and repeat the valid transitions. The phases should match in both runs, while the notification count differs.

Standard

Express

Current shipping quote

5 units

Order phase

Draft

Email notifications

0

Draft

Paid

Shipped

Email observer subscribed

Pay order

Ship order

Choose a shipping strategy, then try a lifecycle command.

Reset lab

## Strategy and Observer with plain functions

Functions already provide a strategy interface in Python, and a list of callables is enough for local observers. The order owns its phase and its listener list, so callers cannot bypass a transition through a separate service method. The assertions below exercise the collaboration, including a rejected transition.

Python

from dataclasses import dataclass, field

3 lines

```
@dataclassclass Order:    fee: Callable[[], int]    phase: str = "draft"    listeners: list = field(default_factory=list)    def advance(self, command):        transitions = {            ("draft", "pay"): "paid",            ("paid", "ship"): "shipped",        }        target = transitions.get((self.phase, command))        if target is None:            return False        self.phase = target        for listener in tuple(self.listeners):            listener(target)        return Truemessages = []order = Order(lambda: 5, listeners=[messages.append])order.fee = lambda: 12assert order.fee() == 12assert not order.advance("ship")assert order.advance("pay")order.listeners.clear()assert order.advance("ship")assert messages == ["paid"]
```

The fee is a replaceable function and the listeners are synchronous callables.

Iterating over a copied tuple of listeners means a subscription change during dispatch takes effect at the next publication. It does not isolate a listener that raises, and it does not make the object thread safe. A production implementation hides mutable fields behind its API and decides how listener failures are handled before adding asynchronous delivery.

## The State pattern moves each phase into its own class

The transition table above is the right size for two commands. When each phase carries real behavior, such as a vending machine that must refund coins while idle, return change while dispensing and refuse coins when out of stock, a table of target states stops being enough. The State pattern gives each phase a class with the same methods. The order holds one state object and delegates every command to it, so the rules for a phase live in one place.

Python

```
class InvalidCommand(Exception):    passclass Draft:    name = "draft"    def pay(self, order):        order.state = Paid()    def ship(self, order):        raise InvalidCommand("cannot ship an unpaid order")class Paid:    name = "paid"    def pay(self, order):        raise InvalidCommand("order is already paid")    def ship(self, order):        order.state = Shipped()class Shipped:    name = "shipped"    def pay(self, order):        raise InvalidCommand("order is already paid")    def ship(self, order):        raise InvalidCommand("order has already shipped")class Order:    def __init__(self):        self.state = Draft()    def pay(self):        self.state.pay(self)    def ship(self):        self.state.ship(self)order = Order()try:    order.ship()    raise AssertionError("a draft order must not ship")except InvalidCommand:    passorder.pay()order.ship()assert order.state.name == "shipped"
```

Draft.pay

and

Paid.ship

are the only methods that move the order forward.

Adding a cancelled phase now means one new class and an edit to each state that may cancel, rather than another branch in every method of `Order`. The cost is that the full transition graph is spread across several classes; reviewers have to read all of them to see every legal edge. That is why the pattern pays off for vending machines, elevators and document workflows, where each state does several things, and is excessive for a two-step order.

## Factory Method, Builder, Command, Decorator and Adapter

| Pattern | Intent | Machine-coding example | Python shape |
|---|---|---|---|
| Factory Method | Let one creation method decide which concrete class to build, so callers depend only on the shared interface. | A parking lot turns a vehicle type from input into a `Car`, `Bike` or `Truck`; a payment service builds a UPI or card processor from the chosen method. | Usually a function or a dict from type name to constructor; a subclass hook only when subclasses must change what gets built. |
| Builder | Assemble a complex object step by step and validate the combination before the object exists. | A movie booking with optional snacks, seat upgrades and a coupon; a report with optional filters and sections. | Keyword arguments with defaults cover most cases; a builder helps when later steps depend on earlier ones or the result must be immutable. |
| Command | Turn a request into an object that can be stored, queued, logged and undone. | Undo and redo in a text editor; an elevator queue of floor requests; a Splitwise expense you can reverse. | An object or closure with `execute` and `undo`, kept on a history stack. |
| Decorator | Wrap an object in another with the same interface to add behavior without changing the original class. | A logging sink wrapped with a timestamp formatter; coffee pricing with milk and syrup add-ons; a repository wrapped with a cache. | A wrapper class that holds the inner object. Python's `@decorator` syntax wraps functions at definition time, which is related but not the same pattern. |
| Adapter | Convert an existing interface into the one your code expects. | A payment SDK that takes amounts in paise behind your `PaymentGateway.charge(rupees)` interface; a legacy SMS client behind a `Notifier`. | A small class that translates names, units and errors in both directions. |

Each pattern answers a specific change. Factory Method absorbs new product types at one creation point. Builder absorbs a growing list of optional parts. Command absorbs new operations that must be queued or undone without the invoker knowing their details. Decorator absorbs extra behavior that must be combined in different orders: a retry decorator outside a cache decorator retries cache misses, while the reverse order caches retried results. Adapter absorbs a vendor interface you cannot edit, so a provider change touches one class.

In an interview, name a pattern after showing the requirement it serves. "Pricing varies by vehicle and by time of day, so `PricingPolicy` is a Strategy" is a design argument; listing patterns before the requirements is not.

What stays true

An order changes phase only through a permitted transition, and observers hear only about transitions that happened.

This is the property the order service must keep whichever pattern implements it. A strategy may change a price and an observer may come or go, but neither can add a lifecycle edge. A database-backed order keeps the same property with a conditional update such as `UPDATE orders SET phase = 'paid' WHERE id = 7 AND phase = 'draft'`, and publishes an event only when that statement changed a row.

## What each structure costs to run and maintain

| Choice | Cost | Pays off when |
|---|---|---|
| A function or small table | Few files; every variant is visible in one place. | Two or three fixed variants with little behavior each. |
| Strategy or State classes | One class per variant; a reader follows more indirection to trace one flow. | Variants carry substantial behavior or are added independently. |
| Synchronous Observer | Every listener adds latency to the transition, and a raising listener can fail it. | Fast in-process reactions, such as updating a cached count. |
| Outbox and an asynchronous consumer | An extra table, a relay process, lag monitoring and duplicate handling. | The reaction, such as a receipt email, must survive a crash. |
| Decorator chains | Wrapper order changes behavior, and stack traces grow deeper. | Optional behaviors must be combined differently per caller. |

## Common design-pattern mistakes

1. Using a strategy to bypass lifecycle checks. The issueAn express-shipping strategy ships a draft order that was never paid. The fixLet the strategy compute a policy result; let the order validate its transition.
2. Publishing before validating the transition. The issueA ship command on a draft order sends a shipment email even though the order stays draft. The fixValidate, commit the local state change, then publish the successful result.
3. Treating Observer as reliable message delivery. The issueA crash after payment changes the order but before the email callback runs loses the email. The fixUse durable outbox delivery when the side effect must survive a crash.
4. Making shared services Singletons. The issueCheckout calls a global `PaymentClient.instance()`, so a test cannot substitute a fake gateway, and configuration set by one test leaks into the next. The fixCreate one instance at startup and pass it to the objects that need it. The process still has a single client, without hidden global state.
5. Adding a class hierarchy for every conditional. The issueTwo fixed fee functions become six classes and obscure the accepted-price rule. The fixIntroduce interfaces around actual variation and keep small policies as functions.

## Related topics and practice

### Related topics

- [LLD and machine coding method →](https://whitebox.ac/system-design/concepts/lld-method)Derive operations and tests before selecting a pattern.
- [Design principles →](https://whitebox.ac/system-design/concepts/design-principles)Single responsibility and dependency injection decide where each pattern belongs.
- [Transactional outbox →](https://whitebox.ac/system-design/concepts/transactional-outbox)Make a state change and its required notification durable together.

## Further reading

- [refactoring.guru Refactoring.Guru: Strategy Interchangeable algorithms behind one interface. refactoring.guru (opens in a new tab)](https://refactoring.guru/design-patterns/strategy)
- [refactoring.guru Refactoring.Guru: State Behavior that changes with internal state, with a state-machine comparison. refactoring.guru (opens in a new tab)](https://refactoring.guru/design-patterns/state)
- [refactoring.guru Refactoring.Guru: Observer Subscription, notification order and the publisher's responsibilities. refactoring.guru (opens in a new tab)](https://refactoring.guru/design-patterns/observer)
- [refactoring.guru Refactoring.Guru: Factory Method A creation method that subclasses or configuration can redirect. refactoring.guru (opens in a new tab)](https://refactoring.guru/design-patterns/factory-method)
- [refactoring.guru Refactoring.Guru: Builder Step-by-step construction and when it beats a long constructor. refactoring.guru (opens in a new tab)](https://refactoring.guru/design-patterns/builder)
- [refactoring.guru Refactoring.Guru: Command Requests as objects, with queues, history and undo. refactoring.guru (opens in a new tab)](https://refactoring.guru/design-patterns/command)
- [refactoring.guru Refactoring.Guru: Decorator Stacking wrappers that share an interface, and why their order matters. refactoring.guru (opens in a new tab)](https://refactoring.guru/design-patterns/decorator)
- [refactoring.guru Refactoring.Guru: Adapter Translating a foreign interface into the one your code expects. refactoring.guru (opens in a new tab)](https://refactoring.guru/design-patterns/adapter)
- [python-patterns.guide Brandon Rhodes: The Singleton pattern in Python Why a module-level instance or explicit passing usually replaces a Singleton class. python-patterns.guide (opens in a new tab)](https://python-patterns.guide/gang-of-four/singleton/)
- [refactoring.guru Refactoring.Guru: Design Patterns Free illustrated pages for all 22 classic patterns. refactoring.guru (opens in a new tab)](https://refactoring.guru/design-patterns)

Read

Previous lesson:Caching strategies

Next lesson:Retries, backoff and jitter

0

## Comments

No comments yet.

Post

## On this page

1. [What a design pattern is](https://whitebox.ac/system-design/concepts/design-patterns#concept)
2. [Strategy, State, Observer](https://whitebox.ac/system-design/concepts/design-patterns#mechanism)
3. [An order lifecycle](https://whitebox.ac/system-design/concepts/design-patterns#scenario)
4. [Drive the order](https://whitebox.ac/system-design/concepts/design-patterns#lab)
5. [Strategy and Observer code](https://whitebox.ac/system-design/concepts/design-patterns#implementation)
6. [The State pattern](https://whitebox.ac/system-design/concepts/design-patterns#state-pattern)
7. [Five more patterns](https://whitebox.ac/system-design/concepts/design-patterns#more-patterns)
8. [What stays true](https://whitebox.ac/system-design/concepts/design-patterns#invariant)
9. [Costs and tradeoffs](https://whitebox.ac/system-design/concepts/design-patterns#costs)
10. [Common mistakes](https://whitebox.ac/system-design/concepts/design-patterns#mistakes)
11. [Related topics and practice](https://whitebox.ac/system-design/concepts/design-patterns#see-also)
12. [Further reading](https://whitebox.ac/system-design/concepts/design-patterns#reading)
