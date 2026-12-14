import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "skills/delusional/lab.py"
LESSON = "Check both sides of the boundary, not just the happy path."


class LabTests(unittest.TestCase):
    """Drive the installed protocol with scripted answers and real Git and checks."""

    def setUp(self):
        sandbox = tempfile.TemporaryDirectory()
        self.addCleanup(sandbox.cleanup)
        self.root = Path(sandbox.name).resolve()
        self.repo = self.root / "repo"
        self.repo.mkdir()
        self.env = dict(os.environ, XDG_STATE_HOME=str(self.root / "state"))
        self.git("init", "-q")
        (self.repo / "check.py").write_text(
            "from answer import value\n"
            "from pathlib import Path\n"
            "assert value == int(Path('expected').read_text())\n"
        )
        self.fixture(1)

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.repo, text=True).strip()

    def fixture(self, target):
        (self.repo / "expected").write_text(str(target))
        (self.repo / "answer.py").write_text("value = 0\n")
        self.git("add", "check.py", "answer.py", "expected")
        self.git("-c", "user.name=Fixture", "-c", "user.email=test@example.org",
                 "-c", "commit.gpgsign=false", "commit", "-qm", f"target {target}")

    def lab(self, *args, answer=None, error=None):
        proc = subprocess.run(
            [sys.executable, str(LAB), *args], cwd=self.repo, env=self.env,
            input=json.dumps(answer), capture_output=True, text=True,
        )
        if error:
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn(error, proc.stderr)
            return
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return json.loads(proc.stdout)

    def start(self, learn=False):
        target = (self.repo / "expected").read_text()
        return self.lab("start", "--task", f"Return {target}", "--file", "answer.py",
                        *(["--learn"] if learn else []), "--check", sys.executable, "check.py")

    def edit(self, value):
        return {"edits": [{"path": "answer.py", "old": "value = 0", "new": f"value = {value}"}]}

    def drive(self, target, learn=True):
        state = self.start(learn)
        run = state["run"]
        self.assertFalse(state["baseline_passed"])
        self.assertEqual(len(state["pending"]), 3)
        for i, job in enumerate(state["pending"]):
            self.lab("submit", run, job["job"], answer=self.edit(target + i))
        state = self.lab("advance", run)
        self.assertEqual(state["phase"], "review")
        orders = set()
        for job in state["pending"]:
            brief = self.lab("brief", run, job["job"])
            self.assertNotIn("effort", brief)
            self.assertNotIn("passed", str(brief))
            labels = list(brief["patches"])
            orders.add(tuple(labels))
            self.lab("submit", run, job["job"], answer={"ranking": labels, "findings": "Check the boundary"})
        self.assertEqual(len(orders), 3)
        state = self.lab("advance", run)
        self.assertEqual(state["pending"][0]["profile"], "parent")
        self.lab("submit", run, state["pending"][0]["job"],
                 answer=dict(self.edit(target), lesson=LESSON, rationale="Passes the oracle"))
        return self.lab("advance", run)

    def test_blind_panel_produces_applicable_patch_without_touching_source(self):
        state = self.drive(1, learn=False)
        self.assertEqual(state["phase"], "done")
        self.assertEqual(state["scores"], {"synthesis": True, "candidates": [True, False, False]})
        self.git("apply", "--check", state["patch"])
        self.assertEqual(self.git("status", "--porcelain"), "")
        self.assertEqual(self.lab("advance", state["run"]), state)

    def test_failure_has_no_export_or_lesson(self):
        state = self.drive(2)
        self.assertEqual(state["phase"], "failed")
        self.assertNotIn("patch", state)
        self.assertEqual(state["learning"], "not eligible")

    def test_resumes_and_rejects_stale_missing_and_out_of_scope_edits(self):
        state = self.start()
        run = state["run"]
        first = state["pending"][0]["job"]
        bad = self.edit(1)
        bad["edits"][0]["path"] = "check.py"
        self.lab("submit", run, first, answer=bad, error="editable file")
        self.lab("submit", run, first, answer=self.edit(1))
        self.lab("submit", run, first, answer=self.edit(2), error="already has an answer")
        self.lab("advance", run, error="All jobs")
        self.assertEqual(self.lab("status", run)["pending"], state["pending"][1:])
        self.lab("status", "../other", error="Invalid run ID")

    def test_project_learning_requires_repeated_wins_and_survives_new_process(self):
        self.assertEqual(self.drive(1)["learning"], "no held-out case")
        self.fixture(2)
        first = self.drive(2)
        self.assertEqual(first["phase"], "replay")
        self.assertEqual(len(first["pending"]), 4)
        for job in first["pending"]:
            brief = self.lab("brief", first["run"], job["job"])
            self.assertNotIn("arm", brief)
            self.lab("submit", first["run"], job["job"],
                     answer=self.edit(1 if brief["guidance"] else 3))
        result = self.lab("advance", first["run"])
        self.assertEqual(result["learning"], "promoted")
        second = self.start()
        brief = self.lab("brief", second["run"], second["pending"][0]["job"])
        self.assertEqual(brief["guidance"], [LESSON])

    def test_one_lost_pass_blocks_promotion_even_with_more_total_passes(self):
        self.drive(1)
        self.fixture(2)
        tie = self.drive(2)
        for job in tie["pending"]:
            self.lab("submit", tie["run"], job["job"], answer=self.edit(1))
        self.assertEqual(self.lab("advance", tie["run"])["learning"], "rejected")
        self.fixture(3)
        state = self.drive(3)
        self.assertEqual(len(state["pending"]), 8)
        dropped = False
        for job in state["pending"]:
            brief = self.lab("brief", state["run"], job["job"])
            value = 1
            if brief["guidance"] and brief["task"] == "Return 2":
                value = 2
            elif brief["guidance"] and not dropped:
                dropped = True
                value = 99
            self.lab("submit", state["run"], job["job"], answer=self.edit(value))
        result = self.lab("advance", state["run"])
        pairs = result["scores"]["replay"].values()
        self.assertCountEqual([(sum(p["rules"].values()), sum(p["proposal"].values()))
                               for p in pairs], [(2, 1), (0, 2)])
        self.assertEqual(result["learning"], "rejected")

    def test_launcher_selects_max_and_starts_only_one_run(self):
        # The shell launcher must pass a run ID, not turn the task into shell or CLI arguments.
        fake = self.root / "devin"
        fake.write_text("""#!/bin/sh
case "$1" in
  models) printf '  gpt-6-3-astra-%s  Astra\\n' low medium high xhigh max ;;
  doctor) exit 0 ;;
  --model) printf '%s\\n' "$@" ;;
  *) exit 1 ;;
esac
""")
        fake.chmod(0o755)
        config = self.root / "installed"
        (config / "pstack").mkdir(parents=True)
        (config / "skills").symlink_to(ROOT / "skills")
        (config / "agents").symlink_to(ROOT / "agents")
        (config / "pstack/config.md").symlink_to(ROOT / "config.example.md")
        env = dict(self.env, DEVIN_CONFIG_HOME=str(config),
                   PATH=f"{self.root}{os.pathsep}{self.env['PATH']}")
        output = subprocess.check_output(
            [str(ROOT / "scripts/delusional"), "Return 1", "--file", "answer.py",
             "--learn", "--check", sys.executable, "check.py"], env=env, cwd=self.repo, text=True,
        ).splitlines()
        self.assertEqual(output[-4:-1], ["--model", "gpt-6-3-astra-max", "--"])
        state = json.loads(output[-5])
        self.assertIn(state["run"], output[-1])
        self.assertEqual(self.lab("status", state["run"]), state)
        self.assertEqual(state["learning"], "requested")
        self.assertEqual([job["profile"] for job in state["pending"]],
                         [f"pstack-astra-{e}-readonly" for e in ("medium", "high", "xhigh")])

    def test_error_is_not_a_failed_assertion(self):
        self.lab("start", "--task", "test", "--file", "answer.py",
                 "--check", sys.executable, "-c", "raise SystemExit(2)", error="Check exited 2")
