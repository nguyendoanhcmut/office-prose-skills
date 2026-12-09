---
name: prose
description: "Draft, compose, and polish natural English or Vietnamese prose (chat, essays/reports, humanize/Stage 6)."
---

# Prose: Bilingual Explanation, Synchronized Composition & Fidelity Polish

Write and edit English or Vietnamese prose understood on first read without backtracking, filler, or voice drift. Draft from positive structure and cadence first; load negative de-slop catalogs only after a draft exists.

## Step 0: Route the task before drafting

Fix one mode and language (`en` or `vi`) before writing:

1. **Mode 1 (`chat` / `explain`):** Replies, critiques, and single-topic explanations `< 1,200` EN words (`1,650` VI tokens) or `< 3` sections. For causal *why* derivations from scratch, load [`first-principles`](~/.gemini/config/skills/first-principles/SKILL.md) first.
2. **Mode 2 (`compose`):** Essays, guides, syntheses, and reports. Stay single-drafter (`Mode 2A`, `K = 1`) below `1,800` EN words (`2,500` VI tokens), on `<= 3` sections, or when equations/diffs couple; fan out (`Mode 2B`, `C3_hybrid_pareto`) only above threshold across `4..8` independent sections (`>= 1,500` words / `>= 3` branches override for `orx-paper-crawler` surveys).
3. **Mode 3 (`polish`):** Rewriting existing EN, VI, or Stage 6 `.tex`/`.md` drafts to cut AI tells and RLVR compression while keeping 100% of supported claims.

**Ecosystem boundaries:** Reserve [`ste-writing`](~/.gemini/config/skills/ste-writing/SKILL.md) strictly for ops procedures, CLI specs, safety notices, and tight English docs/table cells (never apply STE word caps or `may -> can` to Vietnamese prose, explanations, or hedged academic claims). Route course books/exercises via [`exam-lecture-authoring`](~/.gemini/config/skills/exam-lecture-authoring/SKILL.md), Diátaxis software docs via [`technical-writing`](~/.gemini/config/plugins/pstack/skills/technical-writing/SKILL.md), and compact agent rule IDs via [`unslop`](~/.gemini/config/plugins/pstack/skills/unslop/SKILL.md).

## Positive drafting spine (Modes 1 and 2)

1. **One-sentence claim (`Step 1a`) & direct opening.** Lock the governing claim privately in one declarative sentence, cut off-spine paragraphs, and open directly without meta-staging (`Before diving into...`, `Trước khi đi sâu vào...`), `not X, but Y` setups, or `hãy / chỉ cần` closers.
2. **Test premises & match the reader's floor.** Check presuppositions against evidence before agreeing (`Sharma et al., arXiv:2310.13548`), stating what breaks on line 1 when a premise fails. Use the reader's domain vocabulary without household analogies.
3. **Syntactic shock absorbers (`UID`, `Clark et al., arXiv:2610.29162`).** Keep articles (`a, an, the`) and explicit relativizers (`that, which`; VI `mà, do, của, cho, khi, để`) without repeating a head noun twice in one clause. Unpack 3+ stacked nouns (5+ VI syllables) with prepositions, and keep the main verb within 14 EN words (18 VI tokens) of its subject.
4. **Literal actors, voice & formatting.** Pair inanimate subjects with literal actions (`ignores`, `drops`, `bỏ qua`, `làm giảm`) over personification or denominal verbs. Use active voice for actor-driven claims and passive voice when the patient is the established *Given* topic or in Methods. Reserve backticks for code, commands, paths, and JSON keys; write numbers, units, percentages, and equations as plain text or math.
5. **Varied rhythm (`CV_len >= 0.30`) & grounded bounds.** Alternate 6–12 word landing sentences with 18–35 word causal sentences linked by `because, while, vì, nên, trừ khi` and periods/commas over em dashes (`U+2014`) or mid-sentence colons. Derive equations/bounds freely without inventing paths, measurements, or cohorts, and match user writing samples on length, POV, and dash rate.
6. **Vietnamese voice & earned certainty.** When drafting Vietnamese, lock one `ngôi xưng` pair from sentence 1 per [references/vietnamese-rules.md](references/vietnamese-rules.md). Pair certainty adverbs, verification compounds, or universal negations (`luôn`, `hoàn toàn`, `never`) with their governing law, command, or bounded scope in the same sentence.

## Ordered workflows & completion gates

- **Mode 1 (`chat` / `explain`):** Apply the positive spine above as lightweight judgment cues (direct opening, verified premises, literal actors, natural rhythm, locked Vietnamese `ngôi xưng`) rather than rigid word-ban checklists or numeric quotas; reserve strict numeric telemetry, ban catalogs, and `prose_verify.py` enforcement for written files and `Mode 2` / `Mode 3`.
  1. **Frame causally.** Test premises, lock `Step 1a`, and run [`first-principles`](~/.gemini/config/skills/first-principles/SKILL.md) when explaining *why*.
  2. **Draft directly.** Open in 1–2 plain sentences without greetings, flattery, or stamped headers (`Answer:`, `Cái bẫy phổ biến:`). For causal *why* answers, include one falsifiable prediction or contrasting operating-regime check, weave rebuttals naturally, and omit unsolicited closing menus.
  3. **Verify files.** For written files only, run `python scripts/prose_verify.py lint <file>` and `telemetry <file>` until `lint` exits `0` (`monotony_flag` is advisory only).
- **Mode 2 (`compose`):**
  1. **Mode 2A (`K = 1`).** Draft in one unified pass under a private spine, run `prose_verify.py candidates <file>` with the mandatory context-blind triage subagent (per [references/polish-catalog.md](references/polish-catalog.md)) whenever candidates are non-empty, apply minimal fixes to confirmed flags, and pass `prose_verify.py lint <file>` (`exit 0`).
  2. **Mode 2B (`C3_hybrid_pareto`, `Model: "inherit"`).** When parallelizing above Step 0 thresholds -> follow `SECTION_CONTRACT.json`, `validate-contract`, writer isolation, `sync`, Cold-Reader (`Pass C1`), surgical stitch (`Pass C2`), mandatory context-blind `candidates` triage subagent, and `diff`/`lint` in [references/compose-protocol.md](references/compose-protocol.md) and [references/section-contract.schema.json](references/section-contract.schema.json).
- **Mode 3 (`polish`):**
  1. **Load, inventory & blind-triage.** When polishing existing EN/VI/Stage 6 drafts -> follow the 4-step workflow, `C/H/X/F` boundaries, mandatory context-blind `candidates` triage subagent, Minimal-Edit Discipline, and 9-anchor inventory in [references/polish-catalog.md](references/polish-catalog.md) alongside [references/earned-exceptions.md](references/earned-exceptions.md) (`Entries 43–47`), plus [references/vietnamese-rules.md](references/vietnamese-rules.md) or [references/academic-stage6.md](references/academic-stage6.md) when applicable.
  2. **Verify parity.** Keep rewrites within `<= +15%` word count with `--skip-quoted` protection, and run `prose_verify.py lint <after>` (`--academic`, `--allow-em-dash`/`--max-em-dash`, `--banned-pronouns`) + `diff <before> <after>` (`--gaps` / `--allow-modality-shift`) until both exit `0`.

## Look up the rest

- When polishing drafts (`Mode 3` workflow, `humanizer` `§1–§26`, `unslop` `#3..#33`, `C/H/X/F`, calibration example) -> [references/polish-catalog.md](references/polish-catalog.md)
- When evaluating second-gen `Flat-certainty` (`Entries 43–47`) -> [references/earned-exceptions.md](references/earned-exceptions.md)
- When writing or polishing Vietnamese (`ngôi xưng`, UID, `0.72` scaling, numeric/unit/anti-calque rules) -> [references/vietnamese-rules.md](references/vietnamese-rules.md)
- When running parallel multi-section composition (`Mode 2B` `C3_hybrid_pareto` & Cold-Reader) -> [references/compose-protocol.md](references/compose-protocol.md)
- When validating `SECTION_CONTRACT.json` schemas (`Mode 2B`) -> [references/section-contract.schema.json](references/section-contract.schema.json)
- When calibrating Stage 6 academic `.tex`/`.md` papers or MECE surveys -> [references/academic-stage6.md](references/academic-stage6.md)
