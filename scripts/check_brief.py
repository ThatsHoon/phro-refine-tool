"""Check a pitch against its sources: quotes, owners, evidence, numbers, private strings.

python -I -X utf8 check_brief.py <run folder> [--repo <folder>] [--public]
Reads turns.md, cards.json and pitch.md of the run folder. Exit 1 when something fails.
"""
import argparse, getpass, json, re, subprocess, sys
from pathlib import Path

OWNERS = {"user", "user-chose", "ai"}
PRIVATE = [
    ("e-mail address", re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")),
    ("path of this computer", re.compile(r"[A-Za-z]:[\\/]+Users[\\/]|/(?:home|Users)/\w+|(?<!\w)~/")),
    ("key or token", re.compile(r"\b(?:sk-[\w-]{12,}|gh[pousr]_\w{20,}|github_pat_\w+|AKIA[A-Z0-9]{12,}|AIza[\w-]{30,}|xox[abprs]-[\w-]+)|-----BEGIN")),
    ("private address", re.compile(r"\b(?:localhost:\d+|127\.0\.0\.1|10\.\d+\.\d+\.\d+|192\.168\.\d+\.\d+)")),
]
NO_TOOL = re.compile(r"\W*(?:(?:도구|스킬|툴)\s*(?:없음|없이|미사용)|Claude\s*기본|기본\s*Claude|순정|no[- ](?:tool|skill)s?\b|without (?:the |a |any )?(?:tool|skill)|plain claude|(?:the )?model alone|vanilla)", re.I)
ITERATION = re.compile(r"[\\/]runs[\\/](?:i\d+|pilot)\b")
PRAISE = re.compile(r"혁신적|획기적|압도적|최고의|완벽한|탁월한|뛰어난 개발자|숙련된|전문가 수준|통찰력|revolutionary|cutting-edge|world-class|seamless|expert developer|visionary", re.I)


def squeeze(s):
    return re.sub(r"\s+", " ", s.replace(" / ", " ")).strip()


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("run")
    p.add_argument("--repo")
    p.add_argument("--public", action="store_true", help="the user approved this for the public: every name in private.txt must be gone")
    a = p.parse_args()
    run = Path(a.run)
    bad, warn = [], []
    turns = {}
    for part in re.split(r"^## (?=T\d+ )", (run / "turns.md").read_text(encoding="utf-8"), flags=re.M)[1:]:
        said = re.search(r"^said: (.*)$", part, re.M)
        turns[part.split(" ", 1)[0]] = (squeeze(said[1]) if said else "", part.split("\n", 1)[0])
    cards = json.loads((run / "cards.json").read_text(encoding="utf-8"))
    pitch = (run / "pitch.md").read_text(encoding="utf-8")
    ids = [c.get("id") for c in cards]
    if len(set(ids)) != len(ids):
        bad.append("two cards share an id")
    used = [c for c in cards if c.get("use")]
    if not 3 <= len(used) <= 7:
        bad.append(f"{len(used)} design steps are used; a brief carries 3 to 7")
    sources = ""
    for c in cards:
        name = c.get("id", "?")
        if not str(c.get("step", "")).strip():
            bad.append(f"{name}: step is empty")
        if c.get("owner") not in OWNERS:
            bad.append(f"{name}: owner must be one of {sorted(OWNERS)}")
        if c.get("use") and c.get("owner") == "ai" and not str(c.get("by_ai", "")).strip():
            bad.append(f"{name}: the AI did this on its own; by_ai must say so, and the text too")
        quotes = c.get("quotes") or []
        if c.get("owner") != "ai" and not quotes:
            bad.append(f"{name}: no quote of the user")
        own = False
        for q in quotes:
            t = turns.get(q.get("turn"))
            if not t or not q.get("text", "").strip():
                bad.append(f"{name}: turn {q.get('turn')} does not exist or the quote is empty")
            elif squeeze(q["text"]) not in t[0]:
                bad.append(f"{name}: the user did not say this in {q['turn']}: {q['text'][:60]}")
            elif not re.search(r"\((?:short approval|pressed the button|answer to a question, (?:took|chose))", t[1]):
                own = True
        if c.get("owner") == "user" and quotes and not own:
            bad.append(f"{name}: every quote takes a button, an option or a proposal of the AI; the owner is user-chose")
        if c.get("use") and not c.get("evidence"):
            bad.append(f"{name}: a used step needs evidence")
        for e in c.get("evidence") or []:
            if ITERATION.search(e):
                bad.append(f"{name}: a score of a refine iteration is no evidence; use final.md: {e}")
            if e.startswith("commit:"):
                ok = a.repo and subprocess.run(["git", "-C", a.repo, "cat-file", "-e", e[7:] + "^{commit}"], capture_output=True).returncode == 0
                if not ok:
                    bad.append(f"{name}: no such commit in --repo: {e}")
                continue
            m = re.match(r"(.+?):(\d+)(?:-(\d+))?$", e)
            f = Path(m[1]) if m else None
            if f and not f.is_absolute():
                f = Path(a.repo or ".") / f
            if not f or not f.is_file():
                bad.append(f"{name}: evidence is not file:line or the file is missing: {e}")
                continue
            lines = f.read_text(encoding="utf-8", errors="replace").splitlines()
            first, last = int(m[2]), int(m[3] or m[2])
            if not 1 <= first <= last <= len(lines):
                bad.append(f"{name}: no such line: {e}")
            else:
                sources += "\n" + "\n".join(lines[first - 1:last])
    facts = run / "facts.md"
    if facts.is_file():
        sources += "\n" + facts.read_text(encoding="utf-8")
        for m in ITERATION.finditer(facts.read_text(encoding="utf-8")):
            bad.append(f"facts.md takes a number from a refine iteration ({m[0]}); only final.md may be published")
    have = set(re.findall(r"\d+(?:[.,]\d+)*", sources))
    body = re.sub(r"```.*?```", "", pitch, flags=re.S)
    prose = [l for l in body.splitlines() if l.strip() and not l.lstrip().startswith(("|", "#"))]
    words = sum(len(l.split()) for l in prose)
    if words > 350:
        bad.append(f"{words} words outside the tables; a brief has about 250 and 350 at most")
    rows = [l for l in prose if re.match(r"\s*\d+\. ", l)]
    if len(rows) > 7:
        bad.append(f"{len(rows)} numbered steps; at most 7")
    for l in rows:
        if len(l.split()) > 35:
            bad.append(f"a step longer than 35 words: {l.strip()[:50]}")
    if not re.search(r"^\|", body, re.M):
        bad.append("no table: a brief carries a benchmark, a rubric or both")
    for n in sorted(set(re.findall(r"\d+(?:[.,]\d+)+|\d{2,}", body))):
        if n not in have and not (n.isdigit() and f"0.{n}" in have):
            bad.append(f"the number {n} is in no evidence line and not in facts.md")
    table = [l for l in body.splitlines() if l.lstrip().startswith("|")]
    for i, l in enumerate(table):
        cells = [c.strip() for c in l.strip().strip("|").split("|")]
        head = i + 1 < len(table) and re.fullmatch(r"[\s|:-]+", table[i + 1])
        for c in cells if head else cells[:1]:
            if NO_TOOL.match(c):
                bad.append(f"the table compares with working without the tool: {c[:40]}")
    said = [t[0] for t in turns.values()]
    for q in re.findall(r'["\u201c]([^"\u201c\u201d\n]{8,})["\u201d]', body):
        if not any(squeeze(q) in t for t in said):
            bad.append(f"in quotation marks, but the user did not say it: {q[:60]}")
    for what, rx in PRIVATE:
        for m in rx.finditer(pitch):
            bad.append(f"{what} in the pitch: {m[0][:30]}")
    if len(getpass.getuser()) > 3 and re.search(rf"(?<!\w){re.escape(getpass.getuser())}(?!\w)", pitch):
        bad.append("the login name of this computer is in the pitch")
    names = run / "private.txt"
    for w in names.read_text(encoding="utf-8").splitlines() if names.is_file() else []:
        if w.strip() and w.strip().lower() in pitch.lower():
            (bad if a.public else warn).append(f"private name in the pitch: {w.strip()}")
    if a.public and not names.is_file():
        bad.append("private.txt is missing: list the names that must not be public, or leave it empty when there are none")
    for m in PRAISE.finditer(pitch):
        bad.append(f"praise instead of a fact: {m[0]}")
    for w in warn:
        print("WARN", w)
    for b in bad:
        print("FAIL", b)
    print("OK" if not bad else f"{len(bad)} to fix")
    sys.exit(1 if bad else 0)


main()
