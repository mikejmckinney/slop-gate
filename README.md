# slop-gate

https://github.com/user-attachments/assets/ee9677a7-3db7-4aab-9b89-4d0eb6be7c6c

A 98-second tour of the prose, code, image, audio and MIDI checks, built from
recordings and real reports. Turn the sound on for the music loop at 1:01 and
the spoken line at 1:13.

A GitHub Action that blocks pull requests containing the
patterns AI tools leave behind: stock phrasing in docs and PR text, swallowed
errors and truncation markers in code, hidden Unicode, and broken image,
audio and video assets. It checks only the lines a PR changes, posts one report comment
that it rewrites on every push, and never commits to the branch. The PR author
reads the report, fixes the findings, pushes, and the check runs again.

## Add it to a repo

1. Copy [`examples/.github/workflows/slop-gate.yml`](examples/.github/workflows/slop-gate.yml)
   into the repo's `.github/workflows/`. The job it adds:

   ```yaml
   jobs:
     slop-gate:
       # Keeps the check name `slop-gate / slop-gate`, which branch rulesets require.
       name: slop-gate / slop-gate
       runs-on: ubuntu-24.04
       timeout-minutes: 20
       permissions:
         contents: read
         pull-requests: write # the report comment
       steps:
         - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
           with:
             ref: ${{ github.event.pull_request.head.sha }}
             fetch-depth: 0
             persist-credentials: false
         - uses: mikejmckinney/slop-gate@v1
   ```

2. Optional: copy [`examples/.slop-gate.yml`](examples/.slop-gate.yml) to the repo
   root and trim it. Without it, the defaults apply and media gets only the
   universal checks.
3. In the branch ruleset for `main`, require the `slop-gate / slop-gate` status
   check.

`@v1` follows releases: it is a branch that moves forward only to a commit
whose CI passed on `main`, so a rule change here reaches you when `v1` moves.
A commit SHA in place of `v1` freezes the version until you change it.

Each check is a composite action, and the scripts it runs come from the same
download as its `action.yml`, at the ref in your `uses:` line:

| Action | `uses:` | Job permissions | Checkout |
|---|---|---|---|
| PR gate | `mikejmckinney/slop-gate@v1` | `contents: read`, `pull-requests: write` | PR head, `fetch-depth: 0` |
| Image, audio and documentation review | `mikejmckinney/slop-gate/judge@v1` | `contents: read`, `pull-requests: write` | PR head, `fetch-depth: 0` |
| [Film review](#film-review-advisory) | `mikejmckinney/slop-gate/film@v1` | `pull-requests: write` | none |
| Whole-repo audit | `mikejmckinney/slop-gate/audit@v1` | `contents: read` | any depth |
| Footer removal | `mikejmckinney/slop-gate/footer@v1` | `contents: read`, `issues: write`, `pull-requests: write` | none |

The gate and the review stop with an error that names the fix when the
checkout lacks the PR's base or head commit, or has another commit checked
out. On events other than `pull_request` they skip with a warning, except for the
two that [keep a key from every branch](#keys-that-no-branch-can-read).

## See it work

Each clip below is a recording of slop-gate running, not a mock-up. The
browser clips are from [PR #11](https://github.com/mikejmckinney/slop-gate/pull/11),
a demo PR on this repo with deliberate slop in its first commit. How they were
made, and how to re-record them, is in [`docs/media/src`](docs/media/src).

### A PR from blocked to green

The report lands as one comment with a fix for each row: prose in the new
page and the PR description, and lint findings in the new script. The author
rewrites the flagged lines and pushes; the same comment turns green. The
reviewer on that PR, another agent, also caught a bug no rule covers: the
script left plain files in `.cache/` behind. slop-gate is a filter in front of
review, not a replacement for it.

<img src="docs/media/pr-blocked-then-fixed.webp" width="880"
     alt="Scrolling through PR 11: the Blocked report with pr-text, prose and ruff tables, a reviewer requesting changes, the fix commit's diff, then the report showing Passed, a green check on the fix commit and an approving review.">

### Hidden characters and generation residue

`billing.py` looks clean in review. slop-gate finds a zero-width space inside
a string, a right-to-left override in a comment, a Cyrillic letter posing as
the `a` in `paid`, a truncation marker, pasted assistant text and a swallowed
exception. The fixed file passes.

<img src="docs/media/residue.webp" width="880"
     alt="Terminal: cat shows an ordinary Python file; slop-gate check reports 8 blocking findings in residue, ruff and unicode tables; after the fix the same check reports 0 blocking and Passed.">

### Only the lines a PR changes, or the whole repo

Old slop on `main` doesn't block a PR that leaves it alone: the check reports
only the two findings on the PR's new line. `check --all` reads every line,
which is what the `slop-audit` workflow runs before a cleanup.

<img src="docs/media/scope.webp" width="880"
     alt="Terminal: git diff shows a new README line under two old lines that already have slop; slop-gate check reports only the new line's two findings; check --all then reports all seven, old lines included.">

### Tool footers removed from comments

A comment posted from a Claude Code cloud session arrives with a footer. The
footer workflow edits it out within seconds, and the comment shows "edited by
github-actions".

<img src="docs/media/footer.webp" width="880"
     alt="PR 11's last comment ends with 'Generated by Claude Code'; after a reload a few seconds later the line is gone and the comment is marked edited by github-actions.">

## Before and after

Each example is a model's real output, the report slop-gate wrote about it,
and the version that passed. The fixes follow the reports' fix text; slop-gate
never edits a file itself. Prompts, scripts and the full reports are in
[`docs/media/src/before-after`](docs/media/src/before-after).

### Writing

Asked for a "Why sfxpack?" README section for a made-up tool that prepares
sound effects for Unity and Godot, `gemini-2.5-flash` wrote:

<!-- vale off -->
> Working with sound effects in game development often involves repetitive,
> time-consuming tasks. You’ve got a folder of WAVs, but Unity wants OGG and
> Godot prefers OGG or even WAV, each with specific import settings. Before
> that, you’re manually normalizing loudness to ensure a consistent audio
> experience, then meticulously trimming silence from the beginning and end of
> each file. This isn't just tedious; it's a bottleneck that pulls focus from
> creative work.
>
> **sfxpack** automates this entire pipeline. It streamlines your workflow by
> taking a raw folder of WAVs and, in one command, converts them to the correct
> formats for your chosen engine, ensures consistent loudness through LUFS
> normalization, and trims unnecessary silence. […]

| | Line | Rule | Problem and fix |
|---|---|---|---|
| 🛑 | 3 | `SlopGate.ContrastFormula` | 'This isn't just tedious; it's' is a contrast formula. State the true claim once. |
| ⚠️ | 3 | `SlopGate.AIVocabulary` | 'meticulously' is inflated vocabulary. Use the word you'd say out loud. |
| ⚠️ | 5 | `SlopGate.CorporateVerbs` | 'streamlines' names no concrete action. Say what was done to what, or cut the sentence. |
<!-- vale on -->

The rewrite passes with no findings:

> A folder of raw WAV effects needs three passes before it goes into a game:
> convert each file to the format Unity or Godot expects, bring every file to
> the same loudness, and cut the silence at the start and end. sfxpack runs all
> three over the whole folder in one command, with the loudness target set in
> LUFS, so a new batch of effects doesn't mean opening each file in an audio
> editor.

The rules catch phrasing, not facts. "Unity wants OGG" passed, though Unity
[imports WAV directly](https://docs.unity3d.com/2022.3/Documentation/Manual/AudioFiles.html);
checking claims is still the reviewer's job.

### Pixel-art sprite

Five image models got the same prompt: "A 32x32 pixel art sprite of a knight
with a sword and shield, facing right, for a retro 2D game. 16-color palette,
1-pixel dark outline, hard edges, no anti-aliasing, transparent background."
The manifest says what the game needs:

```yaml
- glob: "assets/sprites/**/*.png"
  size: "32x32"
  pixel_art: true
  max_colors: 16
  alpha: required
```

None of the five delivered it; the gate reported 16 blocking findings.

| Model | Output | Findings |
|---|---|---|
| `gpt-image-2.5-sunburst` | <img src="docs/media/before-after/sprites/gpt-image-2.5-sunburst.webp" width="96" alt="Knight with red plume, shield with a gold cross, sword raised, on a transparent background."> | 1024×1024, 60,167 colors, 343,644 semi-transparent pixels: the knight itself is at alpha 252–254, slightly see-through in a game |
| `gemini-3-pro-image` | <img src="docs/media/before-after/sprites/gemini-3-pro-image.webp" width="96" alt="Horned knight with a red lion shield, on a gray checkerboard painted into the image."> | 1024×1024, 65,818 colors, no transparency: the checkerboard is painted in |
| `gemini-3.1-flash-image` | <img src="docs/media/before-after/sprites/gemini-3.1-flash-image.webp" width="96" alt="Knight with red plume and cape, on a light checkerboard painted into the image."> | 1024×1024, 65,759 colors, painted checkerboard |
| `mai-image-2.5-pro` | <img src="docs/media/before-after/sprites/mai-image-2.5-pro.webp" width="96" alt="Gray knight with a red lion shield, on a faint checkerboard painted into the image."> | 1024×1024, 77,346 colors, painted checkerboard |
| `seedream-5-0-pro` | <img src="docs/media/before-after/sprites/seedream-5-0-pro.webp" width="96" alt="Knight in a purple tabard with an orange plume, on a dark checkerboard painted into the image."> | 2048×2048, 96,519 colors, painted checkerboard, and JPEG data in a `.png` file (the API returned JPEG) |

The sunburst knight was the only one with real transparency. Following the
fix text (threshold the alpha, resize to the declared size, quantize to 16
colors with no dithering) gives a sprite that passes with no findings:

<img src="docs/media/before-after/sprite-after.webp" width="192"
     alt="The same knight as a 32 by 32 sprite shown at 6x: hard pixel edges, 16 colors, transparent background.">

A pixel artist would still tidy single-pixel clusters by hand, as the fix text
says; the gate checks the format, not the drawing.

### Image review (advisory)

The [vision review](#vision-review-advisory) asked for "exactly four identical
glowing floor lamps arranged in a 2 by 2 grid". One image in the bakeoff was
made with a fifth lamp; its twin has four.

| Image | What the review said |
|---|---|
| <img src="bakeoff/judge/images/def_lamps_count.jpg" width="360" alt="Top-down metal arena floor with five glowing lamps, three in the top row and two below."> | Fail from both models in every run that completed (one `gemini-4-argon` run errored). `claude-opus-5.5`: "There are five glowing lamps, three in the top row and two in the bottom row, but the spec requires exactly four." |
| <img src="bakeoff/judge/images/base_lamps.jpg" width="360" alt="Top-down metal arena floor with four glowing lamps in a 2 by 2 grid."> | Pass from both models with no findings, in both runs. |

### Game music loop

The same brief went to Mureka and Suno, two takes each: "Looping background
music for a top-down arena bomber game … 120 BPM, instrumental, no vocals, no
intro, no fade-out." Checked against a manifest rule with `loop: true` and
`loudness_lufs: -16`, all four fail:

| Take | Length | Loudness | True peak | Silence at the wrap | Listening review |
|---|---|---|---|---|---|
| Mureka 9.5 A | 2:45 | −10.8 LUFS | +1.0 dBTP | 928 ms at the end | Nothing |
| Mureka 9.5 B | 2:56 | −10.1 LUFS | +0.4 dBTP | 180 ms at the start | An impact sound after the fade-out; the levels agree: a fade, then a jump 6 s before the end |
| Suno A | 2:36 | −13.7 LUFS | −1.7 dBTP | 17 ms at each end | A fade to silence at 2:28, then a drum fill. Not in the audio: the last 8 s stay within 2 dB of the track's average level |
| Suno B | 2:33 | −13.4 LUFS | −1.3 dBTP | 17 ms at the start | Nothing |

Each take is a full-length track whose end doesn't meet its start. One
listening finding was invented, which is why the review never blocks. The Suno
takes came back as MP3 and Mureka's also as FLAC; the loop is re-encoded for
the game anyway, so the lossless source decided it, and the loop below is cut
from Mureka A. Musical quality wasn't judged here.

Committed as Ogg Vorbis with nothing else changed, Mureka A blocks on three
findings:

<!-- vale off -->
| | Rule | Problem and fix |
|---|---|---|
| 🛑 | `true-peak` | True peak +0.9 dBTP exceeds −1.0 dBTP; lossy encoding and resampling will clip it. |
| 🛑 | `loudness` | Integrated loudness −10.9 LUFS; the manifest targets −16 ±2.0. |
| 🛑 | `loop-gap` | Loop has 0 ms of silence at the start and 933 ms at the end, which plays as a gap every time it wraps. **Fix:** Trim to the musical loop points or crossfade the tail into the head before export. |
<!-- vale on -->

The fix: 16 bars cut on the tracked beats (the take runs at about 117.5 BPM,
not the 120 asked for), the audio that follows the cut crossfaded into the
loop's first 350 ms, one gain change to −16 LUFS, Ogg Vorbis. It passes with
no findings. Each row below is the last 6 seconds running into the first 6, as
the game plays them:

<img src="docs/media/before-after/loop-wrap.webp" width="880"
     alt="Two waveforms with a playhead. Before: loud music fades out and stays flat for almost a second before the loop point, then restarts. After: quieter, even music runs straight through the loop point.">

To hear both joins, play the video (before, then after):

https://github.com/user-attachments/assets/99f4eb7f-79e4-4232-bfa0-dd25189e560a

The 12-second clips also download as Ogg:
[before](docs/media/before-after/arena-before-wrap.ogg?raw=true),
[after](docs/media/before-after/arena-after-wrap.ogg?raw=true).

Played three times in a row through the listening review, the loop drew one
finding from one model: "a brief gap" at the first join. The other model heard
nothing. The dip there is in the original track at the same point, a break
before the downbeat, so it was left alone. That is the kind of call the
advisory review leaves to a person.

### Spoken line

The transcript check compares what a model hears against a `.script.txt`
sidecar. For the listening bakeoff, `eleven_v4` read the tutorial script with
one number changed and one word dropped:

<!-- vale off -->
> Words differ from `audio/intro.script.txt` (model transcript compared in code):
>
> - after “hold to charge”: expected “then”, heard “(nothing)”
> - after “seven begins in”: expected “1250”, heard “12050”
<!-- vale on -->

The middle two sentences of each take, where both changes are, download as
Ogg: [before](docs/media/before-after/speech-before.ogg?raw=true),
[after](docs/media/before-after/speech-after.ogg?raw=true).

Read from the real script, the words match and the diff is empty. One review
model added a low-confidence note that "each sentence rises and falls on nearly
the same curve"; the other heard nothing. In a separate test, ElevenLabs,
Gemini TTS and HeyGen each read a line with "1,250 m", "B-12" and "3:45"
correctly, and two transcriptions of each matched the script.

### MIDI

Basic Pitch's transcription of the loop above draws the `restruck-note`
warning: 26 held notes chopped into back-to-back fragments, across 12 bars.
Merging a fragment into the note before it unless that pitch shows a new attack
in the audio (a rise of 3 dB or more in its own frequency band) leaves 9 runs
in 6 bars. Each of those has a rise at its pitch, so it may be a deliberate
retrigger, and the warning now points at bars 1, 5, 7, 8, 11 and 12 to check
by ear.

<img src="docs/media/before-after/midi.webp" width="880"
     alt="Piano roll of bars 1 to 4, before and after. Before: many notes are split into short segments, each start marked white. After: most of those segments are joined into single long notes.">

## What it checks

| Family | Blocks on | Warns on |
|---|---|---|
| `prose` (Markdown, text, and comments in code) | Stock openers and closers, "it's not X, it's Y", hedging preambles, unnamed experts, inflated significance, assistant residue, unfilled placeholders, stacked buzzwords, more than two dashes per paragraph | Single inflated words, prestige labels, corporate verbs, `serves as` for `is`, trailing "-ing" commentary, benefit tails (`, allowing you to…`), sales copy (`an essential tool`, `elevate your…`), filler transitions, stacked hedges, both-sides framing |
| `pr-text` (PR title, body, commits) | The prose rules above on the PR body; tool attribution footers | Attribution trailers in commits (level set by `commit_trailers`) |
| `unicode` (every changed text file) | Bidi controls, zero-width and tag characters, variation-selector runs, Latin look-alikes mixed into words, non-ASCII spaces in source code | Non-ASCII spaces in prose, markup, and data files |
| `secrets` (every commit the PR adds) | Credentials found by [gitleaks](https://github.com/gitleaks/gitleaks), including one a later commit deletes, since it stays in the branch history. Values are redacted in the log. Turn off with `scan-secrets: false`; tune with `.gitleaks.toml` or `.gitleaksignore` | |
| `residue` (source files) | Truncation markers (`... rest of the code`), placeholder secrets, AI banners, pasted assistant text, stub admissions | "In a real application you would…" comments |
| `ruff` (Python) | Unused imports and variables, undefined names, blind `except`, `try/except/pass`, commented-out code, mutable defaults, assign-then-return; formatting in files the PR adds (or every changed line with `ruff_format_scope: changed`) | Formatting in existing files the PR edits |
| `biome` (JS/TS) | Unused imports and variables, empty blocks such as `catch {}`, catch-and-rethrow, unreachable code | |
| `media` (images and audio) | Undecodable files, wrong format for the extension, oversized files, clipping, true peak above 0 dBTP, stereo that collapses in mono by more than 12 dB; and when the manifest declares it: size, frame grid, palette size, soft alpha in pixel art, off-grid pixels, tile seams, loudness target, loop gaps, loop clicks, level jumps at the loop point | True peak between −1 and 0 dBTP, long leading or trailing silence on one-shots, dropouts, cut-off endings, a click at the first sample, a WAV or FLAC that looks decoded from an MP3, hiss in pauses, mono loss over 6 dB; and when the manifest declares a minimum: flat dynamics |
| `video` (`.mp4`, `.webm`, `.mov`, `.mkv`, `.m4v`) | Files that don't decode to the last frame, files with no video stream; and when the manifest declares it: frame rate, size, maximum length, codec. The `max_file_mb` limit from `media` applies too | Variable frame rate, video and audio streams that differ by more than 0.5 s, H.264 not in yuv420p, a check that could not run; and when the manifest asks: frozen picture, black picture, a jump at the loop point, the audio checks on the track |
| `midi` (`.mid`, `.midi`) | Files that don't parse | Notes that never end, overlap on one channel or have no length; a part doubled note for note on a second track with the same instrument; held notes chopped into off-grid fragments; tempo maps of many tiny changes; semitone clashes held for a sixteenth or longer |

The prose rules come from a house style table of AI-writing patterns. Each
rule in [`styles/SlopGate`](styles/SlopGate) has a fixture in
[`tests/fixtures/prose`](tests/fixtures/prose) that must trigger it, because a
Vale rule that matches nothing fails silently.

## Working with the report

The report comment groups findings by family. Each row has the file and line,
the rule id, what is wrong, and how to fix it. Errors block the merge;
warnings are advice. The same table is in the job summary, and the full list
is in the `slop-gate-findings` artifact as JSON.

Nothing here rewrites code or prose for you. Mechanical fixes are one command
(`ruff format <file>`), and the prose findings need a rewrite that a word swap
won't produce.

### Suppressing a finding

Sometimes a flagged pattern is the right call. Make that explicit in the file
so a reviewer sees it:

- **Prose in Markdown:** wrap the passage in
  `<!-- vale SlopGate.ContrastFormula = NO -->` …
  `<!-- vale SlopGate.ContrastFormula = YES -->`.
- **Residue in code:** add `slop-gate: ignore` in a comment on the same line.
  Unicode findings can't be suppressed this way, since an attacker could add
  the same comment.
- **A rule for the whole repo:** set it to `warning` or `off` under
  `overrides` in `.slop-gate.yml`.

## Media manifest

A file can't say whether it is right. `player.png` might be a 32×32 sprite
sheet in 16 colors, and `level1.ogg` might need to loop. The manifest in
`.slop-gate.yml` declares that intent with glob rules, and the media checks
compare each changed file against it. To draft one from the assets a repo
already has:

```bash
PYTHONPATH=path/to/slop-gate python -m slopgate media-init --repo .
```

The draft records what exists today. Keep the values that are intentional and
fill in the commented hints, such as which tracks loop.

For loops, prefer Ogg Vorbis or Opus. MP3 encoders pad the start and end of
the stream, and the padding plays as a gap at the loop point.

Video rules use `size` (`"1280x720"`), `max_duration_s` and `loop` as above,
plus `fps`, `codec` (`h264`, `vp9` and so on), `max_freeze_s` and `max_black_s`.
A key the check doesn't know, or a value that isn't a positive number, stops the
run with an error rather than being ignored.

### Audio defects

The audio checks come from an antipattern list for generated music, speech and
effects, and cover the defects a measurement can find:

| Rule | Finds | Doesn't find |
|---|---|---|
| `audio-unreadable` | An error: the file doesn't decode, has no audio stream, or isn't a WAV, MP3, Ogg, FLAC, MP4/M4A or AAC file inside, such as a text playlist renamed `.wav` | One of those formats under another's extension, such as an MP3 named `.wav` |
| `dropout` | 20 ms or more of digital silence with sound on both sides | Quiet passages and deliberate stops at a lower level |
| `cut-off-ending` | Sound that stops within 12 dB of the file's average level, a severed tail | Loops, once the manifest says `loop: true` |
| `starts-mid-waveform` | A first sample above 5% of full scale, which clicks on playback | |
| `lossy-source` | A WAV or FLAC whose spectrum ends in a wall between 11 and 21 kHz. Usually it was decoded from an MP3 or similar, so the conversion added size and no detail; a steep low-pass filter or upsampling leaves the same wall, so check before re-exporting | Lossy files themselves, and sample rates under 32 kHz |
| `mono-collapse` | Stereo that loses more than 6 dB summed to mono (error above 12 dB), usually an inverted channel | Width that survives the mono sum |
| `hiss` | Spectrally flat noise above −72 dBFS in at least 0.3 s of pauses | Reverb tails and decays, which aren't flat |
| `flat-dynamics` | An EBU R128 loudness range under the manifest's `min_loudness_range_lu`, for tracks of 30 s or more | Anything, until you set the minimum: genres differ too much for a default |
| `audio-check-failed` | A warning that ffmpeg's EBU R128 run failed or printed something unusable, so loudness, loudness range and true peak are unknown for that file | A file ffmpeg measured |

The thresholds were tuned on 206 shipped game assets (Mureka and ElevenLabs
music and effects and a third-party effects pack). On that set the checks
reported dropouts only in a glitch effect, no lossy sources, mono collapse or
hiss, and cut-off endings on review excerpts, on a loop the manifest didn't
declare, and on four short effects (two glitches, an error sound and a reflect sound)
whose hard stops may be the design. A finding can still be intended: a glitch
effect has dropouts on purpose. Skip such a file in the manifest, or turn a
rule off for the repo under `overrides`.

Clicks in the middle of a dense mix aren't checked. A detector tried on the
same assets flagged 19 of 42 clean files and still missed most injected
clicks, so it would have taught people to ignore the report.

slop-gate doesn't try to tell whether audio, images or text were made by AI.
Detectors such as Deezer's only scan streaming playlists, their research code
is licensed for non-commercial use, and a project that generates its music on
purpose would be flagged on every track. A detector score says nothing about
what to fix; these checks do.

### Video

Video gets the part of the video antipattern list that a measurement can
settle. These checks read stream metadata and frame statistics, and nobody
watches anything.

| Rule | Level | Finds | Runs when |
|---|---|---|---|
| `video-unreadable` | error | ffprobe can't read the file, it has no video stream (cover art doesn't count), or a frame doesn't decode. Every frame is decoded, because a truncated MP4 can still have good headers | Always |
| `file-size` | error | Over `max_file_mb` | Always |
| `fps`, `size`, `duration`, `codec` | error | A file that breaks `fps`, `size`, `max_duration_s` or `codec`, or whose value can't be read | The manifest declares the key |
| `variable-frame-rate` | warning | `r_frame_rate` and `avg_frame_rate` more than 1% apart | Always |
| `stream-length-mismatch` | warning | Video and audio streams more than 0.5 s apart | Always |
| `pixel-format` | warning | H.264 in anything other than yuv420p | Always |
| `video-check-failed` | warning | ffprobe or ffmpeg failed or printed something unusable, so that one check is unknown | Whenever it happens |
| `freeze` | warning | ffmpeg `freezedetect` finds a picture held longer than `max_freeze_s` | `max_freeze_s` is set |
| `black-frames` | warning | ffmpeg `blackdetect` finds black longer than `max_black_s` | `max_black_s` is set |
| `loop-jump` | warning | The last frame differs from the first by more than 2.5 times the clip's usual frame-to-frame change, plus 4 on a 0 to 255 scale | `loop: true` |
| Audio rules, `no-audio-track` | warning | The audio track run through the audio checks above, as warnings | The rule sets an audio key such as `loudness_lufs` |

Only an undecodable file, the size limit and a broken declaration block. Eight
real videos were available for tuning, which is too few to trust a threshold
with a merge. On those eight, with no manifest, the always-on checks reported
nothing.

Frozen and black picture checks are opt-in because clean footage trips them:
on this repo's 98-second README tour, which has no defects, `freezedetect`
flagged 47 s of held title cards and terminal pauses, and `blackdetect` flagged
6 stretches of dark terminal. Missing colour tags aren't reported either; that
tour has none.

The rest of the list needs a person or a later model review: flicker, identity
drift, objects appearing or vanishing, floaty timing, contact slip, stalled
actions, camera paths, physics, cause and effect, lip-sync, sound that misses
the picture, narration that doesn't match it, overlays, clip seams, continuity,
screen direction, pacing and generation loss. Video isn't sent to the vision or
listening review. A clean report means the file decodes and its numbers agree,
and says nothing about how it looks when played.

### MIDI

MIDI files get structural checks, aimed at what audio-to-MIDI transcription
and generators leave behind:

| Rule | Finds | Leaves alone |
|---|---|---|
| `midi-unreadable` | A file that doesn't parse (error) | |
| `hanging-note`, `overlapping-note`, `zero-length-note` | Notes with no end, a pitch restarted on its channel before it ends, notes that end on the tick they start | |
| `duplicate-notes` | Four or more notes doubled on another track with the same channel and instrument | Doubling with another instrument or octave |
| `restruck-note` | Three or more back-to-back fragments of one pitch, mostly off the sixteenth-note grid | Repeated notes on the grid, such as a pulsing bassline |
| `tempo-jitter` | Eight or more tempo changes whose median step is under 2 BPM | A handful of real tempo changes |
| `semitone-clash` | Two channels holding notes a minor second apart for a sixteenth or longer, listed by bar | Major sevenths, minor ninths, drums |

On 4 code-generated song files the checks report only semitone clashes, which
are worth a listen. On two Basic Pitch transcriptions of game tracks they
report 77 and 170 chopped held notes. A clash can be the intended color:
listen to the bars it names, and turn `semitone-clash` off under `overrides` if
the repo leans on that sound.

## Vision review (advisory)

Deterministic checks can't see six fingers, a floating character, or text on
a sign that should be blank. The optional `slop-judge` job sends each changed
image to two vision models, `anthropic/claude-opus-5.5` and
`google/gemini-4-argon`, at reasoning effort high. In the
[bakeoff](bakeoff/judge/README.md) of characters, objects and scenes, rerun at
high effort on 2026-11-28 with five models (ten pairs), they caught 32 of 36
defect-runs, more than any other pair, at about $0.04 per image, with two false
claims. Opus with `openai/gpt-6.2-astra` caught 31 with none, at about $0.06: set
`judge.models` to that pair if a false claim costs you more than a miss. Opus catches an image that
doesn't match its spec; Argon catches anatomy, contact and counting. The
[stamp-sheet tests](bakeoff/judge/sheets/README.md) are why a sheet is judged
one cell at a time.

To use it, add an `OPENROUTER_API_KEY` repository secret, add the
`slop-judge` job from the [example workflow](examples/.github/workflows/slop-gate.yml),
and put the `slop-judge` label on a PR. While the label is on, every push
re-runs the review on the images the PR changed and updates one comment.

- **It never blocks.** Models change their verdict on 4–12% of images between
  identical runs, so the job reports and passes. A finding both models raise
  is likely real; a finding from one model is a place to look.
- **It judges against a spec when it has one.** A `<name>.prompt.txt` file next
  to the image wins, then a `spec` on the matching media manifest rule.
  Without a spec, only contradictions inside the image are checked.
- **A generic look is only ever a note.** Waxy skin, detail soup, default
  cinematic lighting and the other "generic or overprocessed look" rows are
  reported as advisory, because they are often deliberate.
- **Sets are compared too.** Give a media manifest rule a `set` name and the
  images it matches are also sent together, to look for a character or object
  that changes between scenes, views, or frames, each beside its own spec.
  Only images inside the `max_images` budget are sent (a limit of 0 sends
  none), at most 8 to a set and 5 sets a run (`judge.max_sets`). An image in a
  set is sent twice: once alone and once with its set. This part has not been
  through a bakeoff yet.
- **A sheet is reviewed one cell at a time.** Give a media manifest rule
  `sheet: {cols: 6, rows: 5}` and an image it matches is cut at its gutters
  into that many cells, each sent as its own image with the sheet's spec and
  its cell number. The whole sheet is not sent: models reviewing 30 stamps in
  one image missed most of the defects they found one stamp at a time. A sheet
  counts as one image toward `max_images`, and at most 60 cells are sent per
  run (`judge.max_cells`). Without clear gutters the sheet is cut into equal
  parts.
- **It caps cost.** At most 20 images per run by default; set `judge.max_images`,
  `judge.models` or `judge.reasoning_effort` (`none` to `xhigh`, default
  `high`) in `.slop-gate.yml` to change that. With the defaults a run sends at
  most 20 images and 60 sheet cells to two models: about $6 and about 8
  minutes at the call times and costs of the stamp-sheet tests, which is why
  the example job's timeout is 30 minutes.
- **Fork PRs are skipped**, because GitHub doesn't give them repository secrets.

## Film review (advisory)

A game or an app can film the same few scenes of itself before and after a PR.
The `film` action takes those films and posts one comment with three things:
links to the films, what the repository's own tool measured in them, and what
`anthropic/claude-opus-5.6` sees in the stills.

The repository makes the films, because only it knows how to start itself and
which scenes matter. It hands over a folder with a `scenes.json`:

```json
{
  "scenes": [
    {
      "title": "The menu on a phone",
      "shows": "The main menu, with a message over it from the start.",
      "film": "menu.mp4",
      "measured": [
        {
          "start_s": 1.5,
          "end_s": 1.52,
          "claim": "9% of the picture changes for one frame and changes back.",
          "pictures": ["menu-flash-90.jpg"]
        }
      ],
      "stills": [
        {
          "at_s": 0.3,
          "must": ["a Play button that can be read in full"],
          "before": "menu-0.3-before.jpg",
          "after": "menu-0.3-after.jpg"
        }
      ]
    }
  ]
}
```

`film`, `measured`, `must` and `before` can be left out. An empty `measured` list says
the scene was measured and nothing was found; without one the comment says nobody
measured. `before` is missing when the scene is new. Files are pictures (`.jpg`, `.png`, `.webp`) and films (`.mp4`,
`.webm`) in the folder itself.

Film in one job and report from another that checks nothing out, so the PR's
code never runs beside the key:

```yaml
  report:
    needs: film
    runs-on: ubuntu-latest
    permissions:
      pull-requests: write
    steps:
      - uses: actions/download-artifact@d3f86a106a0bac45b974a628896c90dbdf5c8093 # v4.3.0
        with:
          name: film
          path: film
      - uses: mikejmckinney/slop-gate/film@v1
        with:
          dir: film
          media-url: https://media.example/pr-${{ github.event.number }}
          openrouter-api-key: ${{ secrets.OPENROUTER_API_KEY }}
```

`media-url` is a public address where the same files can be opened. Without it
the comment has the words only, and names the run whose artifacts hold the files.

- **Only what changed is sent.** A still that looks the same as before is left
  out, and if they all do, no model is asked. That needs films that come out the
  same each time: fix the clock, the random numbers and the input.
- **It asks two questions.** What got worse, and whether each thing under `must`
  can be seen, before and after. Asked about one picture, models say "partly" of
  things that are plainly there, so only a change from before to after counts.
- **It can't see motion.** In the
  [pilot](bakeoff/video/walkthroughs/README.md) stills missed small shaking and
  uneven movement. Measure those, and have somebody watch the film.
- **It never blocks**, and an outage of the model still posts what was measured.
- **Tried on one game** on 2027-01-02: it named ten faults out of ten put in on
  purpose (flames not drawn, characters facing backwards, a minimap upside down)
  and both visible faults of a real change, in three runs out of three. It had
  nothing to say about three harmless changes. All of these were plain to see,
  so expect it to miss subtler ones. Three stills cost about 3 cents, and a film
  of five scenes where most changed about 10.

## Keys that no branch can read

A `pull_request` workflow comes from the PR, so anybody who may push a branch to
the repository can change it and read its secrets. To keep the key from them, put
it in an environment and call the reviews from workflows that GitHub always takes
from the default branch:

1. In the repository's settings, make an environment, for example `production`.
   Under "Deployment branches and tags" choose "Selected branches and tags" and
   add `main` alone. In a private repository that needs GitHub Pro, Team or
   Enterprise.
2. Add the key there, change the workflows as below and merge them.
3. Delete the repository secret of the same name. Until then every branch can
   still read that one.

The image, audio and documentation review moves to a workflow of its own. It reads
the PR's files and runs none of them, which is what makes this trigger safe here:

```yaml
name: slop-judge
on:
  pull_request_target:
    types: [labeled, synchronize]
permissions: {}
jobs:
  slop-judge:
    if: >-
      contains(github.event.pull_request.labels.*.name, 'slop-judge')
      && github.event.pull_request.head.repo.full_name == github.repository
    runs-on: ubuntu-24.04
    timeout-minutes: 30
    environment:
      name: production
      deployment: false
    permissions:
      contents: read
      pull-requests: write
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          ref: ${{ github.event.pull_request.head.sha }}
          fetch-depth: 0
          persist-credentials: false
      - uses: mikejmckinney/slop-gate/judge@v1
        with:
          openrouter-api-key: ${{ secrets.OPENROUTER_API_KEY }}
```

Filming runs the PR's code, so it stays in a `pull_request` workflow without
secrets. Give it a concurrency group per PR, here with a label `film` that asks
for it:

```yaml
name: film
on:
  pull_request:
    types: [labeled]
permissions: {}
concurrency:
  group: film-${{ github.event.pull_request.number }}${{ github.event.label.name != 'film' && format('-other-label-{0}', github.run_id) || '' }}
  cancel-in-progress: true
```

A second workflow starts when that one is done. It has no such group: GitHub
doesn't promise to start one report before the next, so a late one could stop
newer filming. `labels` settles it instead. A report whose label was put on again
since its films were started posts nothing and leaves the label to the newer ones:

```yaml
name: film-report
on:
  workflow_run:
    workflows: [film]
    types: [completed]
permissions: {}
jobs:
  report:
    # Another label ends `film` as `skipped`, and asking again as `cancelled`.
    if: >-
      contains(fromJSON('["success", "failure"]'), github.event.workflow_run.conclusion)
      && github.event.workflow_run.head_repository.full_name == github.repository
    runs-on: ubuntu-24.04
    environment:
      name: production
      deployment: false
    permissions:
      actions: read # the other run's artifact
      pull-requests: write # the comment, and when the label was put on
    steps:
      - if: github.event.workflow_run.conclusion == 'success'
        uses: actions/download-artifact@d3f86a106a0bac45b974a628896c90dbdf5c8093 # v4.3.0
        with:
          name: film
          path: film
          run-id: ${{ github.event.workflow_run.id }}
          github-token: ${{ github.token }}
      - uses: mikejmckinney/slop-gate/film@v1
        with:
          dir: film
          labels: film
          pull-request: ${{ github.event.workflow_run.pull_requests[0].number }}
          openrouter-api-key: ${{ secrets.OPENROUTER_API_KEY }}
```

What the first workflow hands over was made by the PR's code. Treat it as such:
never run it, and check its type before you publish any of it.

GitHub [blocks `pull_request_target`](https://github.blog/changelog/2026-11-02-pull_request_target-blocked-by-default-december-2)
in public repositories unless a policy allows it, and lets a job of that event into an environment
[by the rules for the default branch](https://github.blog/changelog/2025-11-07-actions-pull_request_target-and-environment-branch-protections-changes/).

## Listening review (advisory)

The same `slop-judge` job also listens to the audio a PR changes. Two audio
models, `google/gemini-3.1-pro-preview` and `google/gemini-4-argon`, report
defects by time range using the pattern names from the audio antipattern list:
metallic shimmer, pitch wobble, reverb wash, voice drift, repetition without
purpose, disconnected sections and the rest. In the
[bakeoff](bakeoff/listen/README.md) the pair placed all six planted defects
and made no medium or high finding on the clean clips, at about $0.014 per
30-second clip. That was at each model's default effort. The review now asks
for `judge.reasoning_effort`, `high` by default, which has not been through the
bakeoff.

- **Each finding says how it was found.** The report lists time range,
  pattern, what the model heard, its confidence with "model listening" as the
  basis, and the fix from the antipattern list. It is inference, not
  measurement and not a human listening check: listen to the range before
  acting on it.
- **It checks the words when you give it the words.** Put the script or
  lyrics in a `<name>.script.txt` or `<name>.lyrics.txt` file next to the
  audio. `thinkingmachines/inkling` transcribes the audio and the comparison is
  done in code, so "expected 1250, heard 12050" or a dropped word shows up as a
  plain diff. Chinese, Japanese and Thai, which don't put spaces between
  words, are compared character by character. Write the file as text: "1,250 m"
  and "B-12" match a narrator saying "1,250 meters" and "B12". A file longer than five minutes
  gets no diff, and the report says so, since only its start is transcribed.
- **It reads the brief.** A `<name>.prompt.txt` file or a manifest `spec`
  tells the models what the file is meant to be, so a deliberate distortion or
  a steady loop isn't reported as a defect.
- **It reads only regular files in the checkout.** Sidecars, images and audio
  reached through a symlink are ignored, so a PR can't point a sidecar at a
  file outside the repo and have it sent to the model.
- **It never blocks and it caps cost.** At most 10 audio files per run, the
  first five minutes of each. Set `judge.audio_models`,
  `judge.transcribe_model` or `judge.max_audio` in `.slop-gate.yml` to change
  that.

## Documentation check (advisory)

A readme goes wrong when the code moves and the sentence stays. Name the
documents to watch, and the `slop-judge` job also asks a model which of their
statements a PR leaves false:

```yaml
judge:
  docs: [README.md, "docs/**/*.md"]
```

It is off until you set `judge.docs`. The model gets the whole document and the
PR's diff, without drawings, JSON, CSV and lock files.

- **A finding has to quote the document and name a line of code.** Both are
  looked up before it is reported. One that quotes words the document does not
  have, or a line that is not there, is left out and counted.
- **It reports what is false, not what is missing.** A new feature the readme
  does not mention yet is not a finding.
- **To check a whole document once**, run `python -m slopgate facts README.md`
  with `OPENROUTER_API_KEY` set. A model picks up to 60 statements, the code
  that settles each is searched for, and the model rules on what it is shown.
  What that does not settle is listed as such. It is only shown files that git
  tracks, and never one that `exclude` names, a document, a lock file, an SVG
  or an env file (`.env`, `.env.local`, `prod.env.local`).
- **It never blocks.** `judge.docs_models` sets the models, by default
  `anthropic/claude-opus-5.6` alone.

This is what it wrote when three limits in this repository's code were lowered
and this readme was left alone (all four are right, 8 cents):

| Line | The document says | The code | Where |
|---|---|---|---|
| 488 | 5 sets a run (`judge.max_sets`) | By default at most 3 sets are sent per run (DEFAULT_MAX_SETS = 3). | `slopgate/judge.py:254` |
| 499 | At most 20 images per run by default | The default cap is 12 images per run (DEFAULT_MAX_IMAGES = 12). | `slopgate/judge.py:491` |
| 502 | most 20 images and 60 sheet cells to two models | With the defaults a run is capped at 12 images, not 20, alongside the sheet cells. | `slopgate/judge.py:491` |
| 539 | At most 10 audio files per run | The default cap is 6 audio files per run (DEFAULT_MAX_AUDIO = 6). | `slopgate/listen.py:92` |

It was also tried on five past changes to a private repository with a
4,000-line readme. Opus 5.6 listed 11 false statements and
`google/gemini-4-argon` seven of the same 11. Each was looked up by hand, and
all were false. `google/gemini-4-neon` returned nothing readable on two of
three. That is one run, so expect misses. Cost follows the document's length:
about 45 cents a push with that readme (235,000 characters), and every document
that `judge.docs` matches is a call of its own.

The whole-document run is slower, dearer and less sure. On the same readme with
Argon it took about nine minutes and $5.35. Of 60 statements 45 matched the
code, 11 were not settled, and four were called false. Three of those were. The
fourth was right, and the line that proved it was not in what the model was
shown.

## Settings to pair with it

- **Attribution at the source.** In Claude Code's `.claude/settings.json`,
  `attribution.commit` and `attribution.pr` set to `""` remove the
  `Co-Authored-By` trailer and the PR footer, and `attribution.sessionUrl`
  set to `false` removes the `Claude-Session` link that cloud and Remote
  Control sessions add ([example](examples/.claude/settings.json),
  [reference](https://code.claude.com/docs/en/settings-reference#attribution-sessionurl)).
  A cloud session that clones several repositories reads only the plugin
  keys from each repo's settings file, so add a line to the repo's
  `CLAUDE.md` as well (this repo's imports [`AGENTS.md`](AGENTS.md), which
  has it). Some Claude Code versions
  have ignored the setting, so the PR check stays as the backstop.
- **Footers you can't turn off.** Some agent tooling adds a footer to
  everything it writes through GitHub (PR descriptions, issue bodies,
  comments, reviews) and puts it back on every edit. No repo setting stops it.
  - *PR descriptions:* pass `strip-attribution-footer: true` to the gate
    action and it deletes footer lines (and the rule above them) before
    the check reads the description. Fork PRs are skipped, since their token
    can't edit the PR, and so are descriptions by authors without write
    access (earlier versions stripped those too).
  - *Comments, reviews and issue bodies:* copy
    [`examples/.github/workflows/slop-footer.yml`](examples/.github/workflows/slop-footer.yml).
    It strips the footer from issue and PR comments, review comments, the
    text of PR reviews and issue bodies within a few seconds of each post or
    edit. Reviews and review comments on a fork PR are skipped, because the
    workflow token is read-only there; a backfill run picks them up. The job
    installs nothing, so a run takes seconds.
  - *What's already there:* run the same workflow from the Actions tab. With
    `apply` off it counts, per kind, what it would change and lists every
    line it would remove, with a link to its item; with `apply` on it edits
    every PR description (open or closed), issue body, comment and PR review
    that has a footer. Reviews have no repo-wide listing, so the backfill
    lists them PR by PR, one API call per PR. `python -m slopgate.footers backfill --repo owner/name`
    does the same locally through `gh`.

  In every case only a line that holds nothing but the footer is removed (a
  sentence that mentions one stays), only text by owners, members and
  collaborators is edited, slop-gate's own report comments are skipped, and
  only the footer block at the very end goes: a footer-like line further up, or
  one in code (a fence of either style, closed or not, or indented code), stays.
  The gate's check still reports a footer-like line anywhere in a PR
  description; removal is narrower on purpose, because it edits the text. Edits made with the workflow token
  don't start new workflow runs, so nothing loops. One gap: whether editing a closed PR's
  description triggers a gate run is untested, so such a footer may stay until
  the next backfill.
- **Rules for agent sessions.** Copy the "Copying files between repositories"
  section of [this repo's `AGENTS.md`](AGENTS.md) into yours.
- **Review.** Require one approving review from an account other than the
  PR author, dismiss stale approvals on new pushes, and require the
  `slop-gate` check.

## Audit a whole repo

The PR gate only looks at changed lines. To map the debt a repo already has,
copy [`examples/.github/workflows/slop-audit.yml`](examples/.github/workflows/slop-audit.yml)
into the repo and run it from the Actions tab. It checks every tracked file,
puts the report in the job summary, saves the full list as the
`slop-audit-findings` artifact (JSON and Markdown), and doesn't fail unless
you set `fail-on-errors`.

To fix what it finds:

1. Mechanical fixes, run locally and reviewed like any other diff:
   `ruff check --fix --select F401,F841,F541 .`, `ruff format .`, and
   `npx @biomejs/biome@2.6.3 lint --write --config-path <slop-gate>/configs/biome.json .`.
2. Everything else needs a person or an agent: give it `slop-audit.json`,
   one file at a time, and have it rewrite the flagged passages. Each finding
   carries the rule and the fix.
3. Re-run the audit, then turn on the PR gate so the debt doesn't come back.

Split a large cleanup into several PRs by check family (`only: prose`, then
`code`, then `media`) so each one is reviewable.

## Run it locally

Requires Python 3.13, [Vale](https://vale.sh) 3.25+, Ruff, Node (for Biome),
and ffmpeg for audio.

```bash
pip install -r requirements.txt
PYTHONPATH=. python -m slopgate check --repo ../my-repo --base origin/main --head HEAD
PYTHONPATH=. python -m slopgate check --repo ../my-repo --all --only prose  # whole repo
python -m unittest discover -s tests -t .
```

`SLOPGATE_BIOME` and `SLOPGATE_RUFF` point at specific binaries when they
aren't on `PATH`.

## Limits

These checks are patterns, not authorship detection, and plenty of human
writing trips them. They also miss what needs judgment: invented citations
and statistics, paragraphs that repeat each other, comments that restate the
code. Whether a readme is still true is the advisory
[documentation check](#documentation-check-advisory)'s job, and it reads only
the documents you name. Image defects such as malformed hands or garbled lettering get the
advisory vision review described above, which is a second opinion, not a gate.

Video checks read metadata and frame statistics. They can't judge flicker,
drift, motion, physics or lip-sync, and a passing file may still look wrong at
playback speed. The [film review](#film-review-advisory) sends a model stills, never
motion, and only of scenes a repository films of itself.
