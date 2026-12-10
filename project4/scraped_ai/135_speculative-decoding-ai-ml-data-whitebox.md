# Speculative decoding: AI, ML & Data | WhiteBox

Source: https://whitebox.ac/ai/speculative-decoding?tab=reading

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

# Speculative decoding

A small draft model proposes several tokens and the large model checks them all in one forward pass, keeping its exact output distribution. It speeds up decoding whenever most drafted tokens are accepted.

## Reading

### Papers and essays1

1. 1 [ICML 2023](https://arxiv.org/abs/2211.17192) [Fast Inference from Transformers via Speculative Decoding(opens in a new tab)](https://arxiv.org/abs/2211.17192)  Leviathan, Kalman and Matias · 2023 ·ICML 2023  ·50 min Speculative decoding: a small draft model proposes several tokens, the large model checks them all in one parallel pass, and a modified rejection-sampling rule keeps the output distribution identical to the large model's.  More about Fast Inference from Transformers via Speculative Decoding  Mark as read: Fast Inference from Transformers via Speculative Decoding

### Videos1

LLM Inference and GPU Performance Various speakers 1 video

1. 1 h 9 min   Lecture 22: Hacker's Guide to Speculative Decoding in VLLM

Quantization

Mixture of experts

Inference

1. [Training vs inference](https://whitebox.ac/ai/training-vs-inference?tab=reading)
2. [Attention internals](https://whitebox.ac/ai/attention-internals?tab=reading)
3. [KV cache and decoding](https://whitebox.ac/ai/kv-cache?tab=reading)
4. [Batching and serving](https://whitebox.ac/ai/serving-performance?tab=reading)
5. [Quantization](https://whitebox.ac/ai/quantization?tab=reading)
6. [Speculative decoding](https://whitebox.ac/ai/speculative-decoding?tab=reading)
7. [Mixture of experts](https://whitebox.ac/ai/mixture-of-experts?tab=reading)
8. [Frontier inference](https://whitebox.ac/ai/frontier-inference?tab=reading)
