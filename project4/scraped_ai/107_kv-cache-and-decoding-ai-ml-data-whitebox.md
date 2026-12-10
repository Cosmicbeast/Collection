# KV cache and decoding: AI, ML & Data | WhiteBox

Source: https://whitebox.ac/ai/kv-cache?tab=reading

---

AI, ML & Data

9 of 16 lessons read

· 90 XP

56%

Overview

Curriculum

1. 1  Foundations
2. 2  Data and ML in code
3. 3  Building with agents   8/15
4. 4  Evals   1/1
5. 5  Post-training
6. 6  Inference
  1. [Training vs inference](https://whitebox.ac/ai/training-vs-inference)
  2. [Attention internals](https://whitebox.ac/ai/attention-internals)
  3. [KV cache and decoding](https://whitebox.ac/ai/kv-cache)
  4. [Batching and serving](https://whitebox.ac/ai/serving-performance)
  5. [Quantization](https://whitebox.ac/ai/quantization)
  6. [Speculative decoding](https://whitebox.ac/ai/speculative-decoding)
  7. [Mixture of experts](https://whitebox.ac/ai/mixture-of-experts)
  8. [Frontier inference](https://whitebox.ac/ai/frontier-inference)
7. 7  GPU and ML systems

1. [AI, ML & Data](https://whitebox.ac/spaces/ai)
2. / [Inference](https://whitebox.ac/ai/roadmap?view=list&track=inference)

[Inference](https://whitebox.ac/ai/roadmap?view=list&track=inference)

# KV cache and decoding

The keys and values a model keeps so each new token can attend to the past without recomputing it, how fast that cache grows, and how tokens are chosen from the output. The cache usually limits how many requests one GPU can serve at once.

0 / 10 solved

Questions10

Reading4

## Reading

### WhiteBox lessons1

- [LLM serving: batching and the KV cache WhiteBox lesson · System Design](https://whitebox.ac/system-design/concepts/llm-serving)

### Papers and essays1

1. 1 [SOSP 2023](https://arxiv.org/abs/2309.06180) [Efficient Memory Management for Large Language Model Serving with PagedAttention(opens in a new tab)](https://arxiv.org/abs/2309.06180)  Kwon et al. · 2023 ·SOSP 2023  ·60 min PagedAttention and vLLM: store each request's KV cache in fixed-size blocks found through a block table, like pages of virtual memory, which nearly removes fragmentation and lets requests share blocks.  More about Efficient Memory Management for Large Language Model Serving with PagedAttention  Mark as read: Efficient Memory Management for Large Language Model Serving with PagedAttention

### Videos1

LLM Inference and GPU Performance Various speakers 1 video

1. 32 min   Fast LLM Serving with vLLM and PagedAttention

### Links1

- [stanford-cs336.github.io CS336, Language Modeling from Scratch stanford-cs336.github.io (opens in a new tab)](https://stanford-cs336.github.io/)

Attention internals

Batching and serving

Inference

1. [Training vs inference](https://whitebox.ac/ai/training-vs-inference?tab=reading)
2. [Attention internals](https://whitebox.ac/ai/attention-internals?tab=reading)
3. [KV cache and decoding](https://whitebox.ac/ai/kv-cache?tab=reading)
4. [Batching and serving](https://whitebox.ac/ai/serving-performance?tab=reading)
5. [Quantization](https://whitebox.ac/ai/quantization?tab=reading)
6. [Speculative decoding](https://whitebox.ac/ai/speculative-decoding?tab=reading)
7. [Mixture of experts](https://whitebox.ac/ai/mixture-of-experts?tab=reading)
8. [Frontier inference](https://whitebox.ac/ai/frontier-inference?tab=reading)
