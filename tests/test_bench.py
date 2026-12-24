import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import bench  # noqa: E402


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


class BenchTest(unittest.TestCase):
    def setUp(self):
        self.ws = Path(tempfile.mkdtemp(prefix="refine-test-"))
        self.suite = self.ws / "s"
        os.environ["REFINE_CLAUDE"] = str(ROOT / "tests" / "fake_claude.py")
        write(self.ws / "vendor" / "other" / "SKILL.md", "---\nname: other\ndisable-model-invocation: true\n---\nbody\n")
        write(self.ws / "target-skill" / "SKILL.md", "---\nname: t\n---\nbody\n")
        write(self.suite / "arms.json", json.dumps({"arms": [
            {"name": "target", "type": "skill", "source": "{ws}/target-skill", "as": "t", "invoke": "Use t. cost=2"},
            {"name": "other", "type": "skill", "source": "{vendor}/other", "as": "other", "invocable": True,
             "invoke": "Use other. cost=1"},
            {"name": "rules", "type": "system", "source": "{ws}/rules.md", "invoke": ""}]}))
        write(self.ws / "rules.md", "always do it well\n")
        case = self.suite / "cases" / "c1"
        write(case / "prompt.md", "---\nmax_turns: 5\nbudget_usd: 2  # cap\n---\n\n{invoke} Please write the file.\n")
        write(case / "fixture" / "a.txt", "start\n")
        write(case / "graders" / "made.py", "# class: A\nimport os, sys\nsys.exit(0 if os.path.exists(os.path.join(sys.argv[1], 'done.txt')) else 1)\n")
        write(case / "graders" / "half.py", "# class: B\n# arms: target,other\nprint('SCORE 0.5')\n")
        write(case / "graders" / "judge.md", "---\nclass: X\nfiles: [\"*.txt\"]\n---\nwant PASS\n")
        write(case / "graders" / "fails.md", "---\nclass: A\n---\nnever passes\n")

    def tearDown(self):
        shutil.rmtree(self.ws, ignore_errors=True)
        os.environ.pop("REFINE_CLAUDE", None)

    def quiet(self, fn, *a):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            fn(*a)
        return buf.getvalue()

    def test_build_run_grade_table(self):
        self.quiet(bench.cmd_run, str(self.suite), "i1", None, None, "opus", 2)
        arm = self.suite / "runs" / "i1" / "_arms" / "other" / "skills" / "other" / "SKILL.md"
        self.assertNotIn("disable-model-invocation", arm.read_text(encoding="utf-8"))
        run = json.loads((self.suite / "runs" / "i1" / "target" / "c1" / "run.json").read_text(encoding="utf-8"))
        self.assertEqual((run["cost"], run["turns"], run["reply"], run["skills"]), (2.0, 3, "final answer", ["x"]))
        done = self.suite / "runs" / "i1" / "rules" / "c1" / "work" / "done.txt"
        self.assertEqual(done.read_text(encoding="utf-8"), "plugin=no")
        self.quiet(bench.cmd_grade, str(self.suite), "i1", None, 3, "sonnet", 4)
        g = json.loads((self.suite / "runs" / "i1" / "target" / "c1" / "grade.json").read_text(encoding="utf-8"))
        self.assertEqual({k: v["score"] for k, v in g.items()}, {"made": 1.0, "half": 0.5, "judge": 1.0, "fails": 0.0})
        self.assertEqual(g["half"]["arms"], ["target", "other"])
        out = self.quiet(bench.cmd_table, str(self.suite), "i1", None)
        self.assertIn("target\t0.50\t0.50\t1.00", out)
        self.assertNotIn("GAP", out)
        self.assertIn("VERDICT\ttarget at or above", out)

    def test_gap_and_regress(self):
        self.quiet(bench.cmd_run, str(self.suite), "i1", None, None, "opus", 2)
        self.quiet(bench.cmd_grade, str(self.suite), "i1", None, 1, "sonnet", 4)
        g = self.suite / "runs" / "i1" / "other" / "c1" / "grade.json"
        d = json.loads(g.read_text(encoding="utf-8"))
        d["fails"]["score"] = 1.0
        g.write_text(json.dumps(d), encoding="utf-8")
        shutil.copytree(self.suite / "runs" / "i1", self.suite / "runs" / "i2")
        t = self.suite / "runs" / "i2" / "target" / "c1" / "grade.json"
        d = json.loads(t.read_text(encoding="utf-8"))
        d["judge"]["score"] = 0.0
        t.write_text(json.dumps(d), encoding="utf-8")
        out = self.quiet(bench.cmd_table, str(self.suite), "i2", "i1")
        self.assertIn("GAP\tc1/fails\tA\ttarget=0.00\tother=1.00", out)
        self.assertIn("REGRESS\tc1/judge\ti1=1.00\ti2=0.00", out)

    def test_denied(self):
        arms = json.loads((self.suite / "arms.json").read_text(encoding="utf-8"))
        arms["arms"][0]["invoke"] = "Use t. deny"
        (self.suite / "arms.json").write_text(json.dumps(arms), encoding="utf-8")
        self.quiet(bench.cmd_run, str(self.suite), "i1", ["target"], None, "opus", 1)
        out = self.quiet(bench.cmd_table, str(self.suite), "i1", None)
        self.assertIn("DENIED\ttarget\tc1\t1\t", out)

    def test_not_run(self):
        arms = json.loads((self.suite / "arms.json").read_text(encoding="utf-8"))
        arms["arms"][1]["invoke"] = "signed-out"
        (self.suite / "arms.json").write_text(json.dumps(arms), encoding="utf-8")
        out = self.quiet(bench.cmd_run, str(self.suite), "i1", None, None, "opus", 1)
        self.assertIn("NOTRUN\tother\tc1\tNot logged in", out)
        self.assertEqual(out.count("NOTRUN"), 1)
        self.assertIn("NOTRUN\tother\tc1", self.quiet(bench.cmd_table, str(self.suite), "i1", None))

    def test_regrade_only_keeps_others(self):
        self.quiet(bench.cmd_run, str(self.suite), "i1", ["target"], None, "opus", 1)
        self.quiet(bench.cmd_grade, str(self.suite), "i1", None, 1, "sonnet", 2)
        self.quiet(bench.cmd_grade, str(self.suite), "i1", ["made"], 1, "sonnet", 2)
        g = json.loads((self.suite / "runs" / "i1" / "target" / "c1" / "grade.json").read_text(encoding="utf-8"))
        self.assertEqual(set(g), {"made", "half", "judge", "fails"})

    def test_budget(self):
        out = self.quiet(bench.cmd_budget, str(self.suite))
        self.assertIn("CEILING\t6.00", out)
        self.quiet(bench.cmd_run, str(self.suite), "pilot", ["rules"], None, "opus", 1)
        out = self.quiet(bench.cmd_budget, str(self.suite))
        self.assertIn("ESTIMATE\t1.50", out)


class FinalTest(BenchTest):
    """Inherits the suite of BenchTest and adds held cases."""
    def setUp(self):
        super().setUp()
        held = self.suite / "held" / "h1"
        write(held / "prompt.md", "---\nbudget_usd: 2\n---\n\n{invoke} Please write the file.\n")
        write(held / "graders" / "made.py", "# class: A\nimport os, sys\nsys.exit(0 if os.path.exists(os.path.join(sys.argv[1], 'done.txt')) else 1)\n")
        write(held / "graders" / "plug.py", "# class: A\nimport sys\nprint('SCORE', 1 if 'yes' in open(sys.argv[1] + '/done.txt').read() else 0)\n")

    def finals(self, n):
        for i in range(1, n + 1):
            self.quiet(bench.cmd_run, str(self.suite), f"final{i}", None, None, "opus", 2)
            self.quiet(bench.cmd_grade, str(self.suite), f"final{i}", None, 1, "sonnet", 4)

    def test_budget(self):
        self.assertIn("FINAL\t18.00", self.quiet(bench.cmd_budget, str(self.suite)))

    def test_iterations_never_run_held_cases(self):
        self.quiet(bench.cmd_run, str(self.suite), "i1", None, None, "opus", 2)
        self.assertEqual({p.parent.name for p in (self.suite / "runs" / "i1").glob("*/*/run.json")}, {"c1"})

    def test_final_table(self):
        self.finals(2)
        self.assertIn("FAILED\t2 final runs", self.quiet(bench.cmd_final, str(self.suite)))
        self.assertFalse((self.suite / "final.md").exists())
        self.finals(3)
        self.assertEqual({p.parent.name for p in (self.suite / "runs" / "final1").glob("*/*/run.json")}, {"h1"})
        self.quiet(bench.cmd_final, str(self.suite))
        text = (self.suite / "final.md").read_text(encoding="utf-8")
        self.assertIn("| target | 1.00 (1.00 to 1.00) | - | 2.00 |", text)
        self.assertIn("LEAD A: target 1.00, rules 0.50", text)
        self.assertIn("LEVEL A: target 1.00, other 1.00", text)
        self.assertNotIn("CEILING", text)

    def test_touching_ranges_are_level(self):
        self.finals(3)
        g = self.suite / "runs" / "final2" / "rules" / "h1" / "grade.json"
        d = json.loads(g.read_text(encoding="utf-8"))
        d["plug"]["score"] = 1.0
        g.write_text(json.dumps(d), encoding="utf-8")
        self.assertIn("LEVEL A: target 1.00, rules 0.67", self.quiet(bench.cmd_final, str(self.suite)))

    def test_missing_grade_and_denied(self):
        self.finals(3)
        (self.suite / "runs" / "final3" / "other" / "h1" / "grade.json").unlink()
        r = self.suite / "runs" / "final1" / "rules" / "h1" / "run.json"
        r.write_text(json.dumps(dict(json.loads(r.read_text(encoding="utf-8")), denied=["no"])), encoding="utf-8")
        out = self.quiet(bench.cmd_final, str(self.suite))
        self.assertIn("final3: other on h1 is not fully graded", out)
        self.assertIn("final1: rules was refused", out)
        self.quiet(bench.cmd_grade, str(self.suite), "final3", None, 1, "sonnet", 4)
        self.assertIn("FAILED", self.quiet(bench.cmd_final, str(self.suite)))
        self.assertIn("all runs together: rules 1", self.quiet(bench.cmd_final, str(self.suite), True))

    def test_changed_target_uses_up_the_held_cases(self):
        self.finals(1)
        write(self.ws / "target-skill" / "SKILL.md", "---\nname: t\n---\nbetter body\n")
        self.assertIn("FAILED\ttarget changed since final1", self.quiet(bench.cmd_run, str(self.suite), "final2", None, None, "opus", 1))
        self.assertFalse((self.suite / "runs" / "final2").exists())

    def test_model_alone_is_refused(self):
        write(self.suite / "arms.json", json.dumps({"arms": [{"name": "none", "type": "none"}]}))
        with self.assertRaises(SystemExit) as e:
            bench.cmd_run(str(self.suite), "i1")
        self.assertIn("without a tool is not compared", str(e.exception))


class BriefTest(unittest.TestCase):
    PITCH = ("# t\n\n1. Took two tools as the reference.\n2. Built 41 parts.\n3. Tested them.\n\n"
             "| | t | other |\n|---|---|---|\n| score | 0.71 | 0.64 |\n")

    def check(self, pitch=PITCH, facts="0.71 0.64 from s/final.md\n", evidence="a.md:1"):
        with tempfile.TemporaryDirectory(prefix="brief-test-") as d:
            d = Path(d)
            write(d / "a.md", "41 parts\n")
            write(d / "run" / "turns.md", "# x\n\n## T001 2026-12-01T10:00\nsaid: take two tools and build it\n")
            write(d / "run" / "cards.json", json.dumps([
                {"id": f"c{i}", "step": "s", "owner": "user", "quotes": [{"turn": "T001", "text": "take two tools"}],
                 "evidence": [evidence], "use": True} for i in range(3)]))
            write(d / "run" / "facts.md", facts)
            write(d / "run" / "pitch.md", pitch)
            p = subprocess.run([sys.executable, "-I", "-X", "utf8", str(ROOT / "scripts" / "check_brief.py"),
                                str(d / "run"), "--repo", str(d)], capture_output=True, text=True, encoding="utf-8")
            return p.returncode, p.stdout + p.stderr

    def test_good_brief(self):
        self.assertEqual(self.check(), (0, "OK\n"))

    def test_no_tool_column_and_row(self):
        for name in ("도구 없음", "Claude 기본", "no skill", "plain Claude"):
            self.assertIn("without the tool", self.check(self.PITCH.replace("| other |", f"| {name} |"))[1])
        self.assertIn("without the tool", self.check(self.PITCH + "| 도구 없이 | 0.71 | 0.64 |\n")[1])
        self.assertEqual(self.check(self.PITCH + "| 상주 프로그램 없이 동작 | 있음 | 없음 |\n")[0], 0)

    def test_iteration_score(self):
        self.assertIn("only final.md", self.check(facts="0.71 0.64 from s/runs/i3/table.json\n")[1])
        self.assertIn("use final.md", self.check(evidence="s/runs/i3/table.json:4")[1])

    def test_unsourced_number(self):
        self.assertIn("the number 0.64", self.check(facts="0.71\n")[1])


class SkillTextTest(unittest.TestCase):
    def test_references_exist(self):
        skill = (ROOT / "skills" / "refine" / "SKILL.md").read_text(encoding="utf-8")
        for name in ("profile", "comparators", "metrics", "tasks", "loop", "final", "report"):
            self.assertIn(f"references/{name}.md", skill)
            self.assertTrue((ROOT / "skills" / "refine" / "references" / f"{name}.md").is_file())
        brief = (ROOT / "skills" / "brief" / "SKILL.md").read_text(encoding="utf-8")
        for name in ("cards", "benchmark", "pitch", "readers"):
            self.assertIn(f"references/{name}.md", brief)
            self.assertTrue((ROOT / "skills" / "brief" / "references" / f"{name}.md").is_file())
        for text in (skill, brief):
            self.assertIn("<ws>/rubric.md", text)
            self.assertIn("references/rubric.md", text)
        for name in ("references/rubric.md", "scripts/turns.py", "scripts/check_brief.py"):
            self.assertTrue((ROOT / name).is_file())

    def test_manifest(self):
        m = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
        self.assertEqual(m["name"], "phro-tool-manager")
        shop = json.loads((ROOT / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))
        self.assertEqual((shop["name"], shop["plugins"][0]["name"]), (m["name"], m["name"]))


if __name__ == "__main__":
    unittest.main()
