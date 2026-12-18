# Step 3a: select the metrics

A metric is one grader, run on one case. Each grader has a class that decides how it is scored.

| class | what it checks | scored as |
|---|---|---|
| A, common | the task's outcome: any arm, or the model alone, could pass it by doing the job well, whatever its method | the main score, every arm |
| B, pairwise | a behaviour only some arms instruct (a recommended answer on each question, a test left behind) | a second score, only among the arms listed in the grader's `arms`; `none` shown as reference |
| X, strength | one of the target's own strengths from `profile.md` | never scored against others; the gate in `loop.md` uses it to see that a change kept the strength |

## The independence test

Run it on every A and B grader before any measurement, and write the answer in `<ws>/<suite>/metrics.md`:

1. Name the change the target would make to raise this metric.
2. Walk the strengths and design intent lines of `profile.md`, one by one: does that change weaken any of them?
3. Walk the comparators the same way: is the metric something one of them could only raise by dropping its own design?

A metric passes when every answer is no. A metric that fails is not scored; it moves to the capability table as context. Usual failures:

- cost, time and turns, against a tool that adds gates, tests or checks by design;
- a length or word cap, against a rule to report every problem;
- "asks the question now" against a cap on questions per round;
- a format, file name or step order that is one tool's doctrine.

Cost, turns and time are always reported, never scored, and each cost comparison names the scope behind it (one arm plans, another also executes).

The consequence: when the metrics are right, the target can reach or pass every arm on every scored metric without losing anything. If a fix would cost a strength, the test was applied wrong; move the metric out and record why.

## Grader files

In `cases/<case>/graders/`. The worker never sees them.

- `<name>.py`, a script: `python <name>.py <work> <run_dir>`. Exit 0 passes, anything else fails; a last stdout line `SCORE <0..1>` gives partial credit. The first lines carry `# class: A` and, for B, `# arms: target,<arm>`. Prefer scripts: run the tests, import the module, check the file, parse the output.
- `<name>.md`, an LLM criterion, for what a script cannot decide:

```
---
class: A
files: ["report.md", "src/**/*.py"]   # read from the finished work folder, besides the final reply
---
Pass if ... Fail if ...
```

Judged by three Sonnet votes, majority wins. Write the criterion so a correct answer in another tool's style passes: name the content that must be there, never the wording or layout. State the fixture facts the judge needs in the criterion itself.

## The capability table

Everything that is not scored, in both directions, written in `<ws>/<suite>/metrics.md` and copied to the report:

```
| capability | target | <arm 1> | <arm 2> |
| <what it does> | yes (file:line) / no / partial | ... | ... |
```

- Rows where the target lacks something another arm has are included.
- `yes` means the source instructs it; `yes, M` means a case graded it (X for the target, B or a probe for others).
- Different scope (plan only versus plan and execute) is a row, not a score.
