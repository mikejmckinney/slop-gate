"""GeneVA scoring: an unusable reply is never "no findings", and the matching rules hold."""

import hashlib
import importlib.util
import json
import random
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

GENEVA = Path(__file__).parent.parent / "bakeoff" / "video" / "geneva"
SPEC = importlib.util.spec_from_file_location("bakeoff_geneva_score", GENEVA / "score_geneva.py")
geneva = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(geneva)
pick_clips = sys.modules["pick_clips"]

APPROACH = "native:vendor/model"
OK = json.dumps({"findings": []})


def finding(**kw):
    base = {"start_s": 1.0, "end_s": 2.0, "category": "Motion", "box": [0.1, 0.1, 0.4, 0.4]}
    return {**base, **kw}


def artifact(**kw):
    base = {"categories": ["Motion"], "start_s": 1.2, "end_s": 1.4, "boxes": [[1.3, 0.1, 0.1, 0.4, 0.4]]}
    return {**base, **kw}


class ReplyTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.raw = Path(tmp.name)
        self.folder = self.raw / "native__vendor__model"
        self.folder.mkdir()

    def write(self, clip, rec):
        text = rec if isinstance(rec, str) else json.dumps(rec)
        (self.folder / f"{clip}.run1.json").write_text(text)

    def state(self, clip):
        return geneva.read_reply(APPROACH, clip, self.raw)

    def test_missing_reply_is_reported(self):
        self.assertEqual(self.state("a"), ("missing", None))

    def test_corrupt_file_is_a_failure(self):
        self.write("a", "{not json")
        self.assertEqual(self.state("a"), ("failed", None))

    def test_empty_file_is_a_failure(self):
        self.write("a", "")
        self.assertEqual(self.state("a"), ("failed", None))

    def test_recorded_error_is_a_failure(self):
        self.write("a", {"text": OK, "error": "HTTP 500"})
        self.assertEqual(self.state("a"), ("failed", None))

    def test_empty_reply_is_a_failure(self):
        self.write("a", {"text": "", "error": None})
        self.assertEqual(self.state("a"), ("failed", None))

    def test_prose_reply_is_a_failure(self):
        self.write("a", {"text": "Looks fine to me.", "error": None})
        self.assertEqual(self.state("a"), ("failed", None))

    def test_real_empty_findings_are_kept(self):
        self.write("a", {"text": OK, "error": None})
        self.assertEqual(self.state("a"), ("ok", []))

    def test_failed_and_noted_clips_leave_the_denominator(self):
        flagged = {"text": json.dumps({"findings": [finding()]}), "error": None, "cost": 0.01}
        quiet = {"text": OK, "error": None, "cost": 0.01}
        replies = {
            "a": {"text": "garbage", "error": None},
            "b": flagged,
            "c": quiet,
            "d": quiet,
            "e": flagged,
        }
        groups = {"a": "unannotated", "b": "annotated", "c": "unannotated", "d": "annotated", "e": "noted"}
        for clip, rec in replies.items():
            self.write(clip, rec)
        clips = [{"clip": c, "group": g, "generator": "sora", "seconds": 5.0} for c, g in groups.items()]
        artifacts = {"a": [], "b": [artifact()], "c": [], "d": [artifact()], "e": []}
        result = geneva.score_approach(APPROACH, clips, artifacts, self.raw)
        self.assertEqual(result["replies"], {"ok": 4, "failed": 1, "missing": 0})
        self.assertEqual((result["flagged_unannotated"]["k"], result["flagged_unannotated"]["n"]), (0, 1))
        self.assertEqual((result["flagged_annotated"]["k"], result["flagged_annotated"]["n"]), (1, 2))
        self.assertEqual(result["usd"], 0.04)


class MatchTest(unittest.TestCase):
    def matched(self, f, a):
        return geneva.match(geneva.usable(f), a)

    def test_full_match(self):
        self.assertTrue(self.matched(finding(), artifact())["full"])

    def test_label_categories_match_prompt_spelling(self):
        result = self.matched(
            finding(category="Shape/Form/Geometry"), artifact(categories=["Shape, Form, Geometry"])
        )
        self.assertTrue(result["category"])

    def test_time_tolerance_edges(self):
        self.assertTrue(self.matched(finding(start_s=1.8, end_s=2.0), artifact())["time"])
        self.assertFalse(self.matched(finding(start_s=2.0, end_s=3.0), artifact())["time"])

    def test_box_outside_the_time_window_does_not_count(self):
        late = artifact(boxes=[[4.0, 0.1, 0.1, 0.4, 0.4]])
        self.assertFalse(self.matched(finding(), late)["box"])

    def test_box_below_minimum_iou(self):
        far = finding(box=[0.45, 0.45, 0.4, 0.4])
        self.assertFalse(self.matched(far, artifact())["box"])

    def test_malformed_findings_are_not_usable(self):
        for bad in (
            finding(category="Vibes"),
            finding(box=[0.1, 0.1, 0.0, 0.4]),
            finding(box="center"),
            finding(box=[0.1, 0.1, 0.4]),
            finding(start_s="soon"),
        ):
            self.assertIsNone(geneva.usable(bad))

    def test_malformed_finding_matches_nothing(self):
        self.assertFalse(any(geneva.score_clip([finding(box=None)], [artifact()]).values()))


class LocationTest(unittest.TestCase):
    """Two clips whose artifacts sit in opposite corners, so a match on one can't be luck on the other."""

    ARTIFACTS = {"a": [artifact()], "b": [artifact(boxes=[[1.3, 0.6, 0.6, 0.3, 0.3]])]}

    def score(self, findings):
        rows = [{"clip": c, "generator": "sora", "findings": f} for c, f in findings.items()]
        return geneva.above_chance(rows, self.ARTIFACTS, random.Random(1))

    def test_findings_that_fit_only_their_own_clip(self):
        result = self.score({"a": [finding()], "b": [finding(box=[0.6, 0.6, 0.3, 0.3])]})
        self.assertEqual((result["chance"]["full"], result["location"]["value"]), (0.0, 1.0))

    def test_a_model_that_reports_everything_everywhere_scores_zero(self):
        both = [finding(), finding(box=[0.6, 0.6, 0.3, 0.3])]
        result = self.score({"a": both, "b": both})
        self.assertEqual((result["chance"]["full"], result["location"]["value"]), (1.0, 0.0))

    def test_chance_needs_another_clip_from_the_same_generator(self):
        rows = [
            {"clip": "a", "generator": "sora", "findings": [finding()]},
            {"clip": "b", "generator": "vc2", "findings": []},
        ]
        with self.assertRaises(SystemExit):
            geneva.above_chance(rows, self.ARTIFACTS, random.Random(1))


class DiscriminationTest(unittest.TestCase):
    def test_flagging_everything_scores_zero(self):
        result = geneva.discrimination([True] * 10, [True] * 5, random.Random(1))
        self.assertEqual(result["value"], 0.0)

    def test_empty_group_has_no_score(self):
        self.assertIsNone(geneva.discrimination([], [True], random.Random(1))["value"])


class LabelsTest(unittest.TestCase):
    def load(self, *rows):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "labels.json"
            path.write_text(json.dumps(rows))
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            with mock.patch.object(pick_clips, "LABELS_SHA256", digest):
                return pick_clips.load_labels(path)

    def row(self, labels):
        return {"videoID": "sora/1.mp4", "annotation": "[]", "labels": labels, "videoRating": "7",
                "videoWidth": "640", "videoHeight": "360"}  # fmt: skip

    def test_a_note_naming_a_defect_takes_an_unboxed_clip_out_of_its_group(self):
        item = {
            "clip": "a",
            "video_id": "sora/1.mp4",
            "group": "unannotated",
            "generator": "sora",
            "seconds": 5,
        }
        for category, group in (
            ("Motion", "noted"),
            ("Other", "unannotated"),
            (pick_clips.SEMANTIC, "unannotated"),
        ):
            with self.subTest(category):
                note = json.dumps([{"categories": [category], "text": "the arm bends backward"}])
                videos, _ = self.load(self.row(note))
                [clip], _ = geneva.checked_clips({"clips": [item]}, videos)
                self.assertEqual(clip["group"], group)

    def test_unreadable_notes_are_counted_and_not_taken_for_an_empty_note(self):
        videos, counts = self.load(self.row("{not json"))
        self.assertEqual((videos, counts["unparsable_annotation"]), ({}, 1))

    def test_changed_labels_file_stops_the_score(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "labels.json"
            path.write_text("[]")
            with self.assertRaises(SystemExit):
                pick_clips.load_labels(path)

    def test_clip_that_no_longer_fits_its_group_stops_the_score(self):
        item = {
            "clip": "a",
            "video_id": "sora/1.mp4",
            "group": "unannotated",
            "generator": "sora",
            "seconds": 5.0,
        }
        with self.assertRaises(SystemExit):
            geneva.checked_clips({"clips": [item]}, {"sora/1.mp4": {"artifacts": [artifact()], "noted": []}})
        with self.assertRaises(SystemExit):
            geneva.checked_clips({"clips": [item]}, {})


if __name__ == "__main__":
    unittest.main()
