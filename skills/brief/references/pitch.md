# The brief

One page: about 250 words and two tables. Whoever wants more opens the repository.

1. **What it is.** One or two sentences: what the tool does, for whom, and the one difference from other tools that a table below proves. Without such a row, no difference is claimed.
2. **How it was designed.** The steps in order, one sentence each, as a numbered list or one paragraph. At most 7 steps and about 120 words. The last step is the tool as it is now. The first steps carry the idea: the goal, the references chosen and why. The later ones carry results: what was built, designed for the test or checked.
3. **Benchmark.** One table of numbers. Under it, one or two sentences: what was tested, how many cases and runs, what did not improve.
4. **What it does that others do not.** The rubric as a table, with one line on who graded it and from what.
5. **Limits.** At most three short lines.

Nothing asks the reader for anything: no plan, price or call to support, unless the user wants one for this brief.

## Tone

State and stop. "The functions were taken apart, listed and put into a decision tree. The tree was compared with the list three times." The reader draws the conclusion.

- No scene, no turning point, no "most people would have", no quote for effect, no lesson, no sentence that says why a step was clever.
- A step states its result, not the trouble that led to it. "X did not work, so Y was changed" becomes what Y does now or what was tested. The trouble is not hidden: a number that did not improve stays in the benchmark, and what is still unsolved stays in the limits. Do not turn a check into a success: "compared with four tools" when the record shows a comparison, "better than four tools" only with the numbers.
- No sentence that defends the tool against a question nobody asked. A limit is stated once, where it belongs.
- Say what the developer directed and what the AI carried out, once and plainly: "The AI did the reading and the coding; the order and the checks were mine."
- Scope is stated as what was collected and what was tested. "Every item of the list has a place in the design" can be checked; "covers all of SEO" cannot.
- A technical word gets half a sentence of explanation or is left out.

The same step, told as trouble and as a result:

| Trouble | Result |
|---|---|
| The tasks were too easy to show a difference, so it was measured again with long questions. | Designed long, complex tasks for the benchmark and compared the tool with both references on them. |
| The AI hardly ever called the tool on its own, so it was made to announce related places. | Checked the tool calling; related places now reach the AI by themselves when it searches, opens or edits a file. |

Example of a design section:

> 1. Picked the best open tools of the field and listed what each of them does.
> 2. Set the main functions, and had the AI collect 100 detailed requirements for each.
> 3. Took all of it apart into single functions and removed the overlaps.
> 4. Put them into one decision tree, and compared the tree with the list three times for gaps.
> 5. Used the tree as the blueprint: built each function from it and tested it.
