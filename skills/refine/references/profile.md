# Step 1: profile the target

The profile is the yardstick for every later change: a change that breaks a line of it is refused. Write it before looking at any comparator, so the target is described in its own terms.

## Find the target

- A folder with `.claude-plugin/plugin.json`: a plugin. A folder with `SKILL.md`: one skill. A name: look in the plugin cache (`~/.claude/plugins/cache/<marketplace>/<name>/<version>/`) and in the user's MCP configuration (`claude mcp list`).
- Record the source of truth: a git repository and its HEAD, or the cache path and version. Improvements land in a worktree of that repository (`git -C <repo> worktree add <ws>/target -b refine/<date>`). Without a repository, copy the target to `<ws>/target/` and say so in the profile.

## Read it whole

Every SKILL.md, reference, agent, command, hook, script, test and README. A skill's behaviour is set by text it loads later as much as by its SKILL.md. Count what was read against what exists and write both numbers in the profile.

## Write `<ws>/profile.md`

```
# <target> profile
source: <repo path and HEAD, or cache path and version>
read: <files read>/<files in the target>

## Main functions
| id | function | entry (skill, command, tool) | what the user gets |

## Design intent
- <one line each, quoted from the target's own text>  (file:line)

## Strengths
| id | strength | where it is built (file:line) | how a check would see it |

## Suites
| suite | functions | why this one is measured |
```

- A **main function** is a job a user would start on purpose. Helpers that only serve another function are part of it.
- A **design intent** line is a choice the author made on purpose and wrote down: a cap, an order of steps, a thing it refuses to do, a format. Quote it; do not paraphrase it into something else.
- A **strength** is a capability or guarantee the target has by design: something it can do that a plain model would not do unasked, or a mistake it is built to prevent. Each one needs the place in the files that builds it, and a check: a script or an LLM criterion that would fail if the strength were lost. These checks become the suite's class X graders (`metrics.md`), so the gate in `loop.md` can test them.
- Pick at most 3 suites per run of this skill, the functions users start most. Name the rest as later suites in the profile.
