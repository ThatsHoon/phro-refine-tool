"""Stands in for `claude -p` in the tests. A worker run writes done.txt when its prompt says "write" and reports a cost
set by the arm's invoke line ("cost=N"); a judge run answers PASS when the criterion says "want PASS"."""
import json
import re
import sys

prompt = sys.stdin.read()
args = sys.argv[1:]
if "--output-format" not in args:
    print("PASS ok" if "want PASS" in prompt else "FAIL no")
    sys.exit(0)
if "signed-out" in prompt:
    print(json.dumps({"type": "result", "is_error": True, "result": "Not logged in", "total_cost_usd": 0, "num_turns": 1}))
    sys.exit(1)
if "write" in prompt:
    open("done.txt", "w", encoding="utf-8").write("plugin=" + ("yes" if "--plugin-dir" in args else "no"))
cost = float((re.search(r"cost=([\d.]+)", prompt) or [0, "0.5"])[1])
print(json.dumps({"type": "assistant", "message": {"content": [
    {"type": "tool_use", "name": "Skill", "input": {"skill": "x"}}, {"type": "text", "text": "partial"}]}}))
if "deny" in prompt:
    print(json.dumps({"type": "user", "message": {"content": [
        {"type": "tool_result", "is_error": True, "content": "Permission to use Bash has been denied."}]}}))
print(json.dumps({"type": "result", "result": "final answer", "total_cost_usd": cost, "num_turns": 3}))
