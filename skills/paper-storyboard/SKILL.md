---
name: paper-storyboard
description: "8-stage academic paper router for idea eval, Figure-First storyboarding, drafting, polish-diff, and rebuttal."
---

# Figure-First Paper Storyboard & 8-Stage Lifecycle (`paper-storyboard`)

Plan paper logic skeletons, sequence figures before plotting, and audit drafts, polish diffs, pre-submission readiness, and rebuttals. Adapts [HKUSTDial/Supervisor-Skills](https://github.com/HKUSTDial/Supervisor-Skills) ([CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)) for deterministic CLI checks.

## 8-Stage Academic Paper Lifecycle Router

| Stage | Skill & Gate | Input | Exit Gate |
| --- | --- | --- | --- |
| **1. Survey & Gap** | [`orx-paper-crawler`](../orx-paper-crawler/SKILL.md) (`pipeline.py`) | `queries.json` | `survey.xlsx`, `survey_report.md`, `survey_handoff.json` (exit `0`) |
| **2A. Idea Vetting** | [`idea-evaluator`](../idea-evaluator/SKILL.md) | Idea + `survey_handoff.json` | `idea_eval.json` (`verdict != reject_and_pivot`) |
| **2B. Hypothesis Tree** | [`rsi-anything`](../rsi-anything/SKILL.md) (`Mode C`, optional STEM) | `idea_eval.json` | `.rsi/ledger.jsonl` & `.rsi/tree_state.json` passing `audit-trajectory` |
| **3. Storyboard** | `paper-storyboard` (`storyboard_audit.py --strict`) | `idea_eval.json` + `survey_handoff.json` + `paper_data.json` | Validated `storyboard.json` (`logic_skeleton`, figures, density, `source_ids`) |
| **4. Figures** | [`scientific-figure-making`](../scientific-figure-making/SKILL.md), [`diagram-design`](../diagram-design/SKILL.md), [`drawio-reconstruction`](../drawio-reconstruction/SKILL.md), [`anatomy`](../anatomy/SKILL.md), `storyboard_audit.py` | `storyboard.json` + run data / `posthoc_bundle.json` | 300 DPI PNG + vector PDF/SVG/`.drawio` + `<stem>.manifest.json` (`verify=True`, zero collisions) |
| **5. Drafting** | `paper-storyboard` (`prose_outline_audit.py`) + [`prose`](../prose/SKILL.md) Mode 2B | `storyboard.json` + `survey_handoff.json` + `paper_data.json` + Figures | `<draft_raw.md\|.tex>` passing `sync`, `L0-L4` & `@evidence`, PNG check, Cold-Reader C1, `bib_keys == provenance_keys` |
| **6. Polish** | [`prose`](../prose/SKILL.md) Mode 3 + `--verify-polish-diff` | `<draft_raw.md\|.tex>` + `gaps.json` | `<draft_polished.md\|.tex>` with `0` lint issues, 100% 9-class anchor & 13-span parity, `Modality Shift` table |
| **7. Pre-Submission** | [`latex-compiler`](../latex-compiler/SKILL.md) (`validate_latex.py`) + `prose_outline_audit.py` | `<draft_polished.tex>` + `storyboard.json` + `review_scorecard.json` | Compiled PDF + 2x2 `layout_audit.json` + `pre_submission_report.json` (`ready_to_submit: true`) + revision gate |
| **8A. Rebuttal** | [`first-principles`](../first-principles/SKILL.md) (`Mode 4`) + `--check-rebuttal` | `review_comments.md` + `draft.tex` + `storyboard.json` | `rebuttal.md` + `draft_revised.tex` (loops to Stages 4 & 7 on new runs) |
| **8B. Oral Defense** | [`academic-slide-package`](../academic-slide-package/SKILL.md) + [`first-principles`](../first-principles/SKILL.md) (`Mode 3`) | Final manuscript | 5-file defense package (`.pptx`, `.pdf`, 3 `.docx` handbooks) |

**Express Mode (Completed Experiments Shortcut):** When given finished `idea.md`, `experimental_log.md`, and venue `guidelines.md` (see [`venue-guidelines/`](../latex-compiler/assets/templates/venue-guidelines/)), enter at Stage 3 (`storyboard.json` with upfront `citation_hints`, `literature_plan`, `research_cutoff`) and run Stages 4–7 with all gates intact.

## Core Storyboarding & Editing Rules

1. **Hypotheses as Figure Sketches (Single-Idea & Atomic Panels).** Each subplot answers one question and states one falsifiable hypothesis.
   - **Range Badges (`is_small_multiple_grid`).** Range badges (`"(a-c)"`) require `is_small_multiple_grid: true` with identical `chart_type` and `axis_of_variation`.
   - **Dual Metrics (`dual_axis_justified`).** Joining two metrics with `" and "` in `primary_metric` requires `dual_axis_justified: true`.
   - **Sketch Status (`sketch_status`).** Track `"pre_experiment"`, `"confirmed"`, `"partially_refuted_redesigned"`, or `"failed_simplified"`; replace placeholders (`Proposed_Method`, `Baseline_A`, `X%`) once leaving `"pre_experiment"`.
2. **Causal Panel Ordering (`(a) -> (b) -> (c)`).** Order panels by physical, biological, or algorithmic causality, never experiment chronology.
3. **Axis of Variation Selection (47 Archetypes across 9 Axes).** Match `chart_type` to `axis_of_variation` via `storyboard_audit.py --list-chart-types`, or read the axis catalog when picking archetypes -> [`references/methodology.md`](references/methodology.md).
4. **Figure 1 Teaser & Methodology Overview Topologies.** Set `teaser_paradigm` + `running_example_anchor` on Figure 1 (`is_teaser: true`), and `overview_paradigm` + `component_boxes` matching Section 3 headings verbatim on the Overview figure (valid paradigm enums when configuring Stage 3 -> [`references/paper-logic-skeleton.md`](references/paper-logic-skeleton.md)).
5. **Two Parallel Narratives.**
   - **Visual (`visual_takeaway`).** Figures and captions state findings directly; never copy `visual_takeaway` verbatim into body prose.
   - **Written (`written_narrative_role`).** Define `why_interesting`, `why_this_experiment`, `what_we_conclude`, and `transition_to_next_figure` (`Fig k -> Fig k+1`).
6. **Semantic Hue Locking.** Lock each recurring entity/method to one OKLCH hue (`blue`, `emerald`, `rose`, `amber`, `violet`, `cyan`, `slate`, `neutral`, `red`, `teal`, `indigo`) in `semantic_hue_map` across Figure 1..N.
7. **Top-Down Outline, `C3` Parallel Drafting & UID Cadence.**
   - Open every paragraph with a Topic Sentence and close with a Transition Sentence (`--extract-outline`).
   - For full papers (`>= 1,800` EN words / `>= 2,500` VI tokens), export `SECTION_CONTRACT.json`, keep `§3 Methods` under one writer when equations couple, and fan out `§1-2`, `§3`, `§4`, `§5-6+Abstract` on `Model: "inherit"` writers under a `Model: "inherit"` Spine/Cold-Reader via [`prose`](../prose/SKILL.md) Mode 2B.
   - Enforce [`prose`](../prose/SKILL.md) UID cadence and academic hedging (never run `ste-lint.py` on manuscripts).
8. **Logic Skeleton, Evidence Provenance & Pre-Submission Gates.**
   - Validate the 4-edge `logic_skeleton` (`Limitations -> Key Idea/Goal -> Challenges <-> Modules -> Contributions`) or 5-pillar `benchmark_ml` schema in Stage 3 -> [`references/paper-logic-skeleton.md`](references/paper-logic-skeleton.md).
   - Enforce `L0-L4` provenance, same-state denominators ([`first-principles`](../first-principles/SKILL.md)), zero placeholder tags, 100% 9-class/13-span parity, and `--check-pre-submission` (`0 CRITICAL`, `<= 2 MAJOR`).
9. **Post-Hoc Bundles, Evidence Maps & Reference Gaps.** Run `--audit-posthoc-bundle` + `--check-checkpoint`, `--check-posthoc-ranking`, `--verify-evidence-map --strict-tables` (`source_sha256`, 5-namespace `@evidence`, `outcome_framing`), and `--detect-reference-gaps` / `--enrich-references` (`bib_keys == provenance_keys`) per Stage 5/7 guides -> [`references/evidence-gated-drafting.md`](references/evidence-gated-drafting.md), [`references/pre-submission-audit.md`](references/pre-submission-audit.md).

## CLI Cheat Sheet & Subcommands Index

Run from `~/.gemini/config/skills/paper-storyboard\scripts` (`--help` prints all options):

```text
python storyboard_audit.py --init storyboard.json --domain general_ml --from-idea-eval idea_eval.json --from-survey survey_handoff.json --from-paper-data paper_data.json
python storyboard_audit.py --audit storyboard.json --strict --from-paper-data paper_data.json
python storyboard_audit.py --check-figure-manifests <dir_or_manifest.json> --storyboard storyboard.json
python prose_outline_audit.py --export-section-contract prose_outline.json --storyboard storyboard.json --paper-data paper_data.json --handoff survey_handoff.json --out SECTION_CONTRACT.json
python prose_outline_audit.py --verify-evidence-map <draft> --paper-data paper_data.json --strict-tables
python prose_outline_audit.py --detect-reference-gaps <draft> --bib refs.bib --provenance references_provenance.json --out gaps.json
python prose_outline_audit.py --check-pre-submission <draft> --storyboard storyboard.json --paradigm STEM --out pre_submission_report.json
python prose_outline_audit.py --check-rebuttal rebuttal.md --manuscript draft.tex --storyboard storyboard.json
```

**Other public modes/commands (run `--help` for flags):**
- `storyboard_audit.py`: `--audit-posthoc-bundle`, `--check-checkpoint`, `--render-md`, `--scaffold-plots`, `--list-chart-types`, `--self-test`.
- `prose_outline_audit.py`: `--init`, `--audit`, `--check-cold-reader`, `--extract-outline`, `--check-prepositions`, `--check-figure-sync`, `--check-evidence-hygiene`, `--verify-polish-diff`, `--check-posthoc-ranking`, `--enrich-references`, `--snapshot-audit`, `--check-review-scorecard`, `--verify-revision-gate`, `--check-layout-audit`, `--self-test`.

## Workflow & References

- **When selecting chart archetypes & causal panel layouts (Stage 3)** -> [`references/methodology.md`](references/methodology.md)
- **When positioning paper type, 4-edge logic skeleton, or Figure 1 / Overview topologies (Stage 3)** -> [`references/paper-logic-skeleton.md`](references/paper-logic-skeleton.md)
- **When planning dataset or benchmark-track papers (Stage 3 & 7)** -> [`references/benchmark-track-guide.md`](references/benchmark-track-guide.md)
- **When drafting the 6-paragraph STEM Introduction or running examples (Stage 5)** -> [`references/intro-and-case-studies.md`](references/intro-and-case-studies.md) (verbatim published examples -> [`intro-and-case-studies-part2.md`](references/intro-and-case-studies-part2.md))
- **When drafting/revising Abstract, Method modules, LaTeX experiment tables, or Conclusion limitations (Stage 5)** -> [`references/section-drafting-patterns.md`](references/section-drafting-patterns.md)
- **When enforcing `L0-L4` provenance, `@evidence` contracts, or citation checks (Stage 5)** -> [`references/evidence-gated-drafting.md`](references/evidence-gated-drafting.md)
- **When running paradigm calibration, ablation isolation, or 72-hour pre-submission audits (Stage 7)** -> [`references/pre-submission-audit.md`](references/pre-submission-audit.md)
