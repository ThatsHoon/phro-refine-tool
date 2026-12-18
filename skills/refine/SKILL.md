---
name: refine
description: Benchmarks one Claude Code plugin, skill or MCP server against the frontier tools that do the same job, on independent quantitative metrics only, then improves the target where it falls behind without touching its strengths or design intent, and writes the scores plus a qualitative capability table. Use when the user types "phro-refine-tool <target>", or asks to benchmark a plugin against other AI tools, compare a skill with frontier skills, or "벤치 비교해서 프론티어급으로 개선", "다른 플러그인이랑 비교 측정", "독립 정량 벤치".
---

# refine

Output: the target improved where it fell behind on independent metrics, every change checked against its strengths, and a report with the scores of every iteration and a capability table.

`<target>` is the argument: a plugin folder, a skill folder, an installed plugin's name, or an MCP server's name. `<ws>` is `~/research/refine-<target-name>/` unless the user names another folder. `B` below is `python -I -X utf8 <plugin root>/scripts/bench.py` (`python3` outside Windows), where `<plugin root>` is two folders above this skill's base directory. Working files are English; the report and every message to the user are in the user's language.

## Steps

1. **Profile the target** (`references/profile.md`). Read the target whole: every skill, reference, script, hook and README. Write `<ws>/profile.md`: its main functions, its design intent in its own words, and its strengths, each with `file:line`. Pick the main functions to measure, one suite each (`<ws>/<suite>/`).
2. **Find the comparators** (`references/comparators.md`). Per suite, the frontier tools that claim the same job: official skills and plugins, widely used repositories, MCP servers. At most 3 outside arms plus `none` (the model alone). Write `<ws>/<suite>/comparators.md` with each one's source, version and the overlap of its job with the target's.
3. **Select the metrics and the tasks** (`references/metrics.md`, `references/tasks.md`). Every scored metric must pass the independence test; the rest go to the capability table. Build each suite's `arms.json` and `cases/` (a hard task neutral to the target's method, a fixture, hidden graders).
4. **Budget gate.** Show the user, once: the suites, the arms with their sources, the metrics with their class, the cases in one line each, the repositories to clone, and the spend ceiling (`B budget <ws>/<suite>` per iteration, times the planned iterations). Spend nothing beyond reading until the user says yes. Measurement runs bill the user's Claude account (subscription usage, or API at the stated equivalent).
5. **Measure, one run per arm and case** (`references/loop.md`): `B run`, `B grade`, `B table`. Read the failing runs' transcripts before naming any cause.
6. **Improve under the strength gate** (`references/loop.md`). For each gap the target has, propose a change only when its cause is read in a transcript and it passes the gate: it keeps every strength in `profile.md` and the design intent. Apply passing changes in the target's worktree, never on its main branch.
7. **Repeat 5 and 6** until the target is at or above every arm on every scored metric, or the stop rules in `references/loop.md` end it.
8. **Report** (`references/report.md`): `<ws>/report.md`, then a short reply with the path, the final scores line per suite and the changes waiting for the user to merge.

## Rules

- A scored metric that the target can only raise by losing a strength was chosen wrong: drop it to the capability table and say so. Never trade a strength for a score.
- The prompt is identical for every arm except its one invoke line. The task never names the target's steps, words or files.
- One run per arm, case and iteration. Never call a single-run difference a verdict on its own: a change is made for a cause read in a transcript, and the score confirms or refutes it.
- Comparators are cloned into `<ws>/vendor/` only after the gate; nothing from them runs outside a measured arm.
- Nothing is committed, merged or pushed in the target's repository unless the user says so. Stop only the processes this run started.
- Web queries carry a generic description of the job only: no private project names, paths or data.
- After a compaction, read `<ws>/<suite>/log.md` and the reference of the current step before going on.
