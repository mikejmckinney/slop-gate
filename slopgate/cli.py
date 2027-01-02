"""Command line entry point: `python -m slopgate check|judge|film|facts|media-init`.

Footer stripping has its own entry point, `python -m slopgate.footers`, so it
runs without the image and audio dependencies.
"""

from __future__ import annotations

import argparse
import os
import sys
import tempfile
from pathlib import Path, PurePosixPath

from . import code, config, facts, film, gitdiff, judge, listen, media, media_init, prose, prtext
from .findings import Finding, annotations, apply_overrides, exit_code, markdown_report, to_json
from .paths import repo_file


def run_check(args: argparse.Namespace) -> int:
    repo = Path(args.repo).resolve()
    cfg = config.load(repo)
    if args.all:
        changed = gitdiff.all_files(repo)
    else:
        if not (args.base and args.head):
            raise SystemExit("--base and --head are required unless --all is given")
        gitdiff.require_checked_out(repo, args.head)
        changed = gitdiff.changed_lines(repo, args.base, args.head)
    only = set(args.only.split(",")) if args.only else None

    def enabled(name: str) -> bool:
        return cfg.checks.get(name, True) and (only is None or name in only)

    findings: list[Finding] = []
    checked: dict[str, int] = {}
    if enabled("prose"):
        found, checked["prose files"] = prose.check(repo, changed, cfg.vale_config, cfg.excluded)
        findings += found
    if enabled("code"):
        found, checked["text files for hidden characters"] = code.scan_files(repo, changed, cfg.excluded)
        findings += found
        found, checked["Python files"] = code.ruff_check(
            repo, changed, cfg.excluded, cfg.ruff_format, cfg.ruff_select, cfg.ruff_format_scope
        )
        findings += found
        found, checked["JS/TS files"] = code.biome_check(repo, changed, cfg.excluded, cfg.biome_config)
        findings += found
    if enabled("media"):
        found, checked["media files"] = media.check(repo, changed, cfg.excluded, cfg.media)
        findings += found
    if enabled("pr_text"):
        if args.pr_body_file or args.pr_title:
            body = Path(args.pr_body_file).read_text(encoding="utf-8") if args.pr_body_file else ""
            findings += prtext.check_pr(cfg.vale_config, args.pr_title or "", body)
            checked["PR description"] = 1
        if args.base and args.head and not args.all:
            commits = gitdiff.commit_messages(repo, args.base, args.head)
            findings += prtext.check_commits(cfg.vale_config, commits, cfg.commit_trailers)
            checked["commits"] = len(commits)

    findings = apply_overrides(findings, cfg.overrides)
    report = markdown_report(findings, checked, args.head or "")
    if args.report_md:
        Path(args.report_md).write_text(report, encoding="utf-8")
    if args.report_json:
        Path(args.report_json).write_text(to_json(findings), encoding="utf-8")
    if args.github:
        print(annotations(findings))
    else:
        print(report)
    errors = sum(f.severity == "error" for f in findings)
    print(f"slop-gate: {errors} blocking, {len(findings) - errors} advisory", file=sys.stderr)
    return exit_code(findings)


def run_judge(args: argparse.Namespace) -> int:
    """Advisory model review of changed images and audio, and of the documents a change can make false.

    Exits 0 unless it cannot run.
    """
    repo = Path(args.repo).resolve()
    cfg = config.load(repo)
    if not os.environ.get("OPENROUTER_API_KEY"):
        raise RuntimeError("OPENROUTER_API_KEY is not set; add it as a repository secret")
    gitdiff.require_checked_out(repo, args.head)
    changed = gitdiff.changed_lines(repo, args.base, args.head)
    models = args.models.split(",") if args.models else cfg.judge.get("models", judge.DEFAULT_MODELS)
    limit = (
        args.max_images
        if args.max_images is not None
        else cfg.judge.get("max_images", judge.DEFAULT_MAX_IMAGES)
    )
    effort = cfg.judge.get("reasoning_effort", judge.DEFAULT_EFFORT)
    # Every changed image in path order; `grid` is set when its manifest rule calls it a sheet.
    images, audio = [], []
    set_of: dict[str, str] = {}
    for rel in sorted(changed):
        ext = PurePosixPath(rel).suffix.lower()
        if ext not in media.IMAGE_EXTS | media.AUDIO_EXTS or cfg.excluded(rel) or not repo_file(repo, rel):
            continue
        rule = media.rules_for(rel, cfg.media)
        if rule.get("skip"):
            continue
        if ext in media.IMAGE_EXTS:
            spec, source = judge.find_spec(repo, rel, rule)
            images.append((rel, spec, source, rule.get("sheet")))
            if rule.get("set") and not rule.get("sheet"):
                set_of[rel] = str(rule["set"])
        else:
            audio.append((rel, listen.find_brief(repo, rel, rule)))

    docs = facts.docs_in(repo, cfg.judge.get("docs") or [])
    parts = []
    if images or not (audio or docs):
        skipped = max(0, len(images) - limit)
        kept = images[:limit]
        plain = [(rel, spec, source) for rel, spec, source, grid in kept if not grid]
        sheets = [item for item in kept if item[3]]
        max_cells = cfg.judge.get("max_cells", judge.DEFAULT_MAX_CELLS)
        with tempfile.TemporaryDirectory() as tmp:
            # A sheet is cut into its cells and each cell is reviewed as its own image.
            cells, files = [], {}
            for n, (rel, spec, source, grid) in enumerate(sheets):
                out_dir = Path(tmp) / str(n)
                out_dir.mkdir()
                items, paths = judge.sheet_cells(repo, rel, spec, source, grid, str(out_dir))
                cells += items
                files.update(paths)
            sent = cells[:max_cells]
            results = judge.run(repo, plain + sent, models, files=files, effort=effort)
        parts.append(judge.report(results, models, skipped, len(sheets), len(sent), len(cells) - len(sent)))
        # Images whose manifest rule names a `set` are also compared with each other.
        # Only images inside the `max_images` budget are sent, so a limit of 0 sends nothing.
        groups = judge.group_sets(plain, set_of)
        max_sets = cfg.judge.get("max_sets", judge.DEFAULT_MAX_SETS)
        kept_sets = dict(list(groups.items())[:max_sets])
        sets_text = judge.report_sets(
            judge.run_sets(repo, kept_sets, models, effort=effort), models, len(groups) - len(kept_sets)
        )
        if sets_text:
            parts.append(sets_text)
    if audio:
        audio_models = cfg.judge.get("audio_models", listen.DEFAULT_MODELS)
        max_audio = cfg.judge.get("max_audio", listen.DEFAULT_MAX_AUDIO)
        transcriber = cfg.judge.get("transcribe_model", listen.DEFAULT_TRANSCRIBE_MODEL)
        results = listen.run(repo, audio[:max_audio], audio_models, transcriber, effort)
        if not parts:
            parts.append(judge.MARKER + "\n")
        parts.append(listen.report(results, audio_models, max(0, len(audio) - max_audio)))
    if docs:
        doc_models = cfg.judge.get("docs_models", facts.DEFAULT_MODELS)
        # Drawings, data and lock files are most of a diff's length and settle nothing a document says.
        quiet = lambda p: cfg.excluded(p) or PurePosixPath(p).suffix in (".svg", ".json", ".csv", ".lock")  # noqa: E731
        patch = gitdiff.numbered_patch(repo, args.base, args.head, quiet)
        if not parts:
            parts.append(judge.MARKER + "\n")
        parts.append(
            facts.report([facts.change_review(repo, d, patch, doc_models, effort) for d in docs], doc_models)
        )
    text = "\n".join(parts)
    if args.report_md:
        Path(args.report_md).write_text(text, encoding="utf-8")
    print(text)
    return 0


def run_film(args: argparse.Namespace) -> int:
    """Advisory review of scenes filmed before and after a change. Exits 0 unless it cannot run."""
    if not os.environ.get("OPENROUTER_API_KEY"):
        raise RuntimeError("OPENROUTER_API_KEY is not set; add it as a repository secret")
    brief = Path(args.brief_file).read_text(encoding="utf-8") if args.brief_file else ""
    outcome = film.run(Path(args.dir).resolve(), brief, args.model, args.effort)
    text = film.report(outcome, args.media_url, args.run_url, args.commit)
    if args.report_md:
        Path(args.report_md).write_text(text, encoding="utf-8")
    print(text)
    return 0


def run_facts(args: argparse.Namespace) -> int:
    """Check whole documents against the code. Exits 0 unless it cannot run."""
    repo = Path(args.repo).resolve()
    cfg = config.load(repo)
    if not os.environ.get("OPENROUTER_API_KEY"):
        raise RuntimeError("OPENROUTER_API_KEY is not set")
    docs = facts.docs_in(repo, args.docs or cfg.judge.get("docs") or ["README.md", "readme.md"])
    if not docs:
        raise RuntimeError("no document matches; name one, or set judge.docs in .slop-gate.yml")
    model = args.model or cfg.judge.get("docs_models", facts.DEFAULT_MODELS)[0]
    effort = cfg.judge.get("reasoning_effort", judge.DEFAULT_EFFORT)
    results = [facts.document_review(repo, d, model, cfg.excluded, args.max_claims, effort) for d in docs]
    print(facts.report(results, [model], whole=True))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="slopgate", description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)

    c = sub.add_parser("check", help="lint the lines a PR changed (or the whole repo with --all)")
    c.add_argument("--repo", default=".")
    c.add_argument("--base", help="base commit or ref of the PR")
    c.add_argument("--head", help="head commit or ref of the PR")
    c.add_argument("--all", action="store_true", help="check every tracked file, every line")
    c.add_argument("--only", help="comma list: prose,code,media,pr_text")
    c.add_argument("--pr-title")
    c.add_argument("--pr-body-file")
    c.add_argument("--report-md")
    c.add_argument("--report-json")
    c.add_argument("--github", action="store_true", help="print GitHub annotations instead of Markdown")
    c.set_defaults(func=run_check)

    j = sub.add_parser("judge", help="advisory model review of changed images, audio and documents")
    j.add_argument("--repo", default=".")
    j.add_argument("--base", required=True)
    j.add_argument("--head", required=True)
    j.add_argument("--models", help="comma list of OpenRouter model ids")
    j.add_argument("--max-images", type=int)
    j.add_argument("--report-md")
    j.set_defaults(func=run_judge)

    v = sub.add_parser("film", help="advisory review of scenes filmed before and after a change")
    v.add_argument("dir", help=f"folder with {film.MANIFEST} and the files it names")
    v.add_argument("--brief-file", help="what the author says the change does")
    v.add_argument(
        "--media-url", default="", help="public address of the same folder, for links and pictures"
    )
    v.add_argument(
        "--run-url", default="", help="the run that holds the files, named when there is no media-url"
    )
    v.add_argument("--commit", default="", help="the commit that was filmed, for the report to name")
    v.add_argument("--model", default=film.DEFAULT_MODEL)
    v.add_argument("--effort", default=judge.DEFAULT_EFFORT, choices=judge.EFFORTS)
    v.add_argument("--report-md")
    v.set_defaults(func=run_film)

    f = sub.add_parser("facts", help="advisory check of a whole readme against the code")
    f.add_argument("docs", nargs="*", help="documents or globs (default: judge.docs, else the readme)")
    f.add_argument("--repo", default=".")
    f.add_argument("--model", help="OpenRouter model id")
    f.add_argument("--max-claims", type=int, default=facts.MAX_CLAIMS)
    f.set_defaults(func=run_facts)

    m = sub.add_parser("media-init", help="print a draft media manifest from existing assets")
    m.add_argument("--repo", default=".")
    m.set_defaults(func=lambda a: print(media_init.draft(Path(a.repo).resolve()), end="") or 0)

    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except (RuntimeError, ValueError) as exc:
        # A check that cannot run must fail the job, never pass silently.
        print(f"::error title=slop-gate could not run::{exc}", file=sys.stderr)
        return 2
