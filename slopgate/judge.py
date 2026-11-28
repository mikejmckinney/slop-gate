"""Vision-model review of images against the imagegen antipattern rubric.

Advisory only: model output varies between runs, so it never blocks a PR.
The bakeoff in bakeoff/judge/ picks the model and measures how often it is
right.
"""

from __future__ import annotations

import base64
import io
import json
import os
import re
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path, PurePosixPath

from PIL import Image

from .paths import repo_file

API = "https://openrouter.ai/api/v1/chat/completions"

CATEGORIES = {
    "hands-limbs": "Extra, missing, or fused fingers; impossible joints; limbs that can't connect as shown.",
    "face": (
        "Teeth merging into lips; eyes, eyelids, or pupils that don't agree on "
        "a gaze; features at different scales."
    ),
    "mismatched-pair": (
        "Paired items (eyes, earrings, lenses, gloves, boots, collars) that should match but don't."
    ),
    "contact-weight": (
        "Fingers passing through objects, feet or objects floating, heavy "
        "things with no support, missing contact shadows."
    ),
    "merged-objects": (
        "Separate objects melting into each other with no boundary (fabric into wood, strap into hair)."
    ),
    "construction": "Hinges, buckles, latches, straps, or controls that could not work as drawn.",
    "perspective": "Rigid parts that imply different viewpoints; stairs or windows that don't line up.",
    "lighting": (
        "Shadows or highlights that contradict the light sources, including the lighting the spec asks for."
    ),
    "reflection": "Reflections that show different features, pose, or placement than the reflected object.",
    "lettering": (
        "Near-readable or invented text, garbled signs, labels, or signatures; "
        "any text where the spec forbids text."
    ),
    "count-repetition": (
        "Wrong number of items versus the spec; regular parts that change shape or count; cloned details."
    ),
    "attribute-leak": "One subject inheriting another subject's colors, clothing, or gear.",
    "invented-details": (
        "Convincing but wrong real-world details: a landmark, uniform, insignia, instrument, or diagram "
        "drawn differently from the real thing the spec names."
    ),
    "spec-mismatch": "Anything else the image does differently from the spec it was generated from.",
}

# The "generic or overprocessed look" rows of the imagegen antipattern table.
# They are weaker cues and often deliberate, so a finding in one of these is
# always advisory, whatever the model called it (parse() enforces that).
LOOK = {
    "waxy-skin": "Skin or surfaces smoothed to wax where the intended realism needs variation.",
    "one-finish": "Cloth, rubber, stone, and metal sharing one glossy highlight.",
    "detail-soup": "Texture that resolves into meaningless grooves, ornaments, or tangled marks.",
    "cinematic-default": "Rim light, fog, sparks, bloom, or shallow focus the spec did not ask for.",
    "oversaturated": "Competing bright colors, crushed shadows, glow everywhere.",
    "no-focal-point": (
        "Background as sharp and contrasty as the subject, or smeared; nowhere for the eye to rest."
    ),
    "dead-center": (
        "Subject centered and symmetric, facing camera, nothing cropped, with no reason in the spec."
    ),
    "no-empty-space": "Poster or UI art filled edge to edge, with competing type and styles.",
    "mixed-medium": "Painterly areas meeting photographic or plastic ones with no design reason.",
    "style-average": "The glossy, semi-realistic house look where the spec names a medium or style.",
    "same-faces": "A cast with near-identical features, proportions, expressions, or silhouettes.",
    "empty-staging": (
        "A polished subject posing with nothing happening; eyes on nothing; blank faces in a busy scene."
    ),
}

# The "consistency between images" rows: these need more than one image, so
# they are judged on a set (review_set), never on a single image.
CONSISTENCY = {
    "identity-drift": (
        "A character or object whose face, costume, proportions, or signature features change between images."
    ),
    "view-mismatch": (
        "Front, side, and back views that describe different objects: parts move, resize, or reattach."
    ),
    "frame-flicker": (
        "Features, accessories, or shading that change between animation frames independently of the motion."
    ),
    "pixel-drift": "Pixel art whose grid size, palette, or outline weight changes between images of one set.",
}

RUBRIC = """You review generated game art for production defects before it ships.

You get one image and the spec it was generated from. Report only defects you can
point to in the image. Exaggerated proportions, toy-like shapes, and painterly
style are deliberate when the spec asks for them; they are not defects.

Categories (use these ids):
{categories}

Look (use these ids too, always with severity "advisory"): a generic or
overprocessed look. These are often deliberate. Report one only when the spec
does not ask for it and you can point to where it shows.
{look}

Severity:
- "blocking": a reviewer would reject the asset for it (wrong finger count, text
  on a sign that must be blank, a floating character, a broken hinge, a count
  that contradicts the spec).
- "advisory": real but minor, or you are less than sure.

Reply with JSON only, no prose before or after:
{{"findings": [{{"category": "<id>", "severity": "blocking|advisory",
"where": "<part of the image>", "evidence": "<what you see, one sentence>"}}],
"verdict": "pass|fail"}}
"verdict" is "fail" if and only if at least one finding is blocking. An image
with no defects gets {{"findings": [], "verdict": "pass"}}."""


def rubric() -> str:
    cats = "\n".join(f"- {k}: {v}" for k, v in CATEGORIES.items())
    look = "\n".join(f"- {k}: {v}" for k, v in LOOK.items())
    return RUBRIC.format(categories=cats, look=look)


def encode_image(path: str, max_side: int = 1024) -> str:
    with Image.open(path) as im:
        im = im.convert("RGB")
        im.thumbnail((max_side, max_side))
        buf = io.BytesIO()
        im.save(buf, format="JPEG", quality=90)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def parse(text: str) -> dict:
    """Pull the JSON object out of a reply; raise ValueError when there is none."""
    text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.MULTILINE).strip()
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise ValueError("no JSON object in reply")
    data = json.loads(text[start : end + 1])
    findings = data.get("findings")
    if not isinstance(findings, list):
        raise ValueError("reply has no findings list")
    for f in findings:
        known = CATEGORIES.keys() | LOOK.keys()
        if f.get("category") not in known or f.get("severity") not in ("blocking", "advisory"):
            raise ValueError(f"bad finding: {f}")
        if f["category"] in LOOK:
            f["severity"] = "advisory"
    data["verdict"] = "fail" if any(f["severity"] == "blocking" for f in findings) else "pass"
    return data


def review(model: str, image_path: str, spec: str, timeout: int = 180) -> dict:
    """One review call. Returns parsed findings plus cost, latency, and raw text."""
    body = {
        "model": model,
        "temperature": 0,
        "max_tokens": 4000,
        "messages": [
            {"role": "system", "content": rubric()},
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": f"Spec the image was generated from:\n{spec}"},
                    {"type": "image_url", "image_url": {"url": encode_image(image_path)}},
                ],
            },
        ],
    }
    req = urllib.request.Request(
        API,
        data=json.dumps(body).encode(),
        headers={
            "Authorization": f"Bearer {os.environ['OPENROUTER_API_KEY']}",
            "Content-Type": "application/json",
        },
    )
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            data = json.load(r)
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"{model}: HTTP {exc.code} {exc.read()[:300]!r}") from exc
    seconds = time.time() - t0
    text = (data["choices"][0]["message"].get("content") or "").strip()
    usage = data.get("usage") or {}
    result = {"seconds": round(seconds, 1), "cost": usage.get("cost"), "raw": text, "error": None}
    try:
        result.update(parse(text))
    except (ValueError, json.JSONDecodeError) as exc:
        result.update({"findings": [], "verdict": "invalid", "error": str(exc)})
    return result


# ------------------------------------------------------------------ sets

SET_RUBRIC = """You review a set of generated game-art images that are meant to show the same
thing: one character or object across scenes, views, or animation frames. The
images are numbered in the order given. Report only differences you can point
to in two named images. A change the spec asks for (a pose, an expression, a
different scene) is not a defect.

Categories (use these ids):
{categories}

Severity:
- "blocking": a reviewer would send the set back (a visor that becomes two eyes,
  a backpack mount that moves between views).
- "advisory": real but minor, or you are less than sure.

Reply with JSON only, no prose before or after:
{{"findings": [{{"category": "<id>", "severity": "blocking|advisory",
"images": [<number>, <number>], "evidence": "<what differs, one sentence>"}}],
"verdict": "pass|fail"}}
"verdict" is "fail" if and only if at least one finding is blocking. A
consistent set gets {{"findings": [], "verdict": "pass"}}."""

MAX_SET_IMAGES = 8
DEFAULT_MAX_SETS = 5


def set_rubric() -> str:
    return SET_RUBRIC.format(categories="\n".join(f"- {k}: {v}" for k, v in CONSISTENCY.items()))


def parse_set(text: str, count: int) -> dict:
    """Findings for a set of `count` images; each must name two or more of them."""
    text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.MULTILINE).strip()
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise ValueError("no JSON object in reply")
    data = json.loads(text[start : end + 1])
    findings = data.get("findings")
    if not isinstance(findings, list):
        raise ValueError("reply has no findings list")
    for f in findings:
        imgs = f.get("images")
        ok = (
            isinstance(imgs, list)
            and len(set(imgs)) >= 2
            and all(isinstance(i, int) and not isinstance(i, bool) and 1 <= i <= count for i in imgs)
        )
        if (
            f.get("category") not in CONSISTENCY
            or f.get("severity") not in ("blocking", "advisory")
            or not ok
        ):
            raise ValueError(f"bad finding: {f}")
    data["verdict"] = "fail" if any(f["severity"] == "blocking" for f in findings) else "pass"
    return data


def review_set(model: str, image_paths: list[str], spec: str, timeout: int = 240) -> dict:
    """One call with every image of a set. Same result shape as review()."""
    content = [
        {
            "type": "text",
            "text": f"Spec the set was generated from:\n{spec}\n\n"
            f"{len(image_paths)} images follow, numbered from 1.",
        }
    ]
    for n, path in enumerate(image_paths, 1):
        content.append({"type": "text", "text": f"Image {n}:"})
        content.append({"type": "image_url", "image_url": {"url": encode_image(path)}})
    body = {
        "model": model,
        "temperature": 0,
        "max_tokens": 4000,
        "messages": [{"role": "system", "content": set_rubric()}, {"role": "user", "content": content}],
    }
    req = urllib.request.Request(
        API,
        data=json.dumps(body).encode(),
        headers={
            "Authorization": f"Bearer {os.environ['OPENROUTER_API_KEY']}",
            "Content-Type": "application/json",
        },
    )
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            data = json.load(r)
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"{model}: HTTP {exc.code} {exc.read()[:300]!r}") from exc
    text = (data["choices"][0]["message"].get("content") or "").strip()
    result = {
        "seconds": round(time.time() - t0, 1),
        "cost": (data.get("usage") or {}).get("cost"),
        "raw": text,
        "error": None,
    }
    try:
        result.update(parse_set(text, len(image_paths)))
    except (ValueError, json.JSONDecodeError) as exc:
        result.update({"findings": [], "verdict": "invalid", "error": str(exc)})
    return result


def group_sets(
    images: list[tuple[str, str, str]], set_of: dict[str, str]
) -> dict[str, list[tuple[str, str, str]]]:
    """Changed images by the manifest `set` their rule names. A set needs two or more."""
    groups: dict[str, list[tuple[str, str, str]]] = {}
    for item in images:
        name = set_of.get(item[0])
        if name:
            groups.setdefault(name, []).append(item)
    return {name: items for name, items in groups.items() if len(items) >= 2}


def run_sets(
    repo, groups: dict[str, list[tuple[str, str, str]]], models: list[str], review_fn=None
) -> list[dict]:
    """Review each set with every model. The first MAX_SET_IMAGES images of a set are sent."""
    review_fn = review_fn or review_set
    out = []
    with ThreadPoolExecutor(max_workers=4) as pool:
        jobs = {}
        for name, items in groups.items():
            sent = items[:MAX_SET_IMAGES]
            for m in models:
                jobs[(name, m)] = pool.submit(
                    review_fn, m, [str(Path(repo) / rel) for rel, _, _ in sent], sent[0][1]
                )
        for name, items in groups.items():
            sent = [rel for rel, _, _ in items[:MAX_SET_IMAGES]]
            rows, errors, cost = [], [], 0.0
            for m in models:
                try:
                    r = jobs[(name, m)].result()
                except Exception as exc:  # noqa: BLE001 - one model's outage is reported, not fatal
                    errors.append(f"{m}: {exc}")
                    continue
                if r.get("error"):
                    errors.append(f"{m}: {r['error']}")
                    continue
                cost += r.get("cost") or 0
                rows += [{**f, "model": m} for f in r["findings"]]
            out.append(
                {
                    "set": name,
                    "images": sent,
                    "left_out": len(items) - len(sent),
                    "rows": rows,
                    "errors": errors,
                    "cost": cost,
                }
            )
    return out


def report_sets(results: list[dict], models: list[str], skipped: int) -> str:
    if not results:
        return ""
    cost = sum(r["cost"] for r in results)
    lines = [
        "## slop-judge: consistency across a set (advisory)",
        "",
        f"Compared {len(results)} set(s) of changed images with "
        f"{', '.join(f'`{_short(m)}`' for m in models)}. "
        f"Cost ${cost:.3f}."
        + (f" {skipped} more set(s) were skipped by the `max_sets` limit." if skipped else ""),
    ]
    for r in results:
        lines += ["", f"### set `{r['set']}`", ""]
        lines += [f"{n}. `{rel}`" for n, rel in enumerate(r["images"], 1)]
        if r["left_out"]:
            lines.append(
                f"\n_{r['left_out']} more image(s) in this set were not sent "
                f"(at most {MAX_SET_IMAGES} per set)._"
            )
        if r["rows"]:
            lines += ["", "| | Category | Images | Raised by | What differs |", "|---|---|---|---|---|"]
            order = {"blocking": 0, "advisory": 1}
            for row in sorted(r["rows"], key=lambda x: order[x["severity"]]):
                icon = "🔶" if row["severity"] == "blocking" else "▫️"
                text = str(row.get("evidence", "")).replace("|", "\\|").replace("\n", " ")
                lines.append(
                    f"| {icon} | `{row['category']}` | {', '.join(map(str, row['images']))} "
                    f"| {_short(row['model'])} | {text} |"
                )
        elif not r["errors"]:
            lines.append("\nNo differences found.")
        for e in r["errors"]:
            lines.append(f"\n⚠️ Review failed: {e[:300]}")
    return "\n".join(lines) + "\n"


# ------------------------------------------------------------------ PR job

# Chosen by the 2026-10-27 bakeoff (bakeoff/judge/README.md): Gemini covers
# anatomy, contact, and counting; Opus covers conformance to the spec.
DEFAULT_MODELS = ["anthropic/claude-opus-5.5", "google/gemini-4-argon"]
DEFAULT_MAX_IMAGES = 20
NO_SPEC = (
    "No spec was provided. Judge only defects that are wrong in any style: contradictions "
    "within the image itself."
)


def find_spec(repo, rel: str, rule: dict) -> tuple[str, str]:
    """The text the image was generated from, and where it came from.

    A sidecar `<name>.prompt.txt` next to the image wins (the Bomberguy9
    convention), then a `spec` on the matching media manifest rule.
    """
    p = PurePosixPath(rel)
    for sidecar in (p.with_suffix(".prompt.txt"), p.with_suffix(p.suffix + ".prompt.txt")):
        if path := repo_file(Path(repo), sidecar):
            return path.read_text(encoding="utf-8").strip(), str(sidecar)
    if rule.get("spec"):
        return str(rule["spec"]).strip(), "manifest"
    return NO_SPEC, "none"


def merge(results: dict[str, dict]) -> list[dict]:
    """Combine per-model findings. Same category from several models is one row."""
    rows: dict[tuple[str, str], dict] = {}
    for model, r in results.items():
        for f in r.get("findings", []):
            key = (f["category"], f["severity"])
            row = rows.setdefault(
                key,
                {
                    "category": f["category"],
                    "severity": f["severity"],
                    "models": [],
                    "where": f.get("where", ""),
                    "evidence": f.get("evidence", ""),
                },
            )
            if model not in row["models"]:
                row["models"].append(model)
    order = {"blocking": 0, "advisory": 1}
    return sorted(rows.values(), key=lambda r: (order[r["severity"]], -len(r["models"]), r["category"]))


def run(repo, images: list[tuple[str, str, str]], models: list[str], review_fn=None) -> list[dict]:
    """Review each (path, spec, spec_source) with every model in parallel."""
    review_fn = review_fn or review
    jobs = {}
    with ThreadPoolExecutor(max_workers=8) as pool:
        for rel, spec, _ in images:
            for m in models:
                jobs[(rel, m)] = pool.submit(review_fn, m, str(Path(repo) / rel), spec)
    out = []
    for rel, _, source in images:
        per_model, errors, cost = {}, [], 0.0
        for m in models:
            try:
                r = jobs[(rel, m)].result()
            except Exception as exc:  # noqa: BLE001 - one model's outage is reported, not fatal
                errors.append(f"{m}: {exc}")
                continue
            if r.get("error"):
                errors.append(f"{m}: {r['error']}")
                continue
            per_model[m] = r
            cost += r.get("cost") or 0
        out.append(
            {
                "path": rel,
                "spec_source": source,
                "rows": merge(per_model),
                "errors": errors,
                "cost": cost,
                "models_ok": list(per_model),
            }
        )
    return out


def _short(model: str) -> str:
    return model.split("/", 1)[-1]


MARKER = "<!-- slop-judge-report -->"


def report(results: list[dict], models: list[str], skipped: int) -> str:
    marker = MARKER
    flagged = [r for r in results if any(row["severity"] == "blocking" for row in r["rows"])]
    cost = sum(r["cost"] for r in results)
    lines = [
        marker,
        "## slop-judge: vision review (advisory)",
        "",
        f"Reviewed {len(results)} changed image(s) with {', '.join(f'`{_short(m)}`' for m in models)}; "
        f"{len(flagged)} have likely defects. Cost ${cost:.3f}."
        + (f" {skipped} more image(s) were skipped by the `max_images` limit." if skipped else ""),
        "",
        "This review never blocks the merge. Models disagree with each other and with themselves "
        "between runs, so treat a finding from one model as a pointer to look, and one both models "
        "raise as likely real.",
    ]
    for r in results:
        if not r["rows"] and not r["errors"]:
            continue
        lines += ["", f"### `{r['path']}`", ""]
        if r["spec_source"] == "none":
            lines.append(
                "_No spec found (add a `.prompt.txt` sidecar or a manifest `spec`), so only "
                "internal contradictions were checked._\n"
            )
        if r["rows"]:
            lines += ["| | Category | Raised by | What the model saw |", "|---|---|---|---|"]
            for row in r["rows"]:
                icon = "🔶" if row["severity"] == "blocking" else "▫️"
                who = (
                    "both" if len(row["models"]) == len(models) > 1 else ", ".join(map(_short, row["models"]))
                )
                text = f"{row['where']}: {row['evidence']}".replace("|", "\\|").replace("\n", " ")
                lines.append(f"| {icon} | `{row['category']}` | {who} | {text} |")
        for e in r["errors"]:
            lines.append(f"\n⚠️ Review failed: {e[:300]}")
    clean = len([r for r in results if not r["rows"] and not r["errors"]])
    if clean:
        lines += ["", f"{clean} image(s) had no findings."]
    return "\n".join(lines) + "\n"
