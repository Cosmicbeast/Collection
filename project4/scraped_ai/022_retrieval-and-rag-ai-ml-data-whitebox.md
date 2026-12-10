# Retrieval and RAG: AI, ML & Data | WhiteBox

Source: https://whitebox.ac/ai/retrieval

---

AI, ML & Data

0 of 16 lessons read

0%

Overview

Curriculum

1. 1  Foundations
2. 2  Data and ML in code
3. 3  Building with agents   0/15
  1. [AI coding tools](https://whitebox.ac/ai/coding-tools)
  2. [The AI tools San Francisco engineers use](https://whitebox.ac/ai/fluency/tools)
  3. [Prompts and context](https://whitebox.ac/ai/prompts-and-context)
  4. [Understand what a model can see](https://whitebox.ac/ai/fluency/model-context)
  5. [Write a task an assistant can check](https://whitebox.ac/ai/fluency/task-briefs)
  6. [The agent loop](https://whitebox.ac/ai/agent-loop)
  7. [What a coding agent actually is](https://whitebox.ac/courses/ai-coding-agents/what-a-coding-agent-is)
  8. [Agent harnesses](https://whitebox.ac/ai/agent-harnesses)
  9. [Inside the harness: context, tools and permissions](https://whitebox.ac/courses/ai-coding-agents/inside-the-harness)
  10. [Choose context and limit tool permissions](https://whitebox.ac/ai/fluency/context-permissions)
  11. [Direct an agent through a real task](https://whitebox.ac/ai/fluency/agent-workflows)
  12. [How I work with coding agents: my actual setup](https://whitebox.ac/courses/ai-coding-agents/a-workflow-that-works)
  13. [Tools and MCP](https://whitebox.ac/ai/tools-and-mcp)
  14. [MCP: how agents connect to tools and data](https://whitebox.ac/courses/ai-coding-agents/mcp-explained)
  15. [Build a small MCP server](https://whitebox.ac/courses/ai-coding-agents/build-an-mcp-server)
  16. [Retrieval and RAG](https://whitebox.ac/ai/retrieval)
  17. [Ground each claim in supplied sources](https://whitebox.ac/ai/fluency/source-grounding)
  18. [Verifying agent code](https://whitebox.ac/ai/verifying-agent-code)
  19. [Check generated code with counterexamples](https://whitebox.ac/ai/fluency/counterexamples)
  20. [Verify a generated change before claiming success](https://whitebox.ac/ai/fluency/change-verification)
  21. [Automated code review with Claude](https://whitebox.ac/courses/ai-coding-agents/automated-code-review)
  22. [Practical assessment](https://whitebox.ac/ai/fluency/assessment)
  23. [Agent safety](https://whitebox.ac/ai/agent-safety)
  24. [Agent safety: prompt injection, secrets and permissions](https://whitebox.ac/courses/ai-coding-agents/agent-safety)
  25. [AI in production](https://whitebox.ac/ai/ai-in-production)
4. 4  Evals   0/1
5. 5  Post-training
6. 6  Inference
7. 7  GPU and ML systems

1. [AI, ML & Data](https://whitebox.ac/spaces/ai)
2. / [Building with agents](https://whitebox.ac/ai/roadmap?view=list&track=agents)

[Building with agents](https://whitebox.ac/ai/roadmap?view=list&track=agents)

# Retrieval and RAG

Retrieval-augmented generation embeds documents, finds the passages nearest a question in a vector index and gives them to the model to answer from. It is the usual way to ground a model in private or recent data without retraining it.

## Reading

### WhiteBox lessons3

- [Embeddings and vector indexes WhiteBox lesson · System Design](https://whitebox.ac/system-design/concepts/embeddings)
- [RAG pipelines WhiteBox lesson · System Design](https://whitebox.ac/system-design/concepts/rag)
- [Ground each claim in supplied sources WhiteBox lesson · 17 min](https://whitebox.ac/ai/fluency/source-grounding)

### Papers and essays3

1. 1 [IEEE 2020](https://arxiv.org/abs/1603.09320) [Efficient and robust approximate nearest neighbor search using Hierarchical Navigable Small World graphs(opens in a new tab)](https://arxiv.org/abs/1603.09320)  Malkov and Yashunin · 2020 ·IEEE Transactions on Pattern Analysis and Machine Intelligence  ·60 min HNSW: approximate nearest-neighbor search over stacked proximity graphs, where each element appears in a random number of layers and a search starts in the sparse top layer and descends, giving logarithmic scaling.  More about Efficient and robust approximate nearest neighbor search using Hierarchical Navigable Small World graphs  Mark as read: Efficient and robust approximate nearest neighbor search using Hierarchical Navigable Small World graphs
2. 2 [EMNLP 2020](https://arxiv.org/abs/2004.04906) [Dense Passage Retrieval for Open-Domain Question Answering(opens in a new tab)](https://arxiv.org/abs/2004.04906)  Karpukhin et al. · 2020 ·EMNLP 2020  ·45 min Dense passage retrieval: two BERT encoders, one for questions and one for passages, trained with in-batch negatives so relevant pairs score high by dot product. It beat a strong BM25 system by 9 to 19 points in top-20 retrieval accuracy.  More about Dense Passage Retrieval for Open-Domain Question Answering  Mark as read: Dense Passage Retrieval for Open-Domain Question Answering
3. 3 [NeurIPS 2020](https://arxiv.org/abs/2005.11401) [Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks(opens in a new tab)](https://arxiv.org/abs/2005.11401)  Lewis et al. · 2020 ·NeurIPS 2020  ·50 min Retrieval-augmented generation: a BART generator conditioned on Wikipedia passages found by a DPR retriever, fine-tuned together, so knowledge can be updated by swapping the index without retraining.  More about Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks  Mark as read: Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks

### Videos1

Building with LLMs Various speakers 1 video

1. 19 min   Building Production-Ready RAG Applications: Jerry Liu

Tools and MCP

Verifying agent code

Building with agents

1. [AI coding tools](https://whitebox.ac/ai/coding-tools)
2. [Prompts and context](https://whitebox.ac/ai/prompts-and-context)
3. [The agent loop](https://whitebox.ac/ai/agent-loop)
4. [Agent harnesses](https://whitebox.ac/ai/agent-harnesses)
5. [Tools and MCP](https://whitebox.ac/ai/tools-and-mcp)
6. [Retrieval and RAG](https://whitebox.ac/ai/retrieval)
7. [Verifying agent code](https://whitebox.ac/ai/verifying-agent-code)
8. [Agent safety](https://whitebox.ac/ai/agent-safety)
9. [AI in production](https://whitebox.ac/ai/ai-in-production)
