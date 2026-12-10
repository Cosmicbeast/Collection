# GPU and TPU architecture: AI, ML & Data | WhiteBox

Source: https://whitebox.ac/ai/gpu-architecture?tab=reading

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

# GPU and TPU architecture

How GPUs and TPUs run work: streaming multiprocessors and warps, the memory hierarchy, tensor cores and systolic arrays, and the roofline that compares compute with memory bandwidth. Kernel and serving performance follow from these limits.

0 / 9 solved

Questions9

Reading5

## Reading

### Papers and essays1

1. 1 [ACM 2009](https://doi.org/10.1145/1498765.1498785) [Roofline: An Insightful Visual Performance Model for Multicore Architectures(opens in a new tab)](https://doi.org/10.1145/1498765.1498785)  Williams, Waterman and Patterson · 2009 ·Communications of the ACM  ·45 min The roofline model: plot attainable performance against operational intensity (operations per byte moved from memory), so each kernel is capped either by peak compute or by memory bandwidth.  More about Roofline: An Insightful Visual Performance Model for Multicore Architectures  Mark as read: Roofline: An Insightful Visual Performance Model for Multicore Architectures

### Videos3

LLM Inference and GPU Performance Various speakers 2 videos

1. 57 min   Lecture 4 Compute and Memory Basics
2. 1 h 3 min   Horace He: Building Machine Learning Systems for a Trillion Trillion Floating Point Operations

Jane Street Tech Talks: Machine Learning Jane Street 1 video

1. 1 h 5 min   A Taste of GPU Compute

### Links1

- [github.com GPU MODE, resource stream github.com (opens in a new tab)](https://github.com/gpu-mode/resource-stream)

Kernels

GPU and ML systems

1. [GPU and TPU architecture](https://whitebox.ac/ai/gpu-architecture?tab=reading)
2. [Kernels](https://whitebox.ac/ai/kernels?tab=reading)
3. [JAX and XLA](https://whitebox.ac/ai/jax-and-xla?tab=reading)
4. [Parallelism and collectives](https://whitebox.ac/ai/parallelism?tab=reading)
