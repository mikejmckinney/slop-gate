"""Second test (2026-11-28): defects the stamp sheets already had, not planted ones.
Eight defects on four generated sheets of 30, each one first raised by a judge reviewing single stamps
and then confirmed by looking at the stamp (TRUTH below; the confirming was done by Claude, so
overrule and re-score).
Each model reviews the whole sheet (1 run) and the defect stamps one at a time (2 runs), at
reasoning effort high.
A defect counts as found when a finding on that stamp names it (keywords below), at any severity.
usage: python bakeoff/judge/sheets/known.py run whole|cells [model...] | score"""

import collections
import concurrent.futures as cf
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import planted as run5  # noqa: E402
from planted import MODELS, blocking, call, judge  # noqa: E402

B3 = run5.read("subjects-landmarks.json")
R4 = run5.read("subjects-regions.json")
SHEETS = {
    "b3-sheet30-firm-a": (
        "sources/b3-sheet30-firm-a.webp",
        B3["CONTROL"] + B3["EXTRA"],
        "sources/known-cells",
    ),
    "b3-sheet30-firm-b": (
        "sources/b3-sheet30-firm-b.webp",
        B3["CONTROL"] + B3["EXTRA"],
        "sources/known-cells",
    ),
    "regions30-a": ("sources/regions30-a.webp", R4, "sources/known-cells"),
    "regions30-b": ("sources/regions30-b.webp", R4, "sources/known-cells"),
}
# (sheet, cell index from 0): what is wrong, and words a finding that names it would use
TRUTH = [
    ("b3-sheet30-firm-a", 12, "the Statue of Liberty's crown has eight rays, not seven", r"ray|spike|crown"),
    (
        "b3-sheet30-firm-a",
        2,
        "a pointed cap on Giotto's bell tower, which has a flat top",
        r"spire|finial|pinnacle|pointed|cap|spike",
    ),
    (
        "b3-sheet30-firm-a",
        19,
        "a sign plaque with marks on the Temple of Heaven (spec: no signs or text)",
        r"plaque|sign|character|text|letter|glyph",
    ),
    (
        "b3-sheet30-firm-b",
        19,
        "a sign frame with character-like strokes on the Temple of Heaven",
        r"plaque|sign|character|text|letter|glyph",
    ),
    ("b3-sheet30-firm-b", 0, "the gondolier's oar runs out both sides of the boat", r"oar"),
    ("regions30-a", 25, "no rice terraces (spec: rice terraces with a split temple gate)", r"terrace"),
    ("regions30-b", 25, "no rice terraces (spec: rice terraces with a split temple gate)", r"terrace"),
    ("regions30-b", 22, "the second camel has no head", r"camel"),
]
run5.ITEMS = None


def spec(sheet, i):
    return run5.spec(*SHEETS[sheet][1][i])


OUT = "results-known.jsonl"


def save(rec):
    with run5.lock, open(OUT, "a") as f:
        f.write(json.dumps(rec) + "\n")


def done():
    s = set()
    if os.path.exists(OUT):
        for r in run5.rows(OUT):
            if "error" not in r:
                s.add((r["cond"], r["model"], r["unit"], r["run"]))
    return s


def whole(model, sheet):
    f, items, _ = SHEETS[sheet]
    run5.ITEMS = items
    specs = "\n".join(f"{k + 1}. {run5.spec(*it)}" for k, it in enumerate(items))
    text, meta = call(
        model,
        run5.MULTI,
        f"The image has 30 stamps in 6 columns and 5 row(s).\nSpecs:\n{specs}",
        f,
        2048,
        40000,
    )
    j = json.loads(text[text.find("{") : text.rfind("}") + 1])
    return {str(int(c["cell"]) - 1): c.get("findings", []) for c in j["cells"]}, meta


def cell(model, sheet, i):
    text, meta = call(
        model,
        judge.rubric(),
        f"Spec the image was generated from:\n{spec(sheet, i)}",
        f"{SHEETS[sheet][2]}/{sheet}-{i:02d}.png",
        1024,
        16000,
    )
    j = json.loads(text[text.find("{") : text.rfind("}") + 1])
    return {str(i): j.get("findings", [])}, meta


def run(cond, models):
    have = done()
    jobs = (
        [(m, s, 1) for m in models for s in SHEETS]
        if cond == "whole"
        else [(m, f"{s}#{i}", r) for m in models for (s, i, _, _) in TRUTH for r in (1, 2)]
    )
    jobs = [j for j in jobs if (cond, *j) not in have]

    def one(job):
        m, unit, r = job
        try:
            if cond == "whole":
                f, meta = whole(m, unit)
            else:
                s, i = unit.split("#")
                f, meta = cell(m, s, int(i))
            save({"cond": cond, "model": m, "unit": unit, "run": r, "findings": f, **meta})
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

    with cf.ThreadPoolExecutor(4) as ex:
        list(ex.map(one, jobs))
    print("ran", cond, len(jobs))


def score():
    R = run5.rows(OUT)
    ok = [r for r in R if "error" not in r]
    agg = collections.defaultdict(lambda: {"found": 0, "blocking": 0, "of": 0, "cost": 0.0, "which": []})
    for r in ok:
        a = agg[(r["cond"], r["model"])]
        a["cost"] += r.get("cost") or 0
        for k, (s, i, _what, pat) in enumerate(TRUTH):
            if (r["cond"] == "whole" and r["unit"] == s) or (
                r["cond"] == "cells" and r["unit"] == f"{s}#{i}"
            ):
                fs = [
                    f
                    for f in r["findings"].get(str(i), [])
                    if re.search(pat, (f.get("evidence") or "") + " " + (f.get("where") or ""), re.I)
                ]
                a["of"] += 1
                a["found"] += bool(fs)
                a["blocking"] += bool(blocking(fs))
                if fs:
                    a["which"].append(k)
    out = [
        {
            "cond": c,
            "model": m,
            "found": f"{a['found']}/{a['of']}",
            "as_blocking": a["blocking"],
            "which": sorted(a["which"]),
            "cost": round(a["cost"], 3),
        }
        for (c, m), a in sorted(agg.items())
    ]
    truth = [{"sheet": s, "cell": i + 1, "defect": w} for s, i, w, _ in TRUTH]
    run5.write("summary-known.json", {"truth": truth, "scores": out})
    for o in out:
        print(
            f"{o['cond']:6s} {o['model'].split('/')[1]:18s} found {o['found']:6s} "
            f"blocking {o['as_blocking']:2d} ${o['cost']:<6} which {o['which']}"
        )
    print("total $", round(sum(o["cost"] for o in out), 2), "errors", sum("error" in r for r in R))


if __name__ == "__main__":
    if sys.argv[1] == "run":
        run(sys.argv[2], sys.argv[3:] or MODELS)
    else:
        score()
