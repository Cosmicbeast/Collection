# Quantization: AI, ML & Data | WhiteBox

Source: https://whitebox.ac/ai/quantization?tab=reading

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

# Quantization

Storing weights, activations and the KV cache in fewer bits: bf16, FP8, INT4 weights, and methods such as GPTQ, AWQ and SmoothQuant. Fewer bytes per weight means faster memory-bound decoding and a larger model per GPU.

0 / 9 solved

Questions9

Reading3

## Reading

### Papers and essays2

1. 1 [MLSys 2024](https://arxiv.org/abs/2306.00978) [AWQ: Activation-aware Weight Quantization for LLM Compression and Acceleration(opens in a new tab)](https://arxiv.org/abs/2306.00978)  Lin et al. · 2024 ·MLSys 2024  ·50 min Activation-aware weight quantization: find the roughly 1 percent of weight channels that matter most by looking at activation magnitudes, and scale them up before 4-bit quantization so their rounding error shrinks.  More about AWQ: Activation-aware Weight Quantization for LLM Compression and Acceleration  Mark as read: AWQ: Activation-aware Weight Quantization for LLM Compression and Acceleration
2. 2 [ICLR 2023](https://arxiv.org/abs/2210.17323) [GPTQ: Accurate Post-Training Quantization for Generative Pre-trained Transformers(opens in a new tab)](https://arxiv.org/abs/2210.17323)  Frantar et al. · 2023 ·ICLR 2023  ·75 min GPTQ: quantize a trained model's weights to 3 or 4 bits layer by layer, using approximate second-order information to adjust the not-yet-quantized weights for each rounding error. A 175B model takes about four GPU hours.  More about GPTQ: Accurate Post-Training Quantization for Generative Pre-trained Transformers  Mark as read: GPTQ: Accurate Post-Training Quantization for Generative Pre-trained Transformers

### Links1

- [jax-ml.github.io How to Scale Your Model (the scaling book) jax-ml.github.io (opens in a new tab)](https://jax-ml.github.io/scaling-book/)

Batching and serving

Speculative decoding

Inference

1. [Training vs inference](https://whitebox.ac/ai/training-vs-inference?tab=reading)
2. [Attention internals](https://whitebox.ac/ai/attention-internals?tab=reading)
3. [KV cache and decoding](https://whitebox.ac/ai/kv-cache?tab=reading)
4. [Batching and serving](https://whitebox.ac/ai/serving-performance?tab=reading)
5. [Quantization](https://whitebox.ac/ai/quantization?tab=reading)
6. [Speculative decoding](https://whitebox.ac/ai/speculative-decoding?tab=reading)
7. [Mixture of experts](https://whitebox.ac/ai/mixture-of-experts?tab=reading)
8. [Frontier inference](https://whitebox.ac/ai/frontier-inference?tab=reading)
