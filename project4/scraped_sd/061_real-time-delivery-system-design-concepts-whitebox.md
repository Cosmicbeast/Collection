# Real-time delivery: System design concepts | WhiteBox

Source: https://whitebox.ac/system-design/concepts/real-time-delivery

---

System Design

25 of 63 lessons read

· 250 XP

40%

Distributed

Performance

Overview

Curriculum

1. 1  Foundations   8/8
2. 2  Data   9/11
3. 3  Messaging and streams   7/11
  1. [Message queues](https://whitebox.ac/system-design/concepts/queues)
  2. [Backpressure](https://whitebox.ac/system-design/concepts/backpressure)
  3. [Pub/sub and logs](https://whitebox.ac/system-design/concepts/pub-sub)
  4. [Delivery semantics](https://whitebox.ac/system-design/concepts/delivery-semantics)
  5. [Fan-out on write and read](https://whitebox.ac/system-design/concepts/fan-out)
  6. [Idempotency keys](https://whitebox.ac/system-design/concepts/idempotency)
  7. [Real-time delivery](https://whitebox.ac/system-design/concepts/real-time-delivery)
  8. [Transactional outbox](https://whitebox.ac/system-design/concepts/transactional-outbox)
  9. [Case study: news feed](https://whitebox.ac/system-design/concepts/news-feed)
  10. [Change data capture](https://whitebox.ac/system-design/concepts/cdc)
  11. [Stream processing](https://whitebox.ac/system-design/concepts/stream-processing)
4. 4  Patterns   0/12
5. 5  Scale and reliability   0/11
6. 6  AI systems   1/10

1. [Software & Systems](https://whitebox.ac/spaces/system-design)
2. / [Messaging and streams](https://whitebox.ac/system-design/roadmap)

Lesson 7 of 11

# Real-time delivery

Push updates with long polling, Server-Sent Events or WebSockets, route them through gateways and resume a dropped connection without losing messages.

3,300 words · 15 min read   Ultra Premium Useful background: [API design](https://whitebox.ac/system-design/concepts/api-design), [Pub/sub and logs](https://whitebox.ac/system-design/concepts/pub-sub), [Fan-out on write and read](https://whitebox.ac/system-design/concepts/fan-out)

## Real-time delivery sends an update to a client that is already waiting

*Real-time delivery* puts a change made on the server onto a user's screen within a second or so, without a reload. A chat message from Asha should appear on Ravi's phone, a delivery partner's position should move on the order-tracking map, and a cricket score should change while the page is open. HTTP makes this harder than it sounds: a server answers requests and cannot start a conversation, so the client either asks again and again or keeps open a channel that the server can write to.

Every design has three parts. A *transport* carries updates to one connected client: repeated polls, a held request, a Server-Sent Events stream or a WebSocket. *Routing* finds the server that holds that client's connection, because the service that produced the update usually runs on a different machine. *Recovery* fills the gap when a connection drops, which happens constantly as phones change networks, laptops sleep and servers restart. The transport is the visible choice, while routing and recovery decide whether every message arrives.

Take Ravi's group chat. Asha sends a message at 10:00:01. The chat service stores it as message 42 of the chat and has to show it to the five members who are online, on whichever gateway servers hold their connections. Ravi's train entered a tunnel at 10:00:00, so the same design must also make sure that his phone shows message 42 after it reconnects, even though no connection to him existed when the message was sent.

Input

Asha sends message 42 to a group of 6; Ravi's connection dropped a second earlier

Output

online members receive it over their open connections within about 100 ms; Ravi reconnects, asks for messages after 41, and receives 42 from stored history

## Follow a message to a million open screens

How does a new message reach a million open screens, and what does each way of sending it cost the servers? The scenario below takes one chat app from polling to open connections on gateways, then lets a gateway crash, in six steps. Step through it with Next, or press Play all.

Its numbers come from a small model. The app has 1,000,000 screens open and each receives a message about every 100 seconds. A message takes 50 ms to cross the network, and the chat service starts on servers that answer 400,000 requests a second. With polling, a message waits half the interval on average for the next poll, then the trip back. A held request times out after 30 seconds, and a gateway holds 100,000 connections.

Message wait is the mean time from a message being stored to an open screen showing it. Requests counts what the screens send in order to receive messages, not the messages they write.

Polling every 3 seconds cost 333,333 requests a second for a 1.6 s wait, and polling every second tripled the requests to save one second. Holding the request open, and then keeping one connection open for good, brought the wait to 50 ms, the time of one trip across the network. The price was 1,000,000 open connections, which is why they sit on gateways.

Then a gateway crashed and 5,000 messages had no connection to travel on. They arrived because each one was stored with a sequence number, and each screen asked for what came after the last one it had shown. The sections below take the transports one at a time, then the gateways, then that resume step.

## Polling asks again on a timer; long polling waits for an answer

*Short polling* repeats an ordinary request on a timer, for example `GET /chats/c9/messages?after=41` every 3 seconds. Each response carries the messages after the given sequence number, and the client moves its cursor to the last one it received. It works through every proxy, needs no special server support, and a failed request costs nothing because the next one carries the same cursor. Its costs follow from the timer. A message waits for the next poll, about half the interval on average, and in a quiet chat most polls return nothing while still paying for TLS, headers, authentication and a database read.

A rough budget makes that concrete. One million open chat screens polling every 3 seconds send about 333,000 requests a second, nearly all of them empty. Polling every second cuts the average wait to about half a second and triples the request rate.

*Long polling* sends the same request but lets the server hold it until a message exists or a timeout passes. When message 42 is stored, the server answers the held request at once; the client processes the response and immediately sends the next request with `after=42`. RFC 6202 describes the resulting latency: an update usually needs one network transit, but one that arrives just after a response has left must wait for the client's next request, so the worst case exceeds three transits. The same RFC recommends a timeout of about 30 seconds, because proxies and load balancers close requests that stay idle much longer.

Long polling removes the empty responses but still costs one full HTTP request for each batch of updates, and every held request occupies a connection on the server. It remains reasonable when updates are rare or the network path blocks streaming, and some real-time client libraries fall back to it when a WebSocket cannot be opened.

## Server-Sent Events stream text events over one response

*Server-Sent Events* (SSE) keep a single HTTP response open and write events into it as they happen. The response has the content type `text/event-stream`, and each event is a few lines of text followed by a blank line. In a browser, the `EventSource` object parses the stream and calls a handler for every event.

Text

```
HTTP/1.1 200 OKContent-Type: text/event-streamCache-Control: no-cacheretry: 2000id: 42data: {"chat":"c9","from":"asha","text":"Reached the station"}id: 43data: {"chat":"c9","from":"meera","text":"Coming"}
```

An SSE response.

retry

sets the reconnection delay in milliseconds, and

id

labels each event.

Reconnection is part of the standard. When the stream breaks, the browser waits for the reconnection time and requests the same URL again with a `Last-Event-ID` header holding the last `id` it received. The server reads that header, sends the events after 42 from its stored history, and then continues live. Each browser picks its own default wait, a few seconds, unless the server sets `retry`. A response with a status other than 200 or the wrong content type ends reconnection for good, which gives the server a way to tell a client to stop.

SSE flows only from server to client; the client sends its own messages with ordinary POST requests. It carries text, so binary data has to be encoded. Over HTTP/1.1 a browser opens at most six connections per domain, shared by every tab, so a user with several tabs of the same app open can exhaust them. Over HTTP/2 the streams share one connection, with a negotiated limit that defaults to 100 concurrent streams.

## WebSockets turn one connection into a two-way channel

A *WebSocket* starts as an HTTP request carrying `Upgrade: websocket`. If the server agrees, it answers `101 Switching Protocols`, and from then on both sides send framed messages over the same TCP connection in either direction (RFC 6455). Typing indicators, multiplayer moves and cursors in a shared document use this two-way channel, because each event becomes a small frame instead of a new HTTP request with its headers.

The protocol defines frames, Ping and Pong control frames for checking that the other side is alive, and close codes such as 1000 for a normal close and 1001 when an endpoint is going away. It defines no message ids, acknowledgments or replay. If the connection drops just after the server wrote message 42 into its socket buffer, nothing in the protocol tells either side whether the phone received it. Applications add that layer: each message carries a sequence number, the client remembers the last one it processed, and a reconnecting client sends something like `{"resume": "c9", "after": 41}` as its first frame.

A WebSocket is also stateful for the infrastructure. The connection stays on one server process for its whole life, so restarting that process disconnects every client on it, and a load balancer closes connections that stay quiet past its idle timeout unless one side sends Pings. A deploy that replaces a server holding 50,000 sockets should drain them over minutes rather than closing all of them in the same second.

## Four ways to deliver server updates to a browser

| Transport | Delay | Cost per update | Direction | After a dropped connection |
|---|---|---|---|---|
| Short polling | Half the interval on average | A request per poll, most of them empty | Client asks | The next poll carries the cursor |
| Long polling | One transit, at worst a little over three | A request per response | Client asks | The next request carries the cursor |
| Server-Sent Events | One transit | A few bytes on an open response | Server to client | The browser reconnects with Last-Event-ID; the server must replay |
| WebSocket | One transit | A small frame | Both directions | The application sends its last sequence number; the server must replay |

Choose the simplest transport that meets the delay and direction the feature needs. A dashboard that refreshes every 30 seconds should poll. Notifications, live scores, order status and streamed model output flow one way and fit SSE well, with automatic reconnection over ordinary HTTP infrastructure. Chat, games and shared editing send frequent messages in both directions, which justifies a WebSocket and the connection management it brings.

## Deliver eight messages, then drop the network

Eight chat messages leave the server over 19 seconds while the reader sends two of their own. How long does each message wait, and how many requests does each transport spend? Then cut the network from 8 to 13 seconds: which transports still deliver messages 5 and 6, and what does a stream need in order to deliver them?

Poll every 3 s

Long polling

Server-Sent Events

WebSocket

Drop the network from 8 s to 13 s

- **Request or connection attempt
- **Your messages

Requests and connections

10

Empty responses

3

Messages lost

0

Average delay

2.0 s

Worst delay

3.0 s

Your 2 messages

2 separate POST requests

A message waits for the next poll, 2.0 s on average, and 3 of 8 polls come back empty.

| Message | Sent | Received | Delay |
|---|---|---|---|
| 1 | 1.00 s | 3.10 s | 2.1 s |
| 2 | 2.40 s | 3.10 s | 700 ms |
| 3 | 4.20 s | 6.10 s | 1.9 s |
| 4 | 4.21 s | 6.10 s | 1.9 s |
| 5 | 9.50 s | 12.10 s | 2.6 s |
| 6 | 10.40 s | 12.10 s | 1.7 s |
| 7 | 15.10 s | 18.10 s | 3.0 s |
| 8 | 18.70 s | 21.10 s | 2.4 s |

Polling every 3 seconds delivers a message 2.0 seconds after it was sent on average and spends 10 requests, 3 of them polls that return nothing. Long polling brings the average down to about 60 ms with 11 requests. Its slowest message is message 4, which arrives 0.01 seconds after message 3, while no request is held, and waits 140 ms, almost three transits. Both streams deliver every message in 50 ms over one connection, and the WebSocket also carries the reader's two messages as frames instead of POST requests.

During the outage, the attempts at 10 and 12 seconds fail. Both polling transports recover without help because every request names the last message received. The streams reconnect at 14 seconds; without a resume position they never see messages 5 and 6, and with one the server replays both at 14.1 seconds. The lab assumes every client notices the outage at once. Without heartbeats, a connection that has silently stopped carrying data can look open for minutes.

## Gateway servers hold connections, and a routing layer finds them

At scale, connections end on a fleet of *gateway servers* whose job is to hold sockets, authenticate them and forward messages. A gateway with 100,000 open connections spends memory on every socket's buffers and session state but little CPU while they are idle. The chat service that stores message 42 runs elsewhere and does not know which gateways hold the six members of the group.

Two routing designs are common. In the first, a *connection registry* maps each user to the gateway holding their connection, for example `user:ravi -> gw-7` in Redis with an expiry that the gateway keeps refreshing. The chat service looks up the five online members and sends message 42 to each of their gateways. In the second, gateways subscribe to *topics*: a gateway subscribes to chat c9 when the first member of c9 connects to it, and the chat service publishes each message once to that topic. Topic routing sends one copy per gateway instead of one per user, which matters for a channel whose 50,000 members are spread over 40 gateways.

Slack described this layout in 2023. Stateful channel servers hold each channel's recent history and are assigned channels by consistent hashing; gateway servers in several regions hold users' WebSocket connections and subscribe to channel servers on their behalf. Slack reported delivering messages worldwide within about 500 ms.

The routing layer usually delivers at most once. Redis Pub/Sub, for example, drops a message for a subscriber that is disconnected at that moment. That is acceptable only because the durable copy lives in the chat database or a log. Fan-out to connected users is the fast path; stored history, read by sequence number, is what makes delivery complete.

## Resume from the last sequence number after every reconnect

Ordering and resumption need a *sequence number per stream*: per chat, per user inbox or per order. The server assigns 41, 42, 43 as it stores each message, and the client keeps the highest number it has processed. On reconnect the client sends that number, as `Last-Event-ID` on an SSE request, as the `after` cursor of a poll, or as the first frame of a new WebSocket. The server reads its history after that number, sends the missing messages, and then switches to live delivery.

The switch from history to live is where messages go missing or arrive twice. Suppose the gateway reads history up to 45 and subscribes to live updates a moment later; message 46, published in between, appears in neither. Subscribe first and buffer live messages, then read and send history, then send the buffered messages numbered above the last history message and drop the rest. The client ignores any sequence number it has already processed, so a duplicate does no harm.

The client can detect gaps too. If Ravi's phone holds 41 and then receives 43, message 42 is missing, and the client asks for it instead of trusting the live stream. History needs a retention limit, and a client that returns after that limit, such as a laptop asleep for a week, should be told to reload its state from scratch instead of receiving a partial replay.

Reconnection itself needs pacing. When a gateway holding 80,000 connections restarts, 80,000 clients reconnect. If all of them retry after exactly one second, the replacement gateway and the authentication service receive 80,000 handshakes in the same second, and the failures trigger another synchronized wave. Exponential backoff with random jitter spreads the attempts out, and a server can send SSE `retry` values to slow clients down.

## Push notifications reach apps that are not running

Open connections reach only users whose app or tab is open. A phone app in the background holds no socket, so its alerts go through the platform's push service: Apple Push Notification service (APNs) on iOS and Firebase Cloud Messaging (FCM) on Android. The backend sends an HTTPS request with the device's token to the provider, and the operating system shows the notification or wakes the app. Browsers have the same mechanism for web apps, standardized as Web Push in RFC 8030, where a `TTL` header tells the push service how long to keep a message for a device that is offline.

These services keep messages for offline devices only in limited ways. APNs keeps only the most recent notification for each app while a device is offline. FCM keeps messages for up to 28 days by default and lets a newer message with the same collapse key replace an older one. Treat a push as a hint, such as "new messages in c9": when the user opens the app, it connects and resumes from its last sequence number, which fetches the actual content.

A notification path checks presence first. If Ravi has an open connection, deliver over it; if not, send a push. Apply user preferences and quiet hours, deduplicate with a notification id, and limit the rate per user so a busy group does not buzz a phone 200 times in an hour.

What stays true

A client that reconnects with the last sequence number it processed receives every later message of that stream exactly once and in order, whether the message was published before, during or after the drop.

The open connection only shortens the delay. Completeness comes from stored history read by sequence number, a handover from history to live that leaves no gap, and a client that ignores numbers it has already processed.

## What keeping a million users connected costs

| Decision | What it costs | What it buys |
|---|---|---|
| Open connections | Memory and a file descriptor per socket on the gateways; a gateway restart reconnects all of its clients | Updates within one network transit |
| Heartbeats every 30 s | About 33,000 small frames a second for one million clients | Dead connections found and closed instead of holding memory |
| History retention | Storage for each stream's recent messages | Clients that resume after a drop instead of reloading everything |
| Topic routing to gateways | A pub/sub tier and subscription bookkeeping on every gateway | One copy per gateway instead of one per member for large channels |
| Push notifications | Provider calls, device token upkeep and preference checks | Alerts for users whose app is closed |

## Real-time designs that lose or repeat messages

1. Treat the open connection as the delivery guarantee. The issueRavi's phone loses signal for five seconds; messages 5 and 6 are written to a socket nobody reads, and the reconnected stream starts at message 7. The fixStore messages with per-stream sequence numbers and replay from the client's last number on every reconnect.
2. Read history first, then subscribe to live updates. The issueMessage 46 is published between the history read and the subscription, so it is in neither and the client never shows it. The fixSubscribe and buffer first, then read history, then merge the two by sequence number and drop duplicates.
3. Reconnect every client after the same fixed delay. The issueA gateway restart produces 80,000 reconnection attempts in one second; authentication times out, and the failures cause another synchronized wave. The fixUse exponential backoff with random jitter, and let the server stretch the delay when it is overloaded.
4. Route one copy per member through the pub/sub tier. The issueA message in a 50,000-member channel becomes 50,000 broker messages, although the members sit on only 40 gateways. The fixRoute by topic to gateways and let each gateway copy the message to its local sockets.
5. Put the whole message in a push notification and count it as delivered. The issueAPNs keeps only the latest notification for an offline device, so after a flight the user sees one of twelve messages. The fixSend pushes as hints and fetch the content by sequence number when the app opens.

## Real-time delivery in feeds, chat and tracking

### Related topics

- [Fan-out on write and read →](https://whitebox.ac/system-design/concepts/fan-out)The same one-to-many delivery, prepared in stored feeds instead of sent over live connections.
- [Pub/sub and logs →](https://whitebox.ac/system-design/concepts/pub-sub)Topics and subscriptions that carry events between services before they reach gateways.
- [Delivery semantics →](https://whitebox.ac/system-design/concepts/delivery-semantics)Why a dropped connection turns delivery into at least once, with duplicates to ignore.
- [Load balancing →](https://whitebox.ac/system-design/concepts/load-balancing)Long-lived connections stay on one server, so balancing happens when they open.
- [Backpressure →](https://whitebox.ac/system-design/concepts/backpressure)A slow client must not make its gateway buffer messages without limit.

## Further reading

- [html.spec.whatwg.org WHATWG HTML: Server-sent events The event stream format, the Last-Event-ID header and the reconnection rules. html.spec.whatwg.org (opens in a new tab)](https://html.spec.whatwg.org/multipage/server-sent-events.html)
- [developer.mozilla.org MDN: Using server-sent events EventSource in practice, including the connection limit without HTTP/2. developer.mozilla.org (opens in a new tab)](https://developer.mozilla.org/en-US/docs/Web/API/Server-sent_events/Using_server-sent_events)
- [rfc-editor.org RFC 6455: The WebSocket Protocol The upgrade handshake, framing, Ping and Pong, and close codes. rfc-editor.org (opens in a new tab)](https://www.rfc-editor.org/rfc/rfc6455.html)
- [rfc-editor.org RFC 6202: Long polling and streaming in HTTP Latency, timeouts and the known problems of pushing over HTTP. rfc-editor.org (opens in a new tab)](https://www.rfc-editor.org/rfc/rfc6202.html)
- [slack.engineering Slack Engineering: Real-time messaging Channel servers, gateway servers and consistent hashing behind Slack's message delivery. slack.engineering (opens in a new tab)](https://slack.engineering/real-time-messaging/)
- [redis.io Redis: Pub/Sub At-most-once delivery to connected subscribers, and Streams for messages that must persist. redis.io (opens in a new tab)](https://redis.io/docs/latest/develop/pubsub/)
- [developer.apple.com Apple: Sending notification requests to APNs Expiration, collapse ids and what APNs keeps while a device is offline. developer.apple.com (opens in a new tab)](https://developer.apple.com/documentation/usernotifications/sending-notification-requests-to-apns)
- [firebase.google.com Firebase: Setting the lifespan of a message TTL limits and delivery to Android devices that were offline. firebase.google.com (opens in a new tab)](https://firebase.google.com/docs/cloud-messaging/customize-messages/setting-message-lifespan)

Read

Previous lesson:Idempotency keys

Next lesson:Transactional outbox

0

## Comments

No comments yet.

Post

## On this page

1. [Real-time delivery](https://whitebox.ac/system-design/concepts/real-time-delivery#concept)
2. [A million open screens](https://whitebox.ac/system-design/concepts/real-time-delivery#million-screens)
3. [Short and long polling](https://whitebox.ac/system-design/concepts/real-time-delivery#polling)
4. [Server-Sent Events](https://whitebox.ac/system-design/concepts/real-time-delivery#sse)
5. [WebSockets](https://whitebox.ac/system-design/concepts/real-time-delivery#websockets)
6. [Choosing a transport](https://whitebox.ac/system-design/concepts/real-time-delivery#compare)
7. [Compare the transports](https://whitebox.ac/system-design/concepts/real-time-delivery#lab)
8. [Gateways and fan-out](https://whitebox.ac/system-design/concepts/real-time-delivery#routing)
9. [Reconnect and resume](https://whitebox.ac/system-design/concepts/real-time-delivery#recovery)
10. [Push notifications](https://whitebox.ac/system-design/concepts/real-time-delivery#push)
11. [What stays true](https://whitebox.ac/system-design/concepts/real-time-delivery#invariant)
12. [Capacity and cost](https://whitebox.ac/system-design/concepts/real-time-delivery#costs)
13. [Common mistakes](https://whitebox.ac/system-design/concepts/real-time-delivery#mistakes)
14. [Related topics and practice](https://whitebox.ac/system-design/concepts/real-time-delivery#see-also)
15. [Further reading](https://whitebox.ac/system-design/concepts/real-time-delivery#reading)
