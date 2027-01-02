"""Which of two film requests gets its report, whatever order GitHub starts the reports in."""

import json
import os
import re
import subprocess
import unittest
from pathlib import Path

import yaml

from tests.fake_tools import FakeToolMixin

ROOT = Path(__file__).resolve().parent.parent
# Answers from two files as GitHub would, with the real `jq` for --jq, and writes down what is deleted.
GH = r"""
case "$*" in
*"--method DELETE"*) for a in "$@"; do case "$a" in repos/*) echo "$a" >> "$STATE/deleted" ;; esac; done ;;
*) for a in "$@"; do [ "$last" = --jq ] && filter="$a"; last="$a"; done
   case "$*" in */events*) file=events ;; */labels*) file=labels ;; *) exit 1 ;; esac
   jq -r "$filter" "$STATE/$file.json" ;;
esac
"""


def on(name, at):
    return {"event": "labeled", "label": {"name": name}, "created_at": at}


class NewestFilmsTest(FakeToolMixin, unittest.TestCase):
    def report(self, filmed, events, labels=("film",), asks="film", take_off=True):
        """What a report of films started at `filmed` hears, and the labels it takes off."""
        self.fake("gh", GH)
        state = Path(os.environ["PATH"].split(":")[0])
        (state / "events.json").write_text(json.dumps(events))
        (state / "labels.json").write_text(json.dumps([{"name": n} for n in labels]))
        ran = subprocess.run(
            [ROOT / "scripts" / "newest-films.sh", *(["--take-off"] if take_off else [])],
            env={**os.environ, "STATE": str(state), "REPO": "o/r", "PR_NUMBER": "7"}
            | {"LABELS": asks, "FILMED": filmed},
            capture_output=True,
            text=True,
            check=True,
        )
        gone = state / "deleted"
        deleted = [line.rsplit("/", 1)[1] for line in gone.read_text().split()] if gone.exists() else []
        return ran.stdout.strip(), deleted

    # GitHub makes the run two or three seconds after the label is put on.
    FIRST, FIRST_RUN = "2027-01-02T09:54:02Z", "2027-01-02T09:54:05Z"
    SECOND, SECOND_RUN = "2027-01-02T10:07:30Z", "2027-01-02T10:07:32Z"

    def test_one_request(self):
        self.assertEqual(self.report(self.FIRST_RUN, [on("film", self.FIRST)]), ("true", ["film"]))

    def test_a_late_report_leaves_everything_to_the_newer_films(self):
        both = [on("film", self.FIRST), on("film", self.SECOND)]
        # The second request is being filmed, or has its report already, when the first report starts.
        self.assertEqual(self.report(self.FIRST_RUN, both), ("false", []))
        self.assertEqual(self.report(self.SECOND_RUN, both), ("true", ["film"]))
        self.assertEqual(self.report(self.FIRST_RUN, both, labels=()), ("false", []))

    def test_any_of_several_labels_is_a_request(self):
        both = [on("film", self.FIRST), on("full-ci", self.SECOND)]
        self.assertEqual(self.report(self.FIRST_RUN, both, asks="film, full-ci")[0], "false")
        self.assertEqual(
            self.report(self.SECOND_RUN, both, labels=("full-ci", "bug", "film"), asks="film, full-ci"),
            ("true", ["full-ci", "film"]),
        )

    def test_other_labels_and_taking_one_off_are_no_request(self):
        others = [
            on("film", self.FIRST),
            on("bug", self.SECOND),
            on("film", self.SECOND) | {"event": "unlabeled"},
        ]
        self.assertEqual(self.report(self.FIRST_RUN, others, labels=("bug", "film")), ("true", ["film"]))

    def test_looking_again_takes_nothing_off(self):
        self.assertEqual(self.report(self.FIRST_RUN, [on("film", self.FIRST)], take_off=False), ("true", []))

    def test_without_labels_there_is_nothing_to_compare(self):
        self.assertEqual(self.report(self.FIRST_RUN, [], asks=""), ("true", []))
        self.assertEqual(self.report("", [on("film", self.FIRST)]), ("true", []))

    def test_an_answer_that_fails_is_no_answer(self):
        self.fake("gh", "exit 1")
        env = {**os.environ, "REPO": "o/r", "PR_NUMBER": "7", "LABELS": "film", "FILMED": self.FIRST_RUN}
        ran = subprocess.run(
            [ROOT / "scripts" / "newest-films.sh"], env=env, capture_output=True, text=True, check=False
        )
        self.assertNotEqual(ran.returncode, 0)
        self.assertEqual(ran.stdout, "")


class ReadmeWorkflowsTest(unittest.TestCase):
    def test_no_report_can_stop_newer_filming(self):
        text = (ROOT / "README.md").read_text(encoding="utf-8")
        blocks = re.findall(r"```yaml\n(.+?)```", text, re.DOTALL)
        flows = {w["name"]: w for b in blocks if "name" in (w := yaml.safe_load(b))}
        self.assertTrue(flows["film"]["concurrency"]["cancel-in-progress"])
        self.assertNotIn("concurrency", flows["film-report"])
        review = flows["film-report"]["jobs"]["report"]["steps"][-1]
        self.assertEqual(review["with"]["labels"], "film")
