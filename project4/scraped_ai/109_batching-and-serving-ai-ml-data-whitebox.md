# Batching and serving: AI, ML & Data | WhiteBox

Source: https://whitebox.ac/ai/serving-performance?tab=reading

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

# Batching and serving

Prefill and decode, time to first token and inter-token latency, the roofline, continuous batching and disaggregated serving. Serving engines such as vLLM and SGLang are built around these tradeoffs.

0 / 9 solved

Questions9

Reading7

## Reading

### WhiteBox lessons1

- [Inference optimization WhiteBox lesson · System Design](https://whitebox.ac/system-design/concepts/inference-optimization)

### Papers and essays3

1. 1 [OSDI 2022](https://www.usenix.org/conference/osdi22/presentation/yu) [Orca: A Distributed Serving System for Transformer-Based Generative Models(opens in a new tab)](https://www.usenix.org/conference/osdi22/presentation/yu)  Yu et al. · 2022 ·OSDI 2022  ·60 min Iteration-level scheduling, now usually called continuous batching: the server re-forms the batch after every decoding step, so finished requests leave and new ones join without waiting for the whole batch. Selective batching makes this work for attention.  More about Orca: A Distributed Serving System for Transformer-Based Generative Models  Mark as read: Orca: A Distributed Serving System for Transformer-Based Generative Models
2. 2 [NeurIPS 2024](https://arxiv.org/abs/2312.07104) [SGLang: Efficient Execution of Structured Language Model Programs(opens in a new tab)](https://arxiv.org/abs/2312.07104)  Zheng et al. · 2024 ·NeurIPS 2024  ·60 min SGLang: a language for programs that make many LLM calls, and a runtime whose RadixAttention keeps KV caches in a radix tree so calls that share a prompt prefix reuse it, plus compressed state machines for faster structured output.  More about SGLang: Efficient Execution of Structured Language Model Programs  Mark as read: SGLang: Efficient Execution of Structured Language Model Programs
3. 3 [OSDI 2024](https://arxiv.org/abs/2401.09670) [DistServe: Disaggregating Prefill and Decoding for Goodput-optimized Large Language Model Serving(opens in a new tab)](https://arxiv.org/abs/2401.09670)  Zhong et al. · 2024 ·OSDI 2024  ·60 min Disaggregated serving: run prefill and decoding on separate GPUs and choose resources and parallelism for each phase against its own latency target, time to first token or time per output token.  More about DistServe: Disaggregating Prefill and Decoding for Goodput-optimized Large Language Model Serving  Mark as read: DistServe: Disaggregating Prefill and Decoding for Goodput-optimized Large Language Model Serving

### Videos2

LLM Inference and GPU Performance Various speakers 2 videos

1. 45 min   Lecture 35: SGLang
2. 1 h 15 min   Lecture 58: Disaggregated LLM Inference

### Links1

- [jax-ml.github.io How to Scale Your Model (the scaling book) jax-ml.github.io (opens in a new tab)](https://jax-ml.github.io/scaling-book/)

KV cache and decoding

Quantization

Inference

1. [Training vs inference](https://whitebox.ac/ai/training-vs-inference?tab=reading)
2. [Attention internals](https://whitebox.ac/ai/attention-internals?tab=reading)
3. [KV cache and decoding](https://whitebox.ac/ai/kv-cache?tab=reading)
4. [Batching and serving](https://whitebox.ac/ai/serving-performance?tab=reading)
5. [Quantization](https://whitebox.ac/ai/quantization?tab=reading)
6. [Speculative decoding](https://whitebox.ac/ai/speculative-decoding?tab=reading)
7. [Mixture of experts](https://whitebox.ac/ai/mixture-of-experts?tab=reading)
8. [Frontier inference](https://whitebox.ac/ai/frontier-inference?tab=reading)
