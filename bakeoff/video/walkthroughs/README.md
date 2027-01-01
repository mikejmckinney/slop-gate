# Can a judge find real defects in a pull request's recording? (2027-01-01)

Pull requests for Mike's games and apps come with a recording of the change.
Three judges were tried on 26 of them, and Mike rated 30 of their claims without
seeing which judge made them.

**Result: 18 of 30 claims were real defects, but every judge missed the one they
were most needed for.** The rule written down beforehand was to build only if a
judge caught that defect and at least half its claims were real. Claude Opus 5.6
met the second half (17 of 26) and not the first.

The recordings come from private repositories, so this page has IDs, scores and
code, and no clips, claims or pull request text.

## What was tested

- **10 before-and-after pairs.** Each "before" clip shows a defect that a later
  pull request fixed. Eight "after" clips check whether a judge still claims it.
- **4 walkthroughs (`w01` to `w04`)** in which a defect went unnoticed and was fixed later.
  `w01` was the test that mattered: one stage of a game had lost the thing its
  art is built around. It was also run without the list of what each stage
  should show.
- **4 ordinary walkthroughs (`u03`, `u04`, `u06`, `u07`)** with no known defect.

The known defects were listed and sealed before any judge ran
([`items.sha256`](items.sha256)). One correction: the sealed list puts the
defect in `w01` at 19 to 22 seconds, and it is on screen from 21.5 to 24. No
judge named it at either time.

| Judge | What it gets | Calls | Mean cost |
| --- | --- | --- | --- |
| `anthropic/claude-opus-5.6` | Up to 40 still frames, at most 4 a second | 27 | $0.085 |
| `google/gemini-4-argon` | The video slowed to a quarter speed | 27 | $0.106 |
| `google/gemini-4-argon` | The video as it is | 6 | $0.047 |
| `google/gemini-4-neon` | Both, at high and medium effort | 18 | $0.172 |

Slowing the video matters because Gemini looked at one frame for each second of
it, measured from its token counts.

## Known defects

| ID | Kind | Opus | Argon, slowed | Neon |
| --- | --- | --- | --- | --- |
| `p01b` | Torn hands on a character | yes | yes | not run |
| `p02b` | Torn hands on a character | yes | yes | not run |
| `p03b` | Distorted gear on a character | yes | yes | not run |
| `p04b` | Models facing the wrong way | yes | yes | not run |
| `p05b` | Small shaking movement | no | no | no |
| `p06b` | Small shaking movement | yes | yes | no answer |
| `p07b` | Something restarts after going back | no | no | no |
| `p08b` | Wrong starting state | yes | yes | yes |
| `p09b` | Two screens disagree | yes | yes | not run |
| `p11b` | Back button loses the user's place | yes | yes | yes |
| `w01` | Missing landmark | no | no | no |
| `w02` | Mirrored background | yes | no | no answer |
| `w03` | Squeezed menu | yes | yes | yes |
| `w04` | Small shaking movement | no | no | no answer |
| **Caught** | | **10 of 14** | **9 of 14** | **3 of 9** |

An eleventh pair, uneven movement between frames, was not run, because four
frames a second can't show it.

On the eight "after" clips, Opus repeated the old claim once and Argon twice.
Neon at high effort spent its whole 16,000-token limit on 8 of 10 calls and gave
no answer. With 40,000 it answered on `w01` and found nothing.

## Mike's ratings

30 claims, drawn from 120, with the judge's name hidden.

| | Real | Not a defect | True of the clip, but he can't reproduce it | Can't tell |
| --- | --- | --- | --- | --- |
| All 30 | 18 | 7 | 4 | 1 |
| Opus (26) | 17 | 4 | 4 | 1 |
| Argon (10) | 4 | 4 | 2 | 0 |
| From walkthroughs (24) | 15 | 6 | 2 | 1 |

Six claims came from both judges, so the two rows overlap. Five of the seven
"not a defect" are readings of his comments, such as "by design". A
judge's own labels did not help: 7 of 14 "high confidence" claims were real,
against 11 of 16 others, and 3 of 7 "blocking" ones.

He marked 10 as worth fixing. Checked against the current code:

- Seven were still there, in three projects. All have been fixed or have a pull request.
- Two were already gone.
- One is how the game is meant to work, and is a design question.

## Asking about one thing at a time

Every judge read 40 frames or 31 seconds of `w01` and said nothing about the
missing landmark. Asked directly, "can this stage's landmark be seen?", with one
frame for each stage, all three answered "partly" for it and "yes" after the fix.

That question was written after seeing the misses, so Opus got it again on `u01`,
a recording no judge had been given. Seven stages were labelled from the frames first
(two landmarks missing, one faint, four plain to see), then asked three times at
different moments.

| Stage | Label | Opus, three runs |
| --- | --- | --- |
| 1 | missing | partly, no, no |
| 2 | there | partly, partly, partly |
| 3 | there | yes, yes, yes |
| 4 | there | partly, partly, partly |
| 5 | there | yes, yes, yes |
| 6 | faint | partly, partly, partly |
| 7 | missing | partly, partly, partly |

Both missing landmarks were flagged every time, and so were two that are there.
On `w01` it doubted 3 and 4 of the 12 other stages. One labeller (Claude) who
already knew stage 7 had a history makes this weak evidence.

## What follows

- **By the rule set beforehand, this is a no.** The rule hung on one defect,
  though, and the claims led to seven fixes. Whether that is enough for an
  advisory check is Mike's call, in [#37](https://github.com/mikejmckinney/slop-gate/issues/37).
- If it is built, use Opus 5.6 on still frames. It caught the most, had the most
  claims rated real, and cost less than slowed Argon.
- It can't judge smooth movement, small shaking or sound. A person still has to watch.
- A list of things that must be visible belongs in a question of its own.

## Limits

- One run per clip, 14 known defects, and one rater who made the games.
- Opus has 26 of the 30 rated claims, so the two judges' shares aren't a fair comparison.
- The 30 were chosen to cover different clips and kinds, not drawn at random.

Everything cost $9.69 of a $10 limit.

## Run it

[`review.py`](review.py) takes a folder with `items.json`, `clips/` and
`replies/`. Its first lines say what goes where.
