# Step 2: find the comparators

A comparator is a tool another team ships for the same job, run the way its authors meant it to run. The model alone (`none`) is always an arm: it shows what the tools add at all.

## Search

1. Name the suite's job in generic words (what goes in, what comes out), without the target's vocabulary.
2. Look in this order and stop when 3 good candidates are found:
   - official: Anthropic's skills and plugin repositories, the official plugin marketplace;
   - the plugin cache and marketplaces the user already has (`~/.claude/plugins/`);
   - GitHub: skills, plugins, agents and MCP servers for the job, sorted by stars and recent commits;
   - MCP registries, for jobs a server can do.
3. Read each candidate's main file before choosing it.

## Admit a candidate when

- its own description claims the suite's job, or a clear part of it (write the overlap in one line);
- it runs in Claude Code: a skill, a plugin, a system-prompt rule set, or an MCP server reachable without an account the user has not set up;
- it is frontier: official, or widely used (stars, installs), or the best known of its kind; a toy or an abandoned repository is not;
- its licence allows running it locally.

Prefer variety: one official, one popular community tool, one with a different approach. Two near copies of one idea count once.

## Write `<ws>/<suite>/comparators.md`

```
| arm | kind | source (URL) | version or commit | job overlap | how it is run |
```

Kinds and how `bench.py` loads them (`arms.json`):

| kind | arms.json `type` | loaded as |
|---|---|---|
| a skill folder | `skill` (`source`, `as`; `invocable: true` lets the model start it) | wrapped in a one-skill plugin, `--plugin-dir` |
| a whole plugin | `plugin` (`source` = plugin folder) | `--plugin-dir` |
| always-on rules | `system` (`source` = text or markdown file) | `--append-system-prompt` |
| an MCP server | `mcp` (`source` = an MCP config JSON) | `--mcp-config` |
| the model alone | `none` | nothing |

`invoke` is the one line added before the task so the arm's tool is used the way its README says (`Use the X skill.`); `none` gets an empty line. Use the same wording pattern for every arm.

Clone after the budget gate, into `<ws>/vendor/<owner>__<repo>`, at a recorded commit. Never run a comparator's install scripts; only its skill text, plugin folder or MCP server, inside a measured run. An MCP server that needs a package install is named in the budget gate with its install command, and installed only after the yes.
