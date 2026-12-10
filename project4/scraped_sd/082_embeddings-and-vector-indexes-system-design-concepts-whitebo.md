# Embeddings and vector indexes: System design concepts | WhiteBox

Source: https://whitebox.ac/system-design/concepts/embeddings

---

System Design

47 of 63 lessons read

· 470 XP

75%

Distributed

Performance

Overview

Curriculum

1. 1  Foundations   8/8
2. 2  Data   10/11
3. 3  Messaging and streams   9/11
4. 4  Patterns   9/12
5. 5  Scale and reliability   9/11
6. 6  AI systems   2/10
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

Lesson 2 of 10

# Embeddings and vector indexes

Turn texts into vectors, measure how similar two vectors are, and use an index to search a million of them quickly.

1,196 words · 6 min read   Ultra Premium Useful background: [How an LLM call works](https://whitebox.ac/system-design/concepts/llm-basics)

## How does an app find the article that answers a question?

This lesson follows the support assistant from the "How an LLM call works" lesson. Suppose that before the assistant answers, the app looks up the shop's help articles that match the customer's question. This lookup is called retrieval.

A keyword search finds the articles that share words with the question. Here is a question that a keyword search gets wrong. The customer writes "I can't get into my account". The help article that answers this question is "Reset your password". The two share no words, so a keyword search misses that article.

An app can search by meaning instead, which is called *semantic search*. An *embedding model* turns each text into a list of numbers, called the text's *embedding*. Texts with similar meanings get similar embeddings, so the app looks for the articles whose embeddings are most like the question's embedding. The embedding model is a different model from the one that writes the answers.

## What does an embedding look like?

A list of numbers is also called a *vector*, so each text's embedding is a vector. Here are the customer's question and four help articles, each turned into a vector.

The question and four help articles

1. ** I can't get into my account (0.28, 0.96)
2. ** Reset your password (0.60, 0.80)
3. ** Change your email address (0.80, 0.60)
4. ** Track your order (0.96, 0.28)
5. ** Return an item (1.00, 0.00)

Each arrow runs from (0, 0) to its text's two numbers.

Step through it

A question and four articles

The customer's question shares no words with any of these four help articles. A keyword search finds nothing to match.

1/4

Real embeddings have hundreds or thousands of numbers. In the drawing, the first number may seem to mean "order" and the second "account", but no single number in a real embedding means a topic like that. What matters is which way a vector points, compared with other vectors from the same embedding model. Two embedding models arrange their vectors differently, so the app uses one embedding model for both its articles and its questions.

## How does the app tell which texts are similar?

*Cosine similarity* measures how closely two arrows point the same way: 1 for the same direction, less as they spread apart, and 0 when they are at right angles. Here is the question compared with each article.

The question and four help articles

1. ** I can't get into my account (0.28, 0.96)
2. ** Reset your password (0.60, 0.80)
3. ** Change your email address (0.80, 0.60)
4. ** Track your order (0.96, 0.28)
5. ** Return an item (1.00, 0.00)

0.28 × 0.60 = 0.168

0.96 × 0.80 = 0.768

Each arrow runs from (0, 0) to its text's two numbers.

Step through it

Multiply the matching numbers

To compare the question with 'Reset your password', first multiply their first numbers, then their second numbers.

1/3

For arrows of any length, cosine similarity is the dot product divided by the two arrows' lengths multiplied together. As mentioned before, OpenAI's embeddings all have length 1, so the division changes nothing. For them, the dot product alone gives the cosine similarity, slightly faster because it skips the division.

## How does the app search a million articles quickly?

Suppose the app answers from the 3 articles that score highest against the question, called the question's *nearest neighbors*. The simplest search scores every article, which is called an *exact search*. To keep the drawing below readable, suppose the help center has only 12 articles: the four from before, pointing the same ways, and eight more. An embedding's numbers can be negative, so some of these arrows point left of straight up. Here is an exact search, then a faster one. The faster search uses an *index*: a structure that the app builds before any question arrives, so that a search scores only some of the articles.

Each dot is where an article's arrow ends. Every arrow has length 1, so the dots lie on the dashed arc.

**question**returned**scored**true top 3

The search returns

1. Locked out after too many tries
2. Sign in with a one-time code
3. Reset your password

True top 3

1. Locked out after too many tries
2. Sign in with a one-time code
3. Reset your password

Scored

12 articles

Of the true top 3, found

3 of 3

Step through it

Exact search: score all 12

The app scores the question against every article: 12 articles, 12 scores. The dots nearest the question's arrow score highest, and the app keeps the 3 highest. 'Locked out after too many tries' scores 0.993, 'Sign in with a one-time code' 0.990 and 'Reset your password' 0.936. Since the app scored every article, these 3 are the true top 3. The problem is that with a million articles, each question needs a million scores before the customer gets an answer. With `text-embedding-3-small`, each score multiplies 1,536 pairs of numbers. So a million scores take 1,000,000 × 1,536 multiplications, about 1.5 billion.

1/4

## How many scores does an index save on a million vectors?

The more articles there are, the more scores an index saves. The pgvector extension adds vector search to the Postgres database, and it offers the same kind of bucket index as the figure above.

For 1,000,000 vectors, the guide suggests one bucket per 1,000 vectors, and searching as many buckets as the square root of the number of buckets. Watch what one search scores.

Each square is one bucket. The 1,000 squares are drawn in no order.

**bucket**center scored**bucket searched: all its vectors scored

Buckets

1,000

Vectors in each, on average

not yet

Scores

none yet

Step through it

1,000 buckets

One bucket per 1,000 vectors makes 1,000,000 ÷ 1,000 = 1,000 buckets. Each square is one bucket.

1/5

The problem is that by default, pgvector searches only 1 bucket, like the search that missed 'Reset your password'. The app itself has to set how many buckets to search.

## How does an index that links vectors search?

Another common kind of index, called HNSW, links each vector to the vectors it scores highest against. In the figure below, each article is linked to the two articles it scores highest against, and a link runs both ways.

A search starts at a fixed vector, which the index picks when it is built. It keeps moving to a linked vector that scores higher against the question, until none does. This walk is called a greedy search. Along the way, the search keeps the best vectors it has scored and returns the 3 highest. Watch where the walk goes.

Each dot is where an article's arrow ends. Every arrow has length 1, so the dots lie on the dashed arc.

**question**link**not scored**true top 3

The search returns

1. not yet
2. not yet
3. not yet

True top 3

1. Locked out after too many tries
2. Sign in with a one-time code
3. Reset your password

Scored

none yet

Best score so far

none yet

Of the true top 3, found

not yet

Step through it

Each article links to the two it scores highest against

The index adds these links ahead of time, before any question arrives. Each line is a link.

1/5

Here the walk scored 6 of the 12 articles and still found the true top 3. With two numbers, every article lies on one arc, and each link joins articles close together on it. So a walk that keeps moving toward the question always reaches the top article. With 1,536 numbers, the links don't line up like this. A walk can stop at a vector whose links all score lower, while a vector it never reached scores higher.

So HNSW makes the same trade as the buckets: it scores fewer vectors and can miss some. Indexes that make this trade are called *approximate nearest neighbor (ANN)* indexes. Measure an index's *recall* against an exact search on real questions before you trust the index.

What stays true

An index makes a search faster by scoring fewer vectors. A vector it never scores cannot be in its results. The only way to see what it misses is to compare it with an exact search.

## Common mistakes

1. Comparing vectors from two different embedding models. The issueEach model arranges its vectors in its own way. If the two models return different counts of numbers, the search fails with an error, because the numbers can't be paired up. The problem is that when the counts match, the search runs without an error. Its scores then mean nothing, and the app returns articles that don't answer the question. The fixUse the same embedding model for questions and articles, and turn every article into a vector again when you change models.
2. Using the dot product on vectors that don't have length 1. The issueNot every embedding model returns vectors of length 1. Suppose the vector of 'Change your email address' were twice as long: (1.60, 1.20) instead of (0.80, 0.60). Since 1.60² + 1.20² = 2.56 + 1.44 = 4, its length is √4 = 2. Its dot product with the question doubles: 0.28 × 1.60 + 0.96 × 1.20 = 1.60. Two vectors of length 1 never score above 1, so it would rank first, above every other article. Yet it points the same way as before, so its cosine similarity stays 1.60 ÷ (1 × 2) = 0.80. The fixUse cosine similarity, or scale every vector to length 1 first, which is called *normalizing* it. To normalize a vector, divide each of its numbers by its length: (1.60, 1.20) ÷ 2 = (0.80, 0.60).
3. Trusting an index without measuring its recall. The issueSearching one bucket missed 'Reset your password'. The search was fast and raised no error, so nothing showed the miss. The fixCompare the index's results with an exact search on real questions, and search more buckets until enough of the true results come back.

## Where you'll see this

### Related topics

- [RAG pipelines →](https://whitebox.ac/system-design/concepts/rag)Put the matching articles into the prompt and answer from them.
- [Full-text search →](https://whitebox.ac/system-design/concepts/search)Keyword search, the other way to find documents.
- [Evals →](https://whitebox.ac/system-design/concepts/evals)Measure whether the articles a search returns answer the question.

## Further reading

- [developers.openai.com OpenAI: Vector embeddings What embeddings are and how to compare them. developers.openai.com (opens in a new tab)](https://developers.openai.com/api/docs/guides/embeddings)
- [github.com pgvector How many IVF buckets to make and to search. github.com (opens in a new tab)](https://github.com/pgvector/pgvector)
- [github.com Faiss: Faiss indexes Exact, IVF and HNSW indexes in one library. github.com (opens in a new tab)](https://github.com/facebookresearch/faiss/wiki/Faiss-indexes)

Read

Previous lesson:How an LLM call works

Next lesson:LLM serving: batching and the KV cache

0

## Comments

No comments yet.

Post

## On this page

1. [Search by meaning](https://whitebox.ac/system-design/concepts/embeddings#concept)
2. [Embeddings as arrows](https://whitebox.ac/system-design/concepts/embeddings#numbers)
3. [Which texts are similar](https://whitebox.ac/system-design/concepts/embeddings#similarity)
4. [Searching fast](https://whitebox.ac/system-design/concepts/embeddings#search)
5. [A million vectors](https://whitebox.ac/system-design/concepts/embeddings#scale)
6. [Linked vectors](https://whitebox.ac/system-design/concepts/embeddings#linked)
7. [What stays true](https://whitebox.ac/system-design/concepts/embeddings#invariant)
8. [Common mistakes](https://whitebox.ac/system-design/concepts/embeddings#mistakes)
9. [Related topics](https://whitebox.ac/system-design/concepts/embeddings#see-also)
10. [Further reading](https://whitebox.ac/system-design/concepts/embeddings#reading)
