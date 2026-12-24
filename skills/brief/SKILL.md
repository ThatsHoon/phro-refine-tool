---
name: brief
description: Writes the one-page brief that shows what makes an AI tool competitive, as its developer would state it, in three parts. A short calm account of how the tool was designed, step by step; a benchmark with numbers; and a rubric that shows what it does that other tools do not. Takes the steps from the Claude Code session records and the repository, keeps apart what the user decided and what the AI did, grades the rubric from code, and checks every number and quote. Use it whenever the user wants to introduce, present or promote a tool they made or show its strengths against other tools, or says "소개 글 써줘", "경쟁력 정리해줘", "강점 보여줘", "홍보안 만들어", "설계 과정을 정리해서 보여줘", "다른 툴과 비교표 만들어", "이 툴 어필해줘", "홍보안 더 다듬어". Not for running a benchmark or improving the tool (this plugin's refine), a page with screenshots or motion (phro-showcase), user documentation or a plain README.
argument-hint: "[tool name or repository folder]"
---

# brief

The reader knows other tools of the kind and asks why this one: a developer choosing a tool, an interviewer, a colleague. What answers is a plain statement of how the tool was designed, a measurement, and a comparison by criteria that anyone could check. Stories with a problem, a turning point and a lesson read as persuasion and do the opposite, and so does length. State the idea it started from and then what was built and checked, in order, and stop.

Two mistakes undo such a brief:

- **Borrowed work.** In work with an AI much is done by the AI. The brief says what the developer directed and what the AI carried out; a wrong claim falls apart at the first question in a call.
- **A scope larger than the record.** "Covers everything" is answered by one missed case. State what was collected and what was tested.

`<root>` is the plugin's folder, two above this skill's base directory. `<ws>` is `~/research/<tool>/` unless the user names another; `refine` works in the same folder. `<run>` is `<ws>/brief/`; use absolute paths. Run the scripts with `python -I -X utf8` (`python3` outside Windows). Write the brief and everything the user reads in the user's language.

If `<run>` exists, this is a further round: read `directions.md`, `cards.json`, `<ws>/rubric.md` and `pitch.md` first, and go on from what the user says now. A run from before this plugin is in `~/research/tool-brief/<tool>/`; go on there, with its own `rubric.md`.

## 1. Collect

1. `<root>/scripts/turns.py --cwd <folder the sessions were opened in> --list` shows the sessions. A tool is often built in several, and one session often holds several topics.
2. `<root>/scripts/turns.py <run>/turns.md --session <file> ...` writes what the user said, with what the AI said before and after. It reads the whole record, also what a compaction removed from your context; do not work from memory or from a summary.
3. Read `turns.md` whole, in parts when it is long. Skip the turns that belong to other work.
4. Read the repository: README, status, design and decision documents, `git log`. Results are proven here, not by the AI's reports.

With no session record, ask the user for the steps in their own words and write them into `turns.md` in the same format.

## 2. Lay out the design steps

Write the steps that made the tool what it is, in the order they happened, to `<run>/cards.json`; `references/cards.md` has the format. Four to seven are enough: what was taken as the reference, what was collected, how it was taken apart, what structure it was put into, how that was checked, how it was built and tested.

For each step settle who decided. `user`: the idea is in the user's own words. `user-chose`: the AI proposed it and the user picked it. `ai`: the AI did it on its own; it may be a step, told as such, but not as the developer's idea. Read `before` of the quoted turn each time: when the idea is already there, it is not the user's.

## 3. Measure and compare

The brief carries both kinds when they exist:

- **Benchmark** (`references/benchmark.md`): numbers from a test with its size and its limits, also those that did not improve.
- **Rubric** (`<root>/references/rubric.md`): criteria with fixed levels, the tool beside the best known tools, each grade with a line of code as evidence. When `refine` already wrote `<ws>/rubric.md`, use it, and grade again only the rows of a tool whose version changed.

Use measurements that exist. When none can be published, say so and offer the final measurement of `refine`, which costs money and needs the user's yes; the rubric needs only reading.

## 4. Write

Write `<run>/pitch.md` after `references/pitch.md`. Keep earlier versions as `pitch-<n>.md`. Put numbers that come from another place than the evidence lines into `<run>/facts.md`, each with its source. What only the user can know and has not stated stays a visible blank in square brackets.

## 5. Check

List in `<run>/private.txt` the names that must not be public (clients, people, unreleased products, private sites), one a line. Then:

`<root>/scripts/check_brief.py <run> --repo <repository>`

It fails on a quote the user did not say, an owner the record contradicts, a number without a source or from an iteration of `refine`, a column for working without the tool, evidence that does not exist, praise, a design section that is too long, and keys, addresses or paths of this computer. Fix the cause; do not reword around it.

Then give the text alone to one or two fresh readers after `references/readers.md`. They find what is unclear or not believed. Remove or correct what they stumble over; do not answer a doubt with another paragraph.

## 6. Hand over and go on

Give the user the brief itself, what is weak in it, and the blanks only they can fill. Before it goes public they must see every quote of theirs in it; then run the check with `--public`. Publishing is theirs.

Keep each direction of the user in `<run>/directions.md` in their words, with what it changed, and read the file before every round. When two conflict, the newer one wins; say which one it replaces. When a direction would make the text claim more than the record holds, say so and offer the strongest version that is true. A direction that would fit every tool belongs in this skill: change it in this plugin's repository too, uncommitted, and tell the user.
