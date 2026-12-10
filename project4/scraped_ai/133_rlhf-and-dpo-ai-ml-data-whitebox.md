# RLHF and DPO: AI, ML & Data | WhiteBox

Source: https://whitebox.ac/ai/rlhf?tab=reading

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

# RLHF and DPO

Training a model on human preferences, either with a reward model fitted to ranked pairs and PPO against it, as in InstructGPT, or with Direct Preference Optimization, which needs no reward model. This step turns a base model into an assistant.

## Reading

1. 1 [NeurIPS 2022](https://arxiv.org/abs/2203.02155) [Training language models to follow instructions with human feedback(opens in a new tab)](https://arxiv.org/abs/2203.02155)  Ouyang et al. · 2022 ·NeurIPS 2022  ·90 min InstructGPT: fine-tune GPT-3 on human-written demonstrations, train a reward model on human rankings of outputs, then optimize the model against that reward with reinforcement learning (RLHF).  More about Training language models to follow instructions with human feedback  Mark as read: Training language models to follow instructions with human feedback
2. 2 [NeurIPS 2023](https://arxiv.org/abs/2305.18290) [Direct Preference Optimization: Your Language Model is Secretly a Reward Model(opens in a new tab)](https://arxiv.org/abs/2305.18290)  Rafailov et al. · 2023 ·NeurIPS 2023  ·60 min DPO: fine-tune a language model on pairs of preferred and rejected responses with a simple classification loss, which optimizes the same objective as RLHF without training a separate reward model or sampling from the model during training.  More about Direct Preference Optimization: Your Language Model is Secretly a Reward Model  Mark as read: Direct Preference Optimization: Your Language Model is Secretly a Reward Model

Policy gradients

RL for reasoning

Post-training

1. [Fine-tuning](https://whitebox.ac/ai/fine-tuning?tab=reading)
2. [RL foundations](https://whitebox.ac/ai/rl-foundations?tab=reading)
3. [Policy gradients](https://whitebox.ac/ai/policy-gradients?tab=reading)
4. [RLHF and DPO](https://whitebox.ac/ai/rlhf?tab=reading)
5. [RL for reasoning](https://whitebox.ac/ai/reasoning-rl?tab=reading)
