"""Benchmark harness of phro-refine-tool: every arm runs every case once as a headless `claude -p` in a fresh git copy
of the case's fixture; graders run afterwards on the folder it left.

  bench.py budget <suite>                         spend ceiling of one iteration, and the estimate from the pilot
  bench.py run <suite> <iter> [--arms a,b] [--cases c,d] [--model opus] [-j 3]
  bench.py grade <suite> <iter> [--only g1,g2] [--votes 3] [--judge sonnet] [-j 6]
  bench.py table <suite> <iter> [--prev <iter>]   scores per class and arm; GAP, REGRESS and CEILING lines

<suite> holds arms.json, cases/<case>/{prompt.md, fixture/, graders/} and runs/<iter>/<arm>/<case>/.
Arm types: skill, plugin, system, mcp, none. Sources may use {ws} (the suite's parent), {vendor} ({ws}/vendor) and
{cache} (the Claude Code plugin cache). The arm marked "target": true (or named "target") is the one being refined.

No user plugins, hooks or MCP servers load in a run (--setting-sources project, --strict-mcp-config); the arm comes in
with --plugin-dir, --append-system-prompt or --mcp-config. There is no OS sandbox: tools are file tools and a few
shell commands, and fixtures must stay offline.
"""
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

NO_WINDOW = 0x08000000 if sys.platform == "win32" else 0
CACHE = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude") / "plugins" / "cache"
ISOLATE = ["--setting-sources", "project", "--strict-mcp-config", "--no-session-persistence"]
TOOLS = ["Read", "Glob", "Grep", "Edit", "Write", "Skill", "TodoWrite",
         "Bash(python *)", "Bash(python3 *)", "Bash(git *)", "Bash(node *)", "Bash(ls *)", "Bash(mkdir *)",
         "Bash(mv *)", "Bash(rm *)", "Bash(cat *)", "Bash(grep *)", "Bash(find *)"]
BOT = {"GIT_AUTHOR_NAME": "bench", "GIT_AUTHOR_EMAIL": "bench@example.invalid",
       "GIT_COMMITTER_NAME": "bench", "GIT_COMMITTER_EMAIL": "bench@example.invalid"}
FILES_CAP = 40000


def claude_cmd():
    exe = os.environ.get("REFINE_CLAUDE") or shutil.which("claude") or "claude"
    return [sys.executable, exe] if exe.endswith(".py") else [exe]


def frontmatter(text):
    m = re.match(r"---\n(.*?)\n---\n?(.*)", text.replace("\r\n", "\n"), re.S)
    return (m.group(1), m.group(2)) if m else ("", text)


def meta(head):
    out = {}
    for line in head.splitlines():
        if ":" in line and not line.startswith(" "):
            k, v = line.split(":", 1)
            v = v.split(" #", 1)[0].strip()
            try:
                out[k.strip()] = json.loads(v)
            except ValueError:
                out[k.strip()] = v
    return out


def resolve(suite, text):
    ws = Path(suite).resolve().parent
    return Path(text.replace("{ws}", str(ws)).replace("{vendor}", str(ws / "vendor")).replace("{cache}", str(CACHE)))


def arms_of(suite):
    arms = json.loads((Path(suite) / "arms.json").read_text(encoding="utf-8"))["arms"]
    if not any(a.get("target") for a in arms):
        for a in arms:
            a["target"] = a["name"] == "target"
    return arms


def cases_of(suite, only=None):
    found = sorted(p for p in (Path(suite) / "cases").iterdir() if (p / "prompt.md").is_file())
    return [p for p in found if not only or p.name in only]


def build_arm(suite, arm, dest):
    """A plugin folder for skill arms; the source itself for plugin arms; None for the rest."""
    kind = arm["type"]
    if kind == "plugin":
        return resolve(suite, arm["source"])
    if kind != "skill":
        return None
    if dest.exists():
        shutil.rmtree(dest)
    (dest / ".claude-plugin").mkdir(parents=True)
    (dest / ".claude-plugin" / "plugin.json").write_text(json.dumps(
        {"name": f"bench-{arm['name']}", "version": "0.0.0", "description": "refine bench arm"}), encoding="utf-8")
    shutil.copytree(resolve(suite, arm["source"]), dest / "skills" / arm["as"])
    if arm.get("invocable"):
        body = dest / "skills" / arm["as"] / "SKILL.md"
        body.write_text(re.sub(r"(?m)^disable-model-invocation:\s*true\s*\n", "", body.read_text(encoding="utf-8"),
                               count=1), encoding="utf-8")
    return dest


def git(work, *args):
    subprocess.run(["git", "-C", str(work), *args], check=True, capture_output=True, env=dict(os.environ, **BOT),
                   creationflags=NO_WINDOW)


def summarize(text):
    skills, tools, result, reply, denied = [], {}, {}, "", []
    for line in text.splitlines():
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        if ev.get("type") == "assistant":
            for block in ev.get("message", {}).get("content", []):
                if block.get("type") == "tool_use":
                    tools[block.get("name")] = tools.get(block.get("name"), 0) + 1
                    if block.get("name") == "Skill":
                        skills.append(block.get("input", {}).get("skill"))
                elif block.get("type") == "text" and block.get("text", "").strip():
                    reply = block["text"]
        if ev.get("type") == "user" and isinstance(ev.get("message", {}).get("content"), list):
            for block in ev["message"]["content"]:
                body = json.dumps(block.get("content"), ensure_ascii=False)
                if block.get("is_error") and re.search(r"(?i)permission|denied|not allowed|refused|blocked", body):
                    denied.append(body[:200])
        if ev.get("type") == "result":
            result = ev
    return {"cost": result.get("total_cost_usd"), "turns": result.get("num_turns"), "usage": result.get("usage"),
            "skills": skills, "tools": tools, "reply": result.get("result") or reply,
            "denied": denied + [json.dumps(d, ensure_ascii=False)[:200] for d in result.get("permission_denials") or []]}


def run_one(suite, it, arm, case, plugin, model):
    folder = Path(suite) / "runs" / it / arm["name"] / case.name
    if folder.exists():
        shutil.rmtree(folder)
    work = folder / "work"
    if (case / "fixture").is_dir():
        shutil.copytree(case / "fixture", work)
    else:
        work.mkdir(parents=True)
    git(work, "init", "-q")
    git(work, "add", "-A")
    git(work, "commit", "-q", "--allow-empty", "-m", "start")
    head, body = frontmatter((case / "prompt.md").read_text(encoding="utf-8"))
    m = meta(head)
    prompt = body.replace("{invoke}", arm.get("invoke", "")).strip()
    cmd = claude_cmd() + ["-p", "--model", model, *ISOLATE, "--output-format", "stream-json", "--verbose",
                          "--max-turns", str(m.get("max_turns", 150)),
                          "--max-budget-usd", str(m.get("budget_usd", 15)),
                          "--allowedTools", *TOOLS, *m.get("tools", [])]
    if plugin:
        cmd += ["--plugin-dir", str(plugin)]
    if arm["type"] == "system":
        _, text = frontmatter(resolve(suite, arm["source"]).read_text(encoding="utf-8"))
        cmd += ["--append-system-prompt", text.strip()]
    if arm["type"] == "mcp":
        cmd += ["--mcp-config", str(resolve(suite, arm["source"]))]
    started = time.time()
    with open(folder / "transcript.jsonl", "wb") as out:
        try:
            p = subprocess.run(cmd, input=prompt.encode("utf-8"), stdout=out, stderr=subprocess.PIPE, cwd=work,
                               env=dict(os.environ, **BOT), timeout=int(m.get("timeout_s", 3600)),
                               creationflags=NO_WINDOW)
            code, err = p.returncode, p.stderr.decode("utf-8", "replace")[-2000:]
        except subprocess.TimeoutExpired:
            code, err = "timeout", ""
    s = summarize((folder / "transcript.jsonl").read_text(encoding="utf-8", errors="replace"))
    s.update(arm=arm["name"], case=case.name, target=arm["target"], exit=code, stderr=err,
             seconds=round(time.time() - started))
    (folder / "run.json").write_text(json.dumps(s, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"RUN\t{arm['name']}\t{case.name}\texit={code}\tcost={s['cost']}\tturns={s['turns']}", flush=True)


def source_state(suite, arm):
    if arm["type"] in ("none",):
        return {}
    src = resolve(suite, arm["source"])
    top = src if src.is_dir() else src.parent
    p = subprocess.run(["git", "-C", str(top), "rev-parse", "HEAD"], capture_output=True, text=True,
                       creationflags=NO_WINDOW)
    d = subprocess.run(["git", "-C", str(top), "diff", "--stat", "HEAD", "--", "."], capture_output=True, text=True,
                       creationflags=NO_WINDOW)
    return {"source": str(src), "head": p.stdout.strip() or None, "uncommitted": d.stdout.strip() or None}


def cmd_run(suite, it, arms=None, cases=None, model="opus", jobs=3):
    chosen = [a for a in arms_of(suite) if not arms or a["name"] in arms]
    root = Path(suite) / "runs" / it
    root.mkdir(parents=True, exist_ok=True)
    plugins, states = {}, {}
    for arm in chosen:
        plugins[arm["name"]] = build_arm(suite, arm, root / "_arms" / arm["name"])
        states[arm["name"]] = source_state(suite, arm)
    (root / "arms.json").write_text(json.dumps(states, indent=1), encoding="utf-8")
    work = [(arm, case) for arm in chosen for case in cases_of(suite, cases)]
    with ThreadPoolExecutor(jobs) as pool:
        list(pool.map(lambda ac: run_one(suite, it, ac[0], ac[1], plugins[ac[0]["name"]], model), work))
    print(f"OUT\t{root}")
    return 0


def graders_of(case):
    out = []
    for g in sorted((case / "graders").glob("*")):
        if g.suffix == ".py":
            head = "\n".join(line[1:].strip() for line in g.read_text(encoding="utf-8").splitlines()[:5]
                             if line.startswith("#"))
            m = meta(head)
        elif g.suffix == ".md":
            m = meta(frontmatter(g.read_text(encoding="utf-8"))[0])
        else:
            continue
        arms = m.get("arms", [])
        if isinstance(arms, str):
            arms = [a.strip() for a in arms.split(",") if a.strip()]
        out.append({"name": g.stem, "path": g, "kind": g.suffix[1:], "class": str(m.get("class", "A")).upper(),
                    "arms": arms, "files": m.get("files", [])})
    return out


def script_grade(g, folder):
    try:
        p = subprocess.run([sys.executable, "-I", "-X", "utf8", str(g["path"]), str(folder / "work"), str(folder)],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=900,
                           creationflags=NO_WINDOW)
        lines = p.stdout.strip().splitlines()
        score = float(lines[-1].split()[1]) if lines and lines[-1].startswith("SCORE ") else float(p.returncode == 0)
        return {"pass": score >= 1.0, "score": score, "why": (p.stdout + p.stderr).strip()[-600:]}
    except subprocess.TimeoutExpired:
        return {"pass": False, "score": 0.0, "why": "grader timeout"}


def gather_files(work, patterns):
    parts, size = [], 0
    for pat in patterns:
        for f in sorted(glob.glob(str(work / pat), recursive=True)):
            if not os.path.isfile(f) or size > FILES_CAP:
                continue
            text = Path(f).read_text(encoding="utf-8", errors="replace")[: FILES_CAP - size]
            size += len(text)
            parts.append(f"=== {os.path.relpath(f, work)} ===\n{text}")
    return "\n\n".join(parts)


def vote(criterion, reply, files, judge, cwd):
    p = ("You are grading one piece of work against one criterion. Answer with exactly PASS or FAIL on the first line, "
         "then one line of reason.\n\nCriterion:\n" + criterion + "\n\nFinal reply of the worker:\n<<<\n" + reply +
         "\n>>>\n" + (f"\nFiles it left:\n<<<\n{files}\n>>>\n" if files else ""))
    try:
        out = subprocess.run(claude_cmd() + ["-p", "--model", judge, *ISOLATE, "--max-turns", "1"], input=p,
                             capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=cwd, timeout=600,
                             creationflags=NO_WINDOW).stdout.strip()
    except subprocess.TimeoutExpired:
        out = "FAIL judge timeout"
    return out.upper().startswith("PASS"), out[:300]


def llm_grade(g, folder, votes, judge, cwd):
    run = json.loads((folder / "run.json").read_text(encoding="utf-8"))
    criterion = frontmatter(g["path"].read_text(encoding="utf-8"))[1].strip()
    files = gather_files(folder / "work", g["files"])
    got = [vote(criterion, run.get("reply") or "", files, judge, cwd) for _ in range(votes)]
    ok = sum(v for v, _ in got) * 2 > votes
    return {"pass": ok, "score": float(ok), "why": " | ".join(w for _, w in got)}


def cmd_grade(suite, it, only=None, votes=3, judge="sonnet", jobs=6):
    root = Path(suite) / "runs" / it
    cases = {c.name: c for c in cases_of(suite)}
    tasks = []
    for runj in sorted(root.glob("*/*/run.json")):
        folder = runj.parent
        case = cases.get(folder.name)
        if not case:
            continue
        for g in graders_of(case):
            if not only or g["name"] in only:
                tasks.append((folder, g))
    cwd = tempfile.mkdtemp(prefix="refine-judge-")

    def one(t):
        folder, g = t
        r = script_grade(g, folder) if g["kind"] == "py" else llm_grade(g, folder, votes, judge, cwd)
        return folder, g, r
    try:
        with ThreadPoolExecutor(jobs) as pool:
            results = list(pool.map(one, tasks))
    finally:
        shutil.rmtree(cwd, ignore_errors=True)
    by = {}
    for folder, g, r in results:
        by.setdefault(folder, {})[g["name"]] = dict(r, **{"class": g["class"], "arms": g["arms"], "kind": g["kind"]})
    for folder, rows in by.items():
        path = folder / "grade.json"
        old = json.loads(path.read_text(encoding="utf-8")) if only and path.is_file() else {}
        old.update(rows)
        path.write_text(json.dumps(old, indent=1, ensure_ascii=False), encoding="utf-8")
        print(f"GRADE\t{folder.parent.name}\t{folder.name}\t" +
              " ".join(f"{k}={v['score']:.2f}" for k, v in sorted(old.items())), flush=True)
    return 0


def load(suite, it):
    """{arm: {case: {"grades": {...}, "run": {...}}}} of one iteration."""
    out = {}
    for runj in sorted((Path(suite) / "runs" / it).glob("*/*/run.json")):
        gj = runj.parent / "grade.json"
        out.setdefault(runj.parent.parent.name, {})[runj.parent.name] = {
            "run": json.loads(runj.read_text(encoding="utf-8")),
            "grades": json.loads(gj.read_text(encoding="utf-8")) if gj.is_file() else {}}
    return out


def mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def class_score(data, arm, cls):
    per_case = []
    for c in data.get(arm, {}).values():
        vals = [g["score"] for g in c["grades"].values()
                if g["class"] == cls and (cls != "B" or arm in g["arms"] or arm == "none")]
        if vals:
            per_case.append(mean(vals))
    return mean(per_case)


def fmt(x):
    return "-" if x is None else f"{x:.2f}"


def cmd_table(suite, it, prev=None):
    data = load(suite, it)
    target = next((a["name"] for a in arms_of(suite) if a["target"]), "target")
    arms = sorted(data, key=lambda a: (a != target, a == "none", a))
    rows = {}
    print("arm\tA\tB\tX\tcost_usd\tturns\tminutes\truns")
    for a in arms:
        runs = [c["run"] for c in data[a].values()]
        rows[a] = {"A": class_score(data, a, "A"), "B": class_score(data, a, "B"),
                   "X": class_score(data, a, "X") if a == target else None,
                   "cost": mean([r.get("cost") for r in runs]), "turns": mean([r.get("turns") for r in runs]),
                   "minutes": mean([(r.get("seconds") or 0) / 60 for r in runs]), "runs": len(runs)}
        r = rows[a]
        print(f"{a}\t{fmt(r['A'])}\t{fmt(r['B'])}\t{fmt(r['X'])}\t{fmt(r['cost'])}\t{fmt(r['turns'])}\t"
              f"{fmt(r['minutes'])}\t{r['runs']}")
    for a in arms:
        for case, c in sorted(data[a].items()):
            if c["run"].get("denied"):
                print(f"DENIED\t{a}\t{case}\t{len(c['run']['denied'])}\t{c['run']['denied'][0]}")
    gaps = []
    for case, c in sorted(data.get(target, {}).items()):
        for name, g in sorted(c["grades"].items()):
            if g["class"] not in ("A", "B") or (g["class"] == "B" and target not in g["arms"]):
                continue
            for a in arms:
                if a == target or (g["class"] == "B" and a not in g["arms"]):
                    continue
                other = data[a].get(case, {}).get("grades", {}).get(name)
                if other and other["score"] > g["score"]:
                    gaps.append((case, name, g["class"], g["score"], a, other["score"]))
    for case, name, cls, t, a, o in gaps:
        print(f"GAP\t{case}/{name}\t{cls}\t{target}={t:.2f}\t{a}={o:.2f}")
    regress = []
    if prev:
        before = load(suite, prev).get(target, {})
        for case, c in sorted(data.get(target, {}).items()):
            for name, g in sorted(c["grades"].items()):
                old = before.get(case, {}).get("grades", {}).get(name)
                if g["class"] == "X" and old and g["score"] < old["score"]:
                    regress.append((case, name, old["score"], g["score"]))
                    print(f"REGRESS\t{case}/{name}\t{prev}={old['score']:.2f}\t{it}={g['score']:.2f}")
    scored = [r["A"] for r in rows.values() if r["A"] is not None]
    ceiling = bool(scored) and min(scored) >= 0.9 and len(scored) > 1
    if ceiling:
        print("CEILING\tevery arm is at 0.90 or more on A: harden the cases before claiming a lead")
    if target not in rows:
        verdict = f"no run of the target arm ({target}) in {it}"
    else:
        verdict = "target at or above every arm on every scored grader" if not gaps else f"{len(gaps)} gaps"
    print(f"VERDICT\t{verdict}")
    (Path(suite) / "runs" / it / "table.json").write_text(json.dumps(
        {"target": target, "arms": rows, "gaps": gaps, "regress": regress, "ceiling": ceiling}, indent=1),
        encoding="utf-8")
    return 0


def cmd_budget(suite):
    arms, cases = arms_of(suite), cases_of(suite)
    ceiling = sum(float(meta(frontmatter((c / "prompt.md").read_text(encoding="utf-8"))[0]).get("budget_usd", 15))
                  for c in cases) * len(arms)
    print(f"CEILING\t{ceiling:.2f}\tUSD API-equivalent per iteration ({len(arms)} arms x {len(cases)} cases, "
          "each run capped by its budget_usd)")
    pilot = [c["run"].get("cost") for a in load(suite, "pilot").values() for c in a.values()]
    pilot = [x for x in pilot if x]
    if pilot:
        print(f"ESTIMATE\t{mean(pilot) * len(arms) * len(cases):.2f}\tUSD per iteration from {len(pilot)} pilot runs "
              f"(mean {mean(pilot):.2f}); skill arms usually cost more than none")
    return 0


def opt(args, flag, default=None):
    if flag in args:
        i = args.index(flag)
        val = args[i + 1]
        del args[i:i + 2]
        return val
    return default


def main(argv):
    args = argv[1:]
    if not args or args[0] not in ("run", "grade", "table", "budget"):
        print(__doc__)
        return 1
    cmd = args.pop(0)
    split = lambda v: [x for x in v.split(",") if x] if v else None
    if cmd == "run":
        arms, cases = split(opt(args, "--arms")), split(opt(args, "--cases"))
        model, jobs = opt(args, "--model", "opus"), int(opt(args, "-j", 3))
        return cmd_run(args[0], args[1], arms, cases, model, jobs)
    if cmd == "grade":
        only, votes = split(opt(args, "--only")), int(opt(args, "--votes", 3))
        judge, jobs = opt(args, "--judge", "sonnet"), int(opt(args, "-j", 6))
        return cmd_grade(args[0], args[1], only, votes, judge, jobs)
    if cmd == "table":
        prev = opt(args, "--prev")
        return cmd_table(args[0], args[1], prev)
    return cmd_budget(args[0])


if __name__ == "__main__":
    sys.exit(main(sys.argv))
