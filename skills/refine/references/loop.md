# Steps 5 to 7: measure, improve, repeat

`B` is `python -I -X utf8 <plugin root>/scripts/bench.py`. Iterations are named `i1`, `i2`, ... (the pilot is `pilot`).

## One iteration

1. `B run <ws>/<suite> i<n>`: every arm on every case, once. It snapshots each arm's plugin into `runs/i<n>/_arms/`, so the target as measured is kept.
2. `B grade <ws>/<suite> i<n>`: script graders, then LLM graders (3 Sonnet votes).
3. `B table <ws>/<suite> i<n> [--prev i<n-1>]`: scores per class and arm, then
   - `GAP` lines: an A grader, or a B grader among its arms, where the target is below another arm;
   - `REGRESS` lines: an X grader the target passed in the previous iteration and fails now;
   - `CEILING` when every arm is at 0.9 or more on the A score: the cases are too easy, harden them before claiming anything.
   - `NOTRUN` lines, also printed by `B run`: the model never worked (signed out, no usage left, no network). Remove the cause and run that arm again before grading.
   - `DENIED` lines: a tool call the run was refused. An arm that could not read its own files or run what it needs was not measured: fix the environment (prompt `tools:`) for every arm alike and rerun that iteration.
4. Read before judging. For each `GAP` and each target failure, open the target's transcript (`runs/i<n>/target/<case>/transcript.jsonl`) and the better arm's, and the grader's verdict (`grade.json`). Name the cause in one line with the transcript evidence. A grader that failed a correct answer is a grader fault: fix the grader for every arm alike, regrade, and log it.

## The strength gate

For each cause, write a proposal and run it through the gate before touching anything:

| check | passes when |
|---|---|
| cause | the change answers a cause read in a transcript, not a score alone |
| strengths | for each strength in `profile.md`, a reason it survives the change |
| intent | no design intent line is contradicted: a cap stays a cap, a refusal stays a refusal, the order of steps holds |
| size | the smallest edit that answers the cause; no new step or file when a sentence will do |
| no teaching to the test | the change is a general rule the target would want for any task of this job, not a hint about this fixture's traps |

A proposal that fails any check is not applied; log it as rejected with the failing check. If the only fix for a gap fails the strengths or intent check, the metric is not independent: move it to the rubric (`metrics.md`) and log why.

## Apply and confirm

- Apply passing proposals in the target's worktree (`<ws>/target` or the worktree from `profile.md`), never on its main branch. No commit unless the user says so; `git -C <worktree> diff` is the record.
- Run the target's own tests if it has them.
- Next iteration: all arms again (comparators may vary between runs too). After it, the change is kept only if `B table --prev` shows no `REGRESS` and the gap it answered did not widen; otherwise revert that change and log it.

## Stop rules

Stop the loop when one holds, and say which:

- the target is at or above every arm on every scored metric in an iteration;
- two iterations in a row closed no gap and no new cause was read;
- the spend ceiling agreed at the budget gate is reached;
- 5 iterations ran.

A single run per arm is noisy. When the loop stops at parity or above, the report says the result is from one run per iteration; for a firmer verdict, or numbers to publish, offer the final measurement (`final.md`) as its own budget question.

## `<ws>/<suite>/log.md`

Append only, one block per iteration:

```
## i<n>  <date>
scores: A target <x> | <arm> <y> ...; B ...; cost <usd API-equivalent>
gaps: <case>/<grader> target <x> < <arm> <y> ...
causes: <case>/<grader>: <cause> (transcript line or quote)
proposals: P<k> <change> -> applied | rejected (<check>)
grader fixes: <grader>: <what was wrong>
regress: <none | X grader and the change reverted>
```
