"""List what the user themself said in Claude Code sessions, with what came before and after.

python -I -X utf8 turns.py <out.md> [--session <file.jsonl> ...] [--cwd <folder>] [--since YYYY-MM-DD] [--list]
Without --session, the newest session of the folder is read. --list shows the sessions of the folder.
"""
import argparse, json, re, sys
from pathlib import Path

HOME = Path.home() / ".claude" / "projects"
APPROVAL = re.compile(r"^(?:[\d\s,.]+|(?:응|네|예|좋(?:다|아|습니다)?|ㅇㅋ|오케이|ok(?:ay)?|yes|go|sure|계속|진행(?:해|해줘)?|승인|권장대로|모두 권장대로|전부 수락|그렇게 해(?:줘)?|완료|확정)[\s.!]*)+$", re.I)


def folder_of(cwd):
    return HOME / re.sub(r"[^A-Za-z0-9]", "-", str(Path(cwd).resolve()))


def text_of(content):
    if isinstance(content, str):
        return content
    return "\n".join(x.get("text", "") for x in content or [] if isinstance(x, dict) and x.get("type") == "text")


def by_human(d, text):
    if d.get("isMeta") or d.get("isCompactSummary") or d.get("isSidechain") or not text.strip():
        return False
    origin = d.get("origin")
    if isinstance(origin, dict):
        return origin.get("kind") == "human"
    if d.get("turnOrigin") is not None or d.get("dataFlowOn") is not None:
        return False
    return not re.match(r"\s*<(?:command|local-command|task-notification|system-reminder)|\s*This session is being continued", text)


def clean(text):
    text = re.sub(r"<system-reminder>.*?</system-reminder>", "", text, flags=re.S)
    m = re.search(r"<command-name>(.*?)</command-name>.*?<command-args>(.*?)</command-args>", text, re.S)
    return (f"{m[1]} {m[2]}" if m else text).strip()


def read(path):
    items, asks, seen, offered = [], {}, set(), None
    for line in path.open(encoding="utf-8", errors="replace"):
        try:
            d = json.loads(line)
        except ValueError:
            continue
        uid = d.get("uuid")
        if uid in seen:
            continue
        if uid:
            seen.add(uid)
        at = (d.get("timestamp") or "")[:16]
        kind = d.get("type")
        content = (d.get("message") or {}).get("content")
        if kind == "assistant" and not d.get("isSidechain"):
            t = text_of(content).strip()
            if t:
                items.append(("ai", at, t))
            for x in content if isinstance(content, list) else []:
                if x.get("type") == "tool_use" and x.get("name") == "AskUserQuestion":
                    asks[x.get("id")] = True
                elif x.get("type") == "tool_use" and str(x.get("name")).endswith("wrap_up"):
                    offered = x.get("input") or {}
        elif kind == "user":
            for x in content if isinstance(content, list) else []:
                if isinstance(x, dict) and x.get("type") == "tool_result" and x.get("tool_use_id") in asks:
                    r = d.get("toolUseResult")
                    for q, a in (r.get("answers") or {}).items() if isinstance(r, dict) else []:
                        options = next((o.get("options", []) for o in r.get("questions", []) if o.get("question") == q), [])
                        labels = [o.get("label", "") for o in options]
                        a = ", ".join(a) if isinstance(a, list) else str(a)
                        how = "own words" if a not in labels else "took the recommended option" if "Recommended" in a else "chose against the recommendation" if any("Recommended" in l for l in labels) else "chose an option"
                        items.append(("human", at, a, f"answer to a question, {how}", q + "\nOptions: " + " / ".join(labels)))
            t = text_of(content)
            if by_human(d, t):
                said = clean(t)
                labels = [b.get("label") for b in (offered or {}).get("actions") or [] if isinstance(b, dict) and b.get("label")]
                if said in labels:
                    how = "pressed the button the AI recommended" if said == labels[0] else "pressed the button the AI did not recommend"
                    items.append(("human", at, said, how, f"{offered.get('ask', '')}\nButtons: " + " / ".join(labels)))
                else:
                    items.append(("human", at, said, "", None))
                offered = None
        elif kind == "attachment":
            a = d.get("attachment") or {}
            o = a.get("origin")
            if a.get("type") == "queued_command" and (o.get("kind") == "human" if isinstance(o, dict) else a.get("commandMode") == "prompt" and o is None):
                t = clean(text_of(a.get("prompt")))
                if t and not t.startswith("<"):
                    items.append(("human", at, t, "sent while the AI was working", None))
    return items


def cut(text, n, tail=False):
    text = re.sub(r"\s*\n\s*", " / ", text.strip())
    return text if len(text) <= n else ("..." + text[-n:] if tail else text[:n] + "...")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("out", nargs="?")
    p.add_argument("--session", action="append", default=[])
    p.add_argument("--cwd", default=".")
    p.add_argument("--since", default="")
    p.add_argument("--list", action="store_true")
    a = p.parse_args()
    found = sorted(folder_of(a.cwd).glob("*.jsonl"), key=lambda f: f.stat().st_mtime, reverse=True)
    if a.list:
        for f in found[:40]:
            title = ""
            for line in f.open(encoding="utf-8", errors="replace"):
                if '"custom-title"' in line or '"ai-title"' in line:
                    d = json.loads(line)
                    title = d.get("customTitle") or d.get("aiTitle") or title
            print(f"{f}\t{f.stat().st_size // 1024} KB\t{title}")
        return
    files = [Path(s) for s in a.session] or found[:1]
    if not a.out or not files:
        sys.exit("give an output file; and no session was found: pass --session or --cwd" if not files else "give an output file")
    items = []
    for f in files:
        items += [x for x in read(f) if x[1][:10] >= a.since]
    items.sort(key=lambda x: x[1])
    lines = ["# What the user said", "", "Lines under `said` are the user's own words. `before` and `after` are the AI's. A note in brackets tells when the words are not the user's own idea: a button, an option or a short approval takes what the AI had proposed, so the idea is the AI's and only the choice is the user's.", ""]
    n = 0
    for i, x in enumerate(items):
        if x[0] != "human":
            continue
        n += 1
        said, note, asked = x[2], x[3], x[4]
        if not note and APPROVAL.match(said):
            note = "short approval"
        before = asked or next((y[2] for y in reversed(items[:i]) if y[0] == "ai"), "")
        after = []
        for y in items[i + 1:]:
            if y[0] == "human":
                break
            after.append(y[2])
        lines += [f"## T{n:03d} {x[1]}" + (f" ({note})" if note else ""), "said: " + cut(said, 1500)]
        if before:
            lines.append("before: " + cut(before, 700, tail=not asked))
        if after:
            lines.append("after: " + cut(after[-1], 500))
        lines.append("")
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text("\n".join(lines), encoding="utf-8")
    print(f"{n} turns from {len(files)} session(s) -> {a.out}")


main()
