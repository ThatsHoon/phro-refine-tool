# Design history

## 0.2.1 (2026-12-24)

- **`brief` shows competitiveness, not a case for funding.** The investor in the first version stood in for "a reader who has to be shown why this tool", and brought a funding section with it. The reader is now someone who knows other tools of the kind. The brief opens with the one difference a table proves, and the fresh readers are asked why they would take this tool.

## 0.2.0 (2026-12-24)

Renamed from phro-refine-tool to phro-tool-manager, and took in `brief`, until then the separate skill tool-brief. They stay two skills: one spends money on measuring and changes the target, the other reads and writes a page. What they had in common is now shared, and where their rules contradicted each other one rule holds.

- **No comparison with the model alone.** `refine` always ran it as an arm, `brief` forbade it. It is gone from both, and `bench.py` refuses the arm type: an AI that knows it is tested writes itself a checklist nobody writes on an ordinary day. The pilot that checks the difficulty now runs the strongest outside tool.
- **Final measurement.** The scores of the loop are one run each on the cases the target was changed for, which `brief` does not accept as a result. `held/` keeps cases closed until the target is finished; 3 runs per tool on them make `final.md`. A lead is stated only when the ranges of the runs do not touch. `bench.py` refuses the held cases once the target changed, and `check_brief.py` refuses the scores of an iteration.
- **A small real run before release** (2 tools, 1 held case, 3 runs) showed what the stand-in could not: writing a file in the work folder with `printf ... > file` was refused, and the judge failed a correct file because the worker wrote that it had not checked it again. Runs accept edits inside the work folder now, not outside it, the judge is told that the files count and not the reply, and `final` stops at a refused call until it was read. A run in which the model never worked was scored as 0 before; it is reported as `NOTRUN`.
- **One rubric.** The capability table of `refine` and the rubric of `brief` were nearly the same. Kept: criteria written before looking at other tools, fixed levels, one fresh agent per tool that does not know whose tool it reads. From `refine` came the mark for a level that a run proved.
- **One folder per tool**, `~/research/<tool>/`, so that a brief finds the measurements.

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
