# phro-tool-manager

Two skills for the maker of a Claude Code plugin, skill or MCP server.

| skill | what it does | result |
|---|---|---|
| `refine` | benchmarks the tool against the frontier tools that do the same job, and improves it where it falls behind without giving up what it does by design | a report, and the changes in a worktree |
| `brief` | writes one page that introduces the tool: how it was designed, a benchmark, a comparison table | `pitch.md`, checked against its sources |

```
/phro-tool-manager:refine <target>
/phro-tool-manager:brief <tool>
```

`<target>` is a plugin folder, a skill folder, an installed plugin's name or an MCP server's name. Both skills work in `~/research/<tool>/` and share its `rubric.md`. A brief takes from `refine` only the numbers of the final measurement.

## Install

```
claude plugin marketplace add ThatsHoon/phro-tool-manager
claude plugin install phro-tool-manager@phro-tool-manager
```

It was called `phro-refine-tool` up to 0.1.0. An installed copy under that name is removed and installed again under the new one.

## refine

1. **Profile**: reads the target whole and writes its main functions, design intent and strengths, each with `file:line`.
2. **Comparators**: finds up to three frontier tools for each main function (official, widely used, a different approach). The model without a tool is not compared.
3. **Metrics and tasks**: keeps only metrics that pass the independence test (raising one never costs any tool its own design), and builds hard tasks that are neutral to every tool's method, with hidden graders.
4. **Budget gate**: shows the plan and the spend ceiling once, and waits for a yes.
5. **Measure**: one run per tool and task per iteration, headless, in a fresh git copy of the fixture.
6. **Improve**: for each gap, reads the transcripts, names the cause, and applies a change only if it keeps every strength and the design intent. Changes go to a worktree branch; nothing is committed or pushed.
7. **Repeat** until the target is at or above every tool on every scored metric, or a stop rule ends it.
8. **Final measurement**, on request: 3 runs of every tool on cases that were kept closed during the improvement. Only these numbers are for publication.
9. **Report**: scores of every iteration, the changes and why, and a rubric for what cannot be scored.

### Metric classes

| class | scored as |
|---|---|
| A, common | the task's outcome, every tool |
| B, pairwise | a behaviour only some tools instruct, among those tools |
| X, strength | the target's own strengths, used to catch a change that breaks one |

### Harness

`scripts/bench.py` runs the measurements:

```
python scripts/bench.py budget <suite>
python scripts/bench.py run <suite> <iter> [--arms a,b] [--cases c] [--model opus] [-j 3]
python scripts/bench.py grade <suite> <iter> [--only g1,g2] [--votes 3] [--judge sonnet]
python scripts/bench.py table <suite> <iter> [--prev <iter>]
python scripts/bench.py final <suite>
```

A suite is `arms.json` plus `cases/<case>/{prompt.md, fixture/, graders/}`, and `held/` with cases of the same form for the final measurement. Graders are Python scripts (exit code, optional `SCORE x`) or LLM criteria judged by three Sonnet votes. No user plugins, hooks or MCP servers load in a run. There is no OS sandbox, so fixtures must stay offline.

Runs bill the Claude account in use: on a claude.ai login they come out of the subscription's usage; costs are shown at API prices.

## brief

1. **Collect**: `scripts/turns.py` lists what the user said in the Claude Code sessions; the repository proves the results.
2. **Design steps**: what was done, in order, and who decided it, the user or the AI.
3. **Measure and compare**: a benchmark beside other named tools, and the rubric.
4. **Write**: about 250 words and two tables.
5. **Check**: `scripts/check_brief.py` fails on a quote nobody said, a number without a source, a score from an iteration, a column for working without the tool, praise, and private strings. Then one or two fresh readers.

Session records stay on this computer. Publishing is the user's own step.

## Tests

```
python -m unittest discover -s tests
```

## License

MIT
