# LLM serving: batching and the KV cache: System design concepts | WhiteBox

Source: https://whitebox.ac/system-design/concepts/llm-serving

---

System Design

48 of 63 lessons read

· 480 XP

76%

Distributed

Performance

Overview

Curriculum

1. 1  Foundations   8/8
2. 2  Data   10/11
3. 3  Messaging and streams   9/11
4. 4  Patterns   9/12
5. 5  Scale and reliability   9/11
6. 6  AI systems   3/10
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

Lesson 3 of 10

# LLM serving: batching and the KV cache

Explain how batching and cached attention state affect serving capacity, memory use and response time.

1,315 words · 6 min read Key topic  Ultra Premium Useful background: [How an LLM call works](https://whitebox.ac/system-design/concepts/llm-basics), [Back-of-envelope estimates](https://whitebox.ac/system-design/concepts/back-of-envelope)

## How does one GPU answer many people at once?

When you send a message to a chatbot, your request shares a GPU with other people's requests. The server keeps one copy of the model in GPU memory and generates all of the answers in parallel, adding one token to each answer per step. *LLM serving* is the work of running that server: choosing which requests share the GPU, and wasting as little of its time and memory as possible.

This lesson uses one setup throughout: Llama 2 13B on a single NVIDIA A100 with 40 GB of memory. The model's weights take 26 GB of it, which leaves 14 GB for everything else.

## Why does one request at a time waste the GPU?

The model processes your whole prompt in one pass, called *prefill*, which also produces the first token of the answer. Each later token takes one *decode step*: the newest token passes through all 40 layers, so the GPU reads all 26 GB of weights from its memory.

That read ends up being particularly slow, with the A100 reading memory at 1,555 GB a second, so one read of all 26 GB takes about 17 ms. The arithmetic for one token, about 13 billion multiply-adds, takes the A100's math units less than a tenth of a millisecond at full speed. With one request, the GPU spends nearly the whole step waiting for memory.

So the server uses each read for many requests. If 12 requests each need their next token, the GPU reads the weights once and computes all 12 tokens. This is *batching*. Pick a batch size and watch one step.

Try it

People in the batch

1

4

12

24

One step

28

ms

Whole GPU

143

tokens/s

Each person

36

tokens/s

With four people sharing the read, a step takes 28 ms instead of 25 ms, and the GPU produces 143 tokens a second instead of 40.

So batching raises the GPU's total output and slows each answer. Serving teams measure this trade with two latencies. *Time to first token* (TTFT) is how long a request waits before its answer starts: its time in the queue plus prefill. *Time per output token* (TPOT) is the length of one decode step. A server caps its batch at the largest size whose TPOT still meets the product's target.

Prefill has the opposite limit. All of the prompt's tokens pass through the weights together, so one read serves hundreds of tokens of arithmetic, and the math units limit the speed instead of the memory. A long prompt can delay the next token for everyone in the batch, so engines such as vLLM split a long prefill into chunks and run each chunk in the same step as the batch's decoding (chunked prefill).

## When can a new request join the batch?

Answers differ in length, so batching raises a scheduling question: when can a waiting request join a batch that is already running? Step through the same eight requests under two policies.

Static batching

waiting ABCDEFGH

A group of requests starts together and keeps its slots until its longest answer is done. Then all of its answers go back, and the next group starts.

Continuous batching

waiting ABCDEFGH

After every step, finished answers go back right away, and waiting requests take the free slots.

**producing its answer **empty slot while requests wait **answer sent **answer done, held back

Step through it

Eight requests, four slots

Eight requests arrive at the same time, with answers from 2 to 8 tokens long. The batch has four slots, and each cell is one decode step.

1/6

## What else is in the GPU's memory?

A batch also has to fit in GPU memory, and the weights are not the only thing there. To produce the next token, the model needs every earlier token: at each layer, attention compares the new token with a key for each earlier token and mixes in their values. A token's keys and values don't change once computed, so the server stores them on the GPU instead of recomputing them at every step. This store is the *KV cache*. It grows by one token at every decode step.

Each decode step reads every request's cache in addition to the weights. The weights are read once for the whole batch, but each cache is read for its own request only, so every request added to the batch adds reading time to the step. And the caches, not the weights, limit how many requests fit in memory.

Here is what one token's cache holds, built one factor at a time.

Llama 2 13B

Llama 3 8B

2 bytes

one number

×

5,120

numbers in a key

×

2

a key and a value

×

40

layers

=

819,200 bytes

one token

Step through it

A number is 2 bytes

The cache stores each number in 16 bits, which is 2 bytes. In this drawing, one cube is one number.

1/6

## How many conversations fit in 14 GB?

When a request arrives, the server doesn't know how long its answer will be. Earlier serving systems stored each request's cache in one contiguous range of memory, which can't grow in place, so they reserved the most a request could need up front: all 4,096 tokens of the context here. Step through what that does to the 14 GB, and what vLLM does instead.

Conversations

0

Holding tokens

0 B

Set aside, empty

0 B

**holding tokens **set aside, empty **free

Step through it

The weights come first

The weights take 26 GB and stay loaded for every request. Here the other 14 GB all go to the KV cache, though a real server also needs a little for temporary buffers.

1/8

## What if the model doesn't fit on one GPU?

Llama 2 70B needs 140 GB for its 16-bit weights, more than an 80 GB GPU can hold, so the model has to be split across GPUs. There are two ways to split it.

Switch between them

Split every layer

Split the stack

Weights per GPU

35 GB

Combines per step

160

GPUs working on a token

all four at once

Tensor parallelism

Each GPU holds a quarter of every layer, 35 GB of weights. All four GPUs work on the same token at once and combine their partial results twice in every layer, so they need the fast links inside one server. Each step takes less time than it would without parallelism, because each GPU reads a quarter of the weights and does a quarter of the math in parallel, though combining the results adds some overhead.

vLLM's documentation recommends tensor parallelism inside one server and pipeline parallelism across servers: set the tensor-parallel size to the number of GPUs in each server, and the pipeline-parallel size to the number of servers.

## What happens to one GPU as traffic grows?

Here is the whole server as its users see it, with requests arriving faster and faster. It uses the same GPU, model and step time as the figures above, and each request has a 300-token prompt and a 300-token answer. Answer time counts decoding only, not time in the queue or prefill.

Above about 108 requests a minute, this GPU rejects requests again, so a service runs several such servers behind a load balancer and sizes the fleet from these numbers.

What stays true

A decode step reads the weights once for the whole batch, plus each request's own KV cache, and each cache grows by one token at every step. These facts determine how many requests one GPU can serve and how fast each answer arrives.

## Common mistakes

1. Sizing GPUs by the weights alone. The issueLlama 2 13B's 26 GB fits on a 40 GB card with room to spare, yet with full 4,096-token reservations the card serves only 4 conversations at once. The fixBudget the KV cache too: bytes per token from the model's config (its layers and `num_key_value_heads`), times tokens per conversation, times the conversations you need at once.
2. Setting `max_tokens` far above real answer lengths. The issueOn a server that reserves memory up front, the reservation follows the limit, not the real length: in this lesson's setup 85.4% of each reservation stays empty. On any server, a runaway answer can occupy its batch slot for thousands of steps. The fixSet the limit per feature from real output lengths, and serve with a paged engine.
3. Watching only tokens per second. The issueA bigger batch raises the GPU's total throughput while each person's answer streams more slowly, and a throughput dashboard only shows the gain. The fixTrack TTFT and TPOT at p50 and p99 next to throughput, and cap the batch at your latency target.
4. Static batching for chat traffic. The issueOne 2,000-token answer holds its whole batch for 2,000 steps while the short answers in it finish and wait. The fixUse an engine with continuous batching, such as vLLM, SGLang or TensorRT-LLM.

## Where you'll see this

### Related topics

- [How an LLM call works →](https://whitebox.ac/system-design/concepts/llm-basics)Tokens, the context window, prefill and sampling, one step at a time.
- [Cost and latency for AI features →](https://whitebox.ac/system-design/concepts/ai-cost-latency)Turning tokens per second into cost per request.
- [Inference optimization →](https://whitebox.ac/system-design/concepts/inference-optimization)Quantization, speculative decoding and FlashAttention, the next layer of speed-ups.
- [RAG pipelines →](https://whitebox.ac/system-design/concepts/rag)Long retrieved contexts fill the KV cache.

## Further reading

- [arxiv.org vLLM paper: PagedAttention Kwon et al., 2023. Servers that reserved memory up front used only 20 to 38% of their KV cache for tokens; paging the cache gave 2 to 4 times the throughput of FasterTransformer and Orca at the same latency. arxiv.org (opens in a new tab)](https://arxiv.org/abs/2309.06180)
- [usenix.org Orca: iteration-level scheduling OSDI 2022, where continuous batching comes from: schedule one decode step at a time instead of one batch. 36.9 times the throughput of FasterTransformer on GPT-3 175B at the same latency. usenix.org (opens in a new tab)](https://www.usenix.org/conference/osdi22/presentation/yu)
- [arxiv.org GQA: Grouped-query attention Several attention heads share one key and value head. Llama 3 8B shares each among four, so its cache is a quarter of the size it would be without sharing. arxiv.org (opens in a new tab)](https://arxiv.org/abs/2305.13245)
- [arxiv.org Megatron-LM How tensor parallelism splits each layer, with two all-reduces per layer. arxiv.org (opens in a new tab)](https://arxiv.org/abs/1909.08053)
- [docs.vllm.ai vLLM: Parallelism and scaling When to use tensor parallelism, and when to add pipeline parallelism across servers. docs.vllm.ai (opens in a new tab)](https://docs.vllm.ai/en/latest/serving/parallelism_scaling.html)
- [docs.vllm.ai vLLM: Optimization and tuning The settings that matter in practice: batch limits, chunked prefill, and what vLLM does when the cache runs out. docs.vllm.ai (opens in a new tab)](https://docs.vllm.ai/en/latest/configuration/optimization/)

Read

Previous lesson:Embeddings and vector indexes

Next lesson:RAG pipelines

0

## Comments

No comments yet.

Post

## On this page

1. [One GPU, many people](https://whitebox.ac/system-design/concepts/llm-serving#problem)
2. [One read, many tokens](https://whitebox.ac/system-design/concepts/llm-serving#one-read)
3. [Continuous batching](https://whitebox.ac/system-design/concepts/llm-serving#continuous)
4. [The KV cache](https://whitebox.ac/system-design/concepts/llm-serving#kv-cache)
5. [Reserving and paging memory](https://whitebox.ac/system-design/concepts/llm-serving#paging)
6. [Splitting a model](https://whitebox.ac/system-design/concepts/llm-serving#parallelism)
7. [One GPU under load](https://whitebox.ac/system-design/concepts/llm-serving#one-gpu-under-load)
8. [What stays true](https://whitebox.ac/system-design/concepts/llm-serving#invariant)
9. [Common mistakes](https://whitebox.ac/system-design/concepts/llm-serving#mistakes)
10. [Related topics and practice](https://whitebox.ac/system-design/concepts/llm-serving#see-also)
11. [Further reading](https://whitebox.ac/system-design/concepts/llm-serving#reading)
