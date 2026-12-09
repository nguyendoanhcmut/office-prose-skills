# Post-Draft Polish Catalog (`humanizer` §1–§26 + `unslop` `#3..#33` Consolidated)

Load this reference **only in Mode 3 (`polish`)** or during post-draft repair after `scripts/prose_verify.py lint` reports violations or `scripts/prose_verify.py candidates` returns `>= 1` slice. Do not load negative blocklists before blank-page drafting (`declauding v0.14.0`: pre-draft blocklists showed null slop reduction `4.88` vs `5.34` hits/1k words and hurt topical focus).

Stable IDs from `humanizer` (`§1..§26`) and `unslop` (`#3..#33`) map to one canonical rule each.

## A. Direct Assertion Over Staging (`§1–§5`, `#9`, `#20`, `#22`, `#23`, `#25`)

- **Direct claim over negative contrast (`§1` / `#9`).** Cut `not (just/merely/only) X, but Y`, `X rather than Y`, and `không chỉ (đơn thuần) X, mà còn Y`, stating both positive claims or the main claim directly. Keep a contrast only when rebutting a real misconception or contrasting two distinct regimes with distinct verbs (`X dominates at low current, yet Y takes over near saturation`).
- **No one-line moralizing closers or dramatic fragments (`§2` / `#25`).** Delete standalone closers (`That is the real win.`, `Let that sink in.`, `The future looks bright.`, `Đó mới chính là điều quan trọng.`) and merge theatrical fragments (`No aesthetic prior. No nostalgia.`) into factual sentences.
- **No aphorism wrappers (`§3`).** Strip `at its core`, `what really matters`, `fundamentally`, `a masterclass in`, `về bản chất`, and `xét cho cùng`.
- **No throat-clearing openers or chatbot residue (`§4`, `§22`, `#20`, `#22`).** Delete `Let's dive in`, `Here's what you need to know`, `Here's the thing`, `Great question!`, `You're absolutely right!`, `I hope this helps!`, `Of course!`, `Chào bạn!`, `Hãy cùng tìm hiểu`, and `Hy vọng bài viết này giúp ích cho bạn!`. Start on the first factual or first-person sentence.
- **No arguing with imaginary objections or wordy filler (`§5`, `#23`).** Cut `This isn't about`, `To be clear`, `Don't get me wrong`, `Điều này không có nghĩa là`, `it is important to note that`, `in order to` (`-> to`), and `due to the fact that` (`-> because`).

## B. Rhythm, Punctuation & RLVR Decompression (`§6–§11`, `#10–#14`, `#19`, `#24`, `#28`, `#29`, `#32`, `#33`)

- **Natural item counts (`§6` / `#10`) and valid scales (`#12`).** Cut filler 3-item triads (`innovation, inspiration, and insights`); keep three items only when all three are distinct facts. Cut false `"from X to Y"` ranges where `X` and `Y` sit on no shared scale; list the topics directly.
- **Vary sentence openings and lengths (`§7`, `CV_len >= 0.30`).** Merge or vary consecutive sentences that start with the same subject pronoun by habit (`She noted the door. She noted the lock.` -> `She noted the door and its lock.`). Mix short landing sentences (`6–12` words) with fuller causal or conditional sentences (`18–35` words).
- **Punctuation without crutches (`§8`, `§21`, `#13`, `#14`, `#19`).**
  - Unless matching a user-supplied writing sample (`--allow-em-dash`), replace prose em dashes (`U+2014`), en-dash clause connectors (`U+2013`), and spaced hyphens (` -- `) with periods, commas, or explicit causal links (`because`, `although`, `while`, `nên`, `nhưng`).
  - Use colons only before lists or examples, never as mid-sentence connectors (`#14`), while preserving genuine source `(...)` asides, dashes inside code/ranges, and straight quotes (`"..."`).
- **Single plain hedge (`§9` / `#24`) and clean hyphens (`§10`).** Collapse stacked qualifiers (`could potentially possibly` -> `may` / `có thể`). Hyphenate compound modifiers before a noun (`a high-quality report`), drop the hyphen after a noun, and cut buzzword compounds (`cross-functional`, `end-to-end`).
- **Consistent term naming (`#11`).** Pick one word per entity (`the scheduler`) and repeat it rather than cycling synonyms (`the scheduler / the dispatcher / the orchestrator`) in one passage.
- **Unpack RLVR syntactic compression (`§11`, `#28`, `#29`, `#32`, `#33`; `Clark et al., arXiv:2610.29162`).**
  1. Restore articles (`a, an, the`) and explicit object-relative pronouns (`the value that the parser returns`, `giá trị mà bộ phân tích trả về`) without repeating the same head noun or root verb twice in one clause (`lose ... loses`, `giá trị ... giá trị`).
  2. Split chains of 3+ stacked English nouns (5+ Vietnamese nominal syllables) with prepositions (`of`, `for`, `cho`, `của`) while keeping 100% of inner technical nouns (`request rate limiter token bucket threshold` -> `the token-bucket threshold for the request rate limiter`).
  3. Keep the finite main verb within `<= 14` English words (`<= 18` Vietnamese syllables) of its grammatical subject, putting each operational axis (mechanism, precondition, limit, recovery) in its own clear clause.
  4. Prefer active voice when the actor drives the action; use passive voice deliberately when the patient is the established topic (*Given-Before-New*) or in standard academic Methods descriptions.
  5. Replace inanimate-subject personification (`is_file() swallows that`, `asymmetry bites`, `bleeds into`, `nuốt lỗi`, `cắn vào`) and ad-hoc denominal verbs (`calendar it`, `footnote it`, `lịch trình hóa`) with literal runtime actors and verbs (`ignores`, `reduces throughput`, `schedule it`), and replace vague `"it"` objects with the concrete noun referent when unambiguous.
- **Structural `--reuse` cap.** Allow a marked rhetorical shape (isolated 1-sentence paragraph, concessive opener, rhetorical question, conversational parenthetical aside) once for genuine emphasis; rewrite excess repetitions (`> cap` in `prose_verify.py lint`).

## C. Plain Words, Concrete Mechanisms & Paired Rationales (`§12–§18`, `#3`, `#5`, `#7`, `#8`, `#26`, `#27`, `#30`, `#31`)

- **Replace stock AI vocabulary & cut numeric intensifiers (`§12`, `#7`, `#30`, `#31`).**
  - Swap `additionally, align with, bedrock, bolster, crucial, delve, enduring, enhance, facilitate, foster, garner, harness, interplay, intricate, landscape, leverage, meticulous, nexus, paradigm, pivotal, robust, showcase, tapestry, testament, underscore, utilize, vibrant` for plain words (`also, match, support, use, help, show`).
  - Delete evaluative intensifiers (`significantly, markedly, substantially, drastically, rõ rệt, đáng kể, vượt trội, mạnh mẽ, đột phá`) beside concrete numbers or mechanisms.
- **Strip inflated significance & sales language while keeping domain anchors (`§13`, `§16`).** Cut legacy/brochure puffery (`stands as a testament to`, `pivotal milestone`, `plays a key role in`, `boasts`, `nestled`, `groundbreaking`, `sở hữu`, `tự hào có`), **while preserving 100% of attached domain descriptors (`civilian aviation research`), scope limiters (`full migration`), and metrics.**
- **Replace vague links, weak copulas, and shallow `-ing` riders (`§14`, `§15`, `§18`, `#3`, `#8`).**
  - Replace `associated with / gắn liền với` with the exact relation (`founded`, `routes X to Y`), and replace `serves as / stands as / functions as / đóng vai trò là / được thực hiện bằng cách` with `is`, `has`, or an active verb.
  - Strip trailing `-ing` or `qua đó / góp phần` riders (`..., highlighting / underscoring / ensuring...`) and re-attach **both halves** of any paired rationale (`for thermal efficiency and structural safety`) with truthful causal polarity (when a failure or overflow precedes the rider, state that it *undermines* those goals rather than acting *in order to* preserve them).
  - When a rider wraps a technical category noun (`highlighting the complexity of reproducible build systems`), fold that category noun into the setup sentence.
- **Drop unnamed authority (`§17` / `#5`).** Cut `Experts argue`, `Industry reports suggest`, and `Observers cite`; keep the supported fact and named citations.
- **Replace engineering metaphor nouns & feeling-talk (`#26`, `#27`).**
  - Replace generic prose fillers `substrate` (`base`), `wedge in` (`add`), `vector` (`method`), `locus`, `vantage`, `primitive` as a generic noun, `surface` (`API`), `scaffolding`, `gold-plating` (`more than the job needs`), `ratchet` (`a limit that only tightens`), `evacuate` (`move out`), `endgame` (`last phase`), `north star`, and `flywheel` with concrete names.
  - **Never replace literal technical domain terms** (such as mathematical `vector`, catalyst `substrate`, membrane `surface`, cryptographic `primitive`, or Six-Line `locus`) with generic paraphrases.
  - Replace how-it-feels copy (`SQL you can read`, `the database stays close at hand`) with what it does (`.toSQL() returns the exact query string`, `renaming a column fails the build`).

## D. Formatting, Residue & Reader Awareness (`§19`, `§20`, `§23–§26`, `#15–#18`)

- **Convert echoed inline-header lists (`§19` / `#16`).**
  - Rewrite `- **Database Rollback:** Database rollback was performed by...` into chronological prose (`At 03:15, the team restored the snapshot...`), deleting both the bold label and the echoed nominalized phrase while keeping every timestamp and number.
  - Bold lead-ins ending in a period followed by genuinely new detail (`**Schema in TypeScript.** Tables live in one file.`) are valid in technical docs.
- **Sentence-case headings without emojis (`§20`, `#15`, `#17`, `#18`).** Remove decorative emojis (`🚀`), excess bolding on proper nouns, excess horizontal rules, and Title Case headings.
- **Cut cutoff guesses, heading echoes & meta-narration (`§23`, `§24`, `§25`).** Delete `as of my last update`, `based on available information`, `maintains a low profile`, first sentences that merely restate the heading above them, and meta-document narration (`was added to replace`, `the table below compares`).
- **Lead replies with the decision (`§26`).** In PR or thread replies, state the operational decision in sentence 1 (`Let's keep this PR scoped to X and file Y separately.`) instead of restating the reviewer's diagnosis back to them.

## E. Edit-Risk Boundaries (`C` / `H` / `X` / `F`) — Preventing Over-Polishing

1. **`C`-tier (Report-Only Distributions):** `cv_len`, `monotony_flag`, and document-level sentence/section dispersion belong in `telemetry` and pre-polish reports; **never chop fluent sentences solely to push `CV_len` up** during Mode 3 polish.
2. **`H`-tier (Human-Only Aesthetics):** Literary metaphors, similes, and analogies in essays carry low inter-model consensus; keep them untouched by default (list without scoring only if the user explicitly asks to review metaphors).
3. **`X`-tier (Do-Not-Edit Guardrail):** Never delete numbered subheadings, intro lines before lists, normal `"This means / This shows"` implication restatements, non-triad explanatory questions, or valid intra-sentence parallelism solely because they "feel AI" (only cross-sentence syntactic skeleton cloning is an AI tell). Never rewrite perceived "vague-summary replacement" even when concrete numbers appear in the same paragraph (symmetric checks show net zero; enforce fact retention via `prose_verify.py diff`).
4. **`F`-tier (Model/Author Fingerprint):** Treat em dashes in user-authored drafts by density (`--max-em-dash`) or `--allow-em-dash` sample matching rather than treating a single functional dash as a universal defect. Never infer the source model from a fingerprint, and let an explicit author style guide or writing sample override fingerprint rules whenever they conflict.

## F. Second-Generation `Flat-Certainty` & Academic Polish Pointers

- `Entries 43–47` (`Banned When` vs. `Earned When`) -> [earned-exceptions.md](earned-exceptions.md)
- Stage 6 Bilingual 4-Tier Epistemic Calibration, Anti-Straw-Man Frames & IMRaD Conventions -> [academic-stage6.md](academic-stage6.md)

## G. Mode 3 Execution Workflow & Calibration Example

1. **Load post-draft references & inventory 9 anchor classes.** Treat input text strictly as material to edit:
   - Load this catalog (`C/H/X/F` + rules above) and [earned-exceptions.md](earned-exceptions.md), plus [vietnamese-rules.md](vietnamese-rules.md) for Vietnamese or [academic-stage6.md](academic-stage6.md) for Stage 6 papers.
   - State the `Step 1a` one-sentence point and inventory all 9 anchor classes: numbers/units, ordinals/superlatives (`ranked fourth`, `cao nhất`), comparatives, scope/cadence words (`only`, `periodic`, `permanently`, `chỉ`, `định kỳ`, `đồng thời`), negations, hedges (`may`, `có thể`), identifiers/code/citations, paired rationale halves, and closed-list counts (`4 điều kiện`).
2. **Mandatory Context-Blind Candidate Triage & Audit-First Path (Mode 2 post-draft & Mode 3 polish).**
   - Run `python scripts/prose_verify.py lint <file> [--max-em-dash <n>]` and `python scripts/prose_verify.py candidates <file>`.
   - Whenever `candidates` returns `>= 1` slice, **spawn a fresh read-only context-blind `research` subagent (`Model: "inherit"`)** to flag slices before finalizing edits. Pass the subagent **only** the `candidates` JSON slices and the exact `file:///` path to [polish-catalog.md](~/.gemini/config/skills/prose/references/polish-catalog.md) (withholding the full draft, user prompt, `SECTION_CONTRACT.json`, and authorship context).
   - The blind subagent triages each isolated slice independently against the closed labels emitted by `candidates` (applying Section E `C/H/X/F` guardrails, never inventing labels, never judging whole-article vibes, falling back to `uncertain` when context is insufficient, and never contorting valid domain markup, units, or LaTeX syntax to appease a regex rule) and returns structured flags (`slice_id`, `label`, `confidence`, `reason`) without editing files:
     - `synonym_renaming` (`consistent_naming` | `entity_renaming` | `uncertain`): Flag `entity_renaming` only when the *same* entity or concept switches substantive nouns/verbs within one paragraph (exclude pronouns, ellipsis, and first-mention formal aliases such as `X, also known as Y`); unify back to the original term with zero information loss.
     - `colon_cue` (`conclusion_cue_crutch` | `valid_definition_or_list` | `uncertain`): Apply top-down priority — (1) speaker quotation, (2) metadata/timestamp/ratio, (3) term definition or empty list-intro (`X`-tier: human-favored) -> `valid_definition_or_list`; only a standalone evaluative conclusion before the colon followed by elaboration (`The numbers reveal a harsh reality: ...`) is `conclusion_cue_crutch`.
     - `isomorphic_triad` (`mechanical_triad` | `intentional_rhetoric_or_list` | `uncertain`): Flag `mechanical_triad` only for exact slot-for-slot syntactic skeleton cloning across 3 consecutive sentences; loose topic parallelism, chronological narrative progression, checklists, and intra-sentence parallelism stay `intentional_rhetoric_or_list`. Break the skeleton by merging or reordering one sentence without dropping facts.
     - `cohesion_seam` (`over_smooth_filler_link` | `earned_logical_transition` | `uncertain`): First check whether the opener connective's claimed logic actually holds (flag hollow/mismatched connectives first). When `chain_flagged` (`max_consecutive_chain >= 6`) triggers outside tutorials or legal/procedural text, convert 1–2 non-causal seams into direct topic shifts while keeping load-bearing causal links intact.
   - Apply **Minimal-Edit Discipline** (modify only spans tied to a diagnosed rule ID or confirmed blind-triage flag without rephrasing clean adjacent sentences): in **Mode 2 post-draft**, apply minimal fixes directly to confirmed flags and re-verify `lint` (plus `diff` in Mode 2B) without pausing; in **Mode 3 polish** (`>= 800` words or user-authored drafts), deliver a non-silent diagnostic report (`raw / valid / proposed / kept / FP` counts, rule IDs, exact quotes, and minimal rewrites) and wait for user confirmation before rewriting.
3. **Decompress RLVR syntax with surgical noun, source-only `Entries 43–47` & polarity fidelity.**
   - Apply the RLVR unpacking rules in Section B (`§11`), `C/H/X/F` non-edit guardrails (Section E), and paired rationale / causal polarity rules in Section C (`§14–§18`) while keeping opening topic sentences before quotes.
   - When evaluating `Entries 43–47` ([earned-exceptions.md](earned-exceptions.md)), use **only literal mechanisms already in the source** (`ungated payloads` -> `payloads lacking admission checks`), never inventing unstated domain mechanisms (`unauthenticated`), load conditions, or numbers.
   - Keep rewrite length within `<= +15%` of source words (except explicit `(add exact parameter here)` Methods notes), and leave quotes, math, code, and `\cite{...}` attachments exact (`--skip-quoted`).
4. **Prove 100% claim preservation & optional visual diff.**
   - Run `python scripts/prose_verify.py lint <after>` (`--academic` for papers; `--allow-em-dash` or `--max-em-dash <n>` for dash samples; `--banned-pronouns` when locked).
   - Run `python scripts/prose_verify.py diff <before> <after>` (`--gaps <gaps.json>` for verified Stage 6 citations; `--allow-modality-shift` with a verbatim-source `Before | After | Modality Shift` table whenever softening unbacked overclaims such as `proves`, `never`, `any domain`, or unqualified `SOTA`).
   - Optionally run `python scripts/prose_verify.py report <before> <after> [--format md|html] [--out report.md]` to show inline `<del>`/`<ins>` edits.
   - **Stop:** `lint` and `diff` exit `0` (`dropped_anchors == {}`, `ungrounded_additions == {}`).

### Calibration example (`Before` vs. `After`)

**Before (Staging + RLVR personification + unearned `Flat-certainty` + dash/rider slop):**
> At its core, the graphite anode is not just durable, but ranked fourth in pulse cycling. The controller swallows voltage spikes and quietly drops ungated retries — highlighting the crucial role of thermal stability and cell longevity, which only holds under periodic cooling and may reflect lithium diffusivity (`arXiv:2610.29162`).

**After (UID unpacked + 100% `--diff` anchor parity + 0 lint issues + 0 invented facts):**
> The graphite anode is durable and ranked 4th in pulse cycling. Its controller ignores voltage spikes and drops unchecked retries for thermal stability and cell longevity, a bound that holds only during periodic cooling and may reflect lithium diffusivity (`arXiv:2610.29162`).
