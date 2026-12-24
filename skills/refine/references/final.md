# Step 8: the final measurement

The iterations find causes; they do not give numbers to publish. Each is one run per tool, on the cases the target was changed for. The final measurement runs every tool 3 times on `held/`, which stayed closed until now.

1. The target is finished: its changes are applied and its own tests pass. A change after the first final run uses the held cases up, and `B run` then refuses them.
2. Ask the user with the price of `B budget` (`FINAL` line). It is a separate yes, also when the budget gate named it.
3. `B run <ws>/<suite> final1`, then `B grade <ws>/<suite> final1`; the same for `final2` and `final3`. All arms, the same model.
4. Read the failed graders of every arm. A grader that failed a correct answer is fixed for every arm and all three runs are graded again, as in `loop.md`; say so in the report. Nothing else is changed.
5. `B final <ws>/<suite>` writes `<ws>/<suite>/final.md`, or names what is missing: a run, a grade, a target that changed in between.
   It also stops at each refused tool call. Read it in the transcript. When the tool needed the call and lost by it, allow it for every arm (`tools:` in `prompt.md`) and run all the final runs again. When the tool did the same work another way, `B final <ws>/<suite> --refusals-read` goes on, and `final.md` states the count.

Its lines: `LEAD` or `BEHIND` when the ranges of the runs do not touch, `LEVEL` when they do, `CEILING` when every tool is at 0.9 or more. `LEVEL` is a result and is told as one. A run behind another tool stays in the table; the next improvement needs new held cases before it can be published.
