# Rubric

What a tool does at all, set beside the strongest tools. `refine` and `brief` share one rubric per tool, `<ws>/rubric.md`. It has no total: the criteria do not weigh the same, and it is never added to a benchmark score.

1. Write the criteria before looking at any other tool: 8 to 12, each with what level 2 needs. Levels: 2 = the code does it in normal use, 1 = partly, by hand, or only as advice to the model, 0 = not found after a search.
2. Take the criteria from what a user of such a tool needs. At least a quarter of them are things the tool probably does badly or not at all; a rubric that the tool wins everywhere was written backwards.
3. Compare with the strongest tools, at a fixed version of each. There is no column for the assistant without a tool.
4. One fresh agent for each tool, the developer's own among them, all with the same brief: read the code, give a level with `file:line`, treat documents without code as 1 at most. Do not say which tool is the developer's or what you hope for.
5. Open the evidence of every grade that decides a difference, and of every 2 of the own tool. Correct what does not hold, in both directions, and note it in the file.
6. A criterion added after the tools were read, such as a metric that `refine` could not score, is marked `added` with its reason. It does not count towards step 2.

```
read: <date>; <tool> at <version or commit>; ...
| criterion | level 2 needs | <tool> | <other 1> | <other 2> |
|---|---|---|---|---|
| ... | ... | 2 (file:line) | 1 (file:line) | 0 |
```

`M` after a level means a case of `refine` graded it by running the tool. Every other level comes from reading code.

To a reader outside, show the criteria in plain words with 있음, 일부, 없음 (or the reader's language), and one line: what was read, at which date, and that the grades come from reading code and not from running the tools, except those marked `M`.
