# Authentication and authorization: System design concepts | WhiteBox

Source: https://whitebox.ac/system-design/concepts/auth

---

System Design

35 of 63 lessons read

· 350 XP

56%

Distributed

Performance

Overview

Curriculum

1. 1  Foundations   8/8
2. 2  Data   9/11
3. 3  Messaging and streams   9/11
4. 4  Patterns   8/12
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

Lesson 8 of 12

# Authentication and authorization

Store passwords safely, compare sessions with signed tokens, run the OAuth code flow with PKCE, and pick role, attribute or relationship-based access.

2,984 words · 14 min read   Ultra Premium Useful background: [API design](https://whitebox.ac/system-design/concepts/api-design), [How the web works](https://whitebox.ac/system-design/concepts/how-the-web-works)

## Authentication proves who is calling; authorization decides what they may do

*Authentication* establishes who is making a request. *Authorization* decides whether that identity may perform this operation on this resource. Both run on every request, in that order, and they fail in different ways. A login bug lets the wrong person in. An authorization bug lets the right person do the wrong thing, such as reading another customer's invoice by changing a number in the URL.

After sign-in, the server gives the client a *credential* that stands in for the password on later requests. It is either an opaque session ID that points at state on the server, or a signed token that carries its own claims. That choice decides where each request is checked and how quickly a revocation takes effect. A session is looked up in a store on every request, so deleting it ends access at once. A signed token is checked with a key and a clock, so it keeps working until it expires unless the server adds a lookup back.

Suppose a support agent's laptop is stolen and the account is disabled at 10:05. With sessions, the thief's next request fails. With a 60-minute access token issued at 9:58, the thief keeps working until 10:58. Choosing a credential means choosing that window, and paying for a shorter one with store reads.

Input

Access revoked at minute 5; one request every 5 minutes until minute 60

Output

session: rejected at once; 60-minute token: 11 more requests accepted; 15-minute token with refresh: 2 more

## Store a slow, salted hash instead of the password

Assume the password table will one day be read by someone who should not have it, through a leaked backup, an injection bug or an insider. Store each password as the output of a *password hashing function*: a deliberately slow, salted function such as Argon2id, scrypt or bcrypt. The salt is a random value stored beside each hash, so two users with the same password get different hashes and one precomputed table cannot crack every account. The slowness is the defense. A fast hash such as SHA-256 lets one GPU test billions of guesses a second, while Argon2id makes every guess cost both time and memory.

OWASP's Password Storage Cheat Sheet gives current minimums: Argon2id with 19 MiB of memory, 2 iterations and a parallelism of 1; scrypt with N = 2^17, r = 8 and p = 1; bcrypt with a work factor of at least 10, remembering that bcrypt reads only the first 72 bytes of input; and PBKDF2 with HMAC-SHA256 at 600,000 iterations where FIPS-140 compliance requires it. Store the algorithm and its parameters with each hash. When you raise them later, rehash each password at its owner's next successful sign-in, the only moment the server sees the plain text.

The slowness costs the server too. At 19 MiB per hash, 100 concurrent sign-ins hold about 1.9 GiB of memory, so the login endpoint needs its own rate limit and capacity plan. NIST SP 800-63B-4, published in 2025, also changed password policy: at least 15 characters when the password is the only factor and at least 8 when it is part of multi-factor authentication, no composition rules such as a required symbol, no forced periodic changes, and a check of every new password against a list of compromised and common passwords.

## A second factor stops a stolen password; only some factors stop phishing

*Multi-factor authentication* (MFA) requires proof from two different kinds of factor, such as something the user knows (a password) and something they have (a phone or a security key). A leaked password alone then no longer opens the account. Factors differ in what they resist. A time-based one-time code from an authenticator app (TOTP, RFC 6238) defeats password reuse, but not a phishing page: the user types the code into the fake site, and the attacker relays it within its 30-second window. NIST treats codes sent by SMS or voice as a restricted authenticator, because a SIM swap or a ported number can redirect them.

*Passkeys*, built on the W3C WebAuthn standard, resist phishing by construction. The user's device creates a key pair for one relying party, such as `example.com`, and later signs a fresh challenge from the server with the private key. The browser offers the credential only to that relying party's origins, so a look-alike domain has nothing to ask for and nothing to replay. The server stores only the public key, so a database leak exposes no reusable secret.

Account recovery is the weak point of every factor. If losing a phone means an emailed link restores full access, the account is only as strong as the email account. Give recovery the same care as sign-in, with waiting periods, notices to the user's existing devices or manual checks for high-value accounts.

## Opaque sessions are checked in a store; signed tokens are checked with a key

A *server session* is a random identifier of 128 bits or more, sent in a cookie. The state it names, such as the user ID, creation time and last activity, lives in a store such as Redis or a database table. Every request costs one lookup, usually well under a millisecond from an in-memory store in the same region, and revocation is a delete. Mark the cookie `Secure` so it travels only over HTTPS, `HttpOnly` so page scripts cannot read it, and `SameSite=Lax` or `Strict` so other sites cannot make the browser send it with most cross-site requests.

A *signed token*, usually a JSON Web Token (JWT, RFC 7519), carries claims such as `sub` (the user), `exp` (the expiry) and `scope`, plus a signature. Any service holding the issuer's public key can verify it without a network call, which is why tokens suit systems with many services and regions. The cost is that a valid signature proves only that the issuer once vouched for these claims. A token issued before a password reset, a role change or a ban stays valid until `exp`.

Token-based systems therefore keep access tokens short, often 5 to 15 minutes, and pair them with a *refresh token* held by the server. The client presents the refresh token only when its access token expires, so the store sees one read per user every few minutes rather than one per request, and revocation deletes the refresh token. The exposure after a revocation is then at most one access-token lifetime. When even that is too long, for example for admin actions, the service can check a deny-list or ask the issuer through token introspection (RFC 7662), which brings back the lookup that tokens avoided.

RFC 8725, the JWT Best Current Practices, requires verifiers to accept only the algorithms they expect. A library that trusts the token's own `alg` header can be tricked into accepting an unsigned token, or into checking an RS256 token as HMAC with the public key as the secret. Validate `iss`, `aud` and `exp` too, so a token minted for one service cannot be replayed against another.

## Follow one service from sessions to signed tokens

What does each credential ask of the server on every request, and what does a faster revocation cost? The scenario below follows one service through six steps, from sessions to signed tokens and back toward a lookup. Step through it with Next, or press Play all.

Its numbers come from a small model. 54,000 people are signed in and send 3,000 requests a second between them. The API servers finish 5,000 requests a second and take 5 ms for one while idle, and the session store finishes 50,000 reads a second at 0.5 ms each. A part slows as it fills: its time is its idle time divided by (1 - load). Every user needs one new token in each token lifetime, so the store reads for tokens are the 54,000 users divided by that lifetime. Failed requests counts what the service could not answer; a refused thief is not a failure.

Each design bought a shorter revocation window with store reads: 3,000 a second to revoke at once, 15 for a window of 60 minutes, 60 for 15 minutes, and 210 once sensitive requests checked a deny-list. The share of requests that read the store is also the share that fail as soon as it goes down: 100% with sessions, 0.5% and 2% with the two tokens, 7% with the deny-list.

The lab below zooms in on one stolen credential. Revoke it at minute 5 and count, request by request, how long each design keeps accepting it.

## Revoke access and count the requests that still succeed

How long does each credential keep working after the account is disabled? Revoke access at minute 5, then keep making a request every 5 minutes until minute 60, once with each credential.

Compare the store reads as well. They are what each design pays for faster revocation.

Server session

60-minute signed token

15-minute token with refresh

Send a request

Wait 5 minutes

Revoke access

Minutes since sign-in

0

Access token expires

minute 60

Store reads / requests

0 / 0

Accepted after revocation

0

Signed in at minute 0.

Reset lab

With a revocation at minute 5, the session is rejected on its next request. The 60-minute token is accepted 11 more times, at minutes 5 through 55, and fails at minute 60 only because it expired and the sign-in check refused a new one. The 15-minute token with a refresh token is accepted twice more, at minutes 5 and 10, and fails at minute 15 when the refresh is refused.

Without a revocation, the same hour of 13 requests costs 13 store reads with sessions, 1 with the 60-minute token and 4 with 15-minute tokens. Shorter tokens buy a shorter exposure window with more refreshes. Sessions buy immediate revocation with a read on every request.

## OAuth 2.0 delegates access; OpenID Connect adds sign-in

*OAuth 2.0* (RFC 6749) lets a user grant an application limited access to their data on another service without giving it their password. A calendar app that reads your Google Calendar receives an access token scoped to calendar reads, issued by Google's authorization server after you approve on Google's own page. OAuth answers what the app may do, not who the user is. *OpenID Connect* (OIDC) adds that layer: alongside the access token, the authorization server returns an ID token, a JWT whose required claims `iss`, `sub`, `aud`, `exp` and `iat` state which issuer authenticated which user, for which app, and until when.

The *authorization code flow with PKCE* (RFC 7636) is the standard flow for web, mobile and single-page apps. The app creates a random `code_verifier` of 43 to 128 characters and sends only its SHA-256 hash, the `code_challenge`, in the redirect to the authorization server. After the user signs in and approves, the browser returns to the app with a short-lived authorization code. The app exchanges that code and the original verifier for tokens in a direct request. An attacker who intercepts the code during the redirect cannot redeem it without the verifier, which never left the app. The `state` value ties the callback to a request this browser started, and the app compares it before redeeming the code.

HTTP

```
GET https://auth.example.com/authorize?response_type=code&client_id=calendar-web    &redirect_uri=https://cal.example.org/callback&scope=openid%20calendar.read    &state=af0ifjsldkj&code_challenge_method=S256    &code_challenge=E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cMHTTP/1.1 302 FoundLocation: https://cal.example.org/callback?code=SplxlOBeZQQYbYS6WxSbIA&state=af0ifjsldkjPOST https://auth.example.com/tokenContent-Type: application/x-www-form-urlencodedgrant_type=authorization_code&code=SplxlOBeZQQYbYS6WxSbIA&client_id=calendar-web&redirect_uri=https://cal.example.org/callback&code_verifier=dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk
```

The authorization request, the redirect back with a code, and the token request. The challenge is the base64url

SHA-256

of the verifier, the example pair from RFC 7636.

RFC 9700, the OAuth 2.0 Security Best Current Practice published in January 2025, sets today's baseline. Public clients such as mobile and single-page apps must use PKCE, and confidential clients are recommended to. Clients should not use the implicit grant, which returned tokens in the URL. The resource owner password credentials grant, where the app collects the user's password itself, must not be used. Refresh tokens issued to public clients must be sender-constrained or rotated on every use. OAuth 2.1 gathers these rules into one specification but was still an Internet-Draft at its September 2026 revision.

## Authorization models decide where permission rules live

*Role-based access control* (RBAC) attaches permissions to roles and roles to users: an `editor` may update articles and a `billing-admin` may issue refunds. It is easy to audit, because listing a role's permissions answers who can do what. It strains when permission depends on the resource itself. A rule such as an editor may update only articles in their own section needs either a role per section or something beyond RBAC.

*Attribute-based access control* (ABAC), described in NIST SP 800-162, evaluates a policy over attributes of the user, the resource, the action and the context: allow `update` when `user.section == article.section`. Policies express fine distinctions with few rules, but the question of who can read a given document now means evaluating the policy against every user, and a policy engine such as Open Policy Agent or Cedar sits on every request.

*Relationship-based access control* (ReBAC) derives permission from a graph of relationships: Asha may view a document because she belongs to the team that owns the folder that contains it. Google's Zanzibar paper describes the system behind permissions in products such as Drive, Calendar and YouTube. It stores trillions of access control lists, serves millions of authorization requests a second, and reports a 95th-percentile latency under 10 ms. Open-source systems such as OpenFGA and SpiceDB follow its model.

Whichever model you choose, enforce it on the server for every object, not only on the route. `GET /invoices/:id` must check that the invoice belongs to the caller's account; checking only that the caller is signed in is the most common access-control bug. Deny by default, so a new endpoint without a rule fails closed.

## Services authenticate each other with workload identity

Inside a system, when the order service calls the payment service, the payment service needs the same two answers: which workload is calling, and may it charge cards. A static API key copied into every service's configuration answers the first one badly. It never expires, it leaks through logs and repositories, and every holder looks the same. *Workload identity* replaces it with short-lived credentials issued to each running service.

With *mutual TLS* (mTLS), both sides present certificates during the TLS handshake, so the payment service learns the caller's identity from a certificate that an authority it trusts has signed. SPIFFE standardizes these identities as URIs such as `spiffe://example.org/ns/prod/sa/orders`, delivered as an X.509 certificate or a JWT, called an SVID, which the platform issues and rotates before it expires. Service meshes such as Istio and Linkerd handle the issuing and rotation without application changes.

That identity then feeds authorization: the payment service allows `POST /charges` only from the order service. When a request carries a user's context across services, pass a token that names both the user and the calling service and let each service check what it needs, instead of trusting any request that arrives from inside the network. RFC 8705 binds OAuth tokens to a client certificate, so a token stolen from one service cannot be used by another that lacks the private key.

What stays true

Every request is authenticated and then authorized against the specific resource it touches, and a revocation takes effect within a bound the design states: on the next request with a session lookup, or within one access-token lifetime with signed tokens.

## Each credential trades revocation speed for lookups

| Choice | Check per request | Revocation takes effect | Main risk |
|---|---|---|---|
| Server session in a cookie | One store lookup | On the next request | The store becomes a dependency of every request |
| Long-lived signed token | Signature and expiry, no lookup | At expiry | Stolen or stale tokens work until `exp` |
| Short access token with refresh token | Signature; a lookup per refresh | Within one access-token lifetime | Refresh token theft, which rotation limits |
| Token with introspection or a deny-list | A lookup or a cache check | At once, or within the cache TTL | The lookup cost of sessions with more moving parts |
| mTLS between services | Certificate chain at the handshake | At certificate expiry or trust change | Issuance and rotation must be automated |

## Most auth failures are missing checks, not broken cryptography

1. Checking that the caller is signed in, but not that they own the object. The issueChanging `/invoices/1043` to `/invoices/1044` returns another customer’s invoice. The fixCompare the object’s owner or tenant with the caller on every request, and deny by default.
2. Hashing passwords with SHA-256 or MD5, even with a salt. The issueA leaked table is cracked at billions of guesses a second on one GPU. The fixUse Argon2id, scrypt or bcrypt at current parameters, and store the parameters with each hash.
3. Issuing day-long access tokens with no revocation path. The issueA dismissed employee’s token keeps calling internal APIs until tomorrow. The fixKeep access tokens to minutes, revoke the refresh token, and check a deny-list for sensitive actions.
4. Trusting the `alg` header of a JWT. The issueAn unsigned token, or one signed with HMAC keyed by the public key, passes verification. The fixFix the accepted algorithms and keys in the verifier, and validate `iss`, `aud` and `exp`.
5. Keeping a browser session token in `localStorage`. The issueAny injected script reads the token and sends it elsewhere. The fixUse an `HttpOnly`, `Secure`, `SameSite` cookie, and treat cross-site scripting as an authentication risk.

## Related topics and practice

### Related topics

- [API design →](https://whitebox.ac/system-design/concepts/api-design)Where credentials travel, and why `401` means missing or invalid credentials while `403` means a known caller without permission.
- [Security basics →](https://whitebox.ac/system-design/concepts/security)Broken access control and the other attack classes that change a design.
- [Rate limiting →](https://whitebox.ac/system-design/concepts/rate-limiting)Sign-in, password reset and token endpoints need their own limits.
- [How the web works →](https://whitebox.ac/system-design/concepts/how-the-web-works)The TLS handshake and cookies that carry a session.

## Further reading

- [rfc-editor.org RFC 9700: OAuth 2.0 Security Best Current Practice Current OAuth threats and the required mitigations, including PKCE and refresh-token rotation. rfc-editor.org (opens in a new tab)](https://www.rfc-editor.org/rfc/rfc9700)
- [rfc-editor.org RFC 7636: Proof Key for Code Exchange How the verifier and challenge protect the authorization code. rfc-editor.org (opens in a new tab)](https://www.rfc-editor.org/rfc/rfc7636)
- [openid.net OpenID Connect Core 1.0 ID token claims and the sign-in flows built on OAuth. openid.net (opens in a new tab)](https://openid.net/specs/openid-connect-core-1_0.html)
- [rfc-editor.org RFC 8725: JWT Best Current Practices Algorithm verification and claim validation for JWTs. rfc-editor.org (opens in a new tab)](https://www.rfc-editor.org/rfc/rfc8725)
- [cheatsheetseries.owasp.org OWASP Password Storage Cheat Sheet Current Argon2id, scrypt, bcrypt and PBKDF2 parameters. cheatsheetseries.owasp.org (opens in a new tab)](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html)
- [pages.nist.gov NIST SP 800-63B-4 Password length, blocklists and authenticator types, revised in 2025. pages.nist.gov (opens in a new tab)](https://pages.nist.gov/800-63-4/sp800-63b.html)
- [w3.org W3C Web Authentication Level 3 The standard behind passkeys. w3.org (opens in a new tab)](https://www.w3.org/TR/webauthn-3/)
- [usenix.org Zanzibar: Google’s consistent, global authorization system Relationship-based access control at Google scale, USENIX ATC 2019. usenix.org (opens in a new tab)](https://www.usenix.org/conference/atc19/presentation/pang)
- [spiffe.io SPIFFE Workload identities and SVIDs for service-to-service authentication. spiffe.io (opens in a new tab)](https://spiffe.io/)

Read

Previous lesson:Rate limiting

Next lesson:Security basics

0

## Comments

No comments yet.

Post

## On this page

1. [Who and what](https://whitebox.ac/system-design/concepts/auth#concept)
2. [Storing passwords](https://whitebox.ac/system-design/concepts/auth#passwords)
3. [Multi-factor and passkeys](https://whitebox.ac/system-design/concepts/auth#mfa)
4. [Sessions and tokens](https://whitebox.ac/system-design/concepts/auth#sessions-tokens)
5. [Sessions to signed tokens](https://whitebox.ac/system-design/concepts/auth#credential-fleet)
6. [Revoke a credential](https://whitebox.ac/system-design/concepts/auth#lab)
7. [OAuth and OpenID Connect](https://whitebox.ac/system-design/concepts/auth#oauth)
8. [RBAC, ABAC and ReBAC](https://whitebox.ac/system-design/concepts/auth#authorization-models)
9. [Service to service](https://whitebox.ac/system-design/concepts/auth#service-auth)
10. [What stays true](https://whitebox.ac/system-design/concepts/auth#invariant)
11. [Choices and costs](https://whitebox.ac/system-design/concepts/auth#costs)
12. [Common mistakes](https://whitebox.ac/system-design/concepts/auth#mistakes)
13. [Related topics and practice](https://whitebox.ac/system-design/concepts/auth#see-also)
14. [Further reading](https://whitebox.ac/system-design/concepts/auth#reading)
