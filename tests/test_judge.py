import json
import unittest

from slopgate.judge import (
    CATEGORIES,
    CONSISTENCY,
    LOOK,
    group_sets,
    parse,
    parse_set,
    report_sets,
    rubric,
    run_sets,
    set_rubric,
)


class ParseTests(unittest.TestCase):
    def test_fenced_json_and_verdict_recomputed(self):
        reply = (
            '```json\n{"findings": [{"category": "lettering", "severity": "blocking", '
            '"where": "sign", "evidence": "garbled"}], "verdict": "pass"}\n```'
        )
        self.assertEqual(parse(reply)["verdict"], "fail")

    def test_empty_findings_pass(self):
        self.assertEqual(parse('{"findings": [], "verdict": "pass"}')["verdict"], "pass")

    def test_unknown_category_is_rejected(self):
        with self.assertRaises(ValueError):
            parse('{"findings": [{"category": "vibes", "severity": "blocking"}]}')

    def test_no_json_is_rejected(self):
        with self.assertRaises(ValueError):
            parse("")

    def test_rubric_lists_every_category(self):
        text = rubric()
        for key in CATEGORIES:
            self.assertIn(f"- {key}:", text)

    def test_rubric_lists_every_look_row_and_no_consistency_row(self):
        text = rubric()
        for key in LOOK:
            self.assertIn(f"- {key}:", text)
        # One image can't show a difference between images.
        for key in CONSISTENCY:
            self.assertNotIn(f"- {key}:", text)

    def test_a_look_finding_is_always_advisory(self):
        reply = (
            '{"findings": [{"category": "detail-soup", "severity": "blocking", '
            '"where": "armor", "evidence": "squiggles"}]}'
        )
        got = parse(reply)
        self.assertEqual(got["findings"][0]["severity"], "advisory")
        self.assertEqual(got["verdict"], "pass")

    def test_invented_details_can_block(self):
        reply = (
            '{"findings": [{"category": "invented-details", "severity": "blocking", '
            '"where": "tower", "evidence": "a spire the real tower lacks"}]}'
        )
        self.assertEqual(parse(reply)["verdict"], "fail")


class SetTests(unittest.TestCase):
    def test_set_rubric_lists_the_consistency_rows(self):
        for key in CONSISTENCY:
            self.assertIn(f"- {key}:", set_rubric())

    def test_a_set_finding_names_two_images_that_exist(self):
        def finding(category, images):
            return json.dumps(
                {
                    "findings": [
                        {"category": category, "severity": "blocking", "images": images, "evidence": "x"}
                    ]
                }
            )

        self.assertEqual(parse_set(finding("identity-drift", [1, 3]), 3)["verdict"], "fail")
        for bad in (
            finding("identity-drift", [1]),
            finding("identity-drift", [1, 4]),
            finding("lettering", [1, 2]),
        ):
            with self.assertRaises(ValueError):
                parse_set(bad, 3)

    def test_only_sets_with_two_changed_images_are_compared(self):
        images = [
            ("a/1.png", "s", "manifest"),
            ("a/2.png", "s", "manifest"),
            ("b/1.png", "s", "manifest"),
            ("c.png", "s", "none"),
        ]
        groups = group_sets(images, {"a/1.png": "robot", "a/2.png": "robot", "b/1.png": "ninja"})
        self.assertEqual(list(groups), ["robot"])
        self.assertEqual([i[0] for i in groups["robot"]], ["a/1.png", "a/2.png"])

    def test_set_results_and_failures_are_reported(self):
        groups = {
            "robot": [("a/1.png", "spec one", "a/1.prompt.txt"), ("a/2.png", "spec two", "a/2.prompt.txt")]
        }

        seen = []

        def fake(model, items):
            seen.append(items)
            if model == "m/down":
                raise RuntimeError("HTTP 503")
            return {
                "findings": [
                    {
                        "category": "identity-drift",
                        "severity": "blocking",
                        "images": [1, 2],
                        "evidence": "visor | changes",
                    }
                ],
                "cost": 0.01,
                "error": None,
            }

        results = run_sets("/repo", groups, ["m/up", "m/down"], review_fn=fake)
        self.assertEqual(results[0]["images"], ["a/1.png", "a/2.png"])
        # Every image goes with its own spec, not the first image's.
        self.assertIn([("/repo/a/1.png", "spec one"), ("/repo/a/2.png", "spec two")], seen)
        text = report_sets(results, ["m/up", "m/down"], 0)
        self.assertIn("set `robot`", text)
        self.assertIn("`identity-drift` | 1, 2 | up |", text)
        self.assertIn("Review failed: m/down", text)
        self.assertEqual(report_sets([], ["m/up"], 0), "")


class PrJobTests(unittest.TestCase):
    def setUp(self):
        import shutil
        import tempfile
        from pathlib import Path

        self.repo = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.repo)

    def test_spec_sidecar_then_manifest_then_none(self):
        from slopgate.judge import NO_SPEC, find_spec

        (self.repo / "art").mkdir()
        (self.repo / "art" / "hero.prompt.txt").write_text("A fox courier.\n")
        self.assertEqual(find_spec(self.repo, "art/hero.png", {}), ("A fox courier.", "art/hero.prompt.txt"))
        self.assertEqual(
            find_spec(self.repo, "art/tile.png", {"spec": "Seamless grass"}), ("Seamless grass", "manifest")
        )
        self.assertEqual(find_spec(self.repo, "art/tile.png", {}), (NO_SPEC, "none"))

    def test_findings_merge_by_category_and_failures_are_reported(self):
        from slopgate.judge import report, run

        def fake(model, path, spec):
            if model == "c":
                raise RuntimeError("HTTP 503")
            findings = [
                {"category": "hands-limbs", "severity": "blocking", "where": "hand", "evidence": "six"}
            ]
            if model == "a":
                findings.append(
                    {"category": "lighting", "severity": "advisory", "where": "sky", "evidence": "x"}
                )
            return {"findings": findings, "verdict": "fail", "cost": 0.01, "error": None}

        results = run(self.repo, [("hero.png", "spec", "manifest")], ["a", "b", "c"], review_fn=fake)
        rows = results[0]["rows"]
        self.assertEqual(
            [(r["category"], r["models"]) for r in rows], [("hands-limbs", ["a", "b"]), ("lighting", ["a"])]
        )
        self.assertEqual(results[0]["errors"], ["c: HTTP 503"])
        text = report(results, ["a", "b", "c"], skipped=2)
        self.assertIn("never blocks the merge", text)
        self.assertIn("2 more image(s) were skipped", text)
        self.assertIn("Review failed: c: HTTP 503", text)

    def test_judge_limits_must_be_whole_numbers(self):
        from slopgate.config import load

        for bad in ("max_sets: -1", "max_sets: many", "max_images: 1.5", "max_images: true"):
            (self.repo / ".slop-gate.yml").write_text(f"judge:\n  {bad}\n")
            with self.assertRaises(ValueError, msg=bad):
                load(self.repo)
        (self.repo / ".slop-gate.yml").write_text("judge:\n  max_sets: 0\n  max_images: 3\n")
        self.assertEqual(load(self.repo).judge, {"max_sets": 0, "max_images": 3})

    def test_unknown_judge_key_fails_loudly(self):
        from slopgate.config import load

        (self.repo / ".slop-gate.yml").write_text("judge:\n  model: x\n")
        with self.assertRaises(ValueError):
            load(self.repo)


class BudgetTests(unittest.TestCase):
    """The set comparison sends only images inside the `max_images` budget (the CLI, on a real diff)."""

    def setUp(self):
        import shutil
        import subprocess
        import tempfile
        from pathlib import Path

        from PIL import Image

        self.repo = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.repo)

        def git(*args):
            subprocess.run(["git", *args], cwd=self.repo, check=True, capture_output=True)

        git("init", "-q", "-b", "main")
        git("config", "user.email", "t@example.com")
        git("config", "user.name", "t")
        (self.repo / ".slop-gate.yml").write_text(
            'media:\n  rules:\n    - glob: "art/*.png"\n      set: robot\n      spec: "the same robot"\n'
        )
        git("add", "-A")
        git("commit", "-q", "-m", "base")
        (self.repo / "art").mkdir()
        for n in range(1, 4):
            Image.new("RGB", (8, 8), (n * 40, 0, 0)).save(self.repo / "art" / f"{n}.png")
        git("add", "-A")
        git("commit", "-q", "-m", "art")

    def judge(self, *extra):
        import io
        import os
        import unittest.mock
        from contextlib import redirect_stdout

        from slopgate.cli import main

        singles, sets = [], []

        def one(model, path, spec):
            singles.append(path)
            return {"findings": [], "verdict": "pass", "cost": 0, "error": None}

        def many(model, items):
            sets.append([p for p, _ in items])
            return {"findings": [], "verdict": "pass", "cost": 0, "error": None}

        argv = [
            "judge",
            "--repo",
            str(self.repo),
            "--base",
            "HEAD~1",
            "--head",
            "HEAD",
            "--models",
            "m/a",
            *extra,
        ]
        with (
            unittest.mock.patch.dict(os.environ, {"OPENROUTER_API_KEY": "x"}),
            unittest.mock.patch("slopgate.judge.review", one),
            unittest.mock.patch("slopgate.judge.review_set", many),
            redirect_stdout(io.StringIO()),
        ):
            self.assertEqual(main(argv), 0)
        return singles, sets

    def test_zero_images_sends_nothing_at_all(self):
        self.assertEqual(self.judge("--max-images", "0"), ([], []))

    def test_a_set_is_cut_to_the_image_budget(self):
        singles, sets = self.judge("--max-images", "2")
        self.assertEqual(len(singles), 2)
        self.assertEqual([[p.rsplit("/", 1)[-1] for p in s] for s in sets], [["1.png", "2.png"]])

    def test_one_image_inside_the_budget_is_not_a_set(self):
        singles, sets = self.judge("--max-images", "1")
        self.assertEqual((len(singles), sets), (1, []))


if __name__ == "__main__":
    unittest.main()
