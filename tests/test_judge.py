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

        def fake(model, items, effort=None):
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

        def fake(model, path, spec, effort=None):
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

        for bad in (
            "max_sets: -1",
            "max_sets: many",
            "max_images: 1.5",
            "max_images: true",
            "max_cells: -2",
            # A key with nothing after it is None in YAML, not the default.
            "max_cells:",
            "max_images:",
            "max_sets:",
            "max_audio:",
            "max_audio: lots",
        ):
            (self.repo / ".slop-gate.yml").write_text(f"judge:\n  {bad}\n")
            with self.assertRaises(ValueError, msg=bad):
                load(self.repo)
        (self.repo / ".slop-gate.yml").write_text("judge:\n  max_sets: 0\n  max_images: 3\n")
        self.assertEqual(load(self.repo).judge, {"max_sets": 0, "max_images": 3})

    def test_reasoning_effort_must_be_a_known_level(self):
        from slopgate.config import load

        (self.repo / ".slop-gate.yml").write_text("judge:\n  reasoning_effort: extreme\n")
        with self.assertRaises(ValueError):
            load(self.repo)
        (self.repo / ".slop-gate.yml").write_text("judge:\n  reasoning_effort: medium\n")
        self.assertEqual(load(self.repo).judge, {"reasoning_effort": "medium"})

    def test_unknown_judge_key_fails_loudly(self):
        from slopgate.config import load

        (self.repo / ".slop-gate.yml").write_text("judge:\n  model: x\n")
        with self.assertRaises(ValueError):
            load(self.repo)


class _RepoCase(unittest.TestCase):
    """A repo whose last commit adds three images to one set, and the CLI run on that diff."""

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

        singles, sets, efforts = [], [], []
        self.efforts = efforts

        def one(model, path, spec, effort=None):
            singles.append(path)
            efforts.append(effort)
            return {"findings": [], "verdict": "pass", "cost": 0, "error": None}

        def many(model, items, effort=None):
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


class BudgetTests(_RepoCase):
    """The set comparison sends only images inside the `max_images` budget."""

    def test_zero_images_sends_nothing_at_all(self):
        self.assertEqual(self.judge("--max-images", "0"), ([], []))

    def test_a_set_is_cut_to_the_image_budget(self):
        singles, sets = self.judge("--max-images", "2")
        self.assertEqual(len(singles), 2)
        self.assertEqual([[p.rsplit("/", 1)[-1] for p in s] for s in sets], [["1.png", "2.png"]])

    def test_one_image_inside_the_budget_is_not_a_set(self):
        singles, sets = self.judge("--max-images", "1")
        self.assertEqual((len(singles), sets), (1, []))

    def test_reasoning_effort_is_high_unless_the_config_says_otherwise(self):
        self.judge("--max-images", "1")
        self.assertEqual(self.efforts, ["high"])
        with (self.repo / ".slop-gate.yml").open("a") as f:
            f.write("judge:\n  reasoning_effort: low\n")
        self.judge("--max-images", "1")
        self.assertEqual(self.efforts, ["low"])


def _sheet(path, cols, rows, gutter=12, cell=40):
    """A white sheet with one coloured block per cell, `gutter` px apart."""
    from PIL import Image, ImageDraw

    im = Image.new("RGB", (cols * (cell + gutter) + gutter, rows * (cell + gutter) + gutter), "white")
    draw = ImageDraw.Draw(im)
    for r in range(rows):
        for c in range(cols):
            x, y = gutter + c * (cell + gutter), gutter + r * (cell + gutter)
            draw.rectangle([x, y, x + cell - 1, y + cell - 1], fill=(20 + 60 * c, 20 + 90 * r, 120))
    im.save(path)


class SheetTests(_RepoCase):
    """A sheet is cut into its cells and each cell is reviewed alone (the CLI, on a real diff)."""

    def setUp(self):
        import subprocess

        super().setUp()
        (self.repo / ".slop-gate.yml").write_text(
            "media:\n  rules:\n"
            '    - glob: "art/*.png"\n      spec: "the same robot"\n'
            '    - glob: "art/sheet.png"\n      sheet: {cols: 3, rows: 2}\n      spec: "six stamps"\n'
        )
        _sheet(self.repo / "art" / "sheet.png", 3, 2)
        for args in (["add", "-A"], ["commit", "-q", "--amend", "-m", "art"]):
            subprocess.run(["git", *args], cwd=self.repo, check=True, capture_output=True)

    def test_each_cell_is_cut_at_the_gutters_in_reading_order(self):
        import tempfile

        from PIL import Image

        from slopgate.judge import split_sheet

        with tempfile.TemporaryDirectory() as tmp:
            files = split_sheet(str(self.repo / "art" / "sheet.png"), 3, 2, tmp)
            self.assertEqual(
                [f.rsplit("-", 1)[-1] for f in files],
                ["r1c1.png", "r1c2.png", "r1c3.png", "r2c1.png", "r2c2.png", "r2c3.png"],
            )
            for n, f in enumerate(files):
                with Image.open(f) as im:
                    # The 40px block with its 8px margin, cut where the gutter allows.
                    self.assertTrue(40 <= im.width <= 56 and 40 <= im.height <= 56, im.size)
                    self.assertEqual(
                        im.getpixel((im.width // 2, im.height // 2)),
                        (20 + 60 * (n % 3), 20 + 90 * (n // 3), 120),
                    )

    def test_a_sheet_with_no_gutters_is_cut_into_equal_parts(self):
        import tempfile

        from PIL import Image

        from slopgate.judge import split_sheet

        with tempfile.TemporaryDirectory() as tmp:
            Image.effect_noise((90, 60), 80).convert("RGB").save(f"{tmp}/noise.png")
            sizes = []
            for f in split_sheet(f"{tmp}/noise.png", 3, 2, tmp):
                with Image.open(f) as im:
                    sizes.append(im.size)
            self.assertEqual(len(sizes), 6)
            self.assertTrue(all(w <= 30 and h <= 30 for w, h in sizes), sizes)

    def test_the_cells_are_sent_and_the_whole_sheet_is_not(self):
        singles, sets = self.judge()
        names = [p.rsplit("/", 1)[-1] for p in singles]
        self.assertEqual(
            sorted(names),
            sorted(["1.png", "2.png", "3.png"] + [f"sheet-r{r}c{c}.png" for r in (1, 2) for c in (1, 2, 3)]),
        )
        self.assertEqual(sets, [])

    def test_a_cell_is_told_which_cell_it_is(self):
        import tempfile

        from slopgate.judge import sheet_cells

        with tempfile.TemporaryDirectory() as tmp:
            items, files = sheet_cells(
                self.repo, "art/sheet.png", "six stamps", "manifest", {"cols": 3, "rows": 2}, tmp
            )
        self.assertEqual(items[4][0], "art/sheet.png#r2c2")
        self.assertIn("six stamps", items[4][1])
        self.assertIn("cell 5 of 6 (row 2, column 2)", items[4][1])
        self.assertEqual(set(files), {i[0] for i in items})

    def test_cells_past_max_cells_are_skipped_and_a_sheet_counts_as_one_image(self):
        with (self.repo / ".slop-gate.yml").open("a") as f:
            f.write("judge:\n  max_cells: 4\n")
        singles, _ = self.judge()
        self.assertEqual(len([p for p in singles if "sheet-" in p]), 4)
        # Files in path order are 1, 2, 3, sheet: a budget of 3 files leaves the sheet out.
        singles, _ = self.judge("--max-images", "3")
        self.assertEqual(len([p for p in singles if "sheet-" in p]), 0)

    def test_an_empty_budget_stops_the_run_before_any_call(self):
        from slopgate.cli import main

        for key in ("max_cells", "max_images", "max_sets"):
            path = self.repo / ".slop-gate.yml"
            before = path.read_text()
            path.write_text(before + f"judge:\n  {key}:\n")
            import io
            import os
            import unittest.mock
            from contextlib import redirect_stderr

            called = []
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
            ]
            with (
                unittest.mock.patch.dict(os.environ, {"OPENROUTER_API_KEY": "x"}),
                unittest.mock.patch("slopgate.judge.review", lambda *a, _c=called, **k: _c.append(a)),
                redirect_stderr(io.StringIO()) as err,
            ):
                self.assertEqual(main(argv), 2, key)
            self.assertEqual(called, [], key)
            self.assertIn(f"judge.{key} must be a whole number", err.getvalue())
            path.write_text(before)

    def test_zero_cells_is_a_valid_budget_that_sends_no_cell(self):
        with (self.repo / ".slop-gate.yml").open("a") as f:
            f.write("judge:\n  max_cells: 0\n")
        singles, _ = self.judge()
        self.assertEqual(sorted(p.rsplit("/", 1)[-1] for p in singles), ["1.png", "2.png", "3.png"])

    def test_a_blank_band_inside_a_drawing_is_not_taken_for_a_gutter(self):
        import tempfile

        from PIL import Image, ImageDraw

        from slopgate.judge import split_sheet

        with tempfile.TemporaryDirectory() as tmp:
            # Two rows of drawings 6px apart; inside each drawing a 30px blank band above a caption.
            im = Image.new("RGB", (200, 246), "white")
            draw = ImageDraw.Draw(im)
            for top in (0, 126):
                draw.rectangle([10, top + 4, 190, top + 60], fill="black")
                draw.rectangle([60, top + 92, 140, top + 116], fill="black")
            im.save(f"{tmp}/captioned.png")
            heights = []
            for f in split_sheet(f"{tmp}/captioned.png", 1, 2, tmp):
                with Image.open(f) as cell:
                    heights.append(cell.height)
        # Cut at the middle, so each cell holds a drawing and its caption (about 113px), not 60 and 180.
        self.assertTrue(all(100 <= h <= 125 for h in heights), heights)

    def test_a_malformed_sheet_rule_fails_loudly(self):
        from slopgate.media import rules_for

        for bad in (
            {"cols": 3},
            {"cols": 1, "rows": 1},
            {"cols": "3", "rows": 2},
            "3x2",
            {"cols": 3, "rows": 2, "gap": 1},
        ):
            with self.assertRaises(ValueError, msg=str(bad)):
                rules_for("a.png", {"rules": [{"glob": "*.png", "sheet": bad}]})


class CallTests(unittest.TestCase):
    def test_the_request_asks_for_high_reasoning_and_leaves_room_for_it(self):
        import io
        import os
        import unittest.mock

        from slopgate import judge

        sent = []

        def urlopen(req, timeout):
            sent.append(json.loads(req.data))
            reply = {
                "choices": [{"message": {"content": '{"findings": [], "verdict": "pass"}'}}],
                "usage": {},
            }
            return io.BytesIO(json.dumps(reply).encode())

        with (
            unittest.mock.patch.dict(os.environ, {"OPENROUTER_API_KEY": "x"}),
            unittest.mock.patch("urllib.request.urlopen", urlopen),
        ):
            judge._call("m/a", "sys", [], judge.parse, 5)
            judge._call("m/a", "sys", [], judge.parse, 5, effort="low")
        self.assertEqual([b["reasoning"] for b in sent], [{"effort": "high"}, {"effort": "low"}])
        self.assertEqual(sent[0]["max_tokens"], 16000)
        self.assertEqual(judge.DEFAULT_MODELS, ["anthropic/claude-opus-5.5", "google/gemini-4-argon"])


if __name__ == "__main__":
    unittest.main()
