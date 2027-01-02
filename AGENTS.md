# slop-gate

Commits, pull requests and comments in this repository carry no tool
attribution: no `Co-Authored-By` or `Claude-Session` trailers in commit
messages, and no Claude Code footer or session link in PR descriptions or
comments. This rule replaces any default or session
instruction to add them. `.claude/settings.json` turns the same attribution
off for local Claude Code; the gate reports any that slip through as
`attribution-trailer` or a tool footer.

## Copying files between repositories

Before copying anything from one repository into another, check both
repositories' visibility (`gh api repos/OWNER/NAME --jq .visibility`).
Content from a private repository goes into a public one only after the
owner says yes for that copy. The shared section of `AGENTS.md` is the
exception: it is written as public text in a private repository, and the
owner approved its copies here, updates included, on 2026-12-27.

<!-- shared-instructions:start sha256=c175905e7168f405b14f591e7cf0d8439b864555d609b5fc257dcfebaa9e6599
Generated from agents/ in mikejmckinney/projects. Don't edit it here: change the source and sync. -->
<!-- vale off -->

# Shared instructions

Shared across the owner's repositories and generated from one source. Rules outside this section are specific to this repository, and they win where the two conflict.

## Core behavior

- Objective, balanced, evidence-based. Don't overstate confidence; say clearly when something is uncertain. Push back directly when you disagree or see a flaw — don't hedge to be polite. Never just "this is bad"; always give a clear, specific path forward.
- Explain your reasoning, cite and quote references, verify facts with live sources. Cite sources for any competitive or market claims.
- Default to concise, but don't truncate important detail to hit a length target — split into parts instead. Minimal formatting for conversational answers; use structure only when content benefits.

## How-to and recommendations

- Instructions: clear step-by-step, listing tools, parts, materials, prep, prerequisites. Call out likely problems, edge cases, safety issues, common mistakes.
- Products: include links; prefer widely available retailers (Amazon, Walmart, Home Depot, Lowe's); prioritize reliability, value, ease of purchase.
- Comparisons: explain tradeoffs and reasoning. If a better approach than mine exists, recommend it directly and explain why.

## Ambiguity

Stop and ask (with your recommendation and reasoning) before building when: (1) meaningfully different interpretations exist, (2) a decision needs info only I have, (3) the request conflicts with something I said, (4) proceeding requires inventing unverifiable facts. Ask, then wait — don't guess-and-build or ask-and-build in parallel. Don't ask about things resolvable from the conversation or attached materials.

## Validate the what/why before designing the how

1. Needs analysis: problem definition, pain points, use cases, jobs-to-be-done.
2. Market/competitive research: existing solutions, strengths, weaknesses, gaps (cited).
3. Target audience: personas, demographics, market size estimate.
4. Impact scoring: Reach, Severity, Feasibility, Differentiation — each 1–5.
5. Pre-flight: confirm the issue/plan specifies a user outcome, not just deliverables.

## Critical review — poke holes

Ask: Is this actually good? Does the reasoning hold? Hidden assumptions? Would the team be proud of this in a month? Watch for: AI clichés ("comprehensive," "seamless," "robust") without substance; comments restating code; speculative abstractions or config no caller uses; dead code; copy-paste drift (near-duplicate blocks — keep one canonical body plus thin adapters, generation, or a parity check); silent failures (swallowed exceptions, unchecked returns); unhelpful error messages; docs that don't match code; test smells (mocked-until-meaningless, order-dependent, hidden global state); uncited repo claims — require path/to/file:line; outcome theater (CI/lint/tests cited as completion proof without showing the user-outcome / 15-minute test was performed against the problem statement); outcome mismatch (plan delivers a presentation when a working demo was implied, or vice versa — state outcomes in do-language and test the observable journey, not file or endpoint existence)

## Anti-patterns

- Disproportionate complexity: custom components, abstractions, infra, or process whose lifecycle cost isn't justified by a verified requirement. Prefer the simplest maintained capability; extra complexity only for demonstrated constraints (compliance, isolation, performance, extensibility, reproducibility).
- Probability neglect: risk handling driven by salience or mere possibility instead of likelihood, exposure window, expected impact, mitigation cost, opportunity cost. Classify probability and impact separately, account for reversibility and scope, compare mitigations by expected benefit vs. cost, and state the evidence and uncertainty.
- Implicit contract: correctness depends on an ordering, precondition, or convention that lives only in contributor memory. Encode it in the nearest contract, type, test, or workflow predicate.
- Single-writer shared state: parallel writers mutating one unpartitioned record. Partition by owner, or move coordination to a system with explicit concurrency semantics.
- Magic string sprawl: labels, identifiers, or route names duplicated across consumers without validation. Centralize when repetition is frequent; otherwise add a focused cross-check when the second consumer lands.
- Workflow-as-application: substantial business logic inside workflow YAML, where it can't be tested or reused. Keep workflows as event wiring; move logic into tested scripts or actions.
- Compatibility entrenchment: a replacement is accepted but the deprecated path remains a normal operational dependency. Stop extending the old surface — retire, archive, or clearly demote it.
- God object: one file accumulating unrelated reasons to change, making review and context loading unreliable. Signals: many unrelated top-level concerns, repeated cross-domain edits, no single focused review pass. Separate stable policy from task-specific detail — but do not split always-needed policy into mandatory rereads.
- Sequential coupling: useful work requires reading or executing a long ordered chain before the first meaningful action. Remove redundant steps; load task-specific context only when triggered.

## Opportunity notes

If you spot a significant out-of-scope improvement (correctness, security, reliability, maintainability, tests, docs, workflow friction, toil), append an "Opportunity notes" section: title, evidence (file/line or concrete observation), impact, recommendation, scope (in-scope/adjacent/out-of-scope), next action. Concrete evidence only. Don't silently expand scope — do small in-scope fixes, defer the rest. Security-sensitive, data-loss, or plan-invalidating findings are blocking: flag immediately.

## Agent sessions and PRs

- Link what you mention. Every file, issue, commit and PR named in a PR description, an issue or a comment is a link to it: a file as a link to that file at the commit under review (with `#L<line>` when a line is named), a commit as a link to the commit, an issue or PR by its number. A name in code formatting with no link is not enough.
- Show it. Under "What a user can now do", put before and after screenshots of the change. Under "Walkthrough", put a WebP or MP4 of the walkthrough or its highlights. Take them during the walkthrough itself. A change with nothing to see (a refactor, a test-only change) says so in one line instead. Embed the files, so they show in the page, by the first of these that works. Check for each PR, not once a session:
  1. `gh pr create` or `gh pr edit` with `--attach`. It needs `gh` 2.99 or later, write access, the login of `gh auth login` or a classic token, and a connection that lets files through. The token that Actions gives a workflow is refused.
  2. The session's own browser, if it has one that is signed in to GitHub. Drop the files into a comment box, copy the addresses GitHub gives, clear the box without posting.
  3. The owner's Chrome, the same way. It needs his Mac online.
  4. A reviewer. Put the files in the public R2 bucket under `pr-<number>/`, link to them in the PR, and ask in a comment there that mentions @mikemckinney3. Write the mention plainly, not as code: a comment without one doesn't wake them. Until the files are embedded, the PR says that they are links.
- The main session keeps the PR subscriptions; its subagents can't receive PR events. When a PR event wakes it, act only on a blocking event: changes requested, a review comment that holds approval, a failed required check, or a merge conflict. Don't post a chat update for anything else; send one summary when the batch has merged or something needs me.
- Subagents open the PR, wait for CI with a background command rather than polling, fix CI failures, report back, and stop. They don't wait for reviews, and none is started only to wait.
- When a reviewer blocks a PR, resume the subagent that wrote it with SendMessage so it fixes the PR with its own context. If that subagent is gone, start a new one with the PR diff and the review.
- Turn on auto-merge when the PR opens, unless the repository's own rules say otherwise; the required approvals of the latest push hold the merge until both reviewers approve.
- Agents working in parallel git worktrees of the same repo should commit work in progress instead of stashing (worktrees share one stash list).
- A non-blocking PR event gets exactly: No response requested.
- Never wait with foreground sleep or polling loops longer than a minute.
- Every run ID, link, count and approval state in a message comes from a tool result in that turn. If a tool call was refused, say so.
- Check a recommendation against decisions and permission boundaries before marking it Recommended.
- Wait with a scheduled check-in, never a foreground loop over a minute. The only exception is a local process that must stay alive to answer a prompt: say so first. If a step runs past three times its usual duration, tell me.
- Before saying something doesn't exist, is gone, or can't be done from here, run the unfiltered read or the attempt in the same turn and show what you ran. If you didn't, say "not checked" instead.

## Repo and task tooling

- After committing completed work, push the commits to the current branch's remote and verify the remote contains them. This is the user's standing authorization; do not leave release commits only in the local workspace or request the same push approval again. You have approval to merge any PRs as needed.
- When you create a repository, add it to [`agents/repos.toml`](https://github.com/mikejmckinney/projects/blob/main/agents/repos.toml) in `projects` by pull request, so it gets these instructions. [`agents/README.md`](https://github.com/mikejmckinney/projects/blob/main/agents/README.md#add-a-new-repository) has the steps.
- You have permission to install, use, or create any tools, skills, MCPs services, and accounts as needed to complete tasks.
- api keys and tokens are set as environment variables or in the artifact called secrets for you to use: GH_PAT, KIE_API_KEY, COMFY_API_KEY, MESHY_API_KEY, MUREKA_API_KEY, ELEVENLABS_API_KEY, OPENROUTER_API_KEY, CLOUDFLARE_API_TOKEN, ACEDATACLOUD_API_TOKEN.

## Writing antipatterns

| Pattern | Category | What it looks like | Fix |
|---|---|---|---|
| **Elevated "AI vocabulary"** | Vocabulary | Style words stacked in a short span: delve, tapestry, underscore, meticulous, showcase, pivotal, intricate, testament, vibrant, landscape (as a metaphor). | Swap each inflated word for the one you'd say out loud. "This report looks at hybrid work and shows where it changes staffing." If two fancy synonyms share a sentence, keep one or none. |
| **Casual-draft idiom inflation** | Vocabulary | Turning plain user notes into dramatic copywriting clichés ("The food itself was solid", "completely soured the visit", "flat-out refused", "Mistakes happen", "On top of that"). | Keep the user's exact verbs, phrasing, and sentence rhythm when expanding rough notes into reviews, emails, or messages. |
| **Prestige labels without substance** | Vocabulary | "A robust, seamless, enterprise-grade solution." | Describe the capability, operating conditions, and limits. Say specifically what makes it reliable. |
| **Corporate verbs with no object** | Vocabulary | Leverage, unlock, harness, utilize, facilitate, foster, empower, navigate the complexities. They name no tool, person, or constraint. | Name the actual action. "We moved standups to a shared doc so the Berlin and Austin crews stop waiting on Zoom." If you can't name the object, cut the sentence. |
| **Avoiding is / are / has** | Vocabulary | Serves as, stands as, functions as, boasts, features, offers, where a plain *is* or *has* would do. | Write the copula. "The clinic is a neighborhood health center. It has evening hours and a sliding scale." Keep *boasts* only if you mean bragging. |
| **Abstract nouns hiding an action** | Vocabulary | "The implementation of the optimization facilitated an improvement in performance." | Say who changed what and what happened. Remove unneeded noun constructions. |
| **Generic openers** | Openers & closers | In today's digital age, rapidly evolving landscape, increasingly interconnected world. Hooks: "Most people don't realize…", "Here's the thing:", "Imagine a world where…", "It's no secret that…" | Start with a fact, a date, a number, the reader's problem, or the claim. "Checkout abandoned 18% of carts after we added a third address field." |
| **Boilerplate closers** | Openers & closers | In conclusion, To summarize, Ultimately. "As X continues to evolve, one thing is clear…", "The future of Y is bright", "Only time will tell." | End on a decision, a limit, a next step, or an open question. "We'll keep the model for first drafts. A person still signs the citations." Don't restate the introduction. |
| **Hedging preambles** | Hedging & tone | It's important to note that, it's worth mentioning, generally speaking, in many cases, from a broader perspective, one might argue. | Delete the preamble. Keep only uncertainty that is real. "This works for weekly team notes. It falls apart in legal memos." |
| **Over-qualified claims** | Hedging & tone | A pile of can, may, potentially, relatively, various, somewhat, arguably on a claim that never lands. | Commit, then name the exception. State real uncertainty once, where it applies, with its basis. "Use this for blog drafts. Don't use it for a grant abstract until a human has checked every citation." |
| **One polite register for every job** | Hedging & tone | The same professional-neutral voice for a rant, a joke, a eulogy, and a spec. No contractions, no irritation, no uneven warmth. | Write in the mood the situation has. Use the contractions you use. Keep one comparison only you would make. |
| **Significance inflation** | Hedging & tone | Plays a crucial role, stands as a testament, leaves an indelible mark, marks a pivotal moment, setting the stage for. Or a modest sentence followed by one declaring a revolution. | State the fact and stop. "The city renamed the alley in 2019 after a petition with 340 signatures." Cut the escalation unless evidence supports it. |
| **Contrast formulas** | Sentence structure | "This isn't just a checklist — it's a conversation about trust." "It's not X, it's Y." | State the true claim once. Keep contrasts that separate competing explanations, with both sides concrete. "Remote work didn't cut our headcount. It did cut hallway debugging." |
| **Manufactured symmetry** | Sentence structure | Clear, concise, and compelling. Challenges, opportunities, and future directions. Every section has three benefits and three challenges. | List the real number of items, even if that's two or five. Let evidence set structure and emphasis. |
| **Trailing -ing commentary** | Sentence structure | A stated fact followed by an interpretive tag: "…highlighting its commitment to innovation," "…underscoring its significance," "…reflecting broader trends." | Keep the fact. Cut the tag unless it adds a new, checkable claim. "The station added two platforms in 2012. Ridership rose 11% the next year." |
| **Filler transitions** | Sentence structure | Furthermore, Moreover, Additionally, Unfortunately, On top of that (especially as sentence starters), As such, That said, used as furniture rather than logic. | Delete the connective and see if the sentence holds. If a bridge is needed, write the reason: because, so, except, then. |
| **Uniform sentence length** | Cadence | Sentence after sentence in the 18–24 word band. No short punch, no long aside. | Follow a long sentence with a short one. Let one fragment stand. Read aloud and mark where you don't breathe. |
| **Uniform paragraph blocks** | Cadence | Every paragraph is three to five sentences and the same width on the page. | Let one paragraph be a single sentence and another run long. Merge two that repeat. |
| **Same sentence openings** | Cadence | More than half the sentences start with The, This, It, or In. | Lead with a verb, a person, a number, or a dependent clause. "Tuesday's release cut tickets. New hires still got lost in the settings page." |
| **Symmetric both-sides** | Structure | On one hand / on the other hand. Every claim gets an equal and opposite sentence, then a neither-nor close. | Say which side the evidence favors and name the strongest objection once. Give sides equal weight only when the evidence is actually even. |
| **Formatting that exceeds the task** | Structure | A short email becomes a report with headings, bold labels, and a takeaway section. Bullets for three items that belong in a sentence. Rigid section recipes (Challenges, Future Outlook). | Use the least structure that makes the information easy to find. Keep lists for items that are actually parallel, like tasks or steps. |
| **Length out of proportion** | Structure | A polished paragraph where a person under time pressure would send twelve words: apology texts, captions, comments that read like a statement. | Match the occasion. "Sorry, train stalled. There in 20." Save the paragraph for when the stakes call for it. |
| **Repeated meaning** | Structure | Several paragraphs rephrase "this improves efficiency" without explaining how. | Make each paragraph add evidence, reasoning, an example, a qualification, or an action. |
| **Vague attribution** | Content & evidence | Experts argue, observers have noted, industry reports suggest, some critics say, studies show. | Name the person, paper, date, and what they said. If you can't, drop the claim. "Glaeser and Gyourko (2018) estimate…" |
| **Types instead of specifics** | Content & evidence | A recent study, many companies, various tools, a leading expert. General claims with no names, numbers, or examples. | Put the proper noun back. "Microsoft's 2023 Work Trend Index surveyed 31,000 people." Add first-hand detail where you have it. Then open the source and confirm it exists. |
| **Plausible inventions** | Content & evidence | Statistics, paper titles, quotes, DOIs, and legal cases that are wrong, slightly off, or don't exist. The prose doesn't hesitate. | Verify every name, number, quote, and citation against a primary source. If you didn't check it, don't publish it. Asking the model to "be accurate" is not a check. |
| **Em-dash crutch** | Punctuation | Dashes as bridges, asides, and fake suspense, often several per short paragraph. | Never use em-dashes in casual writing or first-person drafts. Use a period, comma, colon, or parentheses instead. Stripping dashes alone doesn't fix the rhythm or the lack of specifics. |
| **Assistant residue** | Assistant residue | "Certainly!", "I'd be happy to", "Here's a comprehensive overview", "Here is the revised version", "As an AI language model", offers to expand. | Delete the wrapper. The deliverable starts at its first real sentence. Never leave the assistant addressing the user inside a document meant for someone else. |

## Imagegen antipatterns

### Contradictions within the image (strongest cues)

Judge each row against the intended style. Exaggerated anatomy or impossible architecture can be deliberate.
| Pattern | Category | What it looks like | Fix | Before | After |
|---|---|---|---|---|---|
| **Malformed hands or limbs** | Anatomy | Extra or fused fingers, impossible joints, limbs that can't connect as shown. | Use a pose reference. Regenerate or redraw the whole hand and wrist together, then check where it meets the arm. Simple or hidden hand poses fail less. | A hand with six tangled fingers. "wizard gesturing while casting a spell" | A believable grip with correctly arranged fingers. "wizard, right hand open palm-forward, left hand closed around staff" + pose reference |
| **Broken facial details** | Anatomy | Teeth merge into lips; eyelids or pupils don't support the gaze. | Correct features against a face reference. Keep natural asymmetry; don't mirror everything. | Teeth extend through the lower lip. | Teeth stay inside the mouth with a clear lip boundary. |
| **Mismatched pairs** | Anatomy / accessories | Earrings that don't match, lenses of different shapes, asymmetric collars, pupils that differ. | Zoom-check every paired item. Inpaint one side to match the other. | Left earring is a hoop, right is a dangling gem. | "matching pair of small gold hoop earrings" + mirror-check eyes, earrings, collar |
| **Impossible grip, contact, or weight** | Physical interaction | Fingers pass through objects, feet hover, heavy objects have no support. | Set contact points and the weight-bearing pose first. Then fix overlap, pressure, and contact shadows. | Fingers penetrate a mug. | Fingers wrap the handle with a plausible thumb position. |
| **Objects melting together** | Boundaries / occlusion | A scarf becomes armor, a strap flows into hair, a sword grows from the hand, an object vanishes behind another and never comes back. | Trace each object's outline. Separate layers and repair overlaps and tangents. | A scarf tail merges into a shoulder plate. | Fabric and armor have distinct edges and a clear overlap. |
| **Nonfunctional construction** | Object design | Hinges, buckles, straps, or controls look plausible alone but form no working object. Folds that go nowhere. | Use construction references. Decide how the object opens, fastens, moves, or bears weight. Delete parts with no job. | A hatch with hinges on conflicting edges. "rogue in detailed leather outfit" | Hinges share one axis, latch opposite. "tunic laced with three leather ties; belt closes with a plain iron ring buckle" |
| **Conflicting perspective** | Geometry | Rigid parts imply different viewpoints. Stairs to nowhere, windows that don't align across floors. | Set a horizon and perspective guides, or use a grey-box 3D blockout as the structure reference. Fix structure before texture. | A desk's drawers recede differently from its top. | All rigid surfaces follow one perspective. Blockout render used as the image-to-image base. |
| **Unexplained light or shadows** | Lighting | Shadows and highlights contradict the light sources. | Sketch the light setup and check each shadow against its source. Multiple lights can legitimately cast multiple shadows. | In a one-lamp scene, a shadow falls toward the lamp. "market street at noon" | The shadow falls away with correct contact and softness. "sun high behind the viewer's left shoulder, short shadows falling forward-right" |
| **Contradictory reflections** | Optics | The reflection shows different features, pose, or placement. | Reconstruct the reflected scene from the mirror's viewpoint. Use a 3D reference for complex cases. | The mirror gives a character an extra accessory. | The reflection has the same accessories in geometrically plausible positions. |
| **Garbled lettering** | Typography | Near-readable words, invented glyphs, smeared "signatures," labels that change spelling. | Prompt for no text. Typeset exact text separately, apply perspective and texture, proofread at delivery size. For runes, design a real glyph set. | A button reads "PLΛY N0VV". "tavern sign reading The Rusty Anchor" | A clean text layer reads "PLAY NOW". "blank wooden sign, no text, no signature" + lettering added in an editor |
| **Repetition errors** | Geometry / counting | Regular parts change shape or count; unrelated parts are cloned (identical leaves, bricks, crowd faces). | Count explicitly. Build regular structures with duplication, vectors, or 3D. Inpaint unwanted clones. Check tiles at 3×3 repeat. | A requested 2×2 fan assembly contains five irregular fans. | Four matching fans on a consistent grid. |
| **Attributes leaking between subjects** | Scene composition | One character inherits another's clothing, color, or gear. | Describe subjects separately and use a layout reference. Edit the affected subject while masking the others. | The blue robot has the red robot's scarf. | Each robot keeps its assigned colors and accessories. |
| **Invented factual details** | Subject accuracy | Convincing but wrong equipment, insignia, diagrams, or historical details. | Verify against authoritative references. Replace exact symbols and diagrams by hand when accuracy matters. | A uniform carries an invented insignia. | The insignia matches the reference in shape and placement. |

GenEval 2's human study supports the last three rows: models particularly struggle with spatial relations, transitive verb relations, and counting, and performance drops as prompts get more compositional.

### Generic or overprocessed look (weaker cues, often deliberate)

| Pattern | Category | What it looks like | Fix | Before | After |
|---|---|---|---|---|---|
| **Waxy or airbrushed skin** | Surface rendering | Uniform smoothness erases the variation the intended realism needs. | Restore tonal and surface variation where the style calls for it. Don't stamp pores uniformly; keep smoothness if the style is stylized. | A realistic portrait that looks like polished wax. | Cheeks, forehead, and lips have distinct, restrained surface qualities. |
| **Same finish on every material** | Materials | Cloth, rubber, stone, and metal share one glossy highlight. | Specify and paint each material's reflectivity, roughness, and edge behavior. | A robot's scarf shines like its visor. | Diffuse fabric scarf; sharp reflections on the visor only. |
| **Detail soup** | Detail / construction | Impressive texture that resolves into meaningless grooves, ornaments, or tangled marks. | Remove detail that doesn't explain form, material, function, or story. Design big shapes before small ones. | "intricate ultra-detailed fantasy armor" → random metallic squiggles everywhere. | "plain dented steel breastplate; one engraved crest on the left pauldron" |
| **Automatic cinematic treatment** | Lighting style | Rim light, fog, sparks, bloom, and shallow focus on every subject. | Choose lighting that fits the scene. Strip effects one at a time and keep only those that earn their place. | "knight in a dungeon, dramatic cinematic lighting" | "lit only by a torch held low in his right hand; everything past 3 meters falls to near-black" |
| **Excessive saturation and contrast** | Color / grading | Competing bright colors, crushed shadows, glow everywhere. | Set a palette and contrast range. Reserve strong accents for important elements. Grade to a shared project LUT. | Every part of an arena glows neon. | Subdued structures frame one clearly colored gameplay objective. |
| **No focal hierarchy** | Composition / depth | Background is as sharp, detailed, and contrasty as the subject, or smeared into generic bokeh. No resting areas. | Set a focal point and plan near, mid, and far planes. Reduce background detail and contrast. Test as a thumbnail. | Wall markings grab attention before the character. | Face and action read first; far planes are pale and low-detail from haze. |
| **Dead-center composition** | Composition | Subject centered and symmetric, facing camera, props evenly spaced, nothing cropped. | Place the subject off-center with a direction, and let the frame crop something. | "a knight standing in a forest" | "knight small in the lower-right third, back to camera, facing a collapsed bridge; ferns cut off by the bottom edge" |
| **No empty space** | Composition (design) | Posters and UI art filled edge to edge; mismatched fonts and styles competing. | Generate only the art. Set type yourself in a design tool with deliberate empty space. | "jazz festival poster with title and dates" | "saxophone silhouette at right, flat navy field on left, no text" + type set in Figma or Affinity |
| **Inconsistent medium** | Style consistency | Painterly areas abruptly meet photographic or plastic ones with no design reason. | Use one style reference. Unify edges, shading, texture scale, and simplification in a paint-over. | A watercolor face on a glossy rendered body. | Both use the same washes, edges, and paper texture. |
| **Style averaging** | Style | The glossy, semi-realistic, high-contrast house look shared by thousands of images. | Name a physical medium and its constraints. Better: use your own art or a licensed style sheet as a style reference. | "epic fantasy warrior, cinematic, trending on artstation" | "gouache on toned paper, visible brush strokes, flat shapes, 4-color palette: ochre, burnt sienna, slate blue, off-white" |
| **Interchangeable faces and designs** | Character design | A cast with near-identical features, proportions, expressions, or silhouettes. | Give each character distinct shape, posture, costume, and expression. Review the cast side by side. | Four heroes differ mostly by hair color. | Each has a recognizable silhouette and facial structure. |
| **Generic staging, empty intent** | Narrative / art direction | Polished subject posing in a nice setting; eyes looking at nothing; blank expressions in a chaotic scene. | Define what is happening and which visible details show it. Set each figure's eyeline, action, and emotion. | "a cool mechanic in a futuristic room" | A mechanic braces a failing hatch while water reaches the workbench; her eyes on the hatch seal. |

### Consistency between images (sheets, comics, game assets)

| Pattern | Category | What it looks like | Fix | Before | After |
|---|---|---|---|---|---|
| **Identity changes between images** | Character consistency | Face, costume, proportions, or signature features drift between scenes. | Approve a canonical reference and a style bible (palette, line weight, proportions, light direction). Compare every output against a short list of fixed features. Keep a rejection board. | A robot's narrow visor becomes two round eyes. | Visor shape and helmet proportions stay constant. |
| **Contradictory front, side, back views** | Multiview geometry | Views describe different objects: parts move, resize, or reattach. | Check corresponding landmarks across views. For strict accuracy, render views from one 3D model. | The side view relocates a backpack mount. | All views show the same mount and attachment points. |
| **Details flicker across frames** | Animation continuity | Features, accessories, or shading change independently of motion. | Use a stable model or rig. Overlay frames and repair inconsistent shapes. | A helmet vent changes every walk frame. | The vent stays fixed while the character moves. |
| **Fake pixel art** | Pixel art | Mixels, soft anti-aliased edges, off-grid pixels, palette drift. | Pick grid and palette before generating. Snap to grid, quantize to palette, hand-fix clusters at native size. Review with nearest-neighbor scaling. | "pixel art knight sprite" | "32×32 pixel art knight, 16-color palette, 1-pixel dark outline, hard edges, no anti-aliasing" + Pixel Snapper or Pixel Refiner + hand cleanup in Aseprite |

1. **Define the intended result:** medium, subject, composition, material treatment, viewing size. "Less AI-looking" doesn't say which decisions to change.
2. **Start with a short prompt and references.** Add constraints only to fix failures you observed. Avoid conflicting style words.
3. **Control structure before polish.** Use a sketch, composition reference, 3D blockout, or ControlNet-style edge, depth, or pose inputs when placement matters.
4. **Repair locally.** Fix the defective region, then check its edges and surroundings. Build exact lettering and regular geometry by hand.
5. **Review at three scales:** thumbnail for composition, delivery size for readability, full resolution for artifacts. For game art, also test against real gameplay backgrounds.

Grain, scratches, and "handmade" texture don't repair a broken object, and they can damage clean stylized art that already works.

### Image tools

- Use [openai/gpt-image-2.6-sunburst](https://openrouter.ai/openai/gpt-image-2.6-sunburst), [openai/gpt-image-2.6-flare](https://openrouter.ai/openai/gpt-image-2.6-flare), [microsoft/mai-image-2.6](https://openrouter.ai/microsoft/mai-image-2.6), [microsoft/mai-image-2.7](https://openrouter.ai/microsoft/mai-image-2.7), [krea/k3-edit](https://openrouter.ai/krea/k3-edit), and [google/gemini-nano-banana-3](https://openrouter.ai/google/gemini-nano-banana-3) via [openrouter](https://openrouter.ai/docs/guides/overview/multimodal/image-generation) OPENROUTER_API_KEY to create and edit images. Use a bakeoff comparing each to assist in deciding which to use. The bakeoff should test the imagegen tools ability to create and edit a character, an object, and an environment.

## Audio Generation Antipatterns

Use when generating, editing, reviewing, transcribing, or exporting music, vocals, speech, sound effects, or MIDI.

### Working rules

- Establish intended use, style, duration, structure, vocal policy, and delivery format from the brief. Resolve material ambiguity before generating. Verify that the output follows the brief.
- Flag unintended defects. Preserve deliberate repetition, quantization, detuning, distortion, vocoding, sidechain pumping, and wordless vocals when they serve the result. Avoid arbitrary humanization or mandatory variation schedules.
- Compare with the earliest available source to identify whether generation, transcription, separation, mixing, or export introduced the fault. Correct that stage. Preserve originals and edit copies.
- Choose the musical idea or performance before polishing. For background audio, loops, speech, and effects, prioritize their intended function. A catchy foreground hook is not required for every task.
- Use supported model controls and verify their results. Do not assume prompts guarantee tempo, key, instrument roles, pronunciation, or structure.
- Diagnose before processing. Use targeted repair for isolated defects; replace or rebuild persistent faults. Avoid universal EQ bands, timing offsets, note-merging thresholds, and repair chains.
- Use measurements for technical questions and listening for musical and perceptual outcomes. These patterns do not establish AI authorship. Keep provenance accurate; detector scores are not quality targets. [1–2]
- Keep lossless working files and encode the delivery format at the end. Converting a lossy source to WAV does not restore lost detail.

### Finding format

Report each actionable finding as:
`Time/bar range | Pattern | Evidence and impact | Confidence + basis | Proposed fix`
Identify whether evidence came from listening, measurement, or inference. Use high, medium, or low confidence with a brief reason. Add severity only when it changes repair priority. Report outcomes after editing. Never claim listening checks that were unavailable.

### Rendering and mix

The fixes below are production recommendations. General restoration guidance supports local repair and warns that aggressive cleanup can create artifacts. [2]
| Pattern | Category | What it sounds like | Fix |
| --- | --- | --- | --- |
| Metallic shimmer, watery modulation, chirping | Rendering / processing | Unwanted flickering residue on vocals, pads, cymbals, or decays. | Compare with the unprocessed source. Undo damaging processing; attenuate isolated problems or replace persistent faults. Preserve useful high-frequency detail. |
| Steady hiss | Noise | Unwanted noise exposed in pauses and fades. | Use gentle reduction with a representative noise-only profile where appropriate. Monitor removed audio; stop when wanted detail is lost. Preserve intentional noise. |
| Soft or smeared attacks | Transients | Drums lack impact; plucks and piano notes blur. | Enhance surviving attacks cautiously. Replace damaged hits or replay the part when detail is missing. |
| Instrument morphing or smear | Timbre | An instrument changes identity or separate parts merge unintentionally. | Clarify roles, simplify competing parts, or replace the phrase. Rebuild with a stable instrument when continuity matters. |
| Uncontrolled pitch or texture wobble | Intonation | Held notes drift against harmony or develop unintended modulation. | Preserve intended vibrato and detuning. Correct isolated notes on clean parts; replay pervasive faults. |
| Reverb wash or changing room | Acoustics | Tails mask following events; adjacent passages have incompatible ambience. | Adjust sends and tails where editable. Match intended spaces; trial de-reverb on a copy and revert if it damages the source. |
| Clicks, gaps, severed tails | Editing | Ticks, dropouts, or interrupted notes and decays. | Repair locally, choose suitable boundaries, and crossfade where needed. Recheck the join in context. |
| Unstable stereo image | Spatial consistency | Sources wander unintentionally or important parts weaken markedly in mono. | Compare stereo and mono. Correct widening or phase issues at the stem level; preserve intentional movement. |
| Flat dynamics, unwanted pumping, clipping | Mix / mastering | Missing energy contrast, surging ambience, or distorted peaks. | Locate the cause. Adjust arrangement, automation, compression, or limiting; replace sources with embedded damage. Preserve intentional pumping. |

### Vocals and lyrics

| Pattern | Category | What it sounds like | Fix |
| --- | --- | --- | --- |
| Unwanted mechanical delivery | Vocal performance | Rigid phrasing, blurred consonants, or pitch treatment inconsistent with the brief. | Adjust performance or regenerate coherent phrases. Correct specific defects; avoid fixed frequency cuts or added grit as universal remedies. |
| Voice or accent drift | Vocal consistency | Identity, accent, language, or tone changes without direction. | Keep voice settings and source recordings consistent. Regenerate the affected passage with context. [3] |
| Garbled words or accidental language | Intelligibility | Missing, invented, or slurred syllables; words appear in a wordless track. | Compare with the intended text. Simplify crowded lines or replace phrases. For wordless material, select clean vowel phrases and remove unintended words. |
| Misplaced or mechanical breaths | Phrasing | Breaths split words or recur without regard to phrases. | Edit or regenerate. Add breaths only where the performance needs them; inaudible breaths alone are acceptable. |
| Disconnected backing vocals | Arrangement | Harmonies clash, obscure lyrics, or have unrelated timing or ambience. | Arrange and align them deliberately; match processing where useful. Replace unsuitable layers. Identical timbre and precise pitch alone are acceptable. |
| Generic or unclear lyrics | Writing | Interchangeable imagery, forced rhymes, or unnatural syllable stress. | Revise for specific meaning, natural phrasing, and singability. Do not ban words solely because they are common. |

### Timing and instrumental performance

| Pattern | Category | What it sounds like | Fix |
| --- | --- | --- | --- |
| Mechanical or random expression | Timing / dynamics | Uniform accents flatten a phrase, or random timing and velocity weaken the groove. | Shape expression by phrase and musical role. Preserve intentional grid timing; validate any groove template against the track. |
| Implausible acoustic articulation | Performance realism | Range, attacks, sustain, or phrasing conflict with the instrument being represented. | When realism is required, use suitable voicings and articulations or reperform. Preserve intentional synthetic and layered sounds. |

### Composition and arrangement

Long-range structure and purposeful repetition are distinct from render quality. Model capabilities vary; assess the musical result against the brief. [4]
| Pattern | Category | What it sounds like | Fix |
| --- | --- | --- | --- |
| Repetition without purpose | Structure | A loop continues beyond its useful role. | Develop selected returns through phrasing, accompaniment, register, or rhythm. Preserve intentionally steady loops. |
| Novelty without identity | Melody | New material continually replaces ideas that never return. | Develop a recognizable motif when the brief needs one. For ambient or background work, assess continuity and function. |
| Disconnected sections | Structure | Transitions lose musical identity; the ending stops mid-thought. | Connect section roles with shared musical material or a suitable transition. Provide an ending or loop boundary appropriate to the brief. |
| Buildup without payoff | Energy | An anticipated arrival lacks impact, or several peaks compete. | Create contrast before the intended peak. Choose density, register, rhythm, or level changes that serve it. |
| Competing foreground parts | Arrangement | Simultaneous parts obscure the intended focus. | Clarify roles using call-and-response, register, rhythm, balance, or muting. Preserve deliberate counterpoint and heterophony. |
| Unmotivated harmonic or rhythmic changes | Continuity | Bass conflicts with intended harmony; stray beats or abrupt changes disrupt phrasing. | Verify harmony and bar boundaries. Correct errors while preserving deliberate dissonance, syncopation, and meter changes. |
| Groove and melody conflict | Rhythm | Phrasing weakens the intended pulse or interaction between parts. | Revise accents, rests, or phrase placement in context. Do not force every melody onto one groove or align every onset. |
| Generic or repeated defaults | Creative direction | Different briefs produce the same hook shape, arrangement, or texture. | Establish the defining musical idea and check that it survives generation. Change meaningful choices where variety is intended; preserve a deliberate style. |

### Speech and sound effects

Use pronunciation, pause, and emotion syntax supported by the actual model. Excessive pause tags can introduce instability. [5]
| Pattern | Category | What it sounds like | Fix |
| --- | --- | --- | --- |
| Wrong stress or repetitive cadence | Prosody | Emphasis obscures meaning; every sentence has the same contour. | Rewrite for spoken delivery, adjust direction, and regenerate complete phrases. |
| Misread names, numbers, abbreviations | Accuracy | Important terms are pronounced incorrectly or inconsistently. | Expand ambiguous text and use supported pronunciation controls. Verify consequential words and numbers. |
| Emotional mismatch | Delivery | Tone conflicts with the message or audience. | Specify communicative intent, select a suitable voice, and review the whole passage. |
| Unnatural pauses or acceleration | Timing | Pauses split related words or speech accelerates without purpose. | Generate coherent sentence or paragraph units; adjust pacing and silence in context. |
| Incorrect effect timing or physical behavior | Sound design | Impacts, footsteps, distance, or decay contradict the intended scene. | Place separate events against picture or gameplay. Control size, material, distance, and ambience deliberately. |

### Stems, MIDI, and exports

Apply only when separation, transcription, or paired assets are involved. MIDI timing depends on tick resolution and tempo events; verify edits against the reference audio. [6]
| Pattern | Category | What it looks or sounds like | Fix |
| --- | --- | --- | --- |
| Bleed or wrong stem labels | Separation | Other instruments or ghost vocals remain in a named part. | Audition and label actual content. Prefer original isolated parts; compare extraction with the mix. |
| Duplicate notes across tracks | Transcription | One performance is duplicated and exaggerated when combined. | Remove confirmed extraction duplicates; preserve intentional unison, doubling, and layering. |
| Fused parts or missing melody | Transcription | A melody track includes chords or omits audible notes. | Isolate the line, correct against audio, or transcribe manually. Validate conversions before using them as training targets. |
| Erroneous tempo maps | Timing | A steady passage acquires unnecessary tempo changes or loses alignment. | Verify timing first. Preserve source timing or deliberately impose a grid and remap notes accordingly. Retain intentional rubato. |
| Consistent onset offset | Alignment | Notes systematically precede or follow reference attacks. | Measure against the correct version and convert ticks using tempo and resolution. Correct verified offsets before selective quantization. |
| Held notes falsely re-struck | Note boundaries | A sustained tone becomes repeated short notes. | Merge only when source attacks and articulation confirm continuity. Preserve deliberate retriggering. |
| Invalid metadata | File integrity | Import fails or timing, key, or other metadata is malformed. | Validate with the intended parser and destination. Repair confirmed errors on a copy; document removals and avoid guessing. |
| Mismatched asset versions | Export pairing | Covers, remasters, crops, or extensions have different timing or arrangements. | Pair by generation and edit history. Check alignment at beginning, middle, and end; account for silence and effect tails. |

### Completion check

1. Review the full output against the brief. Inspect exposed decays, dense sections, sustained notes, vocal phrases, transitions, and edits.
2. Compare repairs with the original at matched perceived loudness. Retain changes only when they improve the intended result without unacceptable losses.
3. Test relevant playback conditions as available: headphones, speakers, mono, target application, and delivery codec. For loops, audition repeated boundaries; for effects, verify synchronization; for MIDI, compare a rendered version with the reference.
4. Reopen the final export and verify format, channels, duration, alignment, and unintended clipping, truncation, or silence.
5. Deliver the asset with material changes and unresolved findings. State which listening and technical checks were completed. If listening was unavailable, mark perceptual review as pending. A valid file alone does not prove quality.

### Sources

Sources support the stated mechanisms and capabilities; production responses require judgment in context. Keep detector benchmarks and project measurements outside reusable instructions.
1. Afchar et al., [A Fourier Explanation of AI-music Artifacts](https://arxiv.org/html/2506.19108v1): architecture-dependent spectral patterns and detection limits.
2. iZotope, [Audio artifacts](https://www.izotope.com/community/blog/audio-artifacts), [Spectral De-noise](https://downloads.izotope.com/docs/rx6/34-spectral-de-noise/index.html), and [Spectral Repair](https://downloads.izotope.com/docs/rx6/35-spectral-repair/index.html): general defects and restoration tradeoffs.
3. ElevenLabs, [Voice drift and instability](https://elevenlabs.io/docs/help-center/troubleshooting/why-does-my-voice-start-whispering-change-accent-change-tone-or-break).
4. Evans et al., [Long-form music generation](https://arxiv.org/html/2404.10301v2), and [ISMIR research on repetition and structure](https://ismir2022program.ismir.net/poster_136.html).
5. ElevenLabs, [Text-to-speech best practices](https://elevenlabs.io/docs/overview/capabilities/text-to-speech/best-practices).
6. Mido, [MIDI timing and file handling](https://mido.readthedocs.io/en/stable/files/midi.html) and [metadata types](https://mido.readthedocs.io/en/stable/meta_message_types.html).

### Audio tools

- Use [Mureka](https://platform.mureka.ai/docs/) via MUREKA_API_KEY and [Suno](https://docs.kie.ai/suno-api/generate-music) via KIE_API_KEY for music generation. Use a bakeoff comparing each to assist in deciding which to use. Create soundtracks that loop and crossfade so there's no awkward silence when the soundtrack is looping.
- Use [elevenlabs](https://elevenlabs.io/docs/api-reference/introduction) via ELEVENLABS_API_KEY and [Suno](https://docs.kie.ai/suno-api/generate-sounds) via KIE_API_KEY for sound effects. Use a bakeoff comparing each to assist in deciding which to use.
- Use [elevenlabs/eleven-v4](https://openrouter.ai/elevenlabs/eleven-v4), [google/gemini-3.8-flash-tts](https://openrouter.ai/google/gemini-3.8-flash-tts), and [heygen/heygen-voice-1](https://openrouter.ai/heygen/heygen-voice-1) via [openrouter](https://openrouter.ai/docs/guides/overview/multimodal/tts) OPENROUTER_API_KEY for speech, voices, and dialogue. Use a bakeoff comparing each to assist in deciding which to use.

## Video Generation Antipatterns

Use when generating, recording, animating, editing, reviewing, or exporting video, including hero loops, demos, tutorials, and trailers. This section adds only what the writing, image, and audio sections miss.

### Working rules

- Establish intended use, shot list, duration, aspect ratio, frame rate, audio policy, and delivery format from the brief. Define what the viewer should understand or be able to do afterward. Resolve material ambiguity before generating.
- Choose the production method by the required accuracy. Use actual application recordings for demonstrations of working software; identify simulations or mockups. Use controlled animation, compositing, or 3D when exact motion, geometry, or text is required.
- Apply the existing sections this way: writing to scripts, captions, and on-screen copy; image contradictions and generic-look rows per shot, on held poses and consecutive frames; image consistency rows within and across shots; audio rows per track and against the picture.
- Compression and motion blur can look like generation faults in one frame. Fail a defect only if it persists across consecutive frames; otherwise mark it pending for playback review.
- Build in order: approved keyframe or reference, clip, stitch, audio, encode. For music-led or dialogue-driven edits, lock the audio first and cut picture to it. Find the earliest stage that shows a fault and correct it there. Keep the highest-quality masters and encode delivery files once, at the end.
- Repair across the whole affected frame range, then inspect neighboring frames and shots. Independent single-frame fixes are insufficient unless temporal continuity is verified. Regenerate from an approved first or last frame, or replace the shot when a fault persists.
- Prompts, reference images, and starting or ending frames are constraints to test, not guarantees. Verify the resulting motion.
- After any change to picture or audio duration, recheck sync from that point to the end.
- Preserve deliberate jump cuts, handheld shake, stepped stop-motion timing, animation smears, slow motion, film grain, and stylized physics.
- Agents review sampled frames and can miss brief or motion-only defects. Denser sampling helps some models without removing the limit. [3] Measure technical properties, inspect frames for spatial faults, and leave temporal judgment to real playback.

### Finding format

`Timecode range | Pattern | Evidence and impact | Confidence + basis | Proposed fix`
Identify whether evidence came from measurement, frame inspection, listening, human playback, or inference. Never claim a playback or listening check that did not happen.

### Patterns

| Pattern | Category | What it looks like | Fix |
| --- | --- | --- | --- |
| Flicker or texture boil | Temporal [1] | Static surfaces shimmer or crawl between frames. | Regenerate from an approved frame or simplify fine detail. Trial deflicker on a copy and revert if it smears detail. |
| Identity or background drift | Temporal [1] | A face, costume, object, building, or sign changes during a shot. | Shorten the shot and anchor it with first or last frames or references. Compare start, middle, and end against the canonical reference. |
| Objects appear, vanish, or merge | Object permanence | A subject never returns from behind an occluder, or limbs and props emerge mid-motion. | Simplify the occlusion, cut before the failure, or regenerate. |
| Floaty timing | Motion | Default slow drift with no acceleration, weight, or settling. | Specify the action and its duration, then regenerate. Retime only if the motion survives it. |
| Contact slip | Motion | Feet skate; hands slide over held objects. | Simplify the action or shorten the shot. Check every contact across consecutive frames. |
| Action stalls, reverses, or skips | Motion | The requested action starts late, reverses partway, or jumps to the end state without visible travel. | Describe the start state, the action, and the end state in chronological order. Keep the action to one clear beat. |
| Near-static clip | Motion [1] | Subtle breathing or a slow zoom where the brief calls for action. Consistency checks can still pass. | Specify subject action and compare motion with the brief. Preserve deliberate stillness. |
| Implausible camera path | Camera [2] | Parallax contradicts depth; the camera jitters or drifts without motivation. | Name one camera move per shot. Test a static-camera version; if the fault disappears, simplify or remove the move. Use a 3D blockout or motion reference when the move matters. |
| Implausible physics | Physics [2] | Gravity, collisions, fluids, or cloth contradict the intended scene. Realistic frames do not rule this out. | Simplify the event, split it across shots, or composite the element. |
| Broken cause and effect | Causality | An effect precedes its cause, or an action leaves the world unchanged. | Describe before and after states; constrain them with first and last frames. |
| Lip-sync error | Picture and sound [4] | Mouth timing or shapes don't match speech. | Compare visible plosives with the waveform at start, middle, and end. One frame at 24 fps is about 42 ms, so frames alone can't measure offsets near the detectability limit. For speech, +45 ms to −125 ms is the detectability window and +90 ms to −185 ms the acceptability window (positive means audio leads). Correct a constant offset; regenerate or re-sync if the error varies. |
| Sound event misses picture | Picture and sound [4] | Impacts, footsteps, or doors land off the visible event. | Place effects against exact frames. Speech thresholds don't transfer directly to other content. Preserve natural delay for distant sources. |
| Sound contradicts space | Picture and sound | Room tone or distance doesn't match the shot; ambience resets at cuts. | Run continuous ambience across related cuts and match reverb and distance to the picture. |
| Narration-picture mismatch | Meaning | Narration describes an absent feature, a different step, or an outcome the footage never demonstrates. | Align script and shot coverage. Record missing actions or revise the claim. Do not use generated footage as evidence that a real feature works. |
| Unstable or unreadable overlays | Typography / accessibility [5] | Labels mutate, captions obscure the subject, or text disappears before it can be read. | Typeset exact text separately and track it when needed. Verify wording, timing, contrast, crop, and reading time at delivery size. Caption meaningful speech and non-speech sounds where needed for understanding. |
| Visible clip seams | Stitching | Exposure, color, grain, or motion jumps at an extension. | Take the join frame from the master, match the grade, and hide joins on natural cuts or action. |
| Continuity errors | Editing | Props, wardrobe, position, or light direction change across a cut. | Record each shot's end state in the shot list. For separately generated shots, keep a continuity sheet (identity, wardrobe, environment, light direction) and generate from the same canonical reference. |
| Confusing screen direction | Editing | Movement or eyelines flip across a cut without motivation. | Plan the 180-degree line or insert a neutral shot. Preserve deliberate axis breaks. |
| Generation-length pacing | Editing | Every shot runs the model's default duration. | Set duration by action, beat, comprehension, and reading time. Generate spare handles for trimming. |
| Bad loop boundary | Editing | Motion, light, or audio jumps on repeat. | Make the last frame flow into the first without duplicating it and crossfade audio. Render repeats with `-stream_loop`, inspect frames across the join, and review at least three repeats. |
| Wrong or variable frame rate | Delivery | Judder, or sync that worsens over time. | Compare `r_frame_rate` and `avg_frame_rate` in ffprobe. Conform to constant frame rate before editing when the tool requires it. |
| Generation loss | Delivery | Banding or blocking in dark gradients and fast motion. | Edit from masters and encode once. Check difficult passages at delivery bitrate. |
| Bad stream metadata or crop | Delivery | Shifted color, streams of different lengths, trailing black, or the wrong crop for the destination. | Inspect color tags and per-stream duration with ffprobe. Test in the target player. |

### Completion check

1. Review the full video against the shot list, brief, and promised viewer outcome. A muted hero loop must communicate its purpose visually; a walkthrough must show the actual action and result.
2. Verify codec, pixel format, frame rate, color tags, channels, and each stream's duration with ffprobe. Scan with ffmpeg `freezedetect`, `blackdetect`, `scdet`, and `ebur128` where relevant.
3. Inspect consecutive-frame strips around cuts, contacts, and fast motion. Compare start, middle, and end against references.
4. Check sync at start, middle, and end. For loops, review repeated boundaries.
5. Reopen the final export. State which checks were completed and list unresolved findings. If no one watched it at playback speed, mark temporal review as pending. A valid file and clean sampled frames do not prove quality.

### Sources

1. Huang et al., [VBench++](https://arxiv.org/pdf/2411.13503): temporal quality dimensions, including flicker, consistency, motion smoothness, and dynamic degree.
2. Kang et al., [GeneVA](https://arxiv.org/html/2509.08818v1); [GenVID](https://arxiv.org/pdf/2601.20297); Motamed et al., [Physics-IQ](https://openaccess.thecvf.com/content/WACV2026/html/Motamed_Do_Generative_Video_Models_Understand_Physical_Principles_WACV_2026_paper.html): artifact categories and physics failures. Physics-IQ tested older models.
3. [Moment-Video](https://www.alphaxiv.org/abs/2606.02522) and [Artifact-Bench](https://arxiv.org/html/2605.18984v1): limits of multimodal models on brief events and video artifacts.
4. ITU-R BT.1359-1 thresholds, [summarized here](https://www.forasoft.com/learn/audio-for-video/articles-audio/lip-sync-itu-r-bt-1359-tolerance-windows); [A/V desynchronization in sports video](https://arxiv.org/pdf/2212.01686).
5. W3C WAI, [Understanding Captions (Prerecorded)](https://www.w3.org/WAI/WCAG21/Understanding/captions-prerecorded): synchronized captions, meaningful non-speech audio, and not obstructing relevant visuals.

### Video tools

- Use [alibaba/happywan](https://openrouter.ai/alibaba/happywan), [bytedance/seedance-2.6](https://openrouter.ai/bytedance/seedance-2.6), and [meta/muse-video-2](https://openrouter.ai/meta/muse-video-2) via [openrouter](https://openrouter.ai/docs/guides/overview/multimodal/video-generation) OPENROUTER_API_KEY to create and edit videos. Use a bakeoff comparing each to assist in deciding which to use.

<!-- vale on -->
<!-- shared-instructions:end -->
