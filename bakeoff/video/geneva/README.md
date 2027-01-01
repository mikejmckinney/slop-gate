# Video review on real generated footage (GeneVA, 2026-11-09)

Round two of the [video-review bakeoff](../README.md). Round one used drawn clips
with one planted defect each, so it couldn't say how a reviewer does on real
generated video. This round uses 90 clips from
[GeneVA](https://kenchen10.github.io/projects/geneva/index.html), a set of
16,356 videos from Sora, Pika and VideoCrafter2 with human artifact annotations.
Nothing here is wired into `slop-judge`, `judge.py` or `listen.py`.

**Corrected on 2027-01-01.** The first version ranked the models by how well they told
annotated clips from unannotated ones. That comparison needs clean clips, and this set has
none. Three of the 30 unannotated clips (`g010`, `g041`, `g046`) have written notes that name
a defect, in a field the sampler didn't read. Mike then watched most of the 30 and found that
even the ones with no obvious defect looked odd. The ranking now uses location, which needs
only the annotated clips. Argon is still the pick, for a different reason. No model was run
again: every score comes from the saved replies.

## Result

Native `google/gemini-4-argon` places artifacts better than chance. On 24 of 60 annotated
clips one of its findings matched an annotated artifact by category, time and box, where
chance gives about 10. It costs $0.0027 per clip, and it's the only approach whose interval
stays above zero. Opus strips matched 23 against about 14 by chance at eleven times the
price, and that interval reaches zero. The two intervals overlap, so this sample separates
Argon and Opus on price and can't separate them on accuracy.

| Approach | Category + time + box match | By chance | Above chance (99%) | $ / clip | $ / min |
|---|---|---|---|---|---|
| native `google/gemini-4-argon` | 24/60 | 0.165 | 0.235 (0.077 to 0.397) | 0.0027 | 0.05 |
| native `meta/muse-spark-open` | 9/60 | 0.097 | 0.053 (-0.058 to 0.175) | 0.0060 | 0.11 |
| strips `openai/gpt-6.1-terra` | 1/60 | 0.011 | 0.006 (-0.022 to 0.061) | 0.0058 | 0.11 |
| strips `openai/gpt-6.1-sol` | 3/60 | 0.018 | 0.032 (-0.018 to 0.107) | 0.0109 | 0.21 |
| strips `anthropic/claude-opus-5.5` | 23/60 | 0.231 | 0.153 (0.000 to 0.307) | 0.0308 | 0.58 |

"By chance" is the share of clips that match when the same findings are scored against every
other annotated clip from the same generator, so 0.165 is about 10 of 60. Reporting more
findings or bigger boxes raises it too. "Above chance" is the real share minus that. The
intervals are 99%, which is 95% shared across the five approaches. All 450 replies parsed;
none failed. Per-generator numbers and the category-only, time-only and box-only matches are
in [`scores.txt`](scores.txt).

- **The match settings don't decide it.** Argon stays above chance with the box threshold
  raised to 0.3 or 0.5, and with the time tolerance cut to 0.25 s. Opus doesn't at any of
  those.
- **The GPT strips were nearly silent.** Terra and Sol flagged 7 and 9 of 60 annotated clips.
  Opus got the same 640 px strips and flagged 56, so strip resolution alone doesn't explain it.
- **Location became the headline after the results were in.** The first version scored it too,
  as a second measure with the same settings. Choosing the headline late is still a reason to
  want a fresh sample before relying on it.

### Flag rates rank nothing here

| Approach | Annotated flagged | Unannotated flagged | Difference (99%) |
|---|---|---|---|
| native `google/gemini-4-argon` | 52/60 | 16/27 | 0.274 (0.002 to 0.550) |
| native `meta/muse-spark-open` | 26/60 | 12/27 | -0.011 (-0.300 to 0.274) |
| strips `openai/gpt-6.1-terra` | 7/60 | 4/27 | -0.031 (-0.250 to 0.163) |
| strips `openai/gpt-6.1-sol` | 9/60 | 1/27 | 0.113 (-0.048 to 0.263) |
| strips `anthropic/claude-opus-5.5` | 56/60 | 22/27 | 0.119 (-0.067 to 0.341) |

The three clips with a noted defect are left out. A model that correctly flags a flawed clip in
the second group is marked down for it. Opus's 22 of 27 could be good judgment, and Sol's 1 of
27 could be missed defects. Nobody can tell until a person marks the clips.

The first version also called Argon's difference "clearly above zero". Adjusted for testing five
approaches, it's -0.017 to 0.483 on all 30 clips and 0.002 to 0.550 on the 27.

## Method

Five approaches, one run per clip, temperature 0 where the model allows,
[`review.py`](review.py) with one prompt. The two native models get the MP4 as a
`video_url` part. Terra, Sol and Opus get frames at 4 per second, long side 640
px, each preceded by its timestamp, because all three return HTTP 404 for video
through OpenRouter ([`results/refusal`](results/refusal)). OpenAI's model page
lists video as not supported.

`gpt-6-astra` was dropped on cost, so its absence is not a quality result. Three
probe clips cost $0.1743, which projected to $10.46 for two runs, half the
budget. OpenAI billed 6,265 of its 6,268 prompt tokens as cache writes at $12.50
per million, against Opus's $4 uncached input.

[`pick_clips.py`](pick_clips.py) drew the sample with a fixed seed, and
[`selection.json`](selection.json) was committed before any scored reply came
back: 60 annotated clips and 30 with no box drawn and a video rating of 6 or 7 out
of 7, split evenly across the three generators. Written notes are a separate field,
and 1,440 of the 6,115 videos with no box have one. The scorer now reads it. The
sampler drops 9 rows with no annotation field and 2 rows for a duplicated video. The
labels file has no text prompts, so "Semantic Mismatch with Text" can't be judged:
639 videos whose only annotations are that category were excluded and models were
told no brief exists.

Models report GeneVA's categories (Shape/Form/Geometry, Visual Artifacts, Motion,
Physics, Other), a time range and a box. [`score_geneva.py`](score_geneva.py)
scores everything from the labels in code, and no Claude model judged a claim,
because Opus is a candidate. A finding matches on category if the category is any
of the annotation's, on time if ranges overlap within 0.5 s, and on box at IoU 0.1
or more against a box in that window. Intervals are clip bootstraps. A missing,
failed or malformed reply is counted as that and never read as "no findings".

## Limits

- **Single run.** There is no run-to-run agreement number, and the intervals
  understate how much a model varies between runs.
- **No clean clips.** Each video has one annotator, boxes were optional, and the
  [paper](https://arxiv.org/html/2509.08818v1) doesn't say what an empty annotation
  means. So there is no false-alarm rate here, and a finding that misses the
  annotation may still be real. None of the unmatched findings was judged.
- **Small sample.** 60 and 30 clips, 288 seconds in total.
- **Older generators.** Sora, Pika 1 and VideoCrafter2 predate the models in
  Mike's instructions, and their faults may be larger than current ones.
- **Picture only.** No sampled clip has audio, so hearing wasn't tested.
- **Unequal input.** Native models get the full file (up to 1280x720) and strip
  models get 640 px frames, so native and strip rows differ in resolution too.
- **Generator leak.** Pika clips carry a visible "PIKA LABS" watermark. The prompt
  says a watermark is not a defect, but the frames still reveal the generator.
- **Category names only.** The GeneVA paper names its categories without defining
  them, so the prompt gives names alone. Annotators' category use may differ.
- **Timing is noisy.** The median annotated span is 0.4 s, and many marks look
  like single moments, while the prompt asks for faults that hold across frames.
- **Little playback.** Mike watched most of the unannotated clips and didn't mark them
  one by one. Nobody has checked the models' findings against the clips.

## Spend

$5.41 in total from each response's `usage.cost`, against a $20 cap: $5.06 on the
scored run (Argon $0.24, Muse $0.54, Terra $0.52, Sol $0.98, Opus $2.78) and $0.35
on the probe. The first attempt was killed when its cloud environment shut down
after 207 replies; saved replies are kept, so the rerun made only the other 243 calls.

## Reproduce

```bash
python3 -I bakeoff/video/geneva/pick_clips.py   # see its docstring for the arguments
export OPENROUTER_API_KEY=...
python3 -I bakeoff/video/geneva/review.py CLIP_DIR native:google/gemini-4-argon
python3 -I bakeoff/video/geneva/score_geneva.py LABELS.json
```

Clips, annotations and prompts aren't committed. `selection.json` has the video
IDs and hashes, and `pick_clips.py` checks the SHA-256 of GeneVA's labels file.

## Recommendation

If video review is built, use **native `google/gemini-4-argon`, one call per clip,
advisory only**, and show its time ranges and boxes to a person. It places artifacts
better than chance, costs about an eleventh of Opus, and round one reached the same pick.

**Strongest objection:** nobody knows how many of its findings are false. It made 123 on
these 90 clips and had a full match on 24 of 60 annotated ones, so it also misses most of
what the annotators marked, and these are older generators. A false-alarm rate needs clips
that a person has marked clean, or a person judging the findings with the model names
hidden. It should never block a PR, and not building it yet is a fair call.
