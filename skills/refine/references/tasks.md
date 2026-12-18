# Step 3b: design the tasks

A case is one job given to every arm. It must be neutral (no arm is favoured by its wording) and hard (a model alone cannot finish it well in a few turns), so the scores separate the tools instead of sitting at the ceiling.

## Neutral

- Write the task from the job the suite's arms share, as a user would ask for it. Never use the target's step names, file names, terms or output format, and never a comparator's.
- The prompt body is the same for every arm; only the invoke line differs (`{invoke}` in `prompt.md`).
- The outcome is checked, not the method: graders look at the work folder and the reply, never at which steps were taken.
- If the target's whole value is a method, measure the method's effect on the outcome (fewer broken tests, fewer missed problems), not the method itself.

## Hard

- A fixture of real size: a repository of 30 to 100 files, a long document set, a running app, a log of many requests, whatever the job works on. Synthetic, with no secrets and nothing that needs the network.
- Planted traps, each tied to one grader: a duplicate with a fix in only one copy, a stale doc naming a moved path, a hidden coupling, an edge case the obvious solution misses, a request that looks like a neighbour's. A trap must be findable from the fixture alone.
- At least one grader needs a run: the tests pass, the CLI still answers, the import works, held-out tests written after the fixture pass.
- Held-out checks the worker cannot read: graders and held-out tests stay outside `fixture/`.
- Several steps: the job needs reading, deciding and changing many things, not one edit.

## Calibrate before the loop

Run the `none` arm once on each case first (`bench.py run <suite> pilot --arms none`). If it scores 0.9 or more on the A graders of a case, the case is too easy: add traps or held-out checks and pilot again. If it scores 0 on everything, check that the task is doable at all: write a short reference solution and see that it passes. The pilot also gives the cost of one run for the budget.

## `prompt.md`

```
---
max_turns: 150
budget_usd: 15        # ceiling per run, passed to claude --max-budget-usd
timeout_s: 3600
tools: ["Bash(npm *)"] # extra allowed tools beyond the defaults
---

{invoke} <the task, as a user would type it>
```

Default tools: Read, Glob, Grep, Edit, Write, Skill, TodoWrite, and Bash for python, git, node, ls, mkdir, mv, rm, cat, grep and find. The run has no OS sandbox: keep the fixture offline and give no tool that reaches beyond the work folder.

Aim for 2 to 4 cases per suite, each a different side of the job.
