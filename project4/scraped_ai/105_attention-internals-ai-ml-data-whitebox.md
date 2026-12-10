# Attention internals: AI, ML & Data | WhiteBox

Source: https://whitebox.ac/ai/attention-internals?tab=reading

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

# Attention internals

Attention as it runs during generation: causal masks, rotary position embeddings, grouped-query and multi-head latent attention, and stretching a model to longer contexts. Each choice changes how much memory every generated token costs.

0 / 10 solved

Questions10

Reading3

## Reading

### Papers and essays1

1. 1 [EMNLP 2023](https://arxiv.org/abs/2305.13245) [GQA: Training Generalized Multi-Query Transformer Models from Multi-Head Checkpoints(opens in a new tab)](https://arxiv.org/abs/2305.13245)  Ainslie et al. · 2023 ·EMNLP 2023  ·25 min Grouped-query attention: each key and value head is shared by a group of query heads, a middle point between standard multi-head attention and multi-query attention, where every query head shares one key and value head. It also gives a recipe that converts an existing multi-head checkpoint using 5 percent of its original pre-training compute.  More about GQA: Training Generalized Multi-Query Transformer Models from Multi-Head Checkpoints  Mark as read: GQA: Training Generalized Multi-Query Transformer Models from Multi-Head Checkpoints

### Links2

- [stanford-cs336.github.io CS336, Language Modeling from Scratch stanford-cs336.github.io (opens in a new tab)](https://stanford-cs336.github.io/)
- [youtube.com Karpathy, Let’s build GPT from scratch youtube.com (opens in a new tab)](https://www.youtube.com/watch?v=kCc8FmEb1nY)

Training vs inference

KV cache and decoding

Inference

1. [Training vs inference](https://whitebox.ac/ai/training-vs-inference?tab=reading)
2. [Attention internals](https://whitebox.ac/ai/attention-internals?tab=reading)
3. [KV cache and decoding](https://whitebox.ac/ai/kv-cache?tab=reading)
4. [Batching and serving](https://whitebox.ac/ai/serving-performance?tab=reading)
5. [Quantization](https://whitebox.ac/ai/quantization?tab=reading)
6. [Speculative decoding](https://whitebox.ac/ai/speculative-decoding?tab=reading)
7. [Mixture of experts](https://whitebox.ac/ai/mixture-of-experts?tab=reading)
8. [Frontier inference](https://whitebox.ac/ai/frontier-inference?tab=reading)
