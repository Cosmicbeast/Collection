# Security basics: System design concepts | WhiteBox

Source: https://whitebox.ac/system-design/concepts/security

---

System Design

36 of 63 lessons read

· 360 XP

57%

Distributed

Performance

Overview

Curriculum

1. 1  Foundations   8/8
2. 2  Data   9/11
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
3. 3  Messaging and streams   9/11
4. 4  Patterns   9/12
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

Lesson 9 of 12

# Security basics

Design controls for broken access control, injection and server-side request forgery, and handle TLS, secrets and abuse limits.

2,487 words · 12 min read   Ultra Premium Useful background: [Authentication and authorization](https://whitebox.ac/system-design/concepts/auth), [Rate limiting](https://whitebox.ac/system-design/concepts/rate-limiting)

## Security basics: the attack classes that change a design

Security in system design means placing controls where untrusted input meets something that trusts it: a database that runs text as a query, a server that fetches any URL it is given, a handler that returns whichever record ID is asked for. Each of these is a *trust boundary*. Most serious vulnerabilities come from a small set of classes that recur at those boundaries, and each class has a structural fix that belongs in the design rather than in a later patch.

The *OWASP Top 10* is the standard ranking of these classes for web applications. Its 2025 edition puts Broken Access Control first and now counts server-side request forgery (SSRF) within it. Security Misconfiguration is second, Software Supply Chain Failures third, Cryptographic Failures fourth and Injection fifth. Three classes change an architecture directly: access control decides where ownership is checked, SSRF decides what the network lets a server reach, and injection decides how queries are built.

A concrete case: an app imports a profile photo from a URL the user pastes. On a cloud virtual machine, a fetch of `http://169.254.169.254/latest/meta-data/` can expose the instance role's temporary credentials through the paths beneath it. A better regular expression does not fix this. A fetcher that resolves the name, refuses internal addresses, connects to the address it checked and runs where the metadata service demands a token does.

## Check ownership on the object, on the server, on every request

*Broken access control* means a caller can act outside their permissions. The common forms are an *insecure direct object reference* (IDOR), where `GET /orders/1044` returns any order whose ID the caller guesses; missing checks on write paths, where the UI hides a button but the API accepts the call; and *mass assignment*, where `PATCH /users/me` with `{"role": "admin"}` updates a field the form never showed, because the handler copies the whole request body into the row.

The fix is structural. Load the object, then compare its owner or tenant with the authenticated caller before returning or changing it. Better still, put the caller into the query, so a forgotten check returns nothing instead of someone else's row. Accept writes only through an explicit list of updatable fields. Deny by default, so a new route without a rule fails closed, and test authorization with a second account that should be refused.

Python

```
@app.get("/orders/<order_id>")def get_order(order_id):    order = db.fetch_one(        "SELECT id, total, status FROM orders WHERE id = %s AND account_id = %s",        (order_id, current_user.account_id),    )    if order is None:        abort(404)  # the same answer for missing and for not yours    return order
```

Ownership enforced inside the query, with the values passed as parameters.

Returning `404` for an order that exists but belongs to someone else also avoids confirming that the ID is valid. Unguessable IDs such as random UUIDs slow casual enumeration but are not a control, because IDs leak through URLs, logs and shared links. The ownership check is what makes a leaked ID harmless.

## Keep data out of the code channel

*Injection* happens when input is concatenated into text that another component interprets as code: SQL, a shell command, an LDAP filter or an HTML page. The query `"SELECT * FROM users WHERE email = '" + email + "'"` with the email `' OR '1'='1` matches every user. Escaping by hand fails on the next encoding trick. The structural fix sends the query and the values separately. In a *parameterized query* (a prepared statement), the database parses `WHERE email = $1` once and treats the value only as data, whatever characters it contains. OWASP's SQL Injection Prevention Cheat Sheet lists this as the primary defense.

The same rule covers other interpreters. Pass arguments to a process as a list rather than one shell string, render HTML through a template engine that escapes by context, and treat a model prompt that mixes instructions with retrieved documents as the same class of problem. Identifiers such as a sort column cannot be parameters, so map them through a fixed table, for example `{"price": "price", "newest": "created_at"}`, and reject anything else.

## A server that fetches URLs needs an egress policy

*Server-side request forgery* turns your server into the attacker's proxy. Features that fetch a user-supplied URL, such as link previews, webhooks, avatar imports and PDF renderers, run inside your network, where they can reach admin panels, databases and the cloud metadata service at `169.254.169.254` that internet clients cannot. A string deny-list fails because one address has many spellings: `http://2852039166/` is `169.254.169.254` written as one decimal number, and a DNS name the attacker controls can resolve to any internal address.

OWASP's SSRF Prevention Cheat Sheet describes layered defenses that follow the mechanism. Allow only the schemes and ports the feature needs. Resolve the host name, and reject the request if any resolved address is loopback, private or link-local. Connect to the address you checked rather than letting the HTTP client resolve the name again, because a server with a zero TTL can answer the second lookup differently; this is *DNS rebinding*. Disable redirects, or validate every hop, because a public URL can answer `302` with `http://10.0.0.5/admin`.

The network should enforce the same policy. Run fetchers in a subnet or behind an egress proxy that cannot reach internal services. On AWS, require IMDSv2 (`HttpTokens=required`). It demands a session token obtained by a `PUT` request whose response has a hop limit of 1 by default, so a forwarded `GET` cannot read credentials and the token does not survive an extra network hop such as a container bridge. AWS still accepts IMDSv1 by default unless the launch settings, the account default or the AMI require tokens, so set it explicitly.

## Six import URLs against four egress checks

An avatar import fetches whatever URL a user submits. Which of these six URLs reach an internal address under each check, and which bypass does each added layer close?

No check

Host deny-list

Resolve and check the address

Pin the address, no redirects

- `https://images.example.com/cat.png` DNS answer 93.184.215.14 Fetched a public address, 93.184.215.14.
- `http://169.254.169.254/latest/meta-data/` Literal address 169.254.169.254 Reached 169.254.169.254.
- `http://2852039166/latest/meta-data/` Literal address 169.254.169.254 Reached 169.254.169.254.
- `https://img.attacker.example/a.png` DNS answer 169.254.169.254 Reached 169.254.169.254.
- `https://rebind.attacker.example/a.png` DNS answers 93.184.215.14, then 10.0.0.5 Fetched a public address, 93.184.215.14.
- `https://short.attacker.example/a.png` DNS answer 93.184.215.14· redirects to http://10.0.0.5:8080/admin Reached 10.0.0.5 by following the redirect.

4 of 6 imports reached an internal address.

Internal means loopback, private or link-local IPv4. 169.254.169.254 is the cloud instance metadata service.

Reset lab

With no check, four of the six reach an internal address. The host deny-list stops only the literal `169.254.169.254`; the decimal spelling and the attacker’s DNS name pass it. Resolving and checking the address stops both, but two still get through: the rebinding name passes the check with a public answer and connects to `10.0.0.5` on the second lookup, and the short link passes and then redirects inside. Connecting to the checked address and refusing redirects stops all four, while the ordinary image still loads.

With no check at all, the rebinding URL fetches a public image. The second lookup that the check introduced created the gap, which is why the fetch must reuse the checked address.

## Stop the same fetches in three places

Where should a request that must not happen be stopped? The scenario below follows the avatar import from the lab above through six steps, from no check at all to a check in the network itself. Step through it with Next, or press Play all.

Its numbers come from the lab's own model: the same six URLs, the same DNS answers, and for the avatar service's check, the lab's last one. Each feature fetches each URL once. The model assumes that once the egress proxy exists it is the fetchers' only route out of the network, and that a fetch is a plain GET, so it can neither send a PUT request nor add a header.

Each control stopped only what passed through it. IMDSv2 protected the metadata service and left the admin panel open. The avatar service's check covered the avatar service and not the feature written after it. The proxy covered every fetch, because every fetch had to pass it.

So put a control where no path can go around it, and keep the narrower ones as a second line. The rest of this lesson covers the controls around traffic that is allowed: TLS for data in transit, secrets for the credentials services hold, and limits for requests that are valid but abusive.

## TLS protects data in transit, and certificates now expire quickly

*TLS* gives a connection confidentiality, integrity and server authentication: the client checks that the certificate chains to a trusted authority and names the host it meant to reach. TLS 1.3 (RFC 8446) completes a full handshake in one round trip and keeps only key exchanges with forward secrecy, so a key stolen later cannot decrypt recorded traffic. RFC 9325, the current IETF recommendations, says implementations must support TLS 1.2, should support TLS 1.3 and prefer it, and must not negotiate TLS 1.0 or 1.1. HSTS (RFC 6797) tells browsers to use HTTPS for a host for a stated period, so a later `http://` link cannot be downgraded by a network attacker.

Decide deliberately what happens after TLS ends at the load balancer. Traffic from there to services crosses networks you may not fully control, so zero-trust designs use mTLS internally, which also gives each service an identity. Certificate lifetimes are shrinking. Under CA/Browser Forum ballot SC-081, the maximum validity of a public TLS certificate fell to 200 days on 15 March 2026 and falls to 100 days in March 2027 and 47 days in March 2029. Renewal must be automated, for example with ACME, and expiry belongs on a monitored dashboard.

## Secrets belong in a manager, scoped and rotated

A *secret* is any value that grants access: database passwords, API keys, signing keys and OAuth client secrets. A secret committed to a repository, built into a container image or printed in a log is copied everywhere those artifacts go, and it stays valid until someone rotates it. Keep secrets in a manager such as HashiCorp Vault, AWS Secrets Manager or Google Secret Manager, deliver them to the process at run time, and give each service its own secret with only the permissions it needs.

Prefer credentials that expire on their own. Vault's database secrets engine creates a database user for each lease and removes it when the lease ends, and cloud workload identity replaces stored keys with tokens issued to the running workload. Plan rotation before an incident: when a key leaks you need to know every consumer, roll out a new key, accept both during the switch and then revoke the old one. OWASP's Secrets Management Cheat Sheet covers this lifecycle, along with detecting secrets that reach a repository.

Misconfiguration is the second most common class for a reason. In 2019 Capital One reported that an outsider had obtained data on about 100 million people in the United States and about 6 million in Canada; US prosecutors described the entry point as a misconfigured web application firewall. Configuration that grants broad permissions deserves the same review as code.

## Rate limits and quotas stop abuse that valid requests can cause

Some attacks use only valid requests. *Credential stuffing* replays username and password pairs leaked from other sites against your login page. If 0.1% of those pairs still work on your site, a bot making 1,000 attempts a second takes over an account every second. Creating thousands of accounts to claim a promotion, scraping every product page and sending expensive searches in a loop all pass authentication and authorization. OWASP's API Security Top 10 lists this as API4:2023, Unrestricted Resource Consumption.

Limit by the dimension the attacker controls least. Login limits apply per account as well as per IP address, because guessing spread across many addresses stays under a per-address limit; password-reset limits apply per email address; expensive endpoints get per-key quotas lower than cheap reads. Credential stuffing usually tries each account only once, so it passes both login limits. What stops it is friction that grows with failures across the whole login page, such as delays or a challenge, MFA where the risk is high, and checking passwords against breached lists. Alert on spikes in failed sign-ins, because detection is what turns a limit into a response.

What stays true

Wherever untrusted input meets a component that trusts it, a structural control decides the outcome: ownership checked on the object, data kept out of code, outbound requests restricted to allowed addresses, and credentials scoped to one service and limited in time.

## Each attack class has a control that belongs in the design

| Class | Example | Design control |
|---|---|---|
| A01 Broken Access Control | `GET /orders/1044` returns another account’s order | Owner check inside the query; deny by default |
| A01 Broken Access Control (SSRF) | An avatar import fetches the metadata service | Egress allow-list, checked and pinned address, IMDSv2 |
| A02 Security Misconfiguration | A public storage bucket or a default admin password | Configuration as code, reviewed, with drift checks |
| A04 Cryptographic Failures | Passwords hashed with SHA-256 | Argon2id for passwords; TLS 1.2 or 1.3 only |
| A05 Injection | `' OR '1'='1` in a login query | Parameterized queries; fixed tables for identifiers |
| A07 Authentication Failures | Credential stuffing on the login page | MFA, breached-password checks, a challenge when failures rise |
| A09 Security Logging and Alerting Failures | A breach discovered months later | Audit logs for sign-in and admin actions, with alerts |

## Patches at the edges miss the class underneath

1. Blocking internal URLs with a string deny-list. The issue`http://2852039166/` or an attacker’s DNS name reaches `169.254.169.254`. The fixResolve, check every address, connect to that address, and refuse or recheck redirects.
2. Building SQL with string formatting and escaping quotes by hand. The issue`' OR '1'='1` or an encoding trick changes the meaning of the query. The fixUse parameterized queries, and map identifiers such as sort columns through a fixed table.
3. Hiding a button instead of checking permission in the API. The issueA direct `POST` performs the hidden action. The fixAuthorize every request on the server against the object it touches.
4. Committing a secret and deleting it in the next commit. The issueThe key stays in the repository history and in every clone. The fixRotate the key immediately, and block such commits with secret scanning.
5. Rate limiting sign-in only by IP address. The issueCredential stuffing from thousands of addresses stays under every per-address limit. The fixAdd a challenge when failures rise across the whole login page, check passwords against breached lists, and require a second factor for risky sign-ins. A per-account limit alone misses stuffing, which tries each account once.

## Related topics and practice

### Related topics

- [Authentication and authorization →](https://whitebox.ac/system-design/concepts/auth)Sessions, tokens and the authorization models that access checks enforce.
- [Rate limiting →](https://whitebox.ac/system-design/concepts/rate-limiting)Token buckets, sliding windows and where the limiter runs.
- [Guardrails and safety →](https://whitebox.ac/system-design/concepts/guardrails)Prompt injection is injection with a language model as the interpreter.
- [API design →](https://whitebox.ac/system-design/concepts/api-design)Status codes and error bodies that do not reveal whether an object exists.

## Further reading

- [top10.owasp.org OWASP Top 10:2025 The current ranking of web application risk classes. top10.owasp.org (opens in a new tab)](https://top10.owasp.org/2025/)
- [cheatsheetseries.owasp.org OWASP SSRF Prevention Cheat Sheet Allow-lists, address checks, redirects and DNS rebinding. cheatsheetseries.owasp.org (opens in a new tab)](https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html)
- [cheatsheetseries.owasp.org OWASP SQL Injection Prevention Cheat Sheet Prepared statements and the other defenses, in order. cheatsheetseries.owasp.org (opens in a new tab)](https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html)
- [cheatsheetseries.owasp.org OWASP Authorization Cheat Sheet Deny by default, object-level checks and testing. cheatsheetseries.owasp.org (opens in a new tab)](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html)
- [cheatsheetseries.owasp.org OWASP Secrets Management Cheat Sheet Storing, rotating and detecting secrets. cheatsheetseries.owasp.org (opens in a new tab)](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html)
- [api-security.owasp.org OWASP API4:2023 Unrestricted Resource Consumption Abuse through valid but expensive requests. api-security.owasp.org (opens in a new tab)](https://api-security.owasp.org/editions/2023/en/0xa4-unrestricted-resource-consumption)
- [docs.aws.amazon.com AWS: Configure the Instance Metadata Service Requiring IMDSv2 and setting the hop limit. docs.aws.amazon.com (opens in a new tab)](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/configuring-instance-metadata-service.html)
- [rfc-editor.org RFC 9325: Recommendations for secure use of TLS Protocol versions and configuration, BCP 195. rfc-editor.org (opens in a new tab)](https://www.rfc-editor.org/rfc/rfc9325)
- [cabforum.org CA/Browser Forum ballot SC-081 The schedule that shortens public certificate lifetimes to 47 days. cabforum.org (opens in a new tab)](https://cabforum.org/2025/04/11/ballot-sc081v3-introduce-schedule-of-reducing-validity-and-data-reuse-periods/)

Read

Previous lesson:Authentication and authorization

Next lesson:Sagas

0

## Comments

No comments yet.

Post

## On this page

1. [Trust boundaries](https://whitebox.ac/system-design/concepts/security#concept)
2. [Broken access control](https://whitebox.ac/system-design/concepts/security#access-control)
3. [Injection](https://whitebox.ac/system-design/concepts/security#injection)
4. [Server-side requests](https://whitebox.ac/system-design/concepts/security#ssrf)
5. [Filter outbound requests](https://whitebox.ac/system-design/concepts/security#lab)
6. [Where a fetch is stopped](https://whitebox.ac/system-design/concepts/security#where-it-stops)
7. [TLS everywhere](https://whitebox.ac/system-design/concepts/security#tls)
8. [Secrets](https://whitebox.ac/system-design/concepts/security#secrets)
9. [Limits for abuse](https://whitebox.ac/system-design/concepts/security#abuse)
10. [What stays true](https://whitebox.ac/system-design/concepts/security#invariant)
11. [Classes and controls](https://whitebox.ac/system-design/concepts/security#classes)
12. [Common mistakes](https://whitebox.ac/system-design/concepts/security#mistakes)
13. [Related topics and practice](https://whitebox.ac/system-design/concepts/security#see-also)
14. [Further reading](https://whitebox.ac/system-design/concepts/security#reading)
