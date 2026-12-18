# Design history

## 0.1.0 (2026-12-18)

Built from the benchmark of a project-workflow plugin against outside skills, where the first scoreboard claimed leads that came from graders only the plugin's own doctrine asked for.

- **Independence test.** A metric is scored only when any tool can raise it without dropping its own design. If the only fix for a gap would cost a strength, the metric was wrong, not the target. Cost, time and turns are always context, never scored, because tools that add gates and tests pay for them by design.
- **Three classes.** Common outcome graders (A) are the score; behaviour only some tools instruct (B) is scored among those tools; the target's own strengths (X) are not compared but guard every change against a regression.
- **Hard, neutral tasks.** Small cases put every arm at 0.94 to 1.00 and separated nothing. Cases now carry a real-sized fixture, planted traps tied to graders, held-out checks and at least one grader that runs something; a pilot of the model alone hardens any case it scores 0.9 on.
- **One headless runner.** `claude plugin eval` refuses any shell grant on Windows, and hard tasks need one, so every run is `claude -p` in a fresh git copy, isolated from user plugins, hooks and MCP servers, as the earlier hard cases ran.
- **One run per iteration.** The user set one run per arm and case per iteration. A single-run gap is not a verdict on its own: a change is made for a cause read in a transcript, and the next iteration confirms or refutes it.
- **Strength gate before every change.** Cause, strengths, intent, size and no teaching to the test. Changes land in a worktree; the user decides what merges.
- **Grader faults are fixed for every arm alike.** Three graders in the earlier benchmark failed correct answers (a length cap, a test-path count, a font pattern); reading misses against the evidence came first after that.
- **Refused tool calls are counted.** In the earlier benchmark, one tool's subagent could not read its own guide files inside the eval sandbox and fell back on general knowledge, and a grader failed a correct colour fix because a comment named the old value. `table` now prints a `DENIED` line per run with a refused call, and such an iteration is rerun with the environment fixed for every arm.
