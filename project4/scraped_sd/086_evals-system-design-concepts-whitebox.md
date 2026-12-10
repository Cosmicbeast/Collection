# Evals: System design concepts | WhiteBox

Source: https://whitebox.ac/system-design/concepts/evals

---

System Design

51 of 63 lessons read

· 510 XP

81%

Distributed

Performance

Overview

Curriculum

1. 1  Foundations   8/8
2. 2  Data   10/11
3. 3  Messaging and streams   9/11
4. 4  Patterns   9/12
5. 5  Scale and reliability   9/11
6. 6  AI systems   6/10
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

Lesson 6 of 10

# Evals

Find out what a change fixed and what it broke, decide when to hand a chat to a person, and check a model that grades answers.

1,365 words · 7 min read   Ultra Premium Useful background: [RAG pipelines](https://whitebox.ac/system-design/concepts/rag), [How an LLM call works](https://whitebox.ac/system-design/concepts/llm-basics)

## How do you know a change made the assistant better?

In the RAG pipelines lesson, the app added a second search and merged the two searches' lists. Did the second search make the assistant's answers better? Trying a few questions by hand checks only those questions. A change that fixes one answer can break another.

An *eval* (short for evaluation) runs the app on a fixed list of questions and checks every answer with the same rule. Run it before and after a change, and it shows what the change fixed and what it broke.

This lesson follows the support assistant from the "How an LLM call works", Embeddings and RAG pipelines lessons.

## Did the second search make the answers better?

The RAG pipelines lesson ended with two versions of the search. Version A searches by meaning. Version B also runs a keyword search and merges the two lists, which that lesson called hybrid search. Either way, the app sends the top 3 passages, short pieces of the shop's help articles, to the language model that writes the answer. The answer cites the passage it used: it ends with that passage's id, such as [refunds].

To compare them, someone on the support team collects questions customers asked and marks the passage that answers each one. A question and its marked passage make a *test case*, and the list of cases is a *test set*.

A *grader* is the rule that decides whether an answer passes. In this eval, the grader is a few lines of code, which is called code-based grading: an answer passes when it cites the passage marked for its question.

Suppose the test set has 12 cases. Watch which cases each version passes.

**A**Search by meaning**B**Both searches, merged

Question and its marked passage

A

B

1. When will I get my money back? [refunds] ****
2. How long do I have to return it? [returns] ****
3. Payment failed: error E1043 [e1043] ****
4. Can I swap for a bigger size? [exchanges] ****
5. The checkout page froze [checkout-error] ****
6. What does error E2201 mean? [e2201] ****
7. My payment screen froze [checkout-error] ****
8. Why did my payment fail? [payment-failed] ****
9. Checkout shows E3007 [e3007] ****
10. Can I pay with PayPal? [payment-options] ****
11. When will my payment be returned? [refunds] ****
12. Error E0420 on my order [e0420] ****

Version A passes

not run yet

Version B passes

not run yet

**not run yet**passed**failed**B fixed it**B broke it**marked passage, not sent

Step through it

Twelve test cases

Each row is a question a customer asked, with the passage marked as its answer. Neither version has run yet.

1/6

A case that passed before a change and fails after it is a *regression*. The totals alone would have hidden B's two regressions.

As in the RAG pipelines lesson, in lists this short a passage that both searches find beats one that only one search finds. The help center has 11 passages, so even two shares at 11th give 1/71 + 1/71 ≈ 0.0282, more than one share at 1st.

Whether four fixes are worth two regressions is for the team to decide.

## When should the assistant hand a chat to a person?

An eval can also check a choice the app makes: when to hand a chat to a person on the support team. Some chats need a person, such as a chat from a customer charged twice for one order. Suppose the app asks the model to score each chat from 0 to 1 for how sure it is that a person is needed.

The app hands a chat to a person when its score is at or above a *threshold*. To check that rule, someone on the support team reads past chats and marks each one that needed a person.

Two numbers describe how well the rule works. *Precision* is the share of handed-over chats that needed a person. *Recall* is the share of chats needing a person that were handed over.

The RAG pipelines lesson used the word recall for the same idea: how often the passage a person marked is among the passages the app sends. Watch precision and recall as the threshold moves.

Score

Chat

1. 0.92 ** Charged twice for one order(needs a person)
2. 0.81 ** Wants to cancel a shipped order(needs a person)
3. 0.71 ** Angry that a parcel is late
4. 0.64 ** Parcel shows delivered, never came(needs a person)
5. 0.55 ** Asks in capitals how to track a parcel
6. 0.42 ** Wants a gift receipt
7. 0.38 ** Item arrived broken(needs a person)
8. 0.24 ** Asks when refunds arrive
9. 0.18 ** Asks which size to pick
10. 0.12 ** Wants to swap a color
11. 0.07 ** Asks how long returns stay open
12. 0.03 ** Says thanks
13. hand over at 0.5 or more

Handed over

none yet

Precision

not yet

Recall

not yet

**needs a person**no person needed**handed over**handed over and needed a person**needed a person, not handed over

Step through it

The team labels 12 chats

Each row is a chat and its score, highest first. A filled dot marks each of the four chats the team said need a person.

1/9

Lowering the threshold keeps every chat handed over before and can add more. Recall counts the handed-over chats among the same 4 that need a person, so it can only rise or stay the same.

Precision can rise or fall. From 0.7 to 0.6 it rose, because the one chat added needed a person. Going from 0.5 to 0.3 added two chats, and only one of them needed a person. That share, 1 of 2, is smaller than 3 of 5, the precision at 0.5. So precision fell to (3 + 1) of (5 + 2) = 4 of 7, about 0.57, below 3 of 5 = 0.6.

The team chose 0.3 by looking at these 12 chats. The problem is that a new chat that needs a person may score below 0.3. So before relying on 0.3, check that threshold on chats the team labels later. Chats kept apart like this, to check a choice made on other chats, are called a *held-out set*.

## How do you grade answers that code can't check?

Code can check that an answer cites the marked passage, but not whether the answer says what the passage says, or whether it is clear.

A *model judge*, also called LLM-as-a-judge (LLM stands for large language model), is a language model asked to grade answers. One common way is *pairwise comparison*: the judge picks the better of two answers. The problem is that a judge can grade an answer wrongly. So have a person grade some of the answers the judge grades, and count how often the person and the judge agree, which is called their agreement rate.

Here a judge compares version A's and version B's answers to "When will I get my money back?" Both cite [refunds]. The two versions send different passages to the model that writes the answers, so the two answers are worded differently. Watch what the judge picks when the answers trade places.

Question

When will I get my money back?

Passage

[refunds]

Your refund goes back to the card you paid with, within 5 to 7 days.

The judge is asked

Which answer is better, the first or the second?

1. First answer Version A Your refund goes back to the card you paid with, within 5 to 7 days. [refunds] the judge's pick
2. Second answer Version B Within 5 to 7 days, back to the card you paid with. [refunds] the judge's pick

Asked with A first

picked A

Asked with B first

not yet

Counting only the first order

win for A

Counting both orders

not yet

**the judge's pick

Step through it

Ask which answer is better

The app sends the judge the question, its marked passage and both answers, with version A's answer first. Suppose the judge picks the first answer, A. If the app counted only this order, A would win.

1/3

The figure's numbers come from a 2023 study by Zheng and others. In its second test, six models answered the study's questions, and for each pair of answers, experts and GPT-4 picked the better one or called a tie. Counting a pick that changed with the order as a tie, GPT-4 agreed with an expert on 66% of pairs, and two experts agreed on 63%. So GPT-4 agreed with an expert about as often as two experts did.

What stays true

An eval's result holds only for the cases in its test set, graded by its grader. Compare versions on the same cases with the same grader, one case at a time.

Customers keep asking new things, so add cases from real chats as they come in. Keep every case a change once broke in a *regression suite*, a set of cases that every later change must still pass.

## Common mistakes

1. Judging a change by how many cases pass. The issueVersion B passes 10 of 12 cases and version A only 8, but "My payment screen froze" now fails without anyone noticing. The fixCompare the versions case by case, and read every regression before releasing version B.
2. Judging the hand-over by its accuracy, the share of chats it gets right. The issueIf 1 chat in 100 needs a person, never handing one over gets 99 of 100 right and helps no one. The fixCount precision and recall. Never handing a chat over has a recall of 0 of 1.
3. Changing the prompt until the test cases pass. The issueThe team edited the prompt, the instructions sent to the model with each question, until those 12 questions passed. So passing them no longer shows how the assistant does on new questions. This is called overfitting to the test set. The fixChange the prompt while checking one set of cases, called a development set, and keep a held-out set for the final check.
4. Running each case once. The issueThe assistant's model, Llama 3, writes each answer one token, a word or part of one, at a time. At its default temperature of 0.6, the setting for how random its picks are, the server that runs it picks each token with a random draw. So a case that passed once can fail on the next run. The fixRun each case several times and count how often it passes.

## Where you'll see this

### Related topics

- [RAG pipelines →](https://whitebox.ac/system-design/concepts/rag)The two versions of the search that this lesson compares.
- [Agents and tool use →](https://whitebox.ac/system-design/concepts/agents)An agent that calls tools needs test cases for what it does.
- [Fine-tuning versus prompting →](https://whitebox.ac/system-design/concepts/fine-tuning)Keep the cases a model trains on apart from the cases it is tested on.
- [Observability →](https://whitebox.ac/system-design/concepts/observability)Chats from real customers become new test cases.

## Further reading

- [arxiv.org Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena (Zheng et al., 2023) Where the 65%, 30%, 66% and 63% come from. arxiv.org (opens in a new tab)](https://arxiv.org/abs/2306.05685)
- [developers.google.com Google: Classification: Accuracy, recall, precision, and related metrics Precision, recall and the second mistake above. developers.google.com (opens in a new tab)](https://developers.google.com/machine-learning/crash-course/classification/accuracy-precision-recall)
- [developers.google.com Google: Datasets: Dividing the original dataset Why the final check needs a test set of its own. developers.google.com (opens in a new tab)](https://developers.google.com/machine-learning/crash-course/overfitting/dividing-datasets)
- [platform.claude.com Anthropic: Define success criteria and build evaluations Writing test cases and graders for an app. platform.claude.com (opens in a new tab)](https://platform.claude.com/docs/en/test-and-evaluate/develop-tests)
- [hamel.dev Hamel Husain: Your AI Product Needs Evals A practical guide to building and using test sets. hamel.dev (opens in a new tab)](https://hamel.dev/blog/posts/evals/)

Read

Previous lesson:Cost and latency for AI features

Next lesson:Agents and tool use

0

## Comments

No comments yet.

Post

## On this page

1. [What an eval does](https://whitebox.ac/system-design/concepts/evals#concept)
2. [Comparing two versions](https://whitebox.ac/system-design/concepts/evals#compare)
3. [Handing chats to a person](https://whitebox.ac/system-design/concepts/evals#hand-over)
4. [Answers code cannot grade](https://whitebox.ac/system-design/concepts/evals#judge)
5. [What stays true](https://whitebox.ac/system-design/concepts/evals#invariant)
6. [Common mistakes](https://whitebox.ac/system-design/concepts/evals#mistakes)
7. [Related topics](https://whitebox.ac/system-design/concepts/evals#see-also)
8. [Further reading](https://whitebox.ac/system-design/concepts/evals#reading)
