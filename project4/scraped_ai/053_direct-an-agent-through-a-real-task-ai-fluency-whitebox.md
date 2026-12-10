# Direct an agent through a real task: AI fluency | WhiteBox

Source: https://whitebox.ac/ai/fluency/agent-workflows

---

AI, ML & Data

4 of 16 lessons read

· 40 XP

25%

Overview

Curriculum

1. 1  Foundations
2. 2  Data and ML in code
3. 3  Building with agents   4/15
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
3. / [Agent harnesses](https://whitebox.ac/ai/agent-harnesses)

Lesson 4 of 8

# Direct an agent through a real task

Follow a repair from request through tool observations, then use failures to choose the next action and report the checked result.

957 words · 5 min read

## How an agent uses tools and feedback

An *agent* is a system in which a model can choose actions as work proceeds. A coding agent might read a file, run a test and use the result to choose an edit. The tool executes outside the model. The surrounding application, sometimes called a runner or harness, validates the request, performs the operation and returns its result to the model.

For example, asking a tool to read csv.js is a proposed action. The returned file contents supply the observation the next step can use. Asking to run a test supplies no result until the command executes and returns output. This distinction explains why a completion message needs actual test evidence.

A fixed *workflow* specifies the steps in advance. Converting a supplied table into a fixed report may need only one model request and a format check. An agent loop is useful when the next step depends on what the previous tool discovers. A test failure might lead to a different file, another input or a revised diagnosis. Each additional action costs time, so choose a process that matches the uncertainty in the work.

## Follow a missing-row repair end to end

Suppose a small importer loses its final record when the file has no newline at the end. CSV is a format that separates fields with commas and records with newlines. Real CSV also supports quoting and other rules. To make this bug easy to trace, our fictional importer accepts only nonempty, unquoted rows with a comma between fields. The example below is a teaching parser for that restricted format.

A *regression test* preserves a defect as an input with an expected result, so a later change can check whether the defect returns. An *assertion* is a check inside a test, such as requiring the returned rows to equal the expected rows. An assertion reports a failure when the values disagree.

Text

```
Fix the missing-final-row bug in csv.js locally.
Reproduce input "A,1\nB,2" in csv.test.js.
It must return two rows. Preserve the existing behavior
when the input ends with a newline.
Keep this patch limited to the parser and its tests.
Run the regression and existing importer tests.
Return the diff and actual test results; do not publish.
```

User request with scope and a stopping condition

In the prompt, `\n` represents a newline inside a text string. The expected output is two rows, each containing two text fields. JavaScript represents those rows with arrays, ordered lists of values. The agent first reads the implementation and the test file. Imagine that the relevant implementation is:

JavaScript

```
export function parseRows(text) {
  const lines = text.split("\n");
  lines.pop();
  return lines.map(line => line.split(","));
}
```

Original teaching implementation

In JavaScript, split separates a string at each matching delimiter, and pop removes the final array item. If the text ends in a newline, splitting produces an empty final item. The unconditional pop removes that item. Without a final newline, the last item is “B,2,” so the same pop removes a real record. This gives a specific explanation to test.

Text

```
Input text:    A,1\nB,2
Expected rows: [["A","1"],["B","2"]]
Original rows: [["A","1"]]
```

Expected and original results for the reported input

The agent adds or runs the missing-newline test before editing. A failure with the original rows above reproduces the report and connects it to this implementation.

The smallest repair keeps the removal conditional on an empty final item. It preserves the final record when the input has no trailing newline:

JavaScript

```
export function parseRows(text) {
  const lines = text.split("\n");
  if (lines[lines.length - 1] === "") {
    lines.pop();
  }
  return lines.map(line => line.split(","));
}
```

Repaired implementation for the restricted teaching format

Run both forms of the input. They should now produce the same two rows. This check tests the reported defect and the behavior the patch must preserve:

JavaScript

```
import { expect, test } from "bun:test";
import { parseRows } from "./csv.js";

test("keeps the final record with either newline form", () => {
  const expected = [["A", "1"], ["B", "2"]];
  expect(parseRows("A,1\nB,2")).toEqual(expected);
  expect(parseRows("A,1\nB,2\n")).toEqual(expected);
});
```

Two assertions that distinguish the repair from the original

Bun is the JavaScript runtime and test runner used by this example. Saving the two files as csv.js and csv.test.js lets a reader with Bun installed run `bun test csv.test.js`. The expected outcome after the repair is that both assertions succeed; an actual agent must retain the output from its own run. For a real CSV importer, keep the existing parser and its format tests instead of replacing a maintained CSV library with this simplified split implementation.

## Choose the next action from the observed failure

If the same regression still loses the last row after an edit, the proposed repair has not established success. Inspect which function the test imported and trace its changed branch on the failing input. An edit in an unused helper can look correct while leaving the called function unchanged. Another speculative rewrite would add uncertainty before resolving that observation.

If the runner instead reports “Cannot find module ./csv.js,” the assertions never ran. Check the file path and import before changing parsing logic. A tool error about setup and a test assertion about behavior require different next actions. Read enough of the output to distinguish them.

Keep retries bounded by a diagnosis. After repeated failures under the same hypothesis, compare the expected and actual values and reassess the assumption. More workers or broader permission cannot correct a misunderstanding of the input. Independent tasks can run in parallel when their outputs combine cleanly, such as inspecting format documentation while one worker reproduces a defect. Give one writer ownership of the parser.

## Hand off the patch and its evidence

A *diff* shows how files changed. Review it after the tests so that an unrelated edit or removed check does not hide behind a successful command. The request above ends with a local patch. Publishing that patch changes another resource and requires authority for that action.

Text

```
Changed csv.js to remove only an empty final split item.
Added the missing-newline case in csv.test.js.

Checked: bun test csv.test.js
Result: the two-row assertions succeed with and without a final newline.
Existing importer suite: report its actual command and result here.
Publication: none; the request was a local patch.
```

Illustrative handoff after the named checks actually succeed

The existing suite line must contain the real outcome in a finished handoff. If it could not run, record the exact command, error and unchecked behavior. Avoid turning an expected example outcome into a claimed execution result.

For a document-summary task, the same loop uses different evidence: read the current document, draft from its passages and check each claim against them. A file-not-found result calls for source recovery. A request for a draft ends with the draft, even when a sending tool is available. The lab’s checkpoints ask you to apply these choices to observed states; they do not run tools or edit files.

## Try the skill

Fixed local fixture. No model or external tool is called.

Scenario 1

The user reports that the CSV importer loses the last row without a trailing newline. No code or test has been inspected.

Choose the next action

Choose an answer

Scenario 2

A proposed repair was applied. The same regression still loses the last row.

Choose the next action

Choose an answer

Scenario 3

The regression and existing import tests pass locally. The user requested a local patch, with no publication.

Choose the next action

Choose an answer

Check my evidence

Clear this attempt

## Primary references

- [Anthropic: building effective agents ↗](https://www.anthropic.com/research/building-effective-agents)
- [Anthropic: effective harnesses for long-running agents ↗](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents)
- [OWASP: prompt injection prevention ↗](https://cheatsheetseries.owasp.org/cheatsheets/LLM_Prompt_Injection_Prevention_Cheat_Sheet.html)
- [Bun: writing and running tests ↗](https://bun.com/docs/test/writing-tests)
- [MDN: splitting strings in JavaScript ↗](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/String/split)

Read

Previous lesson:Choose context and limit tool permissions

Next lesson:How I work with coding agents: my actual setup

0

## Comments

No comments yet.

Post

## On this page

1. [How an agent uses tools and feedback](https://whitebox.ac/ai/fluency/agent-workflows#feedback)
2. [Follow a missing-row repair end to end](https://whitebox.ac/ai/fluency/agent-workflows#worked-repair)
3. [Choose the next action from the observed failure](https://whitebox.ac/ai/fluency/agent-workflows#failure)
4. [Hand off the patch and its evidence](https://whitebox.ac/ai/fluency/agent-workflows#handoff)
5. [Try the skill](https://whitebox.ac/ai/fluency/agent-workflows#practice)
6. [Primary references](https://whitebox.ac/ai/fluency/agent-workflows#references)
