# phro-refine-tool

Benchmark one Claude Code plugin, skill or MCP server against the frontier tools that do the same job, then improve it where it falls behind, without giving up what it does by design.

```
phro-refine-tool <target>
```

`<target>` is a plugin folder, a skill folder, an installed plugin's name or an MCP server's name.

## What it does

1. **Profile**: reads the target whole and writes its main functions, design intent and strengths, each with `file:line`.
2. **Comparators**: finds up to three frontier tools for each main function (official, widely used, a different approach) and always adds the model alone.
3. **Metrics and tasks**: keeps only metrics that pass the independence test (raising one never costs any tool its own design), and builds hard tasks that are neutral to every tool's method, with hidden graders.
4. **Budget gate**: shows the plan and the spend ceiling once, and waits for a yes.
5. **Measure**: one run per tool and task per iteration, headless, in a fresh git copy of the fixture.
6. **Improve**: for each gap, reads the transcripts, names the cause, and applies a change only if it keeps every strength and the design intent. Changes go to a worktree branch; nothing is committed or pushed.
7. **Repeat** until the target is at or above every tool on every scored metric, or a stop rule ends it.
8. **Report**: scores of every iteration, the changes and why, and a two-way capability table for what cannot be scored.

## Metric classes

| class | scored as |
|---|---|
| A, common | the task's outcome, every tool |
| B, pairwise | a behaviour only some tools instruct, among those tools |
| X, strength | the target's own strengths, used to catch a change that breaks one |

## Harness

`scripts/bench.py` runs the measurements:

```
python scripts/bench.py budget <suite>
python scripts/bench.py run <suite> <iter> [--arms a,b] [--cases c] [--model opus] [-j 3]
python scripts/bench.py grade <suite> <iter> [--only g1,g2] [--votes 3] [--judge sonnet]
python scripts/bench.py table <suite> <iter> [--prev <iter>]
```

A suite is `arms.json` plus `cases/<case>/{prompt.md, fixture/, graders/}`. Graders are Python scripts (exit code, optional `SCORE x`) or LLM criteria judged by three Sonnet votes. No user plugins, hooks or MCP servers load in a run. There is no OS sandbox, so fixtures must stay offline.

Runs bill the Claude account in use: on a claude.ai login they come out of the subscription's usage; costs are shown at API prices.

## Tests

```
python -m unittest discover -s tests
```

## License

MIT
