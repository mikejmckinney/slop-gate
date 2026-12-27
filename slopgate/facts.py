"""Whether a readme still says what the code does.

Two passes, both advisory. On a pull request one model call gets the document
and the diff and lists the statements that are wrong with that change made,
which is how a readme goes wrong: the code moves and the sentence stays. For a
whole repository the model first picks the statements worth checking, the code
that settles each is looked up here, and the model rules on what it is shown.

Either way a finding has to quote the document and point at a line of code, and
both are looked up before it is reported. One that quotes something the document
does not say, or points at a line that is not there, is dropped and counted.
"""

from __future__ import annotations

import json
import re
import subprocess
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path, PurePosixPath

from .judge import DEFAULT_EFFORT, _call, _short
from .paths import repo_file

DEFAULT_MODELS = ["anthropic/claude-opus-5.6"]
# Characters. A 4,000-line readme is about 235,000, and a model that takes a
# million tokens has room for both.
MAX_DOC = 400_000
MAX_DIFF = 300_000
MAX_CLAIMS = 60
CLAIMS_PER_CALL = 6
MAX_EVIDENCE = 16_000
MAX_FILE = 60_000
# A document repeats a claim and never settles one.
PROSE = {".md", ".mdx", ".rst"}
NOT_CODE = PROSE | {".svg", ".lock"}
TIMEOUT_S = 900

SYSTEM = (
    "You check whether a project's documentation matches its code. You report only what the code in "
    "front of you contradicts. Reply with JSON only."
)

CHANGE_PROMPT = """A pull request changes the code of this project. List the statements in the document \
that are false once the change is made, whether the change made them false or they already were and the \
diff shows it. Look at defaults, counts, limits, names, key bindings, lists of modes or endpoints, and \
what a feature does.

Leave out: statements about the past ("until December it was ..."), opinions, measurements of speed or \
cost, statements the diff says nothing about, and things the document merely does not mention yet.

For each: "line" (the document's line number), "quote" (the false words, copied exactly from that line \
or the lines after it, 25 words at most), "evidence" (path:line of the code that contradicts it, from \
the new side of the diff), and "now" (one sentence: what is true). An empty list is the usual answer.

JSON: {"findings": [{"line": 1, "quote": "", "evidence": "path:1", "now": ""}]}"""

CLAIMS_PROMPT = """List up to %d statements in this document that are most worth checking against the \
repository: counts, limits, durations, defaults, key bindings, lists of modes, what a feature does, what \
a named function or file does. Prefer specific numbers and behavior. Skip history, measurements of speed \
or cost, opinions, and facts about other products. Spread them over the whole document.

For each: "line", "quote" (the statement's own words, copied exactly, 25 words at most), and "patterns" \
(2 to 5 case-insensitive regular expressions that find the code that settles it: identifiers and likely \
constant names, not prose).

JSON: {"findings": [{"line": 1, "quote": "", "patterns": [""]}]}"""

RULING_PROMPT = """Rule on each statement from the document: "true", "false" or "unclear". Say false \
only when code shown here contradicts it, and give the path:line that does. What is not shown is \
unclear, not false. For unclear, name up to 3 files under "files" that would settle it, if you can tell \
from what is shown.

JSON: {"findings": [{"statement": 0, "ruling": "", "evidence": "path:1", "now": "", "files": []}]}"""


def parse(text: str) -> dict:
    text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.MULTILINE).strip()
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise ValueError("no JSON object in reply")
    data = json.loads(text[start : end + 1])
    if not isinstance(data.get("findings"), list) or not all(isinstance(f, dict) for f in data["findings"]):
        raise ValueError("reply has no findings list")
    return data


def _numbered(text: str) -> str:
    return "\n".join(f"{n}: {line}" for n, line in enumerate(text.split("\n"), 1))


def _words(text: str) -> str:
    """Text without what Markdown and line breaks add, to compare a quote with its source."""
    return " ".join(re.sub(r"[|>#]", " ", re.sub(r"[*_`]", "", text)).split()).casefold()


def find_quote(lines: list[str], line: object, quote: object) -> int | None:
    """The line `quote` starts on, looking around where the model said it was."""
    if not isinstance(quote, str) or not _words(quote):
        return None
    want = _words(quote)
    said = line if isinstance(line, int) else 1
    for n in sorted(range(1, len(lines) + 1), key=lambda n: abs(n - said)):
        if want in _words(" ".join(lines[n - 1 : n + 3])) and want not in _words(" ".join(lines[n : n + 3])):
            return n
    return None


def find_evidence(repo: Path, cited: object) -> str | None:
    """`cited` as path:line when that line exists in the repository, else None. A document is not evidence."""
    m = re.match(r"`?([^\s:`]+):(\d+)", cited) if isinstance(cited, str) else None
    if not m or PurePosixPath(m[1]).suffix.lower() in PROSE or not repo_file(repo, m[1]):
        return None
    text = (repo / m[1]).read_text(encoding="utf-8", errors="replace")
    return f"{m[1]}:{m[2]}" if 1 <= int(m[2]) <= text.count("\n") + 1 else None


def _span(lines: list[str], line: int, quote: str) -> tuple[int, int]:
    """Where a quote found on `line` starts and ends, counted in the document's own words."""
    start = _words(" ".join(lines)).find(_words(quote), len(_words(" ".join(lines[: line - 1]))))
    return start, start + len(_words(quote))


def _checked(repo: Path, lines: list[str], found: list[dict]) -> tuple[list[dict], int]:
    """The findings whose quote and evidence are really there, and how many were not."""
    kept = []
    for f in found:
        line, evidence = (
            find_quote(lines, f.get("line"), f.get("quote")),
            find_evidence(repo, f.get("evidence")),
        )
        if line and evidence:
            kept.append(
                {
                    "line": line,
                    "quote": f["quote"],
                    "evidence": evidence,
                    "now": str(f.get("now", "")),
                    "span": _span(lines, line, f["quote"]),
                }
            )
    return sorted(kept, key=lambda f: f["line"]), len(found) - len(kept)


def _tracked(repo: Path) -> list[str]:
    out = subprocess.run(["git", "ls-files", "-z"], cwd=repo, capture_output=True, text=True, check=True)
    return [p for p in out.stdout.split("\0") if p and repo_file(repo, p)]


def docs_in(repo: Path, globs: list[str]) -> list[str]:
    if not globs:
        return []
    return [p for p in _tracked(repo) if any(PurePosixPath(p).full_match(g) for g in globs)]


def _env_file(name: str) -> bool:
    """.env, .envrc, .ENV.local, prod.env and prod.env.local, but not env.ts."""
    name = name.lower()
    return name.startswith(".env") or "env" in name.split(".")[1:]


def code_in(repo: Path, excluded: Callable[[str], bool]) -> set[str]:
    """The files a whole-document check may send to the model: tracked, not excluded, and not prose or data.

    The model names files it wants to see. Anything else in the checkout, such as
    an untracked .env or .git/config, must stay out of its reach.
    """
    return {
        p
        for p in _tracked(repo)
        if not excluded(p)
        and PurePosixPath(p).suffix.lower() not in NOT_CODE
        and PurePosixPath(p).name != "package-lock.json"
        and not _env_file(PurePosixPath(p).name)
    }


def change_review(
    repo: Path, doc: str, diff: str, models: list[str], effort: str = DEFAULT_EFFORT, call=_call
) -> dict:
    """What the change in `diff` leaves false in `doc`, by every model."""
    text = (repo / doc).read_text(encoding="utf-8", errors="replace")
    content = [
        {"type": "text", "text": f"{CHANGE_PROMPT}\n\n# The document: {doc}\n\n{_numbered(text[:MAX_DOC])}"},
        {"type": "text", "text": f"# The pull request's diff\n\n{diff[:MAX_DIFF]}"},
    ]
    result = {"doc": doc, "rows": [], "errors": [], "cost": 0.0, "dropped": 0}
    result["cut"] = [
        n for n, long in (("document", len(text) > MAX_DOC), ("diff", len(diff) > MAX_DIFF)) if long
    ]
    with ThreadPoolExecutor(max_workers=4) as pool:
        jobs = {m: pool.submit(call, m, SYSTEM, content, parse, TIMEOUT_S, effort) for m in models}
    for m, job in jobs.items():
        try:
            reply = job.result()
        except Exception as exc:  # noqa: BLE001 - one model's outage is reported, not fatal
            result["errors"].append(f"{m}: {exc}")
            continue
        result["cost"] += reply.get("cost") or 0
        if reply.get("error"):
            result["errors"].append(f"{m}: {reply['error']}")
            continue
        rows, dropped = _checked(repo, text.split("\n"), reply["findings"])
        result["dropped"] += dropped
        for row in rows:
            # Two models rarely quote a statement at the same length, so quotes that share words of
            # the document are one finding. Neighbouring ones are not, nor are two from one model.
            start, end = row["span"]
            same = next(
                (
                    r
                    for r in result["rows"]
                    if m not in r["models"] and r["span"][0] < end and start < r["span"][1]
                ),
                None,
            )
            if same:
                same["models"].append(m)
            else:
                result["rows"].append({**row, "models": [m]})
    result["rows"].sort(key=lambda r: r["line"])
    return result


def _evidence(repo: Path, patterns: list, code: set[str]) -> str:
    """What the files in `code` say about each pattern, with a few lines around every hit."""
    git = ["git", "--literal-pathspecs", "grep", "-i", "-I", "-E"]
    out = []
    for pattern in [p for p in patterns if isinstance(p, str) and p.strip()][:5]:

        def grep(*args: str) -> subprocess.CompletedProcess:
            return subprocess.run(
                [*git, *args], cwd=repo, capture_output=True, text=True, errors="replace", check=False
            )

        names = grep("-l", "-z", "-e", pattern)
        # Six hits of nine lines from each fill the 90 lines below long before 40 files do.
        files = [f for f in names.stdout.split("\0") if f in code][:40]
        if names.returncode > 1:
            # 1 is "no match"; anything else is a pattern git can't read, which the model should hear about.
            lines = ["(not a valid pattern)"]
        elif files:
            lines = grep("-n", "-m", "6", "-C", "4", "-e", pattern, "--", *files).stdout.split("\n")[:90]
        else:
            lines = []
        out.append(f"### {pattern}\n" + "\n".join(line[:220] for line in lines))
    return "\n".join(out)[:MAX_EVIDENCE]


def _statements(items: list[tuple[int, dict]], shown: dict[int, str]) -> list[dict]:
    text = "\n\n".join(
        f'## Statement {n} (line {c["line"]}): "{c["quote"]}"\nThe code found for it:\n{shown[n]}'
        for n, c in items
    )
    return [{"type": "text", "text": f"{RULING_PROMPT}\n\n{text}"}]


def document_review(
    repo: Path,
    doc: str,
    model: str,
    excluded: Callable[[str], bool],
    limit: int = MAX_CLAIMS,
    effort: str = DEFAULT_EFFORT,
    call=_call,
) -> dict:
    """Pick statements out of the whole of `doc`, look each up in the code, and rule on them."""
    text = (repo / doc).read_text(encoding="utf-8", errors="replace")
    lines = text.split("\n")
    result = {"doc": doc, "rows": [], "errors": [], "cost": 0.0, "dropped": 0, "true": 0, "unclear": []}

    def ask(content: list) -> list[dict]:
        try:
            reply = call(model, SYSTEM, content, parse, TIMEOUT_S, effort)
        except Exception as exc:  # noqa: BLE001 - reported; the other batches still count
            result["errors"].append(f"{model}: {exc}")
            return []
        result["cost"] += reply.get("cost") or 0
        if reply.get("error"):
            result["errors"].append(f"{model}: {reply['error']}")
            return []
        return reply["findings"]

    picked = ask([{"type": "text", "text": f"{CLAIMS_PROMPT % limit}\n\n{_numbered(text[:MAX_DOC])}"}])
    claims = []
    for c in picked[:limit]:
        line = find_quote(lines, c.get("line"), c.get("quote"))
        if line and isinstance(c.get("patterns"), list):
            claims.append({"line": line, "quote": c["quote"], "patterns": c["patterns"]})
        else:
            result["dropped"] += 1

    code = code_in(repo, excluded)

    def rule(batch: list[tuple[int, dict]]) -> None:
        shown = {n: _evidence(repo, c["patterns"], code) for n, c in batch}
        rulings = {f.get("statement"): f for f in ask(_statements(batch, shown))}
        # A search shows the lines around a name, and what settles a statement is often further down the file.
        again = []
        for n, c in batch:
            wanted = rulings.get(n, {}).get("files") or []
            files = [f for f in wanted[:3] if isinstance(f, str) and f in code]
            if rulings.get(n, {}).get("ruling") == "unclear" and files:
                parts = [
                    f"=== {f}\n{_numbered((repo / f).read_text(errors='replace'))[:MAX_FILE]}" for f in files
                ]
                shown[n] = "\n".join(parts)
                again.append((n, c))
        for item in again:
            rulings.update({f.get("statement"): f for f in ask(_statements([item], shown))})
        for n, c in batch:
            f = rulings.get(n, {})
            evidence = find_evidence(repo, f.get("evidence"))
            if f.get("ruling") == "true":
                result["true"] += 1
            elif f.get("ruling") == "false" and evidence:
                result["rows"].append(
                    {
                        "line": c["line"],
                        "quote": c["quote"],
                        "evidence": evidence,
                        "now": str(f.get("now", "")),
                        "models": [model],
                    }
                )
            else:
                result["unclear"].append(c["line"])

    numbered = list(enumerate(claims))
    with ThreadPoolExecutor(max_workers=6) as pool:
        list(
            pool.map(
                rule, [numbered[i : i + CLAIMS_PER_CALL] for i in range(0, len(numbered), CLAIMS_PER_CALL)]
            )
        )
    result["rows"].sort(key=lambda r: r["line"])
    result["unclear"].sort()
    return result


def _cell(text: str) -> str:
    return " ".join(text.replace("|", "\\|").split())


def report(results: list[dict], models: list[str], whole: bool = False) -> str:
    """Markdown for the PR comment, or for the terminal when the `whole` document was read."""
    names = ", ".join(f"`{_short(m)}`" for m in models)
    scope = "Statements picked from the whole document" if whole else "What this change leaves false in"
    lines = ["## Readme check (advisory)" if len(results) == 1 else "## Documentation check (advisory)", ""]
    for r in results:
        said = f"{len(r['rows'])} statement(s) look false." if r["rows"] else "Nothing found."
        if r["errors"] and not r["rows"]:
            said = "No findings, but the check did not finish."
        lines += [f"{scope} `{r['doc']}`, by {names}. {said} Cost ${r['cost']:.3f}.", ""]
        if whole:
            text = f"{r['true']} matched the code."
            if r["unclear"]:
                where = ", ".join(map(str, r["unclear"]))
                text += f" The code shown did not settle {len(r['unclear'])}, on lines {where}."
            lines += [text, ""]
        if r["rows"]:
            lines += ["| Line | The document says | The code | Where | Raised by |", "|---|---|---|---|---|"]
            for row in r["rows"]:
                everyone = len(row["models"]) == len(models) > 1
                who = "all" if everyone else ", ".join(map(_short, row["models"]))
                cells = (row["line"], _cell(row["quote"]), _cell(row["now"]), f"`{row['evidence']}`", who)
                lines.append(f"| {' | '.join(map(str, cells))} |")
            lines.append("")
        if r["dropped"]:
            gone = "the words or the line of code they gave could not be found"
            lines += [f"{r['dropped']} more were left out: {gone}.", ""]
        for part in r.get("cut", []):
            lines += [f"The {part} was too long to send whole, so only its start was compared.", ""]
        lines += [f"⚠️ Check failed: {e[:300]}\n" for e in r["errors"]]
    lines.append("A model wrote this from the code it was shown. Open the line before changing anything.")
    return "\n".join(lines) + "\n"
