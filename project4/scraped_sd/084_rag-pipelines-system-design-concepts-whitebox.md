# RAG pipelines: System design concepts | WhiteBox

Source: https://whitebox.ac/system-design/concepts/rag

---

System Design

49 of 63 lessons read

· 490 XP

78%

Distributed

Performance

Overview

Curriculum

1. 1  Foundations   8/8
2. 2  Data   10/11
3. 3  Messaging and streams   9/11
4. 4  Patterns   9/12
5. 5  Scale and reliability   9/11
6. 6  AI systems   4/10
  1. [How an LLM call works](https://whitebox.ac/system-design/concepts/llm-basics)
  2. [Embeddings and vector indexes](https://whitebox.ac/system-design/concepts/embeddings)
  3. [LLM serving: batching and the KV cache](https://whitebox.ac/system-design/concepts/llm-serving)
  4. [RAG pipelines](https://whitebox.ac/system-design/concepts/rag)
  5. [Cost and latency for AI features](https://whitebox.ac/system-design/concepts/ai-cost-latency)
  6. [Evals](https://whitebox.ac/system-design/concepts/evals)
  7. [Agents and tool use](https://whitebox.ac/system-design/concepts/agents)
  8. [Guardrails and safety](https://whitebox.ac/system-design/concepts/guardrails)
  9. [Fine-tuning versus prompting](https://whitebox.ac/system-design/concepts/fine-tuning)
  10. [Inference optimization](https://whitebox.ac/system-design/concepts/inference-optimization)

1. [Software & Systems](https://whitebox.ac/spaces/system-design)
2. / [AI systems](https://whitebox.ac/system-design/roadmap)

Lesson 4 of 10

# RAG pipelines

Send the model only the parts of help articles that answer a question, cut articles so each part makes sense alone, and merge a keyword search with a search by meaning.

1,686 words · 8 min read Key topic  Ultra Premium Useful background: [Embeddings and vector indexes](https://whitebox.ac/system-design/concepts/embeddings), [How an LLM call works](https://whitebox.ac/system-design/concepts/llm-basics)  Cheat sheet

## How does the assistant answer from the shop's own help articles?

A language model knows only what it learned in training and what is in its prompt. In the "How an LLM call works" lesson, the app sent the shop's refund policy in the system message, the instructions at the start of every call. A model reads text as tokens, which are words or pieces of words, and each call is priced by its tokens. Sending every help article in every call would make each call long and costly. A large help center would not even fit in the context window, the most tokens one call can hold.

*Retrieval-augmented generation* (RAG) is a way to send the model only what the question needs. Before calling the model, the app searches its help articles for *passages* (short pieces of articles, often called chunks) that match the question. The app puts the best passages in the prompt, and the model answers from them. The answer ends with a *citation*: a reference to the passage the model used. A citation lets the customer check the answer.

## What does the app send to the model?

Suppose the app has cut its help articles into passages. Like the Embeddings lesson's app with whole articles, it has stored each passage's embedding: the list of numbers that an embedding model computes from the text. Texts with similar meanings get similar embeddings, so a search by meaning looks for the passages whose embeddings are most like the question's embedding. Each passage has an id that an answer can name, such as [refunds]. The prompt starts with instructions that tell the model to answer only from the passages, to name the passage it used, and to say so when no passage answers.

Each passage here is 15 words, and so are the instructions. A common estimate for English is 4 tokens for every 3 words. So suppose each passage and the instructions take 15 × 4 ÷ 3 = 20 tokens. The question is 7 words, or 7 × 4 ÷ 3 ≈ 9.3 tokens, so suppose 10. Watch what the app sends for "When will I get my money back?", and what the model answers.

The prompt, in the order the model reads it

a square is 10 tokens

1. Instructions Use only the passages, and name the one you used. If none answers, say so. ****
2. **1**[returns] You can return an unused item within 30 days of delivery, in its original box. **** not sent
3. **2**[refunds] Your refund goes back to the card you paid with, within 5 to 7 days. **** not sent
4. **3**[exchanges] To swap an item for another size or color, start an exchange from your account. **** not sent
5. Question When will I get my money back? **

The answer

The app has not called the model yet.

Passages sent

0 of 3

Passage tokens

0

[refunds] in the prompt

no

**in the prompt**passage found, not sent**the passage that answers, not sent**citation (a link) and the passage it names

Step through it

The search ranks the passages

Before calling the model, the app searches the passages by meaning, as it searched articles in the Embeddings lesson. Suppose these are the search's top 3 passages, in this order. The search ranks passages by how close they are in meaning to the question, not by whether they answer it. Returning an item is close in meaning to getting money back, so [returns] can come 1st. [refunds], the passage that answers the question, is 2nd.

1/4

Sending more passages makes it likelier that the passage a question needs is among them. But each passage adds its tokens to the prompt, which makes the call longer and more costly. When Anthropic, the AI company that makes Claude, tested ways to search, it sent the top 20 passages with each question.

Real passages are usually longer than these, up to a few hundred tokens. At 200 tokens each, 20 passages would take 20 × 200 = 4,000 tokens. That is just under half the 8,192-token context window of Llama 3 8B, the assistant's model, since half of 8,192 is 4,096. Anthropic also warns that too many passages can distract the model and make its answers worse.

## How does the app cut an article into passages?

As mentioned before, the app cuts each article into passages before it can search them. This cutting is called *chunking*. The search and the model see each passage without the rest of its article, so each passage has to make sense on its own.

The simplest way, *fixed-size chunking*, cuts after every fixed number of words or tokens, even in the middle of a sentence.

Here is the shop's Refunds article: a title and three short paragraphs. Suppose the app cuts it every 20 words. Watch where each cut falls, and what each passage says on its own.

The article

Refunds

We start your refund as soon as the returned item reaches our warehouse.

Your refund goes back to the card you paid with, within 5 to 7 days.

For orders shipped abroad, this takes 3 more days.

The passages the app stores

1. The article is not cut yet.

Passages

not cut yet

Cuts inside a sentence

none yet

Passages that say refund

none yet

**which passage each word lands in**cut**cut inside a sentence**title put in front of each passage**note a model wrote**what the passage is missing

Step through it

An article of 37 words, plus its title

The article has a title and three paragraphs of 13 words, 15 words and 9 words: 13 + 15 + 9 = 37. A customer who asks when a refund arrives needs the second paragraph.

1/5

Real apps cut articles into passages of a few hundred tokens, at paragraph or sentence ends where they can.

In Anthropic's tests of contextual retrieval, the notes its model wrote were usually 50 to 100 tokens. In its tests, notes and a keyword search together cut the searches that missed the needed passage by about half.

## What if the question names an error code?

Some questions name a code that only this shop uses. For example, a customer writes "Payment failed: error E1043". The help center has a passage about that exact code, titled Error E1043. But the embedding model never learned what this shop's codes mean, so a search by meaning (semantic search) can rank that passage low.

A *keyword search* ranks passages by the question's words in their title and text, as a search box does. A word that few passages hold counts for more than one that many hold. This weight for rare words is called inverse document frequency (IDF). In the figure below, 1 of the 5 passages holds E1043, but 3 hold payment, so E1043 counts for more. *BM25*, the formula that many search engines use to score keyword matches, gives rare words this extra weight.

An app can run both searches and merge their lists, which is called *hybrid search*. But the two searches' scores can't be added as they are. A search by meaning gives scores of at most 1, as in the Embeddings lesson, but a keyword search's scores have no such limit. For the question in the figure below, BM25 gives Error E1043 a score of 2.53, more than any score by meaning can be.

*Reciprocal rank fusion* (RRF) merges the lists by rank instead. Each list gives a passage a share of 1/(60 + rank), where rank is the passage's place in that list. In lists of up to 61 passages, the 60 keeps a 1st place in one list from outweighing a passage that both searches find. The passage's score is the sum of its shares. Watch where the passage titled Error E1043 lands in each list.

Payment failed: error E1043

By meaning

closest in meaning first

1. **1**Why a payment failed
2. **2**Card declined
3. **3**Checkout error
4. the app sends the top 3
5. **4**Error E1043not sent
6. **5**Payment options

By keywords

the question's words in each title and text, rare words counting most

1. This search has not run yet. **1**Error E1043payment, error, E1043
2. **2**Why a payment failedpayment, failed
3. **3**Checkout errorerror
4. the app sends the top 3
5. **4**Payment optionspayment
6. not returned
7. Card declinedholds none of the words

Merged

each list gives a share of 1/(60 + rank), and the score is the sum of the shares

1. The two lists are not merged yet. **1** Why a payment failed 1/611/62 0.0325
2. **2** Error E1043 1/641/61 0.0320
3. **3** Checkout error 1/631/63 0.0317
4. the app sends the top 3
5. **4** Payment options 1/651/64 0.0310
6. **5** Card declined 1/62 0.0161

Error E1043

4th by meaning

Sent to the model

no

**sent to the model**the passage the question needs**needed, not sent**share from meaning**share from keywords

Step through it

By meaning: Error E1043 is 4th

Suppose the help center has five passages about payments, and the search by meaning ranks them like this. The passage titled Error E1043 comes 4th, so it is not among the top 3 that the app sends. Without that passage, the model can't say what the error means.

1/3

## Why does the merge add 60 to each rank?

To see what the 60 does, here is the merge for "Payment failed: error E1043" without it, then with it. Watch the 4th place.

Without the 60

each list gives a share of 1/rank

1. 1 Why a payment failed 1/1 + 1/2 = 1.5
2. 2 Error E1043 1/4 + 1/1 = 1.25
3. 3 Checkout error 1/3 + 1/3 ≈ 0.67
4. the app sends the top 3
5. 4 Card declined 1/2 = 0.5
6. 5 Payment options 1/5 + 1/4 = 0.45

With the 60

each list gives a share of 1/(60 + rank)

Not merged this way yet.

4th place without the 60

Card declined

4th place with the 60

not yet

**sent to the model **the two passages that trade places

Step through it

Without the 60: a share of 1/rank

Suppose each list gave a share of 1/rank. Then 1st place would give 1/1 = 1 and 5th place 1/5 = 0.2, so a high place in one list counts for far more than a low one.

1/4

So in short lists like these, a passage that both searches return scores about twice as much as one that only one search returns. Error E1043 gets 0.0320, and Card declined 0.0161.

The 60 comes from the paper that introduced RRF. The paper's authors found that the exact number mattered little. Elasticsearch, a widely used search engine, calls this number the rank constant and uses 60 by default too.

## How does a reranker pick the passages to send?

Many apps also use a *reranker*: a model that reads the question and one passage together and scores how well the passage answers the question. A search by meaning turns the question and each passage into embeddings separately, then compares the numbers. A reranker reads the two together, so its scores are usually more accurate, but slower to compute.

A search by meaning compares the question with embeddings that the app computed once, when it stored each passage. A reranker has to read each passage again for every question, so running it on every stored passage would be slow. So the app gives the reranker only the top of the merged list. In Anthropic's tests, the reranker read the top 150 passages, and the app sent the 20 it scored highest. Watch where each message goes.

AppBoth searchesRerankerModel

**message**what a place does

Step through it

Two searches

The app runs both searches on the question. Each search returns its own list.

1/5

What stays true

The model can use only the passages that reach the prompt. The app sends only the top few passages, so a passage ranked lower never reaches the prompt. No error reports the miss: the model answers from the passages it got. In the first figure, the instructions made it say it couldn't find the answer, but a model can also answer wrongly. So check the search and the answers separately.

To check the search, collect real questions and mark the passage that answers each one. The search's recall is the fraction of those questions whose marked passage is among the passages the app sends. In the Embeddings lesson, recall was measured against an exact search, one that scores every stored embedding. Here, it is measured against a person's marks.

Then check the answers for *faithfulness*: does each answer say only what its cited passage says? If the marked passage never reached the prompt, fix the search. If the marked passage reached the prompt and the answer is still wrong, change the instructions or the model.

## Common mistakes

1. Cutting articles every fixed number of words. The issueThe cut lands between "card" and "you paid with". The passage with "within 5 to 7 days" never says refund, so a search for a refund question can miss it. The fixCut at paragraph ends, and put the article's title in front of each passage.
2. Searching by meaning alone. The issueThe passage about error E1043 ranks 4th by meaning, so it is not among the top 3 that the app sends. The model can't say what the error means. The fixRun a keyword search too, and merge the two lists with reciprocal rank fusion.
3. Searching passages the customer isn't allowed to read. The issueA staff-only passage about refund fraud reaches the prompt, and the answer quotes it to a customer. The fixStore with each passage who may read it, and make the search skip passages the customer isn't allowed to read. Search tools call this metadata filtering.
4. Never updating the stored passages. The issueThe refund policy changes to 7 to 10 days, but the old passage stays. The assistant still answers 5 to 7 days and cites [refunds]. The fixWhen an article changes, delete its old passages and store the new ones.

## Where you'll see this

### Related topics

- [Embeddings and vector indexes →](https://whitebox.ac/system-design/concepts/embeddings)How a search by meaning scores articles, and how an index finds the closest ones quickly.
- [How an LLM call works →](https://whitebox.ac/system-design/concepts/llm-basics)What a prompt holds, and how the context window limits it.
- [Evals →](https://whitebox.ac/system-design/concepts/evals)Measure the search and the answers with test questions.
- [Cost and latency for AI features →](https://whitebox.ac/system-design/concepts/ai-cost-latency)Each passage sent adds prompt tokens that the call pays for.
- [Change data capture →](https://whitebox.ac/system-design/concepts/cdc)Change data capture keeps the stored passages in step with the articles.

## Further reading

- [arxiv.org Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks (Lewis et al., 2020) The paper that named the technique. arxiv.org (opens in a new tab)](https://arxiv.org/abs/2005.11401)
- [anthropic.com Introducing Contextual Retrieval (Anthropic, 2024) Notes and a keyword search halved the misses. anthropic.com (opens in a new tab)](https://www.anthropic.com/research/contextual-retrieval)
- [cormack.uwaterloo.ca Reciprocal Rank Fusion outperforms Condorcet and individual Rank Learning Methods (Cormack, Clarke and Büttcher, 2009) Where RRF and its constant of 60 come from. cormack.uwaterloo.ca (opens in a new tab)](https://cormack.uwaterloo.ca/cormacksigir09-rrf.pdf)

Read

Previous lesson:LLM serving: batching and the KV cache

Next lesson:Cost and latency for AI features

0

## Comments

No comments yet.

Post

## On this page

1. [Answering from help articles](https://whitebox.ac/system-design/concepts/rag#concept)
2. [What the model gets](https://whitebox.ac/system-design/concepts/rag#prompt)
3. [Cutting articles](https://whitebox.ac/system-design/concepts/rag#chunking)
4. [Questions with error codes](https://whitebox.ac/system-design/concepts/rag#hybrid)
5. [The 60 in the merge](https://whitebox.ac/system-design/concepts/rag#constant)
6. [Reranking](https://whitebox.ac/system-design/concepts/rag#rerank)
7. [What stays true](https://whitebox.ac/system-design/concepts/rag#invariant)
8. [Common mistakes](https://whitebox.ac/system-design/concepts/rag#mistakes)
9. [Related topics and practice](https://whitebox.ac/system-design/concepts/rag#see-also)
10. [Further reading](https://whitebox.ac/system-design/concepts/rag#reading)
