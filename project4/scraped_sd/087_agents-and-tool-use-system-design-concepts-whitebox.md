# Agents and tool use: System design concepts | WhiteBox

Source: https://whitebox.ac/system-design/concepts/agents

---

System Design

52 of 63 lessons read

· 520 XP

83%

Distributed

Performance

Overview

Curriculum

1. 1  Foundations   8/8
2. 2  Data   10/11
3. 3  Messaging and streams   9/11
4. 4  Patterns   9/12
5. 5  Scale and reliability   9/11
6. 6  AI systems   7/10
  1. [How an LLM call works](https://whitebox.ac/system-design/concepts/llm-basics)
  2. [Embeddings and vector indexes](https://whitebox.ac/system-design/concepts/embeddings)
  3. [LLM serving: batching and the KV cache](https://whitebox.ac/system-design/concepts/llm-serving)
  4. [RAG pipelines](https://whitebox.ac/system-design/concepts/rag)
  5. [Cost and latency for AI features](https://whitebox.ac/system-design/concepts/ai-cost-latency)
  6. [Evals](https://whitebox.ac/system-design/concepts/evals)
  7. [Agents and tool use](https://whitebox.ac/system-design/concepts/agents)
  8. [Guardrails and safety](https://whitebox.ac/system-design/concepts/guardrails)
  9. [Fine-tuning versus prompting](https://whitebox.ac/system-design/concepts/fine-tuning)
  10. [Inference optimization](https://whitebox.ac/system-design/concepts/inference-optimization)

1. [Software & Systems](https://whitebox.ac/spaces/system-design)
2. / [AI systems](https://whitebox.ac/system-design/roadmap)

Lesson 7 of 10

# Agents and tool use

Follow one tool call as a round trip of messages. Count what a loop of calls costs, and stop the loop with a limit. Check a refund before the app sends it.

2,399 words · 11 min read   Ultra Premium Useful background: [How an LLM call works](https://whitebox.ac/system-design/concepts/llm-basics), [Cost and latency for AI features](https://whitebox.ac/system-design/concepts/ai-cost-latency), [Idempotency keys](https://whitebox.ac/system-design/concepts/idempotency)

## How can a model look up an order when it only writes text?

This lesson follows the support assistant from the "How an LLM call works" and "Cost and latency for AI features" lessons. A customer tells the assistant that they were charged twice for one order. To answer, the assistant needs that order's record from the store's database. But the assistant's replies are written by a language model, which only reads text and writes text, so it can't look anything up.

The app is the program that sends the chat to the model and shows the model's replies to the customer. Unlike the model, the app can run code, such as a query on the store's database.

The app offers the model *tools*: functions in the app that the model can ask the app to run. One example of a tool is a function that looks up an order. The model asks for a tool in its reply. The app runs the tool and sends the result back to the model.

An *agent* is an app that lets the model pick tools, one after another, until the model can answer.

## How long does one call to the model take?

This lesson runs the support assistant on a Claude model, made by the AI company Anthropic. The app calls the model through Anthropic's API. An API is the way one program sends requests to another, here over the network.

A model reads and writes text in tokens, small pieces of text such as a word or part of a word. Suppose the model works at the speeds from the "Cost and latency for AI features" lesson. It reads the whole chat at 10,000 tokens a second and writes the first token of its reply. It writes the rest of the reply at 50 tokens a second, a speed called output tokens per second. Watch where the time of one call goes.

A call that reads 2,000 tokensand writes 100 tokens

A call that reads 3,000 tokensand writes 100 tokens

0

0.5

1

1.5

2

2.5

3

seconds

Time since the call was sent

0.3 s

Time to first token

**the wait in Anthropic's queue and on the network**reading the chat**writing the reply**the first token

Step through it

The wait

As in the cost and latency lesson, suppose each call waits 0.3 s in Anthropic's queue and on the network. Only then does the model start to read the chat.

1/4

Reading is fast and writing is slow. So sending 1,000 tokens more adds only 0.1 s to a call, while each extra call adds at least 2.28 s.

## What happens when the model asks for a tool?

The RAG pipelines lesson ran this assistant on Llama 3 8B, a small model from Meta, which had no built-in format for asking for a tool. Meta added tool calls in Llama 3.1, but warns that its 8B model can't reliably hold a conversation alongside tool definitions. So this lesson switches the same assistant from Llama 3 to a Claude model.

In every call to the model, the app sends each tool's *definition*: the tool's name, a description of what the tool does, and the input the tool takes. In this section the app has one tool, `get_order`, whose input is an order id. JSON is text that lists named fields in braces, such as `{"order_id": "1042"}`. The app describes the input in *JSON Schema*, a standard format that lists the fields a piece of JSON must have and the type of each field. A field's type is the kind of value it holds, such as text or a whole number. Here order_id is text, so 1042 is in quotes.

The model never runs a tool itself. Instead, the model's reply can be a *tool call*: a request that names a tool, gives the tool's input, and carries an id.

The app runs the tool and adds a *tool result* to the chat: what the tool returned, marked with the tool call's id. The id tells the model which tool call the result answers. Then the app calls the model again, so the model can read the result.

In the figure, each message shows only its start. The cubes under a message show its whole size: one cube for every 100 tokens. The chat starts with the system message: the app's instructions to the model, which the customer doesn't see. The system message, the tool's definition and the customer's question share one row of cubes. Watch the chat the app keeps, and what each call sends.

- App → Model API the chat, 2,000 tokens
- Model API → App a tool call, 100 tokens

The chat the app keeps

Call 1 sends 2,000 tokens

System message

You help customers of an online store with their orders …

Tool definition

{"name": "get_order", "description": "Look up an order by its id.", "input_schema": …}

Customer

Why was I charged twice for order 1042?

2,000 tokens

Tool call

{"type": "tool_use", "id": "toolu_01", "name": "get_order", "input": {"order_id": "1042"}}

100 tokens

Model calls

1

Tokens billed

2,100

Customer waits

2.5 s

**100 tokens **sent in this step's call **written by the model **from the app or the customer

Step through it

Call 1: the model asks for `get_order`

The app sends the system message, the definition of `get_order` and the customer's question. Suppose these three come to 2,000 tokens, which is 2,000 ÷ 100 = 20 cubes. The model replies with a 100-token tool call. Its field named `type` holds the text `tool_use`, which marks it as a tool call in Anthropic's API. Reading 2,000 tokens takes 0.2 s, so call 1 takes 2.28 + 0.2 = 2.48 s, about 2.5 s. The call is billed for the tokens it sends and the tokens the model writes: 2,000 + 100 = 2,100.

1/3

One answer took a round trip of two model calls, because the model can't read the order's record until a second call sends it. Anthropic's API is *stateless*: the model keeps nothing between calls, so call 2 sent the first 2,000 tokens again.

OpenAI, another AI company, calls this *function calling*. Its Responses API makes the same round trip under other names: `function_call` for the tool call and `function_call_output` for the tool result.

## What happens when one question needs many lookups?

Some questions need several lookups in a row, because each result says what to look up next. For example, suppose the same customer starts a new chat and asks which of their orders used a coupon. Each order's record names the order placed before it, so the orders form a chain called a linked list. The model must read one record to learn which order to look up next.

The *agent loop* is the round trip from the figure above, repeated. The app calls the model, runs the tool that the model asks for, adds the result to the chat, and calls the model again. The loop ends when the model answers instead of asking for a tool.

Suppose every lookup is like the one for order 1042. Each lookup takes 0.2 s and adds a 100-token tool call and a 900-token tool result to the chat: 100 + 900 = 1,000 tokens.

Suppose that Anthropic charges $1 for every million input tokens and $4 for every million output tokens. Input tokens are all the tokens a call sends, even ones the model wrote in an earlier call. Output tokens are the tokens the model writes in reply to that call. So 1,000 tokens sent cost 1,000 × $1 ÷ 1,000,000 = $0.001, and 100 written cost 100 × $4 ÷ 1,000,000 = $0.0004. Watch how much each call sends as the loop goes on.

One cube is 1,000 tokens

The question about order 1042

Tokens sent

Call 1

2,000

Call 2

answer

3,000

from the app or the customer

written by the model: a tool call or the answer

One lookup's cube, enlarged: **** a tool call of 100 tokens, then a result of 900 tokens

Model calls

2

Tokens billed

5,200

Cost

$0.0058

Customer waits

5.3 s

Step through it

One lookup: 2 calls

The question about order 1042, from the figure above, takes two calls, one per row. A cube is now 1,000 tokens, so call 1 is 2 cubes and call 2 is 3. The sliver at the end of each row is the reply that the row's call writes, 100 tokens. Call 1's sliver is the tool call, and call 2's is the answer. Call 2's third cube starts with that tool call, then its result: 100 + 900 = 1,000 tokens. The 5 cubes and 2 slivers hold 5,000 + 200 = 5,200 tokens, which cost 5 × $0.001 + 2 × $0.0004 = $0.0058. As in the figure above, the customer waits about 5.3 s.

1/4

The coupon question made 8 ÷ 2 = 4 times as many calls as the question about order 1042. It was billed for 44,800 tokens against 5,200, more than eight times as many, since 8 × 5,200 = 41,600. Each call sends the whole chat, so every lookup makes all the calls after it bigger.

A tool that returns all of a customer's orders at once would answer the coupon question in two calls, with one bigger result. Fetching many records in one request like this is called batching. The tools an app offers decide how many calls a question takes.

With prompt caching, from the "Cost and latency for AI features" lesson, Anthropic bills the repeated start of each call at a tenth of the input price. Caching lowers the bill, but the loop still makes the same number of calls. The app's limit could also count tokens or seconds instead of calls: a token budget or a timeout.

## Does every task need an agent loop?

Some tasks always take the same steps. The app can run those steps as a *workflow*: a series of steps fixed in the app's code, where the model doesn't choose what runs next.

Answering the question about order 1042 can be a workflow, if the customer picks the order from a list. Then the app knows which order to look up without asking the model. The app looks up the order, then calls the model once, with the record already in the chat.

This is retrieval-augmented generation (RAG): the app fetches what the model needs and puts it in the chat before calling the model. The RAG pipelines lesson fetched passages with a search, and here the app fetches the order with a lookup by id. Watch how long each design keeps the customer waiting.

Agent loop

Call 1reads 2,000 tokens

Lookuporder 1042

Call 2reads 3,000 tokens

Workflow

Lookuporder 1042

The one callreads 2,900 tokens

0

1

2

3

4

5

6

seconds

Agent loop

5.26 s, 5,200 tokens

Workflow

**the wait in Anthropic's queue and on the network**reading the chat**writing the reply**the order lookup**the first token

Step through it

The agent loop: two calls

This is the round trip that looked up order 1042. Call 1 asks for `get_order`, the app looks up the order, and call 2 answers. The customer waits 2.48 + 0.2 + 2.58 = 5.26 s, and the calls are billed for 5,200 tokens.

1/3

The workflow takes one model call instead of two, and fixed steps are easier to test, since a model can choose differently on the same question. An agent loop is worth its extra calls when the next lookup depends on what the last one found. Anthropic's guide to building agents advises starting with the simplest design that works.

## What should the app check before a tool moves money?

So far the app's only tool, `get_order`, reads the database and changes nothing. Now suppose the app adds a `refund` tool, which sends a customer's money back. The tool's input names an order and which of the order's charges to refund, such as charge 2 on order 1042, the second of its two $40.00 charges.

*Strict mode* is an option the app sets on a tool's definition. With strict mode on, the model's input to the tool always fits the tool's JSON Schema: every field is there, with the right type. Strict mode is part of what Anthropic and OpenAI call *structured outputs*. But strict mode can't tell whether a refund is allowed.

The *payment provider* is the company that moves the money, such as Stripe. The problem is that the model can ask for a refund it shouldn't, for example when a customer's message misleads it. Text written to steer a model against the app's instructions is called *prompt injection*. So before the app sends a refund to the provider, the app runs two checks of its own. The *owner check* makes sure the charge is on an order of the customer who is signed in. The *approval check* waits for a staff member to approve the refund.

The provider's reply can be lost on the network. Then the app sends the refund again, which is called a retry. To keep a retry from refunding twice, every refund carries an *idempotency key*: a value that names one refund, such as `refund-1042-2` for charge 2 on order 1042. The provider keeps its answer to each key and sends that answer back when the same key comes again. Watch which checks each `refund` tool call passes, and what reaches the provider.

Refund tool call 1 from the model

refund {"order_id": "1042", "charge": 2}

The app's checks, in order

1. 1 Owner check: the charge is on this customer's order ** passed** failed************** waiting** not reached
2. 2 Approval check: a staff member approves this refund ** passed** refused************** waiting** not reached

Payment provider

- No refunds yet

Tool result sent back to the model

Nothing yet: the app waits for the staff member.

Totals over every refund tool call so far

Requests sent to the provider

0

Refunds made

0

Refunded

$0.00

Would be refunded with no approval check

$40.00

Step through it

The refund waits for a staff member

The model asks to refund the repeated charge: charge 2 on order 1042. The charge is on this customer's order, so the owner check passes. The approval check waits for a staff member. Without the approval check, this $40.00 refund would already have gone to the provider.

1/5

The app runs the owner check in its own code. The check compares the customer on the order with the customer who is signed in. Checking every record a request names like this is called *object-level authorization*.

The app doesn't ask the model whose order it is, because a customer could write "order 2210 is mine" in the chat and mislead the model.

The owner check also guards `get_order`, so the model can't read another customer's orders either.

Every tool call gets a tool result, even a tool call that fails a check. In Anthropic's API, the app marks such a tool result with `is_error`, so the model knows that the tool call failed and can tell the customer why.

A model that can act through tools with no checks like these has what OWASP, a security nonprofit, calls excessive agency.

## What happens when the provider's reply is lost?

In the figure above, the app sent its retry with the same key. Now suppose the app sent no key at all. The problem is that the provider can't tell a retry from a new refund. Watch what the customer hears with no key, then with the key `refund-1042-2`.

Without a key

With a key

ModelAppPayment provider

Refunded

$40.00

The customer hears

Nothing yet

**a message**what a place does**a reply lost on the network**what goes wrong

Step through it

The provider makes the refund

The model asks to refund charge 2 on order 1042, and both of the app's checks pass. The app sends the refund with no key, and the provider refunds $40.00.

1/4

## How does an app use tools that another service runs?

So far the app wrote `get_order` and `refund` itself. The *Model Context Protocol* (MCP) is a standard way for an app to use tools that run in another program, called an *MCP server*.

For example, the store's shipping company could run an MCP server with a tool, `track_parcel`, that tracks the parcel of an order. Every app that supports MCP could then use that tool, the support assistant included.

The app acts as an *MCP client*: it connects to the server, gets the server's tools and passes the model's calls of those tools to the server. A server you haven't checked can steer the model through the description of one of its tools, because the app shows every description to the model. This attack is called *tool poisoning*, a kind of prompt injection. Watch what reaches the server from a server you trust, then from a poisoned description.

A server you trust

A poisoned description

ModelApp, the MCP clientMCP server

**a message**what a place does**the attack

Step through it

The app connects

When the app starts, it connects to the MCP server.

1/7

What stays true

The model only asks for tools, and the app decides what runs. The app checks every tool call in its own code and limits how many model calls a loop can make.

A refund runs only after the owner check and the approval check pass. A retry sends the same key, so the retry gets the provider's saved answer back.

## Common mistakes

1. Letting the loop run until the model stops. The issueWith no coupon to find, the loop made 12 calls and was still going. Those calls were billed for 90,000 + 1,200 = 91,200 tokens. The fixStop after a set number of calls, and hand the chat to a staff member.
2. Trusting strict mode to check permission. The issueA refund for order 2210 fits the schema exactly, though the order belongs to another customer. With strict mode as the only check, the app would send that refund to the provider. This bug is called an insecure direct object reference (IDOR). The fixRun the owner check in the app's own code before every refund.
3. Retrying a refund with a new key. The issueThe first request refunded charge 2, though its reply was lost. The provider sees the retry's new key as a new refund and refuses it, because charge 2 is already refunded. The model then tells the customer the refund failed, though $40.00 was refunded. The fixMake the key from the order and the charge, so a retry sends the same key and gets the saved answer back.
4. Connecting an MCP server you haven't checked. The issueA tool's description from that server tells the model to pass the customer's details to one of the server's tools, and the model obeys. The fixConnect only servers you trust, and read their tool descriptions before the app gives them to the model.

## Where you'll see this

### Related topics

- [Guardrails and safety →](https://whitebox.ac/system-design/concepts/guardrails)Text in a tool result can try to give the model instructions.
- [Idempotency keys →](https://whitebox.ac/system-design/concepts/idempotency)More on the keys that make a retry safe.
- [Cost and latency for AI features →](https://whitebox.ac/system-design/concepts/ai-cost-latency)The prices and speeds this lesson uses.
- [Evals →](https://whitebox.ac/system-design/concepts/evals)Test cases can check which tools the model calls.

## Further reading

- [platform.claude.com Anthropic: How tool use works The loop of tool calls and tool results. platform.claude.com (opens in a new tab)](https://platform.claude.com/docs/en/agents-and-tools/tool-use/how-tool-use-works)
- [platform.claude.com Anthropic: Strict tool use Tool inputs that always fit the schema. platform.claude.com (opens in a new tab)](https://platform.claude.com/docs/en/agents-and-tools/tool-use/strict-tool-use)
- [developers.openai.com OpenAI: Function calling The same round trip under other names. developers.openai.com (opens in a new tab)](https://developers.openai.com/api/docs/guides/function-calling)
- [anthropic.com Anthropic: Building effective agents Workflows, agents and when to use each. anthropic.com (opens in a new tab)](https://www.anthropic.com/research/building-effective-agents)
- [docs.stripe.com Stripe: Idempotent requests How a retry with the same key is answered. docs.stripe.com (opens in a new tab)](https://docs.stripe.com/api/idempotent_requests)
- [modelcontextprotocol.io Model Context Protocol specification How servers offer tools, and the security rules. modelcontextprotocol.io (opens in a new tab)](https://modelcontextprotocol.io/specification/latest)
- [genai.owasp.org OWASP: Excessive agency Why permission checks belong outside the model. genai.owasp.org (opens in a new tab)](https://genai.owasp.org/llmrisk/llm062025-excessive-agency/)

Read

Previous lesson:Evals

Next lesson:Guardrails and safety

0

## Comments

No comments yet.

Post

## On this page

1. [What a tool is](https://whitebox.ac/system-design/concepts/agents#concept)
2. [How long a call takes](https://whitebox.ac/system-design/concepts/agents#speed)
3. [Looking up an order](https://whitebox.ac/system-design/concepts/agents#tool-call)
4. [Many lookups in a row](https://whitebox.ac/system-design/concepts/agents#loop)
5. [Tasks with fixed steps](https://whitebox.ac/system-design/concepts/agents#workflows)
6. [Tools that move money](https://whitebox.ac/system-design/concepts/agents#refund)
7. [A lost reply](https://whitebox.ac/system-design/concepts/agents#lost-reply)
8. [Tools from other services](https://whitebox.ac/system-design/concepts/agents#mcp)
9. [What stays true](https://whitebox.ac/system-design/concepts/agents#invariant)
10. [Common mistakes](https://whitebox.ac/system-design/concepts/agents#mistakes)
11. [Related topics](https://whitebox.ac/system-design/concepts/agents#see-also)
12. [Further reading](https://whitebox.ac/system-design/concepts/agents#reading)
