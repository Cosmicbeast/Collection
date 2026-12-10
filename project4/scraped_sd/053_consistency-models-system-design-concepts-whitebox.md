# Consistency models: System design concepts | WhiteBox

Source: https://whitebox.ac/system-design/concepts/consistency-models

---

System Design

17 of 63 lessons read

· 170 XP

27%

Distributed

Performance

Overview

Curriculum

1. 1  Foundations   8/8
2. 2  Data   8/11
  1. [Data modeling](https://whitebox.ac/system-design/concepts/data-modeling)
  2. [Indexes](https://whitebox.ac/system-design/concepts/indexes)
  3. [Transactions and isolation](https://whitebox.ac/system-design/concepts/transactions)
  4. [Storage engines](https://whitebox.ac/system-design/concepts/storage-engines)
  5. [Full-text search](https://whitebox.ac/system-design/concepts/search)
  6. [Replication](https://whitebox.ac/system-design/concepts/replication)
  7. [Sharding](https://whitebox.ac/system-design/concepts/sharding)
  8. [Consistency models](https://whitebox.ac/system-design/concepts/consistency-models)
  9. [Choosing SQL or NoSQL](https://whitebox.ac/system-design/concepts/sql-vs-nosql)
  10. [Distributed transactions](https://whitebox.ac/system-design/concepts/distributed-transactions)
  11. [Consensus and leader election](https://whitebox.ac/system-design/concepts/consensus)
3. 3  Messaging and streams   0/11
4. 4  Patterns   0/12
5. 5  Scale and reliability   0/11
6. 6  AI systems   1/10

1. [Software & Systems](https://whitebox.ac/spaces/system-design)
2. / [Data](https://whitebox.ac/system-design/roadmap)

Lesson 8 of 11

# Consistency models

Explain which values a read may return under linearizable, causal and eventual consistency, and what CAP and PACELC say about partitions and latency.

2,140 words · 10 min read   Ultra Premium Useful background: [Replication](https://whitebox.ac/system-design/concepts/replication), [Transactions and isolation](https://whitebox.ac/system-design/concepts/transactions)

## A consistency model defines which results clients may observe

*A consistency model* specifies which results a client may observe as operations overlap and replicas receive updates. It gives a meaning to a successful read beyond “a server returned this value.” A history records when each operation starts and finishes, which lets us ask whether the observed results satisfy the promised model.

*Linearizability* treats each operation as taking effect at one instant between its invocation and response. Suppose a write changes a register from 1 to 2 and finishes before a read begins. If no other write intervenes, the read must return 2. A read that overlaps the write can return 1 or 2, because either ordering fits within the two operations' intervals.

This contract costs coordination when copies disagree. A nearby replica may answer quickly with an older value, but a service promising linearizable reads must establish that the answer reflects the current authority and committed state. Choose the contract from the user operation: a stale recommendation can be acceptable while a stale ownership check can authorize an invalid action.

## Follow one write across three replicas

Which value may a read return, and what does a stronger answer cost? The scenario below keeps one value on three replicas and follows a single write through three read contracts and a network partition, in seven steps. Step through it with Next, or press Play all.

Its numbers come from a small model. Three replicas sit in three regions: a leader and two followers. A replica answers a user in its own region in 5 ms, and a round trip between two regions takes 60 ms. Each user talks to the follower in their own region, and a follower passes writes on to the leader. A follower the leader does not wait for applies a write 200 ms after the leader acknowledges it. Every replica starts at 1 and the writer saves 2. Stale up to is how long after a write is acknowledged the reader can still be given the old value.

The eventual design answered every read in 5 ms and could hand back 1 after 2 had been saved: for 200 ms on a healthy network, and without limit during the partition. The session token fixed that for the writer alone, at 65 ms for the one read that had to go to the leader. The linearizable design never returned 1. It paid 125 ms on every read and write, and it refused the reader after a timeout when the link was cut.

Each design is a contract with its own price, and the rest of this lesson states them exactly: what linearizable, read-your-writes and eventual consistency allow, what a partition forces, and how causal consistency carries the same kind of version information across users, so that a reply is never shown before the message it answers.

## Linearizable, read-your-writes and eventual consistency

An asynchronously updated follower can return an old value after a newer write has completed elsewhere. A service promising linearizable reads needs a protocol that excludes that result, such as confirming a leader's current authority and committed position. Routing to a process called the leader is insufficient after a partition: another leader may already have been elected.

*Read-your-writes* gives a narrower session promise. After saving a profile, that same user should see the saved version on later reads. The response can carry a minimum version token; a replica handling the next read waits until it has applied that version, forwards the read, or reports that it cannot satisfy the request. Another user can still see an older version under this contract.

*Eventual consistency* allows replicas to differ during propagation and requires them to converge once updates stop and communication continues. It places no maximum duration on stale reads. If the product promises freshness within five seconds, it needs an additional measured and enforced bound. These contracts answer different user requirements, so specify which operations use which guarantee rather than assigning one vague label to the whole database.

## Different contracts constrain different orderings

| Contract | Ordering requirement | What it leaves open |
|---|---|---|
| Linearizable register | One legal order respecting operation intervals | Concurrent writes may be ordered either way |
| Read-your-writes | A session sees its own completed writes | Another session can read an earlier value |
| Causal consistency | Causally dependent operations retain their dependency order | Concurrent independent writes need conflict handling |
| Sequential consistency | One legal order preserving each client's operation order | That order need not preserve cross-client real-time order |
| Eventual convergence | Replicas converge after updates stop and messages propagate | No maximum staleness without an extra bound |

## CAP and PACELC: what partitions and distance force you to choose

Replicas talk over a network, and a replica cannot tell a failed link from a slow one. A *network partition* splits replicas into groups that cannot reach each other. Picture a profile replicated in Mumbai and Singapore when the link between the regions is cut. A write arrives in Mumbai. The Mumbai replica can accept it without telling Singapore, or it can refuse or delay the request until the regions can coordinate.

The *CAP theorem*, conjectured by Eric Brewer in 2000 and proved by Seth Gilbert and Nancy Lynch in 2002, states that during a partition a replicated system cannot both stay linearizable and answer every request at every replica that is still running. If both regions keep answering, Singapore returns the old profile after Mumbai acknowledged the new one. If the system stays linearizable, at least one side must refuse or wait. The C in CAP means linearizability specifically, and the A means that every non-failed node answers, which is narrower than the everyday meaning of available.

CAP is often quoted as “pick two of three”, a framing Brewer called misleading in his 2012 retrospective. Partitions happen whether or not a design allows for them, so the real decision is what each operation does when one occurs, and it can differ by operation: a seat booking can refuse writes on the minority side while a like counter accepts them and merges later. Brewer also located the decision at a timeout. When a reply is late, the system either cancels the operation and gives up availability, or proceeds and risks inconsistency.

*PACELC*, proposed by Daniel Abadi in 2010, adds the case CAP leaves out. If there is a *P*artition, the system trades *A*vailability against *C*onsistency; *E*lse, in normal operation, it trades *L*atency against *C*onsistency. With a healthy network, a linearizable write in the profile example still waits for at least one round trip between the regions before it is acknowledged, while an asynchronously replicated write returns after the local commit. Abadi placed Dynamo and Cassandra in their default configurations in the PA/EL group and fully ACID systems in PC/EC. The latency cost of strong consistency is paid on every request, not only during partitions.

## Causal consistency and ordering without clocks

Causal consistency preserves dependencies that can cross clients and keys. If A posts message M, B reads M and then posts reply R, the write of R depends on the write of M. A replica exposing R must satisfy that dependency before making R visible. Otherwise C can see a reply to a message that appears absent, even though the two records are individually valid.

Read-your-writes alone does not supply that cross-client guarantee. It protects B from losing B's own completed writes, but B's read of A's message must also become part of the dependency information sent with R. A causal protocol carries or checks dependency metadata. If a dependency has not arrived, the system delays visibility or routes the read to a replica that has it.

Wall-clock timestamps cannot order these events reliably, because server clocks drift and clock synchronization can move them forward or backward. A *Lamport clock* gives each event a counter larger than every counter its process has seen so far, which produces a total order consistent with causality but cannot tell whether two events were concurrent. A *version vector*, introduced in the replication lesson, keeps one counter per replica and can make that distinction: when each of two versions has a counter the other lacks, neither saw the other and they are concurrent.

Two clients posting independent messages concurrently creates no causal order between those writes, and replicas may expose them in different orders under a causal contract. Concurrent updates to the same field still require a conflict policy, such as retaining both versions as siblings or an application-defined merge. Causal order cannot infer which independent edit the user intended to keep.

## Write 1, then write 2, then inspect one read

The register begins at 0. The first write sets it to 1 and finishes. The second write sets it to 2. In the first history, that write also finishes before the read starts. Linearizability permits only 2. An eventual read might still return 0 or 1 during propagation. A session reading its own completed second write requires 2 under read-your-writes.

In the overlapping history, the read begins while the second write is in flight. The completed first write still excludes 0 under linearizability, but both 1 and 2 are possible linearization results. For the writer session, the session guarantee by itself only requires its last completed write, 1; observing the in-flight value 2 is also compatible with it.

## Which values may this read return?

For a register written to 1 and then 2, which values may one read return under each contract, and how does the answer change when the read overlaps the second write?

Read contract

Eventual consistency

1. Initial value is 0.
2. The writer completes W(1).
3. The writer completes W(2) before the read starts.
4. The selected client reads the register.

Second write overlaps this read

The reader is the writer session

Observed value

0

#### Allowed values for this history

0, 1, 2

This value satisfies the selected contract for this history.

One register, two ordered writes and one read. Allowed eventual values describe a finite observation, without a convergence deadline or multi-key causal check.

Reset lab

A read of 1 after the second write completed violates linearizability but satisfies eventual consistency. Let the read overlap the second write and 1 becomes a legal linearizable result, because the read may take effect before the write. The stored values are identical in both histories; only the operation intervals differ.

What stays true

A linearizable read must reflect the latest write that completed before the read began; a write that overlaps the read may fall on either side of it.

This is a property of operation intervals, not of servers. A value returned by a leader can still be illegal if that leader had been replaced, and a value from a follower is legal if the follower had applied every preceding write.

## What each contract costs to provide

| Approach | Latency | During a partition or failure |
|---|---|---|
| Read any follower (eventual) | One local read | Keeps answering; may return old values for an unbounded time |
| Session token (read-your-writes) | A local read, plus a wait when the follower is behind the token | Waits, reroutes to the leader, or fails when no copy has caught up |
| Linearizable read from a leader | A heartbeat round with a majority, or a clock-based lease | The minority side must refuse or delay reads |
| Linearizable write across regions | At least one inter-region round trip per write | Writes stop on any side that cannot reach a majority |

## Promises that require more than a replica count

1. Calling eventual consistency a fixed five-second delay. The issueA disconnected replica stays stale for longer than five seconds. The fixSpecify a staleness bound separately and define what happens when it cannot be met.
2. Treating read-your-writes as freshness for every client. The issueA new session still reads 0 after another session wrote 2. The fixScope the guarantee to a carried session or require a global contract.
3. Rejecting an old value from every overlapping read. The issueA read that overlaps W(2) can legally linearize before it and return 1. The fixCompare invocation and response intervals.
4. Assuming W + R > N quorums make reads linearizable. The issueA write in progress reaches one of three replicas; one reader's quorum sees the new value and a later reader's quorum sees the old one. The fixUse a protocol that completes the write before a read can return it, such as repairing stale replicas before the read responds, or a consensus-backed register.
5. Reading CAP as “choose two of three”. The issueA design labeled CA has no defined behavior when its regions lose contact. The fixState what each operation does during a partition: refuse, wait, or accept and reconcile later.

## Follow the ordering into the protocol

### Related topics

- [Replication →](https://whitebox.ac/system-design/concepts/replication)Follower lag, multi-leader conflicts and quorum reads create the stale copies these contracts constrain.
- [Consensus and leader election →](https://whitebox.ac/system-design/concepts/consensus)Replicate one agreed log while preserving committed entries.
- [Transactions and isolation →](https://whitebox.ac/system-design/concepts/transactions)Isolation concerns groups of operations over database state.

## Further reading

- [infoq.com Eric Brewer: CAP twelve years later Brewer on partitions as timeouts and why “two of three” misleads. infoq.com (opens in a new tab)](https://www.infoq.com/articles/cap-twelve-years-later-how-the-rules-have-changed/)
- [jepsen.io Jepsen: Consistency models A map of consistency and isolation models, with what each one allows. jepsen.io (opens in a new tab)](https://jepsen.io/consistency)
- [cs.brown.edu Herlihy and Wing: Linearizability The original definition using concurrent operation histories. cs.brown.edu (opens in a new tab)](https://cs.brown.edu/~mph/HerlihyW90/p463-herlihy.pdf)
- [sigops.org COPS: Causal consistency for wide-area storage A system that checks dependencies before exposing replicated writes. sigops.org (opens in a new tab)](https://www.sigops.org/s/conferences/sosp/2011/current/2011-Cascais/28-lloyd-online.pdf)

Read

Previous lesson:Sharding

Next lesson:Choosing SQL or NoSQL

0

## Comments

No comments yet.

Post

## On this page

1. [Read contracts](https://whitebox.ac/system-design/concepts/consistency-models#concept)
2. [One write, three replicas](https://whitebox.ac/system-design/concepts/consistency-models#three-replicas)
3. [Three common contracts](https://whitebox.ac/system-design/concepts/consistency-models#mechanism)
4. [Compare the contracts](https://whitebox.ac/system-design/concepts/consistency-models#contracts)
5. [CAP and PACELC](https://whitebox.ac/system-design/concepts/consistency-models#cap)
6. [Causal dependencies](https://whitebox.ac/system-design/concepts/consistency-models#causality)
7. [Allowed read values](https://whitebox.ac/system-design/concepts/consistency-models#scenario)
8. [Check a history](https://whitebox.ac/system-design/concepts/consistency-models#lab)
9. [What stays true](https://whitebox.ac/system-design/concepts/consistency-models#invariant)
10. [Operational costs](https://whitebox.ac/system-design/concepts/consistency-models#costs)
11. [Common mistakes](https://whitebox.ac/system-design/concepts/consistency-models#mistakes)
12. [Related topics and practice](https://whitebox.ac/system-design/concepts/consistency-models#see-also)
13. [Further reading](https://whitebox.ac/system-design/concepts/consistency-models#reading)
