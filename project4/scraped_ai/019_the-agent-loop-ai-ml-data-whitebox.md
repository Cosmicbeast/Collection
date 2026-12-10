# The agent loop: AI, ML & Data | WhiteBox

Source: https://whitebox.ac/ai/agent-loop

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

# The agent loop

An agent is a model called in a loop: it reads its context, chooses a tool call, sees the result and repeats until it decides to stop. Coding agents and agent products are variations on this loop.

## Reading

### WhiteBox lessons2

- [What a coding agent actually is WhiteBox lesson · 13 min](https://whitebox.ac/courses/ai-coding-agents/what-a-coding-agent-is)
- [Agents and tool use WhiteBox lesson · System Design](https://whitebox.ac/system-design/concepts/agents)

### Papers and essays3

1. 1 [ICLR 2023](https://arxiv.org/abs/2210.03629) [ReAct: Synergizing Reasoning and Acting in Language Models(opens in a new tab)](https://arxiv.org/abs/2210.03629)  Yao et al. · 2023 ·ICLR 2023  ·45 min ReAct: prompt a model to alternate reasoning with actions such as Wikipedia searches and to read each result before its next step, which reduced hallucination in question answering and beat imitation and reinforcement learning agents on interactive tasks.  More about ReAct: Synergizing Reasoning and Acting in Language Models  Mark as read: ReAct: Synergizing Reasoning and Acting in Language Models
2. 2 [Essay 2024](https://www.anthropic.com/research/building-effective-agents) [Building effective agents(opens in a new tab)](https://www.anthropic.com/research/building-effective-agents)  Schluntz and Zhang · 2024  ·Essay ·25 min Anthropic's guide to LLM systems that separates workflows, where code decides the sequence of model calls, from agents, where the model decides its next step and tool calls, and describes five workflow patterns: prompt chaining, routing, parallelization, orchestrator-workers and evaluator-optimizer.  More about Building effective agents  Mark as read: Building effective agents
3. 3 [Essay 2023](https://lilianweng.github.io/posts/2023-06-23-agent/) [LLM Powered Autonomous Agents(opens in a new tab)](https://lilianweng.github.io/posts/2023-06-23-agent/)  Weng · 2023  ·Essay ·45 min A survey of agent design built around three parts: planning (task decomposition and self-reflection), memory (the context window plus an external vector store) and tool use, with summaries of ReAct, Reflexion, Toolformer, HuggingGPT and the generative agents simulation.  More about LLM Powered Autonomous Agents  Mark as read: LLM Powered Autonomous Agents

### Videos1

Building with LLMs Various speakers 1 video

1. 15 min   How We Build Effective Agents: Barry Zhang, Anthropic

### People to follow1

- LW Lilian Weng Lil'Log  Long survey posts that explain one research topic at a time, such as hallucination in LLMs or diffusion models, with references throughout. [lilianweng.github.io](https://lilianweng.github.io/)[@lilianweng](https://x.com/lilianweng)

Prompts and context

Agent harnesses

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
