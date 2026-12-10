# Cost and latency for AI features: System design concepts | WhiteBox

Source: https://whitebox.ac/system-design/concepts/ai-cost-latency

---

System Design

50 of 63 lessons read

· 500 XP

79%

Distributed

Performance

Overview

Curriculum

1. 1  Foundations   8/8
2. 2  Data   10/11
3. 3  Messaging and streams   9/11
4. 4  Patterns   9/12
5. 5  Scale and reliability   9/11
6. 6  AI systems   5/10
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

Lesson 5 of 10

# Cost and latency for AI features

Work out what an AI feature costs and how long its answers take, then cut both with prompt caching, shorter prompts and answers, a smaller model, streaming and the batch API.

1,087 words · 5 min read   Ultra Premium Useful background: [How an LLM call works](https://whitebox.ac/system-design/concepts/llm-basics), [LLM serving: batching and the KV cache](https://whitebox.ac/system-design/concepts/llm-serving)

## What does an AI feature cost, and why is it slow?

When your app calls a language model, the provider bills you for every token the model reads and writes, and the person using your app waits while the model reads the prompt and writes the answer. *Budgeting an AI feature* means working out what a month of calls will cost and how long each answer will take, before you ship it.

This lesson follows one feature: a support assistant on a shop's website that answers customers' questions about their orders and refunds.

## Where does the money go?

A provider sets a price per million tokens, one for input (the tokens the model reads) and a higher one for output (the tokens it writes). Output costs more because the model writes it one token per step, while it reads the whole prompt in one pass. A call costs its input tokens times the input price, plus its output tokens times the output price.

Suppose each of the assistant's calls sends a 3,000-token prompt (tool definitions, instructions, the refund policy and the conversation so far) and gets back a 300-token answer, from a model that charges $1 a million for input and $4 for output.

Input

$0.0030

Output

not yet

One call

not yet

Step through it

3,000 input tokens: 30 cubes

Each column is 100 tokens, and a cube is what 100 input tokens cost: $0.0001. The prompt's 3,000 tokens are 30 columns of one cube each, $0.0030.

1/4

## Where does the time go?

A call's time has three parts: waiting (in the provider's queue and on the network), prefill (the model reads the whole prompt in one pass and writes the first token) and decoding (the model writes the rest of the answer one token per step). With *streaming*, the app shows each token as soon as the model writes it, so the person starts reading at the first token instead of waiting for the whole answer.

Suppose the first words of an answer should appear within 1 second and the whole answer within 8 seconds. Step through one call, and switch streaming off to compare.

Streaming

No streaming

Before the model

300 ms

Words on screen

not yet

Whole answer

not yet

Step through it

300 ms before the model starts

Suppose the request waits in the provider's queue and travels over the network for 300 ms before the model reads any of it.

1/4

## How does a prompt cache save money and time?

Most of the assistant's prompt is the same on every call: 2,000 tokens of tool definitions, instructions and refund policy come before 1,000 tokens of conversation. During prefill, the model computes a key and a value for every token of the prompt (the KV cache from the LLM serving lesson). *Prompt caching* stores them for the start of the prompt, so a later call that starts with exactly the same tokens reads them instead of computing them again.

One call

$0.0047

First token

600 ms

Without a cache

$0.0042

**input, $1 a million **cache write, $1.25 **cache read, $0.10 **output, $4

Step through it

The first call writes the cache

Call 1's prefill computes the keys and values of the 2,000 shared tokens, and the provider stores them. Those tokens are billed as a cache write, $1.25 a million instead of $1, so the call costs $0.0047, a little more than the $0.0042 it costs without a cache.

1/4

On Anthropic's API you mark where the cached part of the prompt ends, and a cache entry lasts 5 minutes, renewed each time a call reads it. OpenAI caches automatically. Both have a minimum length: on Claude the cached part must be at least 512 to 4,096 tokens, depending on the model, and on recent OpenAI models the prompt must be at least 1,024. A shorter prompt runs without the cache, and no error says so: this assistant's 2,000 shared tokens would never be cached on a Claude model with a 4,096-token minimum.

## What else cuts the bill or the wait?

The cache cuts the bill without giving anything up, as long as the start of the prompt stays the same. Every other change gives something up: earlier messages, detail in the answer, accuracy, or how soon a result comes back. Switch on any combination of these five to apply them to the support assistant.

Switch changes on

30 days

$25,200

budget $20,000

First token

600 ms

target 1 s

Whole answer

6.6 s

target 8 s

Cache the shared prompt

read at $0.10 a million

Reads the 2,000 shared tokens at a tenth of the input price and skips their prefill.

Gives up:

Nothing, as long as the start of the prompt stays the same.

Send only recent messages

1,000 to 400 tokens

Sends the last 400 tokens of the conversation instead of all 1,000.

Gives up:

What the customer said earlier in the conversation.

Ask for shorter answers

300 to 150 tokens

Asks for 150-token answers instead of 300, which halves the answer's price and its decoding time.

Gives up:

Detail the customer may need.

Use a smaller model

¼ of the price

2× as fast

Suppose a smaller model charges a quarter of the current model's prices and reads and writes twice as fast.

Gives up:

Accuracy: it gets more hard questions wrong than the current model, so test it on real conversations before you switch.

Batch the overnight emails

½ price

within 24 hours

Suppose 40,000 of the day's calls write follow-up emails overnight. A batch API takes many requests at once and returns their results within 24 hours, at half price.

Gives up:

Speed: a result can take up to a day, so it suits only work nobody waits for.

Decoding is 6 s of the whole answer's 6.6 s, and only shorter answers and the smaller model shorten it.

## How do you check what a call cost?

Every API response reports the call's tokens in a usage object. Log it for every call, and you can price each call and check your estimate against the invoice. The field names look alike across providers, but they don't count the same tokens.

Switch between them

Anthropic

OpenAI

Call 1 writes

Call 2 reads

Anthropic's Messages API, call 1

Uncached tokens = `input_tokens` = 1,000

`cache_creation_input_tokens` counts the tokens this call wrote to the cache for later calls to read. `input_tokens` counts only the tokens that were neither written nor read.

Both report the answer as `output_tokens`: 300 tokens at $4 a million, $0.0012. Call 1 costs $0.0047 in all.

On current models, both providers bill a cache write at 1.25 times the input price and a cache read at a tenth of it, the prices this lesson uses. A longer cache lifetime costs more to write: 2 times the input price for an hour on Claude, and 2.5 times for 12 hours on OpenAI. A few newer models also charge less than a tenth for reads.

Store each call's usage with the ID of the conversation it belongs to, so you can add up what a whole conversation cost, retries included.

What stays true

Every token of a call is billed once. An input token is billed as uncached input, as a cache write or as a cache read. Output and reasoning tokens are billed at the output price.

A cache shortens prefill and lowers the price of input that repeats. Only a shorter answer or a model that writes faster shortens decoding, which is most of the wait for a whole answer.

## Common mistakes

1. Pricing an answer as one call. The issueWhen the assistant needs to look up an order, the first call asks your app to look up the order, and a second call sends back the result and gets the answer. Each call sends the whole prompt, so that answer costs about twice the forecast. The fixCount every call an answer takes, retries included, and log each one with the conversation's ID.
2. Putting a timestamp at the top of the prompt. The issueEvery call starts with different tokens, so every call writes to the cache at 1.25 times the input price and none reads from it. The fixKeep the start of the prompt the same on every call, and put anything that changes after it.
3. Reading one provider's usage with another provider's arithmetic. The issueAnthropic's `input_tokens` already leaves out cache reads. On OpenAI you subtract `cached_tokens` from `input_tokens`; doing the same with Anthropic's `cache_read_input_tokens` gives 1,000 − 2,000 = −1,000 uncached tokens. The fixMap each provider's fields separately, and check that the uncached, written and read tokens add up to the prompt's length.
4. Measuring only the time to the first token. The issueThe first token arrives in 600 ms, but the whole 300-token answer takes 6,580 ms. The fixMeasure the time to the first token and to the whole answer, and set a target for each.

## Where you'll see this

### Related topics

- [LLM serving: batching and the KV cache →](https://whitebox.ac/system-design/concepts/llm-serving)Why decoding is slow, and how one GPU serves many requests at once.
- [Evals →](https://whitebox.ac/system-design/concepts/evals)Check that a cheaper model or a shorter prompt still answers correctly.
- [Inference optimization →](https://whitebox.ac/system-design/concepts/inference-optimization)Quantization and speculative decoding, which make each token cheaper to compute.

## Further reading

- [platform.claude.com Anthropic: Prompt caching Where the cached part ends, how long entries last, minimum lengths and the usage fields. platform.claude.com (opens in a new tab)](https://platform.claude.com/docs/en/build-with-claude/prompt-caching)
- [developers.openai.com OpenAI: Prompt caching Automatic caching, how long entries are kept, and how cache writes are billed. developers.openai.com (opens in a new tab)](https://developers.openai.com/api/docs/guides/prompt-caching)
- [platform.claude.com Anthropic: Pricing Current prices per model, the cache multipliers and the batch discount. platform.claude.com (opens in a new tab)](https://platform.claude.com/docs/en/about-claude/pricing)
- [arxiv.org DistServe: Disaggregating Prefill and Decoding Runs prefill and decoding on separate GPUs so each can meet its own latency target. arxiv.org (opens in a new tab)](https://arxiv.org/abs/2401.09670)

Read

Previous lesson:RAG pipelines

Next lesson:Evals

0

## Comments

No comments yet.

Post

## On this page

1. [Budgeting a feature](https://whitebox.ac/system-design/concepts/ai-cost-latency#concept)
2. [Price each token](https://whitebox.ac/system-design/concepts/ai-cost-latency#bill)
3. [Time each call](https://whitebox.ac/system-design/concepts/ai-cost-latency#wait)
4. [Prompt caching](https://whitebox.ac/system-design/concepts/ai-cost-latency#prompt-caching)
5. [Changes to try](https://whitebox.ac/system-design/concepts/ai-cost-latency#changes)
6. [Read the usage](https://whitebox.ac/system-design/concepts/ai-cost-latency#implementation)
7. [What stays true](https://whitebox.ac/system-design/concepts/ai-cost-latency#invariant)
8. [Common mistakes](https://whitebox.ac/system-design/concepts/ai-cost-latency#mistakes)
9. [Related topics and practice](https://whitebox.ac/system-design/concepts/ai-cost-latency#see-also)
10. [Further reading](https://whitebox.ac/system-design/concepts/ai-cost-latency#reading)
