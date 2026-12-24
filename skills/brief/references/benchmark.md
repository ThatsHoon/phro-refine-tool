# Benchmark

It says how well the job was done; the rubric says what the tool does at all. Never add them up.

## The table

Take results that exist in the repository or in `<ws>`. The table shows the tool beside other named tools run on the same task. It has no "no tool" or "no skill" column, and none is run for it: an AI asked to do the task without the tool, knowing that it is a test, writes itself an elaborate prompt with a checklist, which nobody does on an ordinary day, so the column measures that prompt and not work without the tool. The same goes for a column of what the assistant does by default, such as "plain Claude" or its built-in document skills. Leaving it out goes both ways: the brief then makes no claim about working without the tool, neither "fewer tokens than grep" nor "better than plain Claude Code", and the limits say that the effect against ordinary work is not shown. When no other tool was run on the task, compare versions of the tool, or give its own numbers against known answers. Say how many cases and runs, who made the test, and whether the pass mark was set before. Keep the rows in which the tool did not win and the cost. A result of an earlier version is marked as one. When a difference comes from one run, it is not a result.

## Numbers from `refine`

Of its numbers only those of `<ws>/<suite>/final.md` may be published. The file holds several runs of every tool on cases that were kept closed while the tool was improved. The scores of the iterations (`i1`, `i2`, the pilot) never go into a brief: they are one run each, on the very cases the tool was changed for. Copy what the file says about a difference: `LEAD` and `BEHIND` may be stated as such, `LEVEL` is told as no clear difference. Put its numbers into `facts.md` with the path of `final.md`.

When none exists, say that it was not measured, and tell the user what the smallest useful test would be and what it would cost.
