# Fine-tuning: AI, ML & Data | WhiteBox

Source: https://whitebox.ac/ai/fine-tuning?tab=reading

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
  1. [Fine-tuning](https://whitebox.ac/ai/fine-tuning)
  2. [RL foundations](https://whitebox.ac/ai/rl-foundations)
  3. [Policy gradients](https://whitebox.ac/ai/policy-gradients)
  4. [RLHF and DPO](https://whitebox.ac/ai/rlhf)
  5. [RL for reasoning](https://whitebox.ac/ai/reasoning-rl)
6. 6  Inference
7. 7  GPU and ML systems

1. [AI, ML & Data](https://whitebox.ac/spaces/ai)
2. / [Post-training](https://whitebox.ac/ai/roadmap?view=list&track=post-training)

[Post-training](https://whitebox.ac/ai/roadmap?view=list&track=post-training)

# Fine-tuning

Training an existing model further on your own examples, in full or with parameter-efficient methods such as LoRA and QLoRA, and when prompting or retrieval does the job instead.

## Reading

### WhiteBox lessons1

- [Fine-tuning versus prompting WhiteBox lesson · System Design](https://whitebox.ac/system-design/concepts/fine-tuning)

### Papers and essays2

1. 1 [ICLR 2022](https://arxiv.org/abs/2106.09685) [LoRA: Low-Rank Adaptation of Large Language Models(opens in a new tab)](https://arxiv.org/abs/2106.09685)  Hu et al. · 2022 ·ICLR 2022  ·50 min LoRA: freeze the pre-trained weights and train two small low-rank matrices per layer whose product is added to a frozen weight matrix, which for GPT-3 175B cut trainable parameters by 10,000 times and GPU memory by 3 times.  More about LoRA: Low-Rank Adaptation of Large Language Models  Mark as read: LoRA: Low-Rank Adaptation of Large Language Models
2. 2 [NeurIPS 2023](https://arxiv.org/abs/2305.14314) [QLoRA: Efficient Finetuning of Quantized LLMs(opens in a new tab)](https://arxiv.org/abs/2305.14314)  Dettmers et al. · 2023 ·NeurIPS 2023  ·60 min QLoRA: train LoRA adapters through a frozen model stored in a new 4-bit NormalFloat format, with double quantization of the quantization constants and paged optimizers for memory spikes, which fits fine-tuning of a 65B model on a single 48GB GPU.  More about QLoRA: Efficient Finetuning of Quantized LLMs  Mark as read: QLoRA: Efficient Finetuning of Quantized LLMs

RL foundations

Post-training

1. [Fine-tuning](https://whitebox.ac/ai/fine-tuning?tab=reading)
2. [RL foundations](https://whitebox.ac/ai/rl-foundations?tab=reading)
3. [Policy gradients](https://whitebox.ac/ai/policy-gradients?tab=reading)
4. [RLHF and DPO](https://whitebox.ac/ai/rlhf?tab=reading)
5. [RL for reasoning](https://whitebox.ac/ai/reasoning-rl?tab=reading)
