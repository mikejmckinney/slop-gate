# Stamp sheets: can a judge review 30 drawings in one image?

Two tests from 2026-11-28 on sheets of 30 postmark-style stamps laid out 6 by 5.
Seven models, every call at reasoning effort high with the judge's own rubric.
They are the reason `slop-judge` cuts a sheet into cells
([`split_sheet`](../../../slopgate/judge.py)) and the source of the current
default models.

## How the sheets were drawn

The four sheets in [`sources/`](sources) come from one prompt, rebuilt by
[`draw.py`](draw.py): 30 subjects in a 6 by 5 grid, black rubber-stamp ink on
white, no text, no border ring. Each was drawn by
`openai/gpt-image-2.6-sunburst` through OpenRouter at 5:4, quality "high"
(1536 x 1232 pixels, about $0.057 and 40 seconds a sheet), on 2026-11-21 UTC.

- **Names:** `b3` is the third stamp bakeoff. **firm** is the version of the
  prompt that says the sheet is plain white paper at its start and again at
  its end; the 30-stamp sheet drawn about half an hour earlier without those
  sentences came back on a dark background. **a** and **b** are two draws of the same prompt.
  `regions30-a` and `-b` are the same prompt with the regions.
- **Subjects:** [`subjects-landmarks.json`](subjects-landmarks.json) (ten
  cities, then twenty well-known ones) and
  [`subjects-regions.json`](subjects-regions.json). Claude named each landmark
  or scene in the prompt. In the first bakeoff the image model chose its own
  and drew the wrong ones for Bend, Eugene, Medellín and Portland. Four of
  the ten cities were checked against a source, and two buildings (Tacoma's
  Museum of Glass, from SAH Archipedia; Eugene's Hayward Field tower, from
  uoregon.edu) are described from it. The other subjects were not checked.

## What the tests found

- **A whole sheet hides defects the same model finds one stamp at a time.** On
  eight defects the sheets already had, the best whole-sheet result was 5 of 8
  and Opus found none. One stamp at a time, five of the seven models found
  10 to 14 of 16 (two runs of eight).
- **Planted defects don't show this.** All seven models flagged all 16 planted
  defects in every layout: whole sheet, whole sheet at 1024 px, one row, one
  stamp. Planted defects (a word under the drawing, red ink, a swapped
  subject) are easier than the ones image models make.
- **Between the pairs the difference is small.** One stamp at a time, Neon with
  Astra found 7 and 8 of 8 across two runs, Opus with Argon found 7 and 7, and
  Argon with Neon found 8 and 7. Neon with Astra costs about $0.076 a stamp
  against $0.027 for Opus with Argon.

## Test 1: planted defects ([`planted.py`](planted.py))

[`sheet30-planted.webp`](sheet30-planted.webp) is the 30 stamps of
[`sources/b3-sheet30-firm-a.webp`](sources/b3-sheet30-firm-a.webp) with one
defect planted in each of 16 cells, 5 of them subtle
([`truth-planted.json`](truth-planted.json)). A planted cell counts as found
when the model raises a blocking finding on it.

Every model found 16 of 16 in every layout (two runs for the sheet and row
layouts, one for single stamps). Blocking findings on the 14 unplanted stamps:

| Model | Whole sheet (28 stamp-runs) | One row (28) | One stamp (14) |
|---|---|---|---|
| `anthropic/claude-fable-5.2` | 0 | 0 | 0 |
| `anthropic/claude-opus-5.5` | 0 | 0 | 0 |
| `google/gemini-4-argon` | 0 | 0 | 0 |
| `google/gemini-4-neon` | 0 | 0 | 0 |
| `openai/gpt-6.1-sol` | 0 | 1 | 2 |
| `openai/gpt-6.1-terra` | 0 | 0 | 0 |
| `openai/gpt-6.2-astra` | 0 | 0 | 4 |

Those flags were not checked one by one, so some may be real: the unplanted
stamps are generated art, and test 2 took its defects from notes like these
([`notes-unplanted.json`](notes-unplanted.json)). Cost $6.96.

## Test 2: defects the sheets already had ([`known.py`](known.py))

Eight defects on four sheets in [`sources/`](sources), each first raised by a
judge on a single stamp and then confirmed by looking at the stamp: a crown
with eight rays, a camel with no head, a plaque with marks where the spec says
no signs, rice terraces the spec asks for and the drawing lacks. The list is
`TRUTH` in the script. A defect counts as found when a finding on that stamp
names it, at any severity, by keyword match.

| Model | Whole sheet, of 8 | One stamp, of 16 | Cost per stamp |
|---|---|---|---|
| `google/gemini-4-neon` | 4 | **14** | $0.037 |
| `google/gemini-4-argon` | 1 | 12 | $0.010 |
| `openai/gpt-6.2-astra` | **5** | 11 | $0.039 |
| `anthropic/claude-fable-5.2` | 2 | 11 | $0.043 |
| `anthropic/claude-opus-5.5` | 0 | 10 | $0.017 |
| `openai/gpt-6.1-sol` | 1 | 5 | $0.008 |
| `openai/gpt-6.1-terra` | 2 | 5 | $0.004 |

Cost $5.91.

## Limits

- Eight defects, confirmed by Claude, not by a person. Overrule `TRUTH` and
  run `known.py score` to re-score from the saved replies.
- Test 2 has no clean stamps, so it says nothing about false claims.
- A keyword match can credit a finding that names the right part for the wrong
  reason.
- Line-art stamps only. The [main bakeoff](../README.md) covers characters,
  objects and scenes; its high-effort rerun with Neon, Astra and Fable is
  what set the defaults back to Opus with Argon.

## Reproduce

```sh
export OPENROUTER_API_KEY=...
python bakeoff/judge/sheets/planted.py build          # cells/ and row*.png from sources/firm-a-cells
python bakeoff/judge/sheets/planted.py run cells      # or whole, whole1024, rows; skips calls already saved
python bakeoff/judge/sheets/planted.py score
python bakeoff/judge/sheets/known.py run cells        # or whole
python bakeoff/judge/sheets/known.py score
```

`score` reads the saved replies ([`results-planted.jsonl`](results-planted.jsonl),
[`results-known.jsonl`](results-known.jsonl)) and makes no calls. The sheets
are lossless WebP; the models were sent JPEGs made from them.
