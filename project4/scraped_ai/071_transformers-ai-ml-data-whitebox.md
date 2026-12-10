# Transformers: AI, ML & Data | WhiteBox

Source: https://whitebox.ac/ai/transformers?tab=reading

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

# Transformers

Queries, keys and values, scaled dot-product attention, multiple heads and positional information, assembled into the transformer block that language models are built from. Model cards, serving configs and kernels all assume this vocabulary.

0 / 4 solved

Questions4

Reading12

## Reading

### Papers and essays6

1. 1 [Essay 2018](https://jalammar.github.io/illustrated-transformer/) [The Illustrated Transformer(opens in a new tab)](https://jalammar.github.io/illustrated-transformer/)  Alammar · 2018  ·Essay ·35 min A visual walk through the Transformer from Attention Is All You Need: how each word becomes query, key and value vectors, how attention scores are computed and combined across heads, and how the encoder and decoder stacks fit together.  More about The Illustrated Transformer  Mark as read: The Illustrated Transformer
2. 2 [ICLR 2013](https://arxiv.org/abs/1301.3781) [Efficient Estimation of Word Representations in Vector Space(opens in a new tab)](https://arxiv.org/abs/1301.3781)  Mikolov et al. · 2013 ·ICLR 2013 Workshop  ·40 min Two cheap architectures, continuous bag-of-words and skip-gram, that learn word vectors from very large text corpora, plus an analogy test set (king minus man plus woman should land near queen) for measuring them.  More about Efficient Estimation of Word Representations in Vector Space  Mark as read: Efficient Estimation of Word Representations in Vector Space
3. 3 [NeurIPS 2014](https://arxiv.org/abs/1409.3215) [Sequence to Sequence Learning with Neural Networks(opens in a new tab)](https://arxiv.org/abs/1409.3215)  Sutskever, Vinyals and Le · 2014 ·NeurIPS 2014  ·40 min Sequence-to-sequence learning: one LSTM reads the source sentence into a fixed-size vector and a second LSTM generates the translation from it, trained end to end. Reversing the source word order improved results markedly.  More about Sequence to Sequence Learning with Neural Networks  Mark as read: Sequence to Sequence Learning with Neural Networks
4. 4 [ICLR 2015](https://arxiv.org/abs/1409.0473) [Neural Machine Translation by Jointly Learning to Align and Translate(opens in a new tab)](https://arxiv.org/abs/1409.0473)  Bahdanau, Cho and Bengio · 2015 ·ICLR 2015  ·60 min Attention for translation: at each output step the decoder takes a learned weighted average of all encoder states, so the source no longer has to fit into a single vector.  More about Neural Machine Translation by Jointly Learning to Align and Translate  Mark as read: Neural Machine Translation by Jointly Learning to Align and Translate
5. 5 [ACL 2016](https://arxiv.org/abs/1508.07909) [Neural Machine Translation of Rare Words with Subword Units(opens in a new tab)](https://arxiv.org/abs/1508.07909)  Sennrich, Haddow and Birch · 2016 ·ACL 2016  ·40 min Byte-pair encoding for word segmentation: start from characters and repeatedly merge the most frequent adjacent pair, giving a fixed vocabulary of subword units that can spell any word.  More about Neural Machine Translation of Rare Words with Subword Units  Mark as read: Neural Machine Translation of Rare Words with Subword Units
6. 6 [NeurIPS 2017](https://arxiv.org/abs/1706.03762) [Attention Is All You Need(opens in a new tab)](https://arxiv.org/abs/1706.03762)  Vaswani et al. · 2017 ·NeurIPS 2017  ·90 min The Transformer: an encoder-decoder built only from multi-head self-attention and feed-forward layers, with positional encodings in place of recurrence, so training runs in parallel across the whole sequence.  More about Attention Is All You Need  Mark as read: Attention Is All You Need

### Videos5

Neural Networks 3Blue1Brown (Grant Sanderson) 3 videos

1. 27 min   Transformers, the tech behind LLMs | Deep Learning Chapter 5
2. 26 min   Attention in transformers, step-by-step | Deep Learning Chapter 6
3. 8 min   Large Language Models explained briefly

Neural Networks: Zero to Hero Andrej Karpathy 2 videos

1. 1 h 56 min   Let's build GPT: from scratch, in code, spelled out.
2. 2 h 14 min   Let's build the GPT Tokenizer

### People to follow1

- Jay Alammar Author of The Illustrated Transformer  Illustrated guides to the Transformer, BERT and GPT-2 that draw each step of the model, and Hands-On Large Language Models, the book he co-wrote. [jalammar.github.io](https://jalammar.github.io/)[YouTube](https://www.youtube.com/channel/UCmOwsoHty5PrmE-3QhUBfPQ)[jalammar](https://github.com/jalammar)[@JayAlammar](https://x.com/JayAlammar)

Training deep networks

How LLMs are built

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
