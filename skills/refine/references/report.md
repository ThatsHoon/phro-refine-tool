# Step 8: the report

`<ws>/report.md`, in the user's language. Technical terms stay as practitioners say them. Every number names its class, case count and run count.

```
# <target> benchmark and refinement report (<date>)

## Summary
One line per suite: A score of the target in the last iteration against the best other arm, B where it applies,
and whether the target reached every arm on every scored metric. Then the changes waiting to merge.

## Target
Main functions, design intent and strengths from profile.md, short, with file:line.

## Comparators
| arm | kind | source | version | job overlap |

## Metrics
| grader | case | class | what it checks | independence test (why it passes) |
Metrics moved out of the score, with the reason.

## Tasks
One paragraph per case: the job, the fixture size, the traps, how each is checked. Pilot score and which arm ran it.

## Scores per iteration
| iteration | arm | A | B | cost (API-equivalent) | turns | minutes |
GAP lines of the last iteration, if any, each with its cause.

## Changes
| id | change | gap it answers | cause (evidence) | gate | kept or reverted |
Rejected proposals with the failing check. The worktree path and branch, and that nothing is committed.

## Final measurement
The content of each suite's `final.md`, or that none was made and the scores above are not for publication.

## Rubric
The table of `rubric.md`, with what was read and when.

## Limits
One run per arm and iteration; judge model and votes; what the cases do not cover; what costs were scoped.
```

The reply to the user: the report path, one line per suite, the worktree with the changes to review, and the spend. Nothing else.
