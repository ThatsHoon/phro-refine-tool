import contextlib
import io
import json
import os
import shutil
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
            {"name": "none", "type": "none", "invoke": ""}]}))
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
        done = self.suite / "runs" / "i1" / "none" / "c1" / "work" / "done.txt"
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

    def test_regrade_only_keeps_others(self):
        self.quiet(bench.cmd_run, str(self.suite), "i1", ["target"], None, "opus", 1)
        self.quiet(bench.cmd_grade, str(self.suite), "i1", None, 1, "sonnet", 2)
        self.quiet(bench.cmd_grade, str(self.suite), "i1", ["made"], 1, "sonnet", 2)
        g = json.loads((self.suite / "runs" / "i1" / "target" / "c1" / "grade.json").read_text(encoding="utf-8"))
        self.assertEqual(set(g), {"made", "half", "judge", "fails"})

    def test_budget(self):
        out = self.quiet(bench.cmd_budget, str(self.suite))
        self.assertIn("CEILING\t6.00", out)
        self.quiet(bench.cmd_run, str(self.suite), "pilot", ["none"], None, "opus", 1)
        out = self.quiet(bench.cmd_budget, str(self.suite))
        self.assertIn("ESTIMATE\t1.50", out)


class SkillTextTest(unittest.TestCase):
    def test_references_exist(self):
        skill = (ROOT / "skills" / "refine" / "SKILL.md").read_text(encoding="utf-8")
        for name in ("profile", "comparators", "metrics", "tasks", "loop", "report"):
            self.assertIn(f"references/{name}.md", skill)
            self.assertTrue((ROOT / "skills" / "refine" / "references" / f"{name}.md").is_file())

    def test_manifest(self):
        m = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
        self.assertEqual(m["name"], "phro-refine-tool")


if __name__ == "__main__":
    unittest.main()
