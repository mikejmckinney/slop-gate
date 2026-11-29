"""Draws a sheet of 30 postmark stamps, the way the sheets in sources/ were made.

b3-sheet30-firm-a/b (cities, 2026-11-21 UTC) and regions30-a/b (regions, the
same day) are this prompt, drawn twice each by openai/gpt-image-2.6-sunburst
through OpenRouter at 5:4 and "high" quality: 1536 x 1232 pixels, about $0.057
and 40 seconds a sheet. "firm" names the version of the prompt that says the
sheet is plain white paper at its start and again at its end; the 30-stamp
sheet drawn about half an hour earlier without those sentences came back on a
dark background. "a" and "b" are two draws of the same prompt.

The subjects are subjects-landmarks.json (cities: CONTROL then EXTRA) and
subjects-regions.json. Each subject was named by Claude, not left to the image
model; see this folder's README.

usage: OPENROUTER_API_KEY=... python bakeoff/judge/sheets/draw.py cities|regions OUT.png
"""

import base64
import json
import os
import sys
import urllib.request
from pathlib import Path

HERE = Path(__file__).parent
MODEL = "openai/gpt-image-2.6-sunburst"

STYLE = (
    "single-colour rubber-stamp ink illustration in pure black on a pure white background. "
    "Bold simple linework like a postmark vignette, slightly uneven ink texture, "
    "roughly circular composition with empty margin all around. "
    "No text, no letters, no numbers, no logos, no signs, no border ring, no other colours."
)
WHITE = (
    "The whole sheet is plain bright white paper (#FFFFFF) from edge to edge, "
    "and every vignette is printed on it in solid black ink. "
    "No grey, dark, tinted, textured or shaded background anywhere, "
    "and no grey tones in the drawings: only black ink on white."
)


def subjects(which: str) -> list[tuple[str, str]]:
    if which == "cities":
        s = json.loads((HERE / "subjects-landmarks.json").read_text())
        return [tuple(x) for x in s["CONTROL"] + s["EXTRA"]]
    return [tuple(x) for x in json.loads((HERE / "subjects-regions.json").read_text())]


def prompt(items: list[tuple[str, str]], cols: int = 6) -> str:
    rows = len(items) // cols
    cells = "; ".join(f"{i + 1}. {s} ({p})" for i, (p, s) in enumerate(items))
    return (
        f"{WHITE} A sheet of exactly {len(items)} separate stamp vignettes "
        f"in a grid of {cols} columns by {rows} rows, each in its own cell "
        "with wide white gutters between cells, read left to right, top row first. "
        f"Each vignette is a {STYLE} "
        "Each shows exactly the subject listed for its cell, drawn accurately as it really looks. "
        f"Cells: {cells}. {WHITE}"
    )


def draw(text: str, out: Path) -> dict:
    body = json.dumps(
        {"model": MODEL, "prompt": text, "aspect_ratio": "5:4", "quality": "high", "output_format": "png"}
    ).encode()
    req = urllib.request.Request(
        "https://openrouter.ai/api/v1/images",
        data=body,
        headers={
            "Authorization": "Bearer " + os.environ["OPENROUTER_API_KEY"],
            "Content-Type": "application/json",
        },
        method="POST",
    )
    answer = json.loads(urllib.request.urlopen(req, timeout=400).read().decode())
    out.write_bytes(base64.b64decode(answer["data"][0]["b64_json"]))
    return {"out": str(out), "cost": (answer.get("usage") or {}).get("cost")}


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in ("cities", "regions"):
        sys.exit(__doc__)
    print(draw(prompt(subjects(sys.argv[1])), Path(sys.argv[2])))
