"""The composite actions: scripts they call exist, third-party actions are pinned, inputs are documented."""

import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

from slopgate.media import AUDIO_EXTS
from slopgate.video import VIDEO_EXTS

ROOT = Path(__file__).resolve().parent.parent
ACTIONS = {
    "action.yml": ROOT / "action.yml",
    "audit/action.yml": ROOT / "audit" / "action.yml",
    "film/action.yml": ROOT / "film" / "action.yml",
    "footer/action.yml": ROOT / "footer" / "action.yml",
    "judge/action.yml": ROOT / "judge" / "action.yml",
}
SCRIPT_PATH = re.compile(r"""\$\{?SLOPGATE_DIR\}?/([^"'\s;)]+)""")
MODULE = re.compile(r"python3? -P -m (slopgate(?:\.\w+)?)")
PINNED = re.compile(r"^[\w.-]+/[\w./-]+@[0-9a-f]{40}$")
INPUT_REF = re.compile(r"inputs\.([\w-]+)")
# A composite input is always a string, so `if: inputs.x` is true for "false".
BARE_INPUT_IN_IF = re.compile(r"inputs\.[\w-]++(?!\s*[=!]=)")


def load(path):
    return yaml.safe_load(path.read_text())


def steps(action):
    return action["runs"]["steps"]


class ActionsTest(unittest.TestCase):
    def test_every_action_yml_is_listed(self):
        found = {str(p.relative_to(ROOT)) for p in [ROOT / "action.yml", *ROOT.glob("*/action.yml")]}
        self.assertEqual(found, set(ACTIONS))

    def test_python_never_imports_from_the_checkout(self):
        files = [*ACTIONS.values(), *(ROOT / "scripts").glob("*.sh")]
        starts = [
            (path.name, line.strip())
            for path in files
            for line in path.read_text().splitlines()
            if re.search(r"\bpython3?\s+-", line) and not line.lstrip().startswith("#")
        ]
        self.assertGreaterEqual(len(starts), 7)
        for name, line in starts:
            self.assertRegex(line, r"\bpython3? -P -m ", name)

    def test_a_package_in_the_checkout_is_not_run(self):
        # What `-P` is for, tried: a PR with its own `slopgate` and `pip`.
        with tempfile.TemporaryDirectory() as checkout:
            for package in ("slopgate", "pip"):
                folder = Path(checkout) / package
                folder.mkdir()
                (folder / "__init__.py").write_text("")
                (folder / "__main__.py").write_text("print('from the pull request')")
            env = {**os.environ, "PYTHONPATH": str(ROOT)}
            env.pop("PYTHONSAFEPATH", None)

            def run(*args):
                done = subprocess.run(
                    [sys.executable, *args],
                    cwd=checkout,
                    env=env,
                    capture_output=True,
                    text=True,
                    check=False,
                )
                return done.stdout + done.stderr

            self.assertIn("from the pull request", run("-m", "slopgate", "--help"))
            self.assertNotIn("from the pull request", run("-P", "-m", "slopgate", "--help"))
            self.assertIn("usage", run("-P", "-m", "slopgate", "--help"))
            self.assertNotIn("from the pull request", run("-P", "-m", "pip", "--version"))

    def test_composite(self):
        for name, path in ACTIONS.items():
            action = load(path)
            self.assertEqual(action["runs"]["using"], "composite", name)
            for step in steps(action):
                if "run" in step:
                    self.assertEqual(step.get("shell"), "bash", f"{name}: {step.get('name')}")

    def test_first_step_sets_slopgate_dir(self):
        for name, path in ACTIONS.items():
            first = steps(load(path))[0]
            self.assertEqual(first["env"]["ACTION_DIR"], "${{ github.action_path }}", name)
            self.assertIn("SLOPGATE_DIR=", first["run"], name)
            self.assertIn('>> "$GITHUB_ENV"', first["run"], name)
            nested = "/" in name
            self.assertEqual('"$ACTION_DIR/.."' in first["run"], nested, name)

    def test_which_events_the_reviews_run_on(self):
        def decides(name, **env):
            pre = next(s for s in steps(load(ACTIONS[name])) if s.get("id") == "pre")
            with tempfile.TemporaryDirectory() as folder:
                out = Path(folder, "out")
                given = {
                    "ACTION_DIR": str(ROOT / "film"),
                    "GITHUB_ENV": str(Path(folder, "env")),
                    "GITHUB_OUTPUT": str(out),
                }
                # The checkout a judge needs is this repository's own.
                head = subprocess.run(
                    ["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=True
                ).stdout.strip()
                given |= {
                    "KEY": "key",
                    "ENDED": "success",
                    "PR_NUMBER": "7",
                    "BASE_SHA": head,
                    "HEAD_SHA": head,
                    "PATH": os.environ["PATH"],
                }
                ran = subprocess.run(
                    ["bash", "-e", "-c", pre["run"]],
                    cwd=ROOT,
                    env=given | env,
                    capture_output=True,
                    text=True,
                    check=True,
                )
                return "run=true" in out.read_text(), ran.stdout

        for name, event in (
            ("film/action.yml", "pull_request"),
            ("film/action.yml", "workflow_run"),
            ("judge/action.yml", "pull_request"),
            ("judge/action.yml", "pull_request_target"),
        ):
            with self.subTest(action=name, event=event):
                self.assertTrue(decides(name, EVENT=event)[0])
                self.assertFalse(decides(name, EVENT=event, KEY="")[0])
        # Filming runs the PR's code, which has no place in a pull_request_target workflow.
        for name, event in (
            ("film/action.yml", "pull_request_target"),
            ("film/action.yml", "push"),
            ("judge/action.yml", "workflow_run"),
        ):
            with self.subTest(action=name, event=event):
                self.assertFalse(decides(name, EVENT=event)[0])
        ran, said = decides("film/action.yml", EVENT="workflow_run", ENDED="failure")
        self.assertFalse(ran)
        self.assertIn("nothing to review", said)
        ran, said = decides("film/action.yml", EVENT="workflow_run", PR_NUMBER="")
        self.assertFalse(ran)
        self.assertIn("pull-request", said)

    def test_judge_runs_nothing_in_the_checkout(self):
        pythons = [s for s in steps(load(ACTIONS["judge/action.yml"])) if "python " in s.get("run", "")]
        self.assertEqual(len(pythons), 2)
        for step in pythons:
            self.assertTrue(step["run"].startswith('cd "$RUNNER_TEMP"\n'), step["name"])
        self.assertIn('--repo "$GITHUB_WORKSPACE"', pythons[1]["run"])

    def test_script_paths_exist(self):
        for name, path in ACTIONS.items():
            runs = [s["run"] for s in steps(load(path)) if "run" in s]
            text = "\n".join(runs)
            self.assertNotIn(".slop-gate/", text, f"{name}: use $SLOPGATE_DIR, not the old checkout path")
            called = SCRIPT_PATH.findall(text)
            self.assertTrue(called or MODULE.findall(text), name)
            for rel in called:
                self.assertTrue((ROOT / rel).is_file(), f"{name}: {rel} does not exist")
            for module in MODULE.findall(text):
                parts = module.split(".")
                file = ROOT.joinpath(*parts[:-1], parts[-1] + ".py") if len(parts) > 1 else None
                package = ROOT / module.replace(".", "/") / "__main__.py"
                self.assertTrue((file and file.is_file()) or package.is_file(), f"{name}: {module}")
            for line in text.splitlines():
                if "python" in line and " -m slopgate" in line:
                    self.assertIn('PYTHONPATH="$SLOPGATE_DIR"', line, name)

    def test_uses_are_pinned_to_a_sha(self):
        for name, path in ACTIONS.items():
            for step in steps(load(path)):
                if "uses" in step:
                    self.assertRegex(step["uses"], PINNED, name)

    def test_no_checkout_inside_an_action(self):
        # A checkout into the workspace would wipe the action's own files under `uses: ./`.
        for name, path in ACTIONS.items():
            for step in steps(load(path)):
                self.assertNotIn("actions/checkout", step.get("uses", ""), name)

    def test_inputs_are_documented_and_used(self):
        for name, path in ACTIONS.items():
            action = load(path)
            self.assertTrue(action.get("name") and action.get("description"), name)
            inputs = action.get("inputs") or {}
            text = path.read_text()
            for key, spec in inputs.items():
                self.assertTrue(str(spec.get("description", "")).strip(), f"{name}: {key} has no description")
                self.assertIsInstance(spec.get("default"), str, f"{name}: {key} needs a string default")
                self.assertIn(f"inputs.{key}", text, f"{name}: {key} is never used")
            for ref in INPUT_REF.findall(text):
                self.assertIn(ref, inputs, f"{name}: inputs.{ref} is not declared")

    def test_if_conditions_compare_inputs_as_strings(self):
        for name, path in ACTIONS.items():
            for step in steps(load(path)):
                cond = str(step.get("if", ""))
                self.assertIsNone(BARE_INPUT_IN_IF.search(cond), f"{name}: {cond}")


class FfmpegInstallConditionTest(unittest.TestCase):
    """Each grep runs before Python's packages exist, so it stays literal and is checked here."""

    GREP = re.compile(r"grep -qiE '\\\.\(([a-z0-9|]+)\)\$'")

    def test_grep_lists_exactly_the_extensions_that_need_ffmpeg(self):
        for name in ("action.yml", "audit/action.yml"):
            text = "\n".join(s["run"] for s in steps(load(ACTIONS[name])) if "run" in s)
            found = self.GREP.findall(text)
            self.assertEqual(len(found), 1, f"{name}: expected one extension grep")
            self.assertEqual({f".{e}" for e in found[0].split("|")}, AUDIO_EXTS | VIDEO_EXTS, name)


class CallersTest(unittest.TestCase):
    def test_ci_keeps_the_required_check_names(self):
        jobs = load(ROOT / ".github" / "workflows" / "ci.yml")["jobs"]
        names = {job.get("name", job_id) for job_id, job in jobs.items()}
        self.assertLessEqual({"test", "gate / slop-gate", "audit / slop-audit"}, names)

    def test_ci_runs_the_local_actions(self):
        jobs = load(ROOT / ".github" / "workflows" / "ci.yml")["jobs"]
        used = {s.get("uses") for job in jobs.values() for s in job.get("steps", [])}
        self.assertLessEqual({"./", "./audit", "./judge"}, used)

    def test_example_gate_keeps_the_ruleset_check_name(self):
        jobs = load(ROOT / "examples" / ".github" / "workflows" / "slop-gate.yml")["jobs"]
        self.assertEqual(jobs["slop-gate"]["name"], "slop-gate / slop-gate")
        self.assertIn("mikejmckinney/slop-gate@v1", [s.get("uses") for s in jobs["slop-gate"]["steps"]])


if __name__ == "__main__":
    unittest.main()
