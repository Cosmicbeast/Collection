# KV cache and decoding: AI, ML & Data | WhiteBox

Source: https://whitebox.ac/ai/kv-cache?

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

## Questions

Practice again

0/10

solved

Status

Tags

Difficulty

Question

Difficulty

Success

1. What's in the Vault

Medium

63%

2. One Decode Step, Counted in Bytes

Medium

50%

3. The Cache That Ate the GPU

Medium

50%

4. Cache Arithmetic

Medium

33%

5. Counting the Wasted Slots

Hard

—

6. Roll the Dice or Don't

Hard

—

7. Speculative Speedup, Actually

Hard

—

8. Draft and Verify

Hard

—

9. MLA's RoPE Workaround

Hard

—

10. EAGLE Eats Medusa's Lunch

Insane

—

Attention internals

Batching and serving

Inference

1. [Training vs inference](https://whitebox.ac/ai/training-vs-inference)
2. [Attention internals](https://whitebox.ac/ai/attention-internals)
3. [KV cache and decoding](https://whitebox.ac/ai/kv-cache)
4. [Batching and serving](https://whitebox.ac/ai/serving-performance)
5. [Quantization](https://whitebox.ac/ai/quantization)
6. [Speculative decoding](https://whitebox.ac/ai/speculative-decoding)
7. [Mixture of experts](https://whitebox.ac/ai/mixture-of-experts)
8. [Frontier inference](https://whitebox.ac/ai/frontier-inference)
