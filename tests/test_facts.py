"""Documentation check: what counts as a finding, the two passes and the report. No network."""

import contextlib
import io
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from slopgate import config, facts, gitdiff, judge
from slopgate.cli import main

README = """# Game

A match is **three rounds**, and the
first to two wins.

| Key | Does |
|---|---|
| `Space` | drops a bomb |
"""
NONE = lambda _path: False  # noqa: E731 - nothing excluded
CODE = "export const ROUNDS = 5;\nexport const DROP = 'Space';\n"


def reply(*findings: dict, cost: float = 0.01) -> dict:
    return {"findings": list(findings), "cost": cost, "error": None}


class RepoCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name)
        self.git("init", "-q", "-b", "main")
        (self.repo / "readme.md").write_text(README)
        (self.repo / "rules.ts").write_text(CODE.replace("5", "3"))
        self.commit()

    def git(self, *args: str) -> str:
        who = ["-c", "user.name=t", "-c", "user.email=t@example.com"]
        out = subprocess.run(["git", *who, *args], cwd=self.repo, capture_output=True, text=True, check=True)
        return out.stdout.strip()

    def commit(self) -> str:
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "x")
        return self.git("rev-parse", "HEAD")


class FindTests(RepoCase):
    def test_a_quote_is_found_across_markup_and_line_breaks(self):
        lines = README.split("\n")
        self.assertEqual(facts.find_quote(lines, 3, "three rounds, and the first to two wins"), 3)
        self.assertEqual(facts.find_quote(lines, 40, "Space drops a bomb"), 8)

    def test_a_quote_the_document_does_not_have_is_nothing(self):
        lines = README.split("\n")
        for quote in ("five rounds", "", "**", None, 3):
            self.assertIsNone(facts.find_quote(lines, 3, quote), quote)

    def test_evidence_has_to_be_a_line_that_is_there(self):
        self.assertEqual(facts.find_evidence(self.repo, "`rules.ts:2`"), "rules.ts:2")
        for cited in (
            "readme.md:3",
            "rules.ts:9",
            "gone.ts:1",
            "../rules.ts:1",
            "/etc/passwd:1",
            "rules.ts",
            None,
        ):
            self.assertIsNone(facts.find_evidence(self.repo, cited), cited)


class DiffTests(RepoCase):
    def test_added_lines_carry_their_new_line_numbers_and_quiet_files_are_left_out(self):
        (self.repo / "rules.ts").write_text("// limits\n" + CODE)
        (self.repo / "notes.sql").write_text("-- data.json is loaded first\nselect 1;\n")
        base = self.commit()
        (self.repo / "notes.sql").write_text("select 1;\n")
        (self.repo / "rules.ts").write_text("// limits\n" + CODE.replace("5", "7"))
        (self.repo / "data.json").write_text("[1]\n")
        patch = gitdiff.numbered_patch(self.repo, base, self.commit(), lambda p: p.endswith(".json"))
        self.assertIn("rules.ts", patch)
        self.assertRegex(patch, r"2:?\s*\+?\s*export const ROUNDS = 7")
        self.assertIn("- -- data.json is loaded first", patch)
        self.assertNotIn("=== data.json", patch)


class ChangeTests(RepoCase):
    def review(self, replies: dict) -> dict:
        def call(model, _system, content, _parse, _timeout, _effort):
            self.sent = content
            if isinstance(replies[model], Exception):
                raise replies[model]
            return replies[model]

        return facts.change_review(self.repo, "readme.md", "the diff", list(replies), call=call)

    def test_models_that_agree_share_a_row_and_unfounded_findings_are_counted(self):
        found = {"line": 3, "quote": "three rounds", "evidence": "rules.ts:1", "now": "Five."}
        r = self.review(
            {
                "a/one": reply(found, {**found, "quote": "nine lives"}),
                "a/two": reply({**found, "line": 4}, {**found, "evidence": "rules.ts:700"}),
            }
        )
        self.assertEqual([(row["line"], row["models"]) for row in r["rows"]], [(3, ["a/one", "a/two"])])
        self.assertEqual(r["dropped"], 2)
        self.assertAlmostEqual(r["cost"], 0.02)
        self.assertIn("3: A match is **three rounds**", self.sent[0]["text"])
        self.assertIn("the diff", self.sent[1]["text"])

    def test_two_findings_of_one_model_on_neighbouring_lines_both_stay(self):
        found = {"line": 3, "quote": "three rounds", "evidence": "rules.ts:1", "now": "Five."}
        r = self.review({"a/one": reply(found, {**found, "line": 4, "quote": "first to two wins"})})
        self.assertEqual(
            [(row["line"], row["models"]) for row in r["rows"]], [(3, ["a/one"]), (4, ["a/one"])]
        )

    def test_different_statements_on_neighbouring_lines_are_never_called_agreement(self):
        rounds = {"line": 3, "quote": "three rounds", "evidence": "rules.ts:1", "now": "Five."}
        wins = {"line": 4, "quote": "first to two wins", "evidence": "rules.ts:2", "now": "Three."}
        for second in (reply(), reply(wins)):
            r = self.review({"a/one": reply(rounds, wins), "a/two": second})
            self.assertEqual([row["line"] for row in r["rows"]], [3, 4])
            self.assertEqual(r["rows"][0]["models"], ["a/one"])
        self.assertEqual(r["rows"][1]["models"], ["a/one", "a/two"])
        r = self.review({"a/one": reply(rounds), "a/two": reply(wins)})
        self.assertEqual([row["models"] for row in r["rows"]], [["a/one"], ["a/two"]])
        self.assertNotIn("| all |", facts.report([r], ["a/one", "a/two"]))

    def test_quotes_of_different_length_from_one_statement_are_agreement(self):
        short = {"line": 4, "quote": "first to two wins", "evidence": "rules.ts:1", "now": "Three."}
        r = self.review(
            {"a/one": reply(short), "a/two": reply({**short, "line": 3, "quote": "and the first to two"})}
        )
        self.assertEqual([row["models"] for row in r["rows"]], [["a/one", "a/two"]])

    def test_one_model_failing_does_not_hide_the_other(self):
        found = {"line": 3, "quote": "three rounds", "evidence": "rules.ts:1", "now": "Five | not three."}
        r = self.review({"a/one": RuntimeError("HTTP 500"), "a/two": reply(found)})
        text = facts.report([r], ["a/one", "a/two"])
        self.assertIn("Check failed: a/one: HTTP 500", text)
        self.assertIn(r"| 3 | three rounds | Five \| not three. | `rules.ts:1` | two |", text)

    def test_a_failed_check_never_reads_as_nothing_found(self):
        r = self.review({"a/one": {"findings": [], "cost": 0.0, "error": "no JSON object in reply"}})
        text = facts.report([r], ["a/one"])
        self.assertIn("Check failed", text)
        self.assertNotIn("Nothing found", text)


class DocumentTests(RepoCase):
    def test_a_statement_is_looked_up_and_the_file_it_needs_is_shown(self):
        claims = [
            {"line": 3, "quote": "three rounds", "patterns": ["ROUNDS", "("]},
            {"line": 8, "quote": "drops a bomb", "patterns": ["nothing-has-this"]},
            {"line": 8, "quote": "opens a door", "patterns": ["door"]},
        ]
        asked = []

        def call(_model, _system, content, _parse, _timeout, _effort):
            text = content[0]["text"]
            asked.append(text)
            if len(asked) == 1:
                return reply(*claims)
            if len(asked) == 2:
                return reply(
                    {"statement": 0, "ruling": "false", "evidence": "rules.ts:1", "now": "Three, in code."},
                    {"statement": 1, "ruling": "unclear", "files": ["rules.ts", "../outside.ts"]},
                )
            return reply({"statement": 1, "ruling": "true"})

        r = facts.document_review(self.repo, "readme.md", "a/one", NONE, call=call)
        self.assertEqual([row["line"] for row in r["rows"]], [3])
        self.assertEqual((r["true"], r["unclear"], r["dropped"]), (1, [], 1))
        self.assertIn("export const ROUNDS", asked[1])
        self.assertIn("(not a valid pattern)", asked[1])
        self.assertNotIn("A match is **three", asked[1], "the document is not evidence for itself")
        self.assertIn("=== rules.ts", asked[2])
        self.assertNotIn("outside.ts", asked[2])

    def test_only_tracked_code_that_is_not_excluded_is_ever_sent(self):
        canary = "CANARY_VALUE"
        (self.repo / "private").mkdir()
        env_files = [".env.shared", ".ENV.local", "prod.env", "prod.env.local", "PROD.Env"]
        for name in ("old.env", "private/keys.ts", "notes.md", *env_files):
            (self.repo / name).write_text(f"ROUNDS = '{canary}'\n")
        self.git("add", "private/keys.ts", "notes.md", *env_files)
        self.git("commit", "-q", "-m", "x")
        (self.repo / ".env").write_text(f"ROUNDS={canary}\n")
        self.git("config", "remote.origin.url", canary)
        wanted = [".env", ".git/config", "old.env", "private/keys.ts", "notes.md", *env_files]
        sent = []

        def call(_model, _system, content, _parse, _timeout, _effort):
            sent.append(content[0]["text"])
            if len(sent) == 1:
                claim = {"line": 3, "quote": "three rounds", "patterns": ["ROUNDS", canary]}
                return reply(*[claim] * 4)
            asks = [wanted[n : n + 3] for n in range(0, len(wanted), 3)]
            return reply(*({"statement": n, "ruling": "unclear", "files": f} for n, f in enumerate(asks)))

        excluded = lambda p: p.startswith("private/")  # noqa: E731
        r = facts.document_review(self.repo, "readme.md", "a/one", excluded, call=call)
        self.assertEqual(len(sent), 2, "none of the files it asked for may be sent")
        self.assertIn("export const ROUNDS", sent[1])
        self.assertNotIn(f"'{canary}'", "".join(sent))
        self.assertNotIn(f"={canary}", "".join(sent))
        self.assertEqual(r["unclear"], [3] * 4)

    def test_code_with_env_in_its_name_is_still_code(self):
        for name in ("env.ts", "environment.py", "next-env.d.ts"):
            (self.repo / name).write_text("x\n")
        self.git("add", "-A")
        self.assertLessEqual({"env.ts", "environment.py", "next-env.d.ts"}, facts.code_in(self.repo, NONE))

    def test_a_false_ruling_with_no_line_of_code_is_unclear(self):
        replies = [
            reply({"line": 3, "quote": "three rounds", "patterns": ["ROUNDS"]}),
            reply({"statement": 0, "ruling": "false", "evidence": "rules.ts:99", "now": "Five."}),
        ]
        r = facts.document_review(self.repo, "readme.md", "a/one", NONE, call=lambda *_: replies.pop(0))
        self.assertEqual((r["rows"], r["unclear"]), ([], [3]))
        self.assertIn("did not settle 1, on lines 3", facts.report([r], ["a/one"], whole=True))


class CommandTests(RepoCase):
    def judge(self, settings: str) -> str:
        base = self.git("rev-parse", "HEAD")
        (self.repo / config.CONFIG_NAME).write_text(settings)
        (self.repo / "rules.ts").write_text(CODE)
        head = self.commit()
        out = self.repo / "report.md"
        found = {"line": 3, "quote": "three rounds", "evidence": "rules.ts:1", "now": "Five."}
        with (
            mock.patch.dict("os.environ", {"OPENROUTER_API_KEY": "test"}),
            mock.patch.object(facts.change_review, "__defaults__", ("high", lambda *_: reply(found))),
            contextlib.redirect_stdout(io.StringIO()),
        ):
            args = ["--repo", str(self.repo), "--base", base, "--head", head, "--report-md", str(out)]
            self.assertEqual(main(["judge", *args]), 0)
        return out.read_text()

    def test_a_code_change_alone_gets_the_documents_checked(self):
        text = self.judge("judge:\n  docs: [readme.md]\n")
        self.assertTrue(text.startswith(judge.MARKER))
        self.assertIn("| 3 | three rounds | Five. |", text)
        self.assertNotIn("changed image(s)", text)

    def test_nothing_is_checked_until_a_document_is_named(self):
        self.assertNotIn("Readme check", self.judge("judge: {}\n"))


class SettingsTests(RepoCase):
    def test_docs_are_globs_over_tracked_files(self):
        (self.repo / "docs").mkdir()
        (self.repo / "docs" / "new.md").write_text("x\n")
        self.assertEqual(facts.docs_in(self.repo, ["**/*.md"]), ["readme.md"])
        self.assertEqual(facts.docs_in(self.repo, []), [])

    def test_a_string_where_a_list_belongs_is_refused(self):
        for value in (json.dumps("readme.md"), "[]", "[3]"):
            (self.repo / config.CONFIG_NAME).write_text(f"judge:\n  docs: {value}\n")
            with self.assertRaisesRegex(ValueError, r"judge\.docs must be a list"):
                config.load(self.repo)


if __name__ == "__main__":
    unittest.main()
