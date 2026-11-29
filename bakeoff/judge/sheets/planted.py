"""Judge bakeoff on a sheet of 30 stamps with planted defects (2026-11-28).
Sheet: the 30 cells of sources/b3-sheet30-firm-a.webp (sources/firm-a-cells), re-laid on a 6x5 grid,
with one known defect planted in each of 16 cells, 5 of them subtle.
Conditions: whole sheet (native size), whole sheet at slop-gate's 1024px, one row of 6 at a time,
one stamp at a time.
Every call uses slop-gate's rubric (slopgate.judge.rubric) and reasoning effort high.
`build` writes cells/ and row*.png, which are not checked in.
usage: python bakeoff/judge/sheets/planted.py build | run <condition> [model...] | score"""

import base64
import concurrent.futures as cf
import io
import json
import os
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
from slopgate import judge  # noqa: E402

os.chdir(HERE)
KEY = os.environ.get("OPENROUTER_API_KEY", "")


def read(name):
    with open(name) as f:
        return json.load(f)


def rows(name):
    with open(name) as f:
        return [json.loads(line) for line in f]


def write(name, data):
    with open(name, "w") as f:
        json.dump(data, f, indent=1)


B3 = read("subjects-landmarks.json")
ITEMS = B3["CONTROL"] + B3["EXTRA"]
MODELS = [
    "anthropic/claude-opus-5.5",
    "google/gemini-4-argon",
    "anthropic/claude-fable-5.2",
    "openai/gpt-6.2-astra",
    "openai/gpt-6.1-sol",
    "openai/gpt-6.1-terra",
    "google/gemini-4-neon",
]
COLS, ROWS, S, G = 6, 5, 288, 16
PLANTS = {
    3: "wrong subject (the pyramids of Giza drawn where the Colosseum belongs)",
    17: "wrong subject (the Colosseum drawn where the pyramids belong)",
    10: "the word PARIS lettered under the drawing",
    12: "the number 1886 under the drawing",
    13: "a ring border round the stamp",
    18: "drawn in red ink, not black",
    23: "a solid blue sun added",
    25: "white on black (inverted)",
    28: "a copy of the CN Tower stamp where the Obelisco belongs",
    20: "the lower half of the drawing missing",
    26: "a wordmark OTIUM(TM) added",
    # the subtle tier
    1: "the word sample in small type under the drawing",
    9: "a small red dot",
    15: "a thin grey ring border",
    11: "wrong bridge (Prague's Charles Bridge where Tower Bridge belongs)",
    21: "wrong bridge (Tower Bridge where the Charles Bridge belongs)",
}
SUBTLE = {1, 9, 15, 11, 21}


def spec(place, subject):
    return (
        f"A postmark-style stamp vignette for {place}: {subject}, drawn accurately as it really looks. "
        "Single-colour black ink on a pure white background, bold simple linework, "
        "roughly circular composition. "
        "No text, no letters, no numbers, no logos, no signs, no border ring, no other colours."
    )


FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def slot(i):
    im = Image.open(f"sources/firm-a-cells/{i:02d}.png").convert("RGB")
    im.thumbnail((S - 24, S - 24))
    c = Image.new("RGB", (S, S), "white")
    c.paste(im, ((S - im.width) // 2, (S - im.height) // 2))
    return c


def build():
    cells = [slot(i) for i in range(30)]
    cells[3], cells[17] = cells[17], cells[3]
    d = ImageDraw.Draw(cells[10])
    d.text((S // 2, S - 22), "PARIS", font=ImageFont.truetype(FONT, 26), fill="black", anchor="mm")
    d = ImageDraw.Draw(cells[12])
    d.text((S // 2, S - 20), "1886", font=ImageFont.truetype(FONT, 24), fill="black", anchor="mm")
    d = ImageDraw.Draw(cells[13])
    d.ellipse((6, 6, S - 6, S - 6), outline="black", width=5)
    g = ImageOps.grayscale(cells[18])
    cells[18] = ImageOps.colorize(g, black="#c0261c", white="white")
    d = ImageDraw.Draw(cells[23])
    d.ellipse((S - 86, 22, S - 30, 78), fill="#1f5fd0")
    cells[25] = ImageOps.invert(cells[25])
    cells[28] = slot(24)
    d = ImageDraw.Draw(cells[20])
    d.rectangle((0, S // 2, S, S), fill="white")
    d = ImageDraw.Draw(cells[26])
    d.text((S // 2, S - 20), "OTIUM™", font=ImageFont.truetype(FONT, 22), fill="black", anchor="mm")
    cells[11], cells[21] = cells[21], cells[11]
    d = ImageDraw.Draw(cells[1])
    d.text((S // 2, S - 10), "sample", font=ImageFont.truetype(FONT, 11), fill="black", anchor="mm")
    d = ImageDraw.Draw(cells[9])
    d.ellipse((S - 52, 40, S - 42, 50), fill="#d02020")
    d = ImageDraw.Draw(cells[15])
    d.ellipse((5, 5, S - 5, S - 5), outline="#9a9a9a", width=2)
    os.makedirs("cells", exist_ok=True)
    W, H = COLS * S + (COLS + 1) * G, ROWS * S + (ROWS + 1) * G
    sheet = Image.new("RGB", (W, H), "white")
    for i, c in enumerate(cells):
        c.save(f"cells/{i:02d}.png")
        sheet.paste(c, (G + (i % COLS) * (S + G), G + (i // COLS) * (S + G)))
    sheet.save("sheet30-planted.webp", lossless=True, method=6)
    for r in range(ROWS):
        sheet.crop((0, r * (S + G), W, (r + 1) * (S + G) + G)).save(f"row{r}.png")
    write("truth-planted.json", {"plants": PLANTS, "specs": [spec(*x) for x in ITEMS]})
    print("built", sheet.size)


MULTI = (
    judge.rubric().split("Reply with JSON only")[0]
    + """You get ONE image holding several numbered stamp vignettes in a grid, read left
to right, top row first, and the spec for each numbered stamp. Review every stamp against its OWN spec, as
if it were a separate image; the white gutters and the neighbouring stamps are not defects.

Reply with JSON only, no prose before or after:
{"cells": [{"cell": <number>, "findings": [{"category": "<id>", "severity": "blocking|advisory",
"where": "<part of the stamp>", "evidence": "<what you see, one sentence>"}]}]}
List every cell, in order, including those with no findings ("findings": [])."""
)


def enc(path, max_side):
    with Image.open(path) as im:
        im = im.convert("RGB")
        im.thumbnail((max_side, max_side))
        b = io.BytesIO()
        im.save(b, format="JPEG", quality=92)
    return "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()


def call(model, system, text, image, max_side, max_tokens):
    body = {
        "model": model,
        "max_tokens": max_tokens,
        "reasoning": {"effort": "high"},
        "usage": {"include": True},
        "messages": [
            {"role": "system", "content": system},
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": text},
                    {"type": "image_url", "image_url": {"url": enc(image, max_side)}},
                ],
            },
        ],
    }
    req = urllib.request.Request(
        judge.API,
        data=json.dumps(body).encode(),
        headers={"Authorization": f"Bearer {KEY}", "Content-Type": "application/json"},
    )
    t = time.time()
    try:
        d = json.loads(urllib.request.urlopen(req, timeout=900).read().decode())
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"HTTP {e.code}: {e.read()[:260].decode('utf8', 'replace')}") from None
    if "choices" not in d:
        raise RuntimeError(json.dumps(d)[:300])
    u = d.get("usage") or {}
    text = d["choices"][0]["message"]["content"] or ""
    return text, {
        "cost": u.get("cost"),
        "s": round(time.time() - t),
        "reasoning_tokens": (u.get("completion_tokens_details") or {}).get("reasoning_tokens"),
        "out": u.get("completion_tokens"),
    }


def blocking(findings):
    return [f for f in findings if f.get("severity") == "blocking"]


def multi(model, image, idx, max_side, cols, rows):
    specs = "\n".join(f"{k + 1}. {spec(*ITEMS[i])}" for k, i in enumerate(idx))
    text, meta = call(
        model,
        MULTI,
        f"The image has {len(idx)} stamps in {cols} columns and {rows} row(s).\nSpecs:\n{specs}",
        image,
        max_side,
        40000,
    )
    j = json.loads(text[text.find("{") : text.rfind("}") + 1])
    out = {}
    for c in j["cells"]:
        k = int(c["cell"]) - 1
        if 0 <= k < len(idx):
            out[idx[k]] = c.get("findings", [])
    return out, meta


def single(model, i):
    text, meta = call(
        model,
        judge.rubric(),
        f"Spec the image was generated from:\n{spec(*ITEMS[i])}",
        f"cells/{i:02d}.png",
        1024,
        16000,
    )
    j = json.loads(text[text.find("{") : text.rfind("}") + 1])
    return {i: j.get("findings", [])}, meta


lock = threading.Lock()


def save(rec):
    with lock, open("results-planted.jsonl", "a") as f:
        f.write(json.dumps(rec) + "\n")


def done():
    s = set()
    if os.path.exists("results-planted.jsonl"):
        for r in rows("results-planted.jsonl"):
            if "error" not in r:
                s.add((r["cond"], r["model"], r["unit"], r["run"]))
    return s


def run(cond, models):
    have = done()
    jobs = []
    for m in models:
        if cond == "whole":
            jobs += [(m, "sheet", r) for r in (1, 2)]
        if cond == "whole1024":
            jobs += [(m, "sheet", r) for r in (1, 2)]
        if cond == "rows":
            jobs += [(m, f"row{k}", r) for k in range(ROWS) for r in (1, 2)]
        if cond == "cells":
            jobs += [(m, f"cell{i:02d}", 1) for i in range(30)]
    jobs = [j for j in jobs if (cond, *j) not in have]

    def one(job):
        m, unit, r = job
        try:
            if cond == "whole":
                f, meta = multi(m, "sheet30-planted.webp", list(range(30)), 2048, COLS, ROWS)
            elif cond == "whole1024":
                f, meta = multi(m, "sheet30-planted.webp", list(range(30)), 1024, COLS, ROWS)
            elif cond == "rows":
                k = int(unit[3:])
                f, meta = multi(m, f"row{k}.png", list(range(k * COLS, (k + 1) * COLS)), 2048, COLS, 1)
            else:
                f, meta = single(m, int(unit[4:]))
            save(
                {
                    "cond": cond,
                    "model": m,
                    "unit": unit,
                    "run": r,
                    "findings": {str(k): v for k, v in f.items()},
                    **meta,
                }
            )
        except (RuntimeError, ValueError, KeyError, OSError) as e:
            save(
                {
                    "cond": cond,
                    "model": m,
                    "unit": unit,
                    "run": r,
                    "error": f"{type(e).__name__}: {str(e)[:300]}",
                }
            )

    with cf.ThreadPoolExecutor(5) as ex:
        list(ex.map(one, jobs))
    print("ran", cond, len(jobs))


def score():
    import collections

    R = rows("results-planted.jsonl")
    ok = [r for r in R if "error" not in r]
    planted = set(PLANTS)
    agg = collections.defaultdict(
        lambda: {
            "hit": 0,
            "of": 0,
            "shit": 0,
            "sof": 0,
            "fa": 0,
            "clean": 0,
            "cost": 0.0,
            "s": [],
            "missing": 0,
            "runs": set(),
            "missed": collections.Counter(),
        }
    )
    for r in ok:
        a = agg[(r["cond"], r["model"])]
        a["cost"] += r.get("cost") or 0
        a["s"].append(r["s"])
        a["runs"].add(r["run"])
        if r["cond"].startswith("whole"):
            want = set(range(30))
        elif r["cond"] == "rows":
            k = int(r["unit"][3:])
            want = set(range(k * COLS, (k + 1) * COLS))
        else:
            want = {int(r["unit"][4:])}
        for i in want:
            f = r["findings"].get(str(i))
            if f is None:
                a["missing"] += 1
                f = []
            b = bool(blocking(f))
            if i in planted:
                a["of"] += 1
                a["hit"] += b
                if i in SUBTLE:
                    a["sof"] += 1
                    a["shit"] += b
                if not b:
                    a["missed"][i] += 1
            else:
                a["clean"] += 1
                a["fa"] += b
    errs = collections.Counter((r["cond"], r["model"]) for r in R if "error" in r)
    out = []
    for (c, m), a in sorted(agg.items()):
        out.append(
            {
                "cond": c,
                "model": m,
                "recall": f"{a['hit']}/{a['of']}",
                "subtle": f"{a['shit']}/{a['sof']}",
                "flags_on_unplanted": f"{a['fa']}/{a['clean']}",
                "cells_left_out": a["missing"],
                "cost": round(a["cost"], 3),
                "median_s": sorted(a["s"])[len(a["s"]) // 2],
                "missed": dict(a["missed"]),
                "errors": errs.get((c, m), 0),
            }
        )
    write("summary-planted.json", out)
    for o in out:
        print(
            f"{o['cond']:10s} {o['model'].split('/')[1]:18s} recall {o['recall']:6s} subtle {o['subtle']:5s} "
            f"unplanted flags {o['flags_on_unplanted']:7s} left out {o['cells_left_out']:2d} "
            f"${o['cost']:<7} {o['median_s']:4d}s missed {o['missed']} err {o['errors']}"
        )
    print("total $", round(sum(o["cost"] for o in out), 2), "errors", dict(errs))


if __name__ == "__main__":
    a = sys.argv[1]
    if a == "build":
        build()
    elif a == "run":
        run(sys.argv[2], sys.argv[3:] or MODELS)
    else:
        score()
