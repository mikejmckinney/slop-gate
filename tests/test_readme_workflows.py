"""The README's two film workflows, run against made-up runs: who stops whom."""

import re
import unittest
from pathlib import Path

import yaml

README = Path(__file__).resolve().parent.parent / "README.md"
TOKEN = re.compile(r"'[^']*'|github(?:\.\w+|\[\d+\])+|&&|\|\||!=|==|[(),]|\w+|\s+")


def evaluate(text: str, github: dict) -> str:
    """`text` with each `${{ }}` worked out, for the few operators the two groups use."""

    def value(path: str):
        at = github
        for key, index in re.findall(r"\.(\w+)|\[(\d+)\]", path):
            at = at[key] if key else at[int(index)]
        return at

    def expression(m: re.Match) -> str:
        words = {"&&": " and ", "||": " or "}
        parts = [repr(value(t)) if t.startswith("github") else words.get(t, t) for t in TOKEN.findall(m[1])]
        # Like Python's, GitHub's && and || give back one of the values they join.
        return str(eval("".join(parts), {"__builtins__": {}}, {"format": str.format}))  # noqa: S307

    return re.sub(r"\$\{\{(.+?)\}\}", expression, text)


class TestFilmWorkflows(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        blocks = re.findall(r"```yaml\n(.+?)```", README.read_text(encoding="utf-8"), re.DOTALL)
        cls.flows = {w["name"]: w for b in blocks if "name" in (w := yaml.safe_load(b))}

    def asked(self, run: int, label: str = "film", pr: int = 7) -> str:
        """The group of the run that starts when `label` is put on."""
        event = {"pull_request": {"number": pr}, "label": {"name": label}}
        return evaluate(self.flows["film"]["concurrency"]["group"], {"run_id": run, "event": event})

    def reports(self, run: int, conclusion: str = "success", pr: int = 7) -> str:
        """The group of the report that starts when a film run has ended."""
        event = {"workflow_run": {"conclusion": conclusion, "pull_requests": [{"number": pr}]}}
        return evaluate(self.flows["film-report"]["concurrency"]["group"], {"run_id": run, "event": event})

    def test_a_newer_request_stops_an_older_report(self):
        for name in ("film", "film-report"):
            self.assertIs(self.flows[name]["concurrency"]["cancel-in-progress"], True, name)
        # Filmed, and the report is being written when the label is put on again.
        self.assertEqual(self.reports(2), self.asked(3))
        # The second film is done before the first report.
        self.assertEqual(self.reports(2), self.reports(4))

    def test_nothing_else_stops_a_film_or_its_report(self):
        for conclusion in ("skipped", "cancelled", "failure"):
            self.assertNotEqual(self.reports(4, conclusion), self.asked(3), conclusion)
        self.assertNotEqual(self.asked(4, label="bug"), self.asked(3))
        self.assertNotEqual(self.asked(4, label="bug"), self.reports(2))
        self.assertNotEqual(self.asked(4, pr=8), self.asked(3))
        self.assertNotEqual(self.reports(4, pr=8), self.reports(2))
