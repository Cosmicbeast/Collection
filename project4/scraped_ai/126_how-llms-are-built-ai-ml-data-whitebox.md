# How LLMs are built: AI, ML & Data | WhiteBox

Source: https://whitebox.ac/ai/language-models?tab=reading

---

AI, ML & Data

9 of 16 lessons read

· 90 XP

56%

Overview

Curriculum

1. 1  Foundations
  1. [Math for ML](https://whitebox.ac/ai/math-for-ml)
  2. [Supervised learning](https://whitebox.ac/ai/supervised-learning)
  3. [Classical models](https://whitebox.ac/ai/classical-models)
  4. [Neural networks](https://whitebox.ac/ai/neural-networks)
  5. [Training deep networks](https://whitebox.ac/ai/deep-learning)
  6. [Transformers](https://whitebox.ac/ai/transformers)
  7. [How LLMs are built](https://whitebox.ac/ai/language-models)
  8. [Advanced ML](https://whitebox.ac/ai/advanced-ml)
  9. [NLP, vision and recommenders](https://whitebox.ac/ai/ml-domains)
2. 2  Data and ML in code
3. 3  Building with agents   8/15
4. 4  Evals   1/1
5. 5  Post-training
6. 6  Inference
7. 7  GPU and ML systems

1. [AI, ML & Data](https://whitebox.ac/spaces/ai)
2. / [Foundations](https://whitebox.ac/ai/roadmap?view=list&track=foundations)

[Foundations](https://whitebox.ac/ai/roadmap?view=list&track=foundations)

# How LLMs are built

How a transformer becomes a chat model: tokenisation, pretraining on next-token prediction, scaling laws, then instruction tuning and preference training. The agent, eval, post-training and inference tracks all work with this model.

## Reading

### Papers and essays9

1. 1 [Essay 2023](https://writings.stephenwolfram.com/2023/02/what-is-chatgpt-doing-and-why-does-it-work/) [What Is ChatGPT Doing … and Why Does It Work?(opens in a new tab)](https://writings.stephenwolfram.com/2023/02/what-is-chatgpt-doing-and-why-does-it-work/)  Wolfram · 2023  ·Essay ·120 min A long explanation, for readers without a machine learning background, of how ChatGPT produces text: it repeatedly picks a next token from probabilities computed by a trained neural network, and Wolfram builds up to that through embeddings, training and the Transformer with small examples.  More about What Is ChatGPT Doing … and Why Does It Work?  Mark as read: What Is ChatGPT Doing … and Why Does It Work?
2. 2 [NAACL 2019](https://arxiv.org/abs/1810.04805) [BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding(opens in a new tab)](https://arxiv.org/abs/1810.04805)  Devlin et al. · 2019 ·NAACL 2019  ·60 min BERT: pre-train a Transformer encoder on unlabeled text by predicting masked words and whether two sentences follow each other, then fine-tune the same model with one small output layer per task.  More about BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding  Mark as read: BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding
3. 3 [Preprint 2019](https://openai.com/index/better-language-models/) [Language Models are Unsupervised Multitask Learners(opens in a new tab)](https://openai.com/index/better-language-models/)  Radford et al. · 2019   ·50 min GPT-2: a Transformer language model of up to 1.5 billion parameters trained on WebText, 40 GB of text from pages linked on Reddit, that answered questions, translated and summarized with no task-specific training, by treating each task as text to continue.  More about Language Models are Unsupervised Multitask Learners  Mark as read: Language Models are Unsupervised Multitask Learners
4. 4 [arXiv 2020](https://arxiv.org/abs/2001.08361) [Scaling Laws for Neural Language Models(opens in a new tab)](https://arxiv.org/abs/2001.08361)  Kaplan et al. · 2020   ·90 min Language model loss falls as a power law in model size, dataset size and training compute, with some trends spanning more than seven orders of magnitude, while width and depth matter little within a wide range.  More about Scaling Laws for Neural Language Models  Mark as read: Scaling Laws for Neural Language Models
5. 5 [NeurIPS 2020](https://arxiv.org/abs/2005.14165) [Language Models are Few-Shot Learners(opens in a new tab)](https://arxiv.org/abs/2005.14165)  Brown et al. · 2020 ·NeurIPS 2020  ·120 min GPT-3, a 175-billion-parameter decoder-only model that performs many tasks from a few examples placed in the prompt, with no gradient updates (in-context learning).  More about Language Models are Few-Shot Learners  Mark as read: Language Models are Few-Shot Learners
6. 6 [NeurIPS 2022](https://arxiv.org/abs/2203.15556) [Training Compute-Optimal Large Language Models(opens in a new tab)](https://arxiv.org/abs/2203.15556)  Hoffmann et al. · 2022 ·NeurIPS 2022  ·75 min For a fixed compute budget, parameters and training tokens should grow in equal proportion. Chinchilla, a 70B model trained on 4 times more data with Gopher's compute budget, outperformed the 280B Gopher.  More about Training Compute-Optimal Large Language Models  Mark as read: Training Compute-Optimal Large Language Models
7. 7 [arXiv 2024](https://arxiv.org/abs/2407.21783) [The Llama 3 Herd of Models(opens in a new tab)](https://arxiv.org/abs/2407.21783)  Grattafiori et al. · 2024   ·240 min Meta's report on Llama 3: dense Transformers of up to 405B parameters with grouped-query attention and a context window of up to 128K tokens, pre-trained on 15.6T tokens and post-trained with supervised fine-tuning, rejection sampling and DPO.  More about The Llama 3 Herd of Models  Mark as read: The Llama 3 Herd of Models
8. 8 [Essay 2019](http://www.incompleteideas.net/IncIdeas/BitterLesson.html) [The Bitter Lesson(opens in a new tab)](http://www.incompleteideas.net/IncIdeas/BitterLesson.html)  Sutton · 2019  ·Essay ·10 min Sutton's argument from 70 years of AI research that general methods which use more computation, chiefly search and learning, end up beating methods built on human knowledge of the domain, with chess, Go, speech recognition and computer vision as his examples.  More about The Bitter Lesson  Mark as read: The Bitter Lesson
9. 9 [Essay 2017](https://karpathy.medium.com/software-2-0-a64152b37c35) [Software 2.0(opens in a new tab)](https://karpathy.medium.com/software-2-0-a64152b37c35)  Karpathy · 2017  ·Essay ·15 min Karpathy's argument that neural networks are a new way to write software: instead of coding the behavior, engineers collect a dataset and choose an architecture, and optimization finds the program, which is stored as weights.  More about Software 2.0  Mark as read: Software 2.0

### Videos4

Building with LLMs Various speakers 2 videos

1. 1 h   [1hr Talk] Intro to Large Language Models
2. 3 h 31 min   Deep Dive into LLMs like ChatGPT

Neural Networks 3Blue1Brown (Grant Sanderson) 1 video

1. 23 min   How might LLMs store facts | Deep Learning Chapter 7

Neural Networks: Zero to Hero Andrej Karpathy 1 video

1. 4 h 1 min   Let's reproduce GPT-2 (124M)

### People to follow2

- Andrej Karpathy Neural Networks: Zero to Hero  His Zero to Hero videos build neural networks up to a GPT in code, and Deep Dive into LLMs explains how chat models work. [karpathy.ai](https://karpathy.ai/)[@AndrejKarpathy](https://www.youtube.com/@AndrejKarpathy)[karpathy](https://github.com/karpathy)[@karpathy](https://x.com/karpathy)
- Sebastian Raschka Author of Build a Large Language Model (From Scratch)  Code-first explanations of LLM architectures and training, written so you can implement the pieces yourself. [sebastianraschka.com](https://sebastianraschka.com/)[rasbt](https://github.com/rasbt)[@rasbt](https://x.com/rasbt)

Transformers

Advanced ML

Foundations

1. [Math for ML](https://whitebox.ac/ai/math-for-ml?tab=reading)
2. [Supervised learning](https://whitebox.ac/ai/supervised-learning?tab=reading)
3. [Classical models](https://whitebox.ac/ai/classical-models?tab=reading)
4. [Neural networks](https://whitebox.ac/ai/neural-networks?tab=reading)
5. [Training deep networks](https://whitebox.ac/ai/deep-learning?tab=reading)
6. [Transformers](https://whitebox.ac/ai/transformers?tab=reading)
7. [How LLMs are built](https://whitebox.ac/ai/language-models?tab=reading)
8. [Advanced ML](https://whitebox.ac/ai/advanced-ml?tab=reading)
9. [NLP, vision and recommenders](https://whitebox.ac/ai/ml-domains?tab=reading)
