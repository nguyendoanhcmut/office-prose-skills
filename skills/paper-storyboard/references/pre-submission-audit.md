# Pre-Submission Manuscript Audit and 72-Hour Triage Guide

Use this guide in Stage 7 (`72h Pre-Submission Gate`) alongside `prose_outline_audit.py --check-pre-submission`, `prose_outline_audit.py --check-cold-reader`, [`prose_verify.py`](../../prose/scripts/prose_verify.py) (`lint --academic` and `telemetry`), and [`latex_lint.sh`](../../latex-compiler/scripts/latex_lint.sh). Every review finding must quote an exact substring from the manuscript and assign a calibrated severity (`CRITICAL`, `MAJOR`, or `MINOR`).

## 1. Step 0 Paradigm and Venue Calibration

Calibrate the audit criteria to `--paradigm` before evaluating sections so that non-empirical tracks are never penalized for omitting empirical ablation tables.

| `--paradigm` Flag | Primary Audit Criteria | Explicit Exemption Rules |
|---|---|---|
| **`stem` (Default Empirical CS / Engineering / ML / Env)** | 6-paragraph Introduction spine, 1-to-1 `Challenge <-> Module <-> Section` mapping, transitive baseline coverage, ablation attribution isolation (`All / -A / -B / -C`), and Q1 vector figure quality. Benchmark papers additionally require [`benchmark-track-guide.md`](benchmark-track-guide.md) and [`benchmark-checklist`](../../../plugins/pstack/skills/benchmark-checklist/SKILL.md) gates. | None |
| **`theory` (Formal Proofs / Algorithms)** | Theorem-lemma-proof chain completeness, boundary assumptions, tightness of complexity bounds, and constructive counterexamples. | **Exempt from empirical ablation tables and leaderboard baselines.** Read `"experiments"` as `"formal proofs"`. |
| **`social_science` (Empirical Social Science)** | Operationalized research questions (`RQs`), sampling frame and data-source justification, statistical tests matched to measurement scales, and conclusions bounded by sample demographics. | Exempt from architectural module ablations when evaluating survey or observational cohorts. |
| **`econ_finance` (Finance / Economics)** | Identification strategy credibility (IV, DiD, RDD), endogeneity and selection-bias controls, multi-specification robustness tables, and economic magnitude alongside $p$-values. | Missing robustness checks are flagged as `MAJOR` or `CRITICAL`. |
| **`law` (Humanities / Legal Scholarship)** | Explicit interpretive thesis, conceptual stability across sections, primary-source/archive engagement, and exact verification of statutes, case numbers, and holdings. | **Exempt from empirical baselines and ablation tables.** Any fabricated or misquoted statute/holding is `CRITICAL`. |

- **Venue Scope Check.** If the manuscript's topic or contribution track mismatches the target venue (`SIGMOD` vs. `ICML` vs. `NeurIPS Evaluations & Datasets` vs. `Water Research`), log a `MAJOR` finding and name 2 or 3 better-aligned venues.

## 2. Macro Logic, Self-Consistency, and Ablation Attribution Isolation

### Five Core Structural Rules (`logic-and-structure`)

1. **Logic First Rule.** Every sentence must advance the paragraph's topic sentence, every claim must carry `L0-L4` evidence, and every critique of prior work must cite a concrete ground.
2. **Self-Contained Rule.** Define every acronym and mathematical symbol on first use, summarize every cited baseline mechanism in one sentence before comparing against it, and make every figure caption readable without consulting body text.
3. **Leading Text Rule.** Open every top-level section (`\section`) and subsection (`\subsection`) with 1 to 3 navigation sentences stating the section goal, internal subsection structure, and link to the preceding section. Never place a bare `\subsection` immediately after `\section` without leading text.
4. **Running Example Continuity Rule.** Verify via `--check-figure-sync` and `--check-pre-submission` that `running_example_anchor` from `Figure 1` recurs in the Methodology walkthrough (`§3`) and Experiments case study (`§4/§5`).
5. **Paragraph Discipline (`3-6` Sentences).** Open every paragraph with a standalone topic sentence, keep body length within 3 to 6 sentences with varied UID sentence cadence (`CV_len >= 0.30` per [`prose`](../../prose/SKILL.md)), and close with a synthesis or transition sentence. Fold 1-to-2-sentence orphan paragraphs into adjacent paragraphs.

### Cross-Section Consistency and Ablation Attribution Isolation

- **1-to-1 Contribution-to-Section Verification.** Every bullet in Introduction Paragraph 6 must cite a valid section (`Section 3.2`, `Section 4`), and every methodology module in `storyboard.json` must appear verbatim as a Methodology subsection header.
- **Ablation Attribution Isolation (`stem` Paradigm).** Verify that the ablation study isolates the proposed core mechanism from peripheral confounders (such as a larger backbone LLM, extra MCTS rollouts, heuristic post-processing, or favorable test subset filtering). For modules `A, B, C`, require `All`, `-A`, `-B`, and `-C` rows. If headline gains could come from a peripheral factor without an isolating ablation, flag `"attribution unverified"` as `MAJOR`.
- **Overclaim and Unreferenced Equation Checks.** Flag unqualified superlatives (`"we solve"`, `"proves conclusively"`, `"state-of-the-art"` without naming the benchmark and metric, `"comprehensive/extensive experiments"` in contribution bullets) and numbered equations (`\begin{equation}`) that lack `\ref{...}` or `\eqref{...}` citations in prose.
- **Retrieval-Grounded Novelty and Baseline Check.** Query [`orx-paper-crawler`](../../orx-paper-crawler/SKILL.md) or Exa MCP (`web_search_exa`) for the 3 to 5 closest recent works. Flag any missing canonical baseline or uncovered direct competitor as `MAJOR`.
- **Post-Hoc Analysis, Evidence Map & Reference Gap Gates.** Audit post-hoc bundles (`--audit-posthoc-bundle`), figure manifest budgets (`max_panels <= 4`, `max_panels_per_row <= 3`, `max_categories_per_panel <= 8`, `max_series_per_panel <= 4`, `Collision_Audit_Passed == true`, `source_ids`), contiguous `1..N` post-hoc routing (`--check-posthoc-ranking`), 5-namespace `@evidence[[...]]` / strict `mean ± std` table parity (`rel_tol=0.015`, honest `outcome_framing`), reference gaps (`--detect-reference-gaps` / `--enrich-references`), and Stage 6 polish diffs per [evidence-gated-drafting.md §5](evidence-gated-drafting.md#5-quantitative-evidence-map-post-hoc-ranking-and-citation-gap-weaving).
- **Upstream Snapshot Audit, 5-Persona Review Scorecard, Anti-Inflation Lit Caps, Swapped SxS & Revision Gate.**
  - Record upstream SHA-256 digests over `.rsi/final_invocation.json`, `paper_data.json`, `storyboard.json`, and `aggregated/*.csv` via `prose_outline_audit.py --snapshot-audit <paper_dir> --out paper_snapshot.json`.
  - Validate the 5 orthogonal reviewer personas (`R1_Domain_Process_Engineer`, `R2_ML_Methodology_Leakage`, `R3_Ablation_Statistical_Rigor`, `R4_Clarity_Visual_Density`, `R5_Novelty_Scope_Calibration`) and `area_chair` synthesis via `--check-review-scorecard`, enforcing `R5` anti-inflation literature caps (`<= 60` when `descriptive_listing_only` or `missing_direct_comparison`; `<= 55` when `citation_count < 0.5 * venue_avg_citations`).
  - Gate revision promotion via `--verify-revision-gate` (`sub-axis tie-breaker`: `total_gain >= total_drop` on overall tie; swapped blind SxS `sxs_score >= 0`).

## 3. Quote-Backed Severity Taxonomy and 72-Hour Triage Protocol

`prose_outline_audit.py --check-pre-submission` writes `pre_submission_report.json` and enforces `ready_to_submit: critical_count == 0 and major_count <= 2`.

### Severity Classification Matrix

| Severity | Diagnostic Definition | Mandatory Reporting Contract |
|---|---|---|
| **`CRITICAL` (Blocks Submission)** | Broken Introduction logic chain, contribution with no delivering section, fabricated citation or statute, `--` placeholder or `[TODO]` tag left in manuscript, raster/illegible Figure 1, missing core baseline, or venue page-limit violation. | Must include an **exact verbatim quote** from the draft and a **concrete drop-in rewrite or structural fix** (never `"rewrite this section"`). |
| **`MAJOR` (First-Round Reviewer Flag)** | `Attribution unverified` (missing module ablation), `running_example_anchor` dropped after Introduction, Methodology subsection titles mismatching Introduction/Figure 2 box names, missing leading text in 2+ sections, unreferenced numbered equations, or overclaim phrases. | Must include an **exact verbatim quote** (or section heading) and a specific remediation step. |
| **`MINOR` (Polish & Hygiene)** | Single-sentence or $>6$-sentence paragraphs, preposition chains $\ge 4$ (`--check-prepositions`), minor notation drift, or suboptimal float placement. | Quote the target sentence and provide the trimmed replacement. |

### 72-Hour Pre-Submission Triage Sequence

1. **Hour 72 to 48 (Resolve All `CRITICAL` Blockers).** Fix broken `Challenge <-> Module <-> Contribution` links, replace missing ablations or downgrade overclaimed contributions to match `L0` evidence, eliminate all `[TODO]`/`--` placeholders (`--check-evidence-hygiene --mode final`), and re-export any low-resolution figures to 300 DPI PNG + vector PDF (`pdf.fonttype=42`).
2. **Hour 48 to 24 (Resolve `MAJOR` Alignment and Sync Findings).** Unify module names verbatim across Introduction Paragraph 5, Figure 2 `component_boxes`, and Section 3 `\subsection` headers (`--check-figure-sync`). Thread `running_example_anchor` through Section 3 and Section 4. Add missing section leading texts.
3. **Hour 24 to 0 (Deterministic Linter Sweep and Final PDF Gate).**
   - Run `prose_outline_audit.py --snapshot-audit <paper_dir> --verify` and `prose_outline_audit.py --check-review-scorecard <review_scorecard.json>`.
   - Run `prose_outline_audit.py --check-pre-submission <draft.tex|.md> --storyboard <storyboard.json> --out pre_submission_report.json` (`ready_to_submit: true`).
   - Run `prose_outline_audit.py --verify-evidence-map <draft.tex|.md> --evidence-source <paper_data.json> --strict-tables` and `prose_outline_audit.py --detect-reference-gaps <draft.tex|.md> --bib <refs.bib>`.
   - When post-hoc analyses or figure manifests are included, run `storyboard_audit.py --audit-posthoc-bundle <bundle.json>`, `storyboard_audit.py --check-figure-manifests <dir_or_manifest.json> --storyboard <storyboard.json>`, and `prose_outline_audit.py --check-posthoc-ranking <ranking.json>`.
   - Run `prose_outline_audit.py --check-prepositions <draft.tex|.md> --max-chain 4`.
   - Run `prose/scripts/prose_verify.py lint --academic <draft.tex|.md>` and `prose/scripts/prose_verify.py telemetry <draft.tex|.md>` (`passed == true`; review `monotony_flag` as advisory telemetry without chopping fluent prose solely to force `CV_len`).
   - Compile via [`latex-compiler`](../../latex-compiler/SKILL.md) (`compile_latex.sh`, `latex_lint.sh`, and [`latex_citation_extract.sh`](../../latex-compiler/scripts/latex_citation_extract.sh) at `~/.gemini/config/skills/latex-compiler\scripts\latex_citation_extract.sh`).
   - Render 2×2 PDF contact sheets via `validate_latex.py --render-grid <doc.pdf>`, inspect every sheet into `layout_audit.json` (reporting overflow/orphan layout defects without flagging full-column floats), verify via `prose_outline_audit.py --check-layout-audit layout_audit.json`, and repair only LaTeX formatting/spacing without altering claims, numbers, or citations.
