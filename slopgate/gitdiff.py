"""Which files and lines a PR changed.

Checks only report on lines the PR added or modified, so a repo with existing
debt can adopt slop-gate without fixing everything first.
"""

from __future__ import annotations

import re
import subprocess
from collections.abc import Callable
from pathlib import Path

# None means "the whole file is in scope" (new binary file, or --all mode).
ChangedLines = dict[str, set[int] | None]

_HUNK = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@")


def _git(repo: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", "-c", "core.quotePath=false", *args],
        cwd=repo,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed: {result.stderr.strip()}")
    return result.stdout


def _unquote(path: str) -> str:
    # git still C-quotes paths with control characters or quotes.
    if path.startswith('"') and path.endswith('"'):
        return path[1:-1].encode("latin-1").decode("unicode_escape").encode("latin-1").decode("utf-8")
    return path


def parse_unified_diff(diff: str) -> ChangedLines:
    changed: ChangedLines = {}
    current: str | None = None
    for line in diff.splitlines():
        if line.startswith("+++ "):
            target = line[4:]
            current = None if target == "/dev/null" else _unquote(target)[2:]  # strip "b/"
            if current is not None:
                changed.setdefault(current, set())
        elif line.startswith("Binary files ") and " and b/" in line:
            path = line.split(" and b/", 1)[1].rsplit(" differ", 1)[0]
            changed[_unquote(path)] = None
        elif current is not None and (m := _HUNK.match(line)):
            start, count = int(m.group(1)), int(m.group(2) or 1)
            lines = changed[current]
            if lines is not None:
                lines.update(range(start, start + count))
    # Pure deletions and renames without edits leave empty sets; drop them.
    return {p: ls for p, ls in changed.items() if ls is None or ls}


def require_checked_out(repo: Path, head: str) -> None:
    """Stop when `head` is not the commit in the working tree.

    The checks read files from disk, so a run with another commit checked out
    would report on the wrong version of every changed file.
    """
    try:
        want = _git(repo, "rev-parse", "--verify", "--quiet", f"{head}^{{commit}}").strip()
    except RuntimeError:
        raise SystemExit(
            f"--head {head} is not a commit in {repo}. Fetch it, or pass a SHA or branch name."
        ) from None
    have = _git(repo, "rev-parse", "HEAD").strip()
    if want != have:
        raise SystemExit(
            f"--head {head} is {want[:7]}, but the working tree has {have[:7]} checked out. "
            f"The checks read files from disk: run `git checkout {head}` first."
        )


def changed_lines(repo: Path, base: str, head: str) -> ChangedLines:
    merge_base = _git(repo, "merge-base", base, head).strip()
    diff = _git(
        repo,
        "diff",
        "--unified=0",
        "--no-color",
        "--no-ext-diff",
        "--find-renames",
        "--diff-filter=ACMR",
        merge_base,
        head,
    )
    return parse_unified_diff(diff)


def numbered_patch(repo: Path, base: str, head: str, skip: Callable[[str], bool]) -> str:
    """The change as a patch whose kept and added lines carry their line number in `head`.

    A reader who has to point at a line should not have to count down from the
    hunk header to find its number. Files `skip` names are left out.
    """
    merge_base = _git(repo, "merge-base", base, head).strip()
    diff = _git(repo, "diff", "--no-color", "--no-ext-diff", "--find-renames", merge_base, head)
    out: list[str] = []
    for part in re.split(r"^(?=diff --git )", diff, flags=re.MULTILINE):
        # Only the header: a removed line that starts with "-- " looks the same as a file name.
        header = part.split("\n@@ ", 1)[0]
        names = re.findall(r"^(?:---|\+\+\+) (.+)$", header, flags=re.MULTILINE)
        paths = [_unquote(n)[2:] for n in names if n != "/dev/null"]
        if not paths or any(skip(p) for p in paths):
            continue
        out.append(f"=== {paths[-1]}" + (" (deleted)" if names[1:] == ["/dev/null"] else ""))
        n = 0
        for line in part.split("\n"):
            if m := _HUNK.match(line):
                n = int(m.group(1))
                out.append("...")
            elif n and line[:1] in ("+", " "):
                out.append(f"{line[0]} {n}: {line[1:]}")
                n += 1
            elif n and line[:1] == "-":
                out.append(f"- {line[1:]}")
    return "\n".join(out)


def all_files(repo: Path) -> ChangedLines:
    return {p: None for p in _git(repo, "ls-files", "-z").split("\0") if p}


def commit_messages(repo: Path, base: str, head: str) -> list[tuple[str, str]]:
    merge_base = _git(repo, "merge-base", base, head).strip()
    raw = _git(repo, "log", "--format=%H%x00%B%x1e", f"{merge_base}..{head}")
    out = []
    for record in raw.split("\x1e"):
        record = record.strip("\n")
        if record:
            sha, _, body = record.partition("\0")
            out.append((sha, body))
    return out


def in_scope(changed: ChangedLines, path: str, line: int | None) -> bool:
    lines = changed.get(path, set())
    if lines is None:
        return True
    return line is not None and line in lines
