"""The film review: which stills are sent, what counts in the reply, and the report."""

import json
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw

from slopgate import film


def picture(path: Path, mark=None):
    image = Image.new("RGB", (320, 180), (40, 90, 160))
    if mark:
        ImageDraw.Draw(image).rectangle(mark, fill=(0, 0, 0))
    image.save(path, quality=90)


class FilmTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        for name, mark in {
            "same-before.jpg": None,
            "same-after.jpg": None,
            "board-before.jpg": None,
            "board-after.jpg": (100, 60, 180, 120),
            "new-after.jpg": None,
            "flash.jpg": None,
        }.items():
            picture(self.dir / name, mark)
        (self.dir / "board.mp4").write_bytes(b"film")
        self.scenes = [
            {
                "title": "The menu",
                "shows": "A menu.",
                "stills": [
                    {"at_s": 1, "before": "same-before.jpg", "after": "same-after.jpg", "must": ["a menu"]}
                ],
            },
            {
                "title": "The board",
                "shows": "A board with a lamp.",
                "film": "board.mp4",
                "measured": [
                    {
                        "start_s": 0.5,
                        "end_s": 0.52,
                        "claim": "9% of the picture flashes.",
                        "pictures": ["flash.jpg"],
                    }
                ],
                "stills": [
                    {
                        "at_s": 2,
                        "before": "board-before.jpg",
                        "after": "board-after.jpg",
                        "must": ["a lamp", "a door"],
                    },
                    {"at_s": 3, "before": None, "after": "new-after.jpg", "must": []},
                ],
            },
        ]
        self.write()

    def write(self):
        (self.dir / film.MANIFEST).write_text(json.dumps({"scenes": self.scenes}))

    def reply(self, findings=(), visible=(("yes", "yes"), ("yes", "yes"))):
        """A model that answers with these, and remembers what it was sent."""
        self.sent = None

        def call(model, system, content, parser, timeout, effort):
            self.sent = content
            text = json.dumps(
                {
                    "findings": list(findings),
                    "visible": [
                        {"still": 1, "thing": n, "before": b, "after": a}
                        for n, (b, a) in enumerate(visible, 1)
                    ],
                }
            )
            return {"cost": 0.05, "error": None, **parser(text)}

        return call

    def run_film(self, call, brief="Moves the lamp."):
        return film.run(self.dir, brief, "maker/model", call=call)

    def test_only_changed_and_new_stills_are_sent(self):
        outcome = self.run_film(self.reply())
        self.assertEqual([s["at_s"] for s in outcome["sent"]], [2.0, 3.0])
        self.assertEqual(sum(part["type"] == "image_url" for part in self.sent), 3)
        words = "\n".join(part["text"] for part in self.sent if part["type"] == "text")
        self.assertIn("Moves the lamp.", words)
        self.assertIn("1. a lamp\n2. a door", words)
        self.assertIn("There is no BEFORE", words)
        self.assertNotIn("A menu.", words)

    def test_nothing_is_asked_when_nothing_changed(self):
        self.scenes = self.scenes[:1]
        self.write()

        def call(*_):
            self.fail("the model was called")

        text = film.report(self.run_film(call))
        self.assertIn("all 1 stills look the same as before", text)
        self.assertIn("Nothing was measured in these films.", text)

    def test_only_what_went_missing_counts(self):
        for before, after, reported in [
            ("yes", "no", True),
            ("yes", "partly", True),
            ("partly", "no", True),
            ("partly", "partly", False),
            ("no", "no", False),
            ("no", "yes", False),
        ]:
            outcome = self.run_film(self.reply(visible=((before, after), ("yes", "yes"))))
            self.assertEqual(bool(film.gone(outcome["result"])), reported, f"{before} to {after}")

    def test_report_has_times_pictures_and_cost(self):
        finding = {
            "still": 1,
            "kind": "picture",
            "claim": "A black box covers the board.",
            "evidence": "Middle.",
        }
        outcome = self.run_film(self.reply([finding], (("yes", "no"), ("yes", "yes"))))
        text = film.report(outcome, "https://media.example/pr-1/")
        self.assertTrue(text.startswith(film.MARKER))
        self.assertIn("1 measured, 2 seen in the stills", text)
        self.assertIn("**The board, 2 s**\n\n- A black box covers the board. _Middle._", text)
        self.assertIn('Must be visible: a lamp. _Asked whether it is, "yes" before and "no" after._', text)
        self.assertEqual(text.count("board-after.jpg"), 2, "one link and one picture, however much is said")
        self.assertIn('<img src="https://media.example/pr-1/board-after.jpg"', text)
        self.assertIn("[Watch](https://media.example/pr-1/board.mp4)", text)
        self.assertIn("**The board, 0.5 to 0.52 s.** 9% of the picture flashes.", text)
        self.assertIn("2 of 3 stills changed. Cost $0.050.", text)

    def test_report_without_an_address_is_text_only(self):
        text = film.report(self.run_film(self.reply()))
        self.assertNotIn("<img", text)
        self.assertNotIn("Watch", text)
        run = "https://github.com/o/r/actions/runs/1"
        self.assertIn(
            f"in the artifacts of [this run]({run})", film.report(self.run_film(self.reply()), "", run)
        )
        self.assertNotIn(run, film.report(self.run_film(self.reply()), "https://media.example", run))
        self.assertIn("No defects seen", text)

    def test_report_names_the_commit_that_was_filmed(self):
        outcome = self.run_film(self.reply())
        self.assertIn(
            "\n\nFilmed at `2c30f60`. 1 measured", film.report(outcome, commit="2c30f600952787dbd41f")
        )
        self.assertNotIn("Filmed at", film.report(outcome))

    def test_a_list_that_is_a_link_is_refused(self):
        listed = self.dir / film.MANIFEST
        listed.rename(self.dir / "elsewhere.json")
        listed.symlink_to(self.dir / "elsewhere.json")
        with self.assertRaisesRegex(RuntimeError, "no scenes.json"):
            self.run_film(self.reply())

    def test_model_text_cannot_add_html_or_notify_anybody(self):
        finding = {"still": 1, "kind": "other", "claim": "<img src=x> ask @somebody\n# now", "evidence": ""}
        text = film.report(self.run_film(self.reply([finding])))
        self.assertIn("- &lt;img src=x> ask @\u200bsomebody # now\n", text)

    def test_an_outage_keeps_what_was_measured(self):
        def call(*_):
            raise RuntimeError("maker/model: HTTP 503")

        text = film.report(self.run_film(call))
        self.assertIn("9% of the picture flashes.", text)
        self.assertIn("The review failed: RuntimeError: maker/model: HTTP 503", text)

    def test_measured_and_found_nothing_is_not_the_same_as_not_measured(self):
        for scene, measured in zip(self.scenes, ([], None), strict=True):
            scene["measured"] = measured
        self.write()
        text = film.report(self.run_film(self.reply()))
        self.assertIn("Nothing found in the 1 of 2 scenes that were measured.", text)

    def test_scenes_without_stills_are_called_unreviewed(self):
        for scene in self.scenes:
            scene.pop("stills")
        self.write()
        text = film.report(self.run_film(lambda *_: self.fail("the model was called")))
        self.assertIn("Not reviewed: there are no stills in these scenes.", text)
        self.assertNotIn("look the same", text)

    def test_a_clean_answer_says_how_much_was_looked_at(self):
        text = film.report(self.run_film(self.reply()))
        self.assertIn(
            "No defects seen in the 2 sent, and nothing lost of the 2 things that must be visible in them.",
            text,
        )

    def test_a_new_scene_is_asked_without_a_before(self):
        self.scenes = [
            {"title": "New", "stills": [{"at_s": 1, "after": "new-after.jpg", "must": ["a lamp", "a door"]}]}
        ]
        self.write()
        for before in (None, "no", "yes"):
            text = film.report(self.run_film(self.reply(visible=((before, "no"), (before, "partly")))))
            self.assertIn('Must be visible: a lamp. _Asked whether it is, "no"._', text)
            self.assertNotIn("a door", text)
            self.assertNotIn("None", text)

    def test_a_reply_must_answer_for_everything_it_was_asked(self):
        stills = [{"must": ["a lamp", "a door"], "before": "x.jpg"}]
        full = {"still": 1, "thing": 1, "before": "yes", "after": "partly"}
        for visible in (
            [full],
            [full, {"still": 1, "thing": 2, "after": "yes"}],
            [full, {"still": 1, "thing": 2, "before": "maybe", "after": "yes"}],
            [full, {"still": 1, "thing": 2, "before": "yes"}],
        ):
            with self.assertRaisesRegex(ValueError, "no full answer for thing 2"):
                film.parse(json.dumps({"findings": [], "visible": visible}), stills)
        for reply in (
            {"findings": [{"still": 2, "claim": "x"}], "visible": []},
            {"findings": ["x"], "visible": []},
            {"findings": [], "visible": ["x"]},
            {"findings": [], "visible": None},
            {"findings": {}, "visible": []},
            {"visible": []},
        ):
            with self.assertRaises(ValueError, msg=str(reply)):
                film.parse(json.dumps(reply), stills)

    def test_no_failure_of_the_model_loses_what_was_measured(self):
        for error in (
            KeyError("choices"),
            IndexError("0"),
            TypeError("x"),
            ValueError("not JSON"),
            TimeoutError("t"),
        ):

            def call(*_, error=error):
                raise error

            text = film.report(self.run_film(call))
            self.assertIn("9% of the picture flashes.", text)
            self.assertIn(f"The review failed: {type(error).__name__}", text)

    def test_files_outside_the_folder_are_refused(self):
        (self.dir / "link.jpg").symlink_to("/etc/hostname")
        for name in (
            "../secret.jpg",
            "/etc/passwd",
            "a/b.jpg",
            "missing.jpg",
            "link.jpg",
            "board.mp4",
            7,
            None,
        ):
            self.scenes[0]["stills"][0]["after"] = name
            self.write()
            with self.assertRaises(ValueError, msg=str(name)):
                film.load(self.dir)

    def test_a_long_film_is_cut_at_the_limit(self):
        still = self.scenes[1]["stills"][0]
        self.scenes[1]["stills"] = [{**still, "at_s": n, "must": []} for n in range(30)]
        self.write()
        outcome = self.run_film(self.reply(visible=()))
        self.assertEqual(len(outcome["sent"]), film.MAX_PICTURES // 2)
        self.assertIn("30 of 31 stills changed, and the first 20 were sent", film.report(outcome))


if __name__ == "__main__":
    unittest.main()
