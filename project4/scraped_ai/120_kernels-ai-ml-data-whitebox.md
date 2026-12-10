# Kernels: AI, ML & Data | WhiteBox

Source: https://whitebox.ac/ai/kernels?tab=reading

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
7. 7  GPU and ML systems
  1. [GPU and TPU architecture](https://whitebox.ac/ai/gpu-architecture)
  2. [Kernels](https://whitebox.ac/ai/kernels)
  3. [JAX and XLA](https://whitebox.ac/ai/jax-and-xla)
  4. [Parallelism and collectives](https://whitebox.ac/ai/parallelism)

1. [AI, ML & Data](https://whitebox.ac/spaces/ai)
2. / [GPU and ML systems](https://whitebox.ac/ai/roadmap?view=list&track=ml-systems)

[GPU and ML systems](https://whitebox.ac/ai/roadmap?view=list&track=ml-systems)

# Kernels

Writing GPU kernels in CUDA, Triton and Pallas: launch geometry, tiling, fusion, occupancy and the online softmax behind FlashAttention. A fused, tiled kernel avoids round trips to slow memory, which is where FlashAttention’s speedup comes from.

0 / 11 solved

Questions11

Reading6

## Reading

### Papers and essays1

1. 1 [NeurIPS 2022](https://arxiv.org/abs/2205.14135) [FlashAttention: Fast and Memory-Efficient Exact Attention with IO-Awareness(opens in a new tab)](https://arxiv.org/abs/2205.14135)  Dao et al. · 2022 ·NeurIPS 2022  ·75 min FlashAttention: compute exact attention in tiles that stay in on-chip SRAM, so the full attention matrix is never written to GPU memory, which cuts memory traffic and makes memory use linear in sequence length.  More about FlashAttention: Fast and Memory-Efficient Exact Attention with IO-Awareness  Mark as read: FlashAttention: Fast and Memory-Efficient Exact Attention with IO-Awareness

### Videos3

LLM Inference and GPU Performance Various speakers 2 videos

1. 56 min   Lecture 1 How to profile CUDA kernels in PyTorch
2. 59 min   FlashAttention - Tri Dao

Jane Street Tech Talks: Machine Learning Jane Street 1 video

1. 48 min   Making GPUs Actually Fast: A Deep Dive into Training Performance

### Links2

- [triton-lang.org Triton, tutorials triton-lang.org (opens in a new tab)](https://triton-lang.org/main/getting-started/tutorials/index.html)
- [github.com GPU MODE, lectures github.com (opens in a new tab)](https://github.com/gpu-mode/lectures)

GPU and TPU architecture

JAX and XLA

GPU and ML systems

1. [GPU and TPU architecture](https://whitebox.ac/ai/gpu-architecture?tab=reading)
2. [Kernels](https://whitebox.ac/ai/kernels?tab=reading)
3. [JAX and XLA](https://whitebox.ac/ai/jax-and-xla?tab=reading)
4. [Parallelism and collectives](https://whitebox.ac/ai/parallelism?tab=reading)
