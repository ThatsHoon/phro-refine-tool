# Design steps

```json
[
  {
    "id": "blueprint",
    "step": "what was done, one plain sentence with its count",
    "owner": "user | user-chose | ai",
    "by_ai": "what the AI carried out in this step, or empty",
    "limit": "what this step does not show, or empty",
    "quotes": [{"turn": "T062", "text": "an exact part of the line `said`"}],
    "evidence": ["docs/design.md:7", "commit:1a2b3c4"],
    "use": true
  }
]
```

The order in the file is the order in time and in the brief. A quote shows who decided; it is for the check and rarely enters the text. Evidence is a line of a file or a commit, never the AI's report in `after`, which is a claim until a file proves it.

## A good step

- It names an object and what was done to it: "the functions of three tools and 700 collected items were taken apart into 3,885 units".
- The next step uses its result. Together they answer how one gets from nothing to this tool.
- Its number says how the work was done, such as units, conflicts settled or rounds of checking, and not how much effort it took: hours, lines of code, commits.

## Leave out

- Doubts, reversals and stops, unless the design cannot be followed without them. When a step came out of a problem, `step` states what was built or checked in the end, and the problem goes to `limit` if it still stands.
- What any careful developer does: used git, wrote tests, read the documentation.
- The reason for a step when the next step makes it plain.
