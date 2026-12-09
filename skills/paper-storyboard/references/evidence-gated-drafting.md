# Evidence-Gated Manuscript Drafting and Citation Verification Ladder

Use this guide in Stage 5 when drafting manuscript sections (`<draft.md|.tex>`) and running `prose_outline_audit.py --check-evidence-hygiene`. Every factual claim must map to a verified evidence level (`L0` through `L4`) before a sentence is written. Unverified model memory is never a valid source.

## 1. Write-Time `L0`-to-`L4` Evidence Provenance Hierarchy

Before drafting any paragraph, bind every claim to one of five provenance levels. Any claim that exceeds its source level is graded `OVERCLAIM` and must be rewritten down to the supported level or deleted.

| Level | Source Artifact | Permitted Claims in Prose | Forbidden Claims (`OVERCLAIM` if Violated) |
|---|---|---|---|
| **`L0` Author Artifacts** | User-supplied experimental logs, CSVs, code, plots, or `storyboard.json` (`sketch_status: "confirmed"`) | Exact metrics, ablation deltas, hyperparameters, equations, and system architecture details | Claims beyond the tested regimes, splits, or hardware configurations |
| **`L1` Full Text** | Verified full text of cited papers (`<RUN>/texts/<PID>.txt` from [`orx-paper-crawler`](../../orx-paper-crawler/SKILL.md) or user-provided PDFs) | Specific baseline mechanisms, published benchmark numbers, and concrete methodological limitations | Extrapolating results to untested tasks without explicit qualification |
| **`L2` Abstract Only** | Retrieved abstract without full text (`candidates.json` or scholarly search abstract) | High-level research direction and headline directional findings | Specific hyperparameter values, internal pipeline equations, or sub-table numbers |
| **`L3` Metadata Only** | Title, authors, venue, and year only (`BibTeX` or index hit without abstract/full text) | Citation-level topic attribution (`"Author et al. [N] studied task X"`) | Any claim about how the method works, numerical accuracy, or specific failure modes |
| **`L4` Common Knowledge** | Uncontroversial textbook or domain background where removing the sentence does not weaken the thesis | General task definitions and broad domain context | **Zero specific numbers, zero named baselines, zero dates, and zero quantitative comparisons** |

### Five Fabrication Red-Flag Families (Never Invent)

Omit any concrete detail that is not present in `L0` or `L1` artifacts across five high-risk families.
1. **Application Scenarios.** Mention only deployment domains (`"full-scale FR-MBR"`, `"autonomous driving"`) that the user or `L1` source explicitly names.
2. **Causal Mechanisms.** State physical, biological, or algorithmic causes only when backed by `L0` diagnostics or `L1` derivations. Label untested explanations explicitly as working hypotheses (`"we hypothesize that"`).
3. **Magnitudes and Scale Words.** Never invent quantifier phrases (`"hundreds of categories"`, `"tenfold speedup"`, `"sub-millisecond latency"`) without `L0` measurements.
4. **Procedural & Implementation Details.** Never guess optimizer settings, beam widths, missing-data rates, software versions, annotator counts, or IRB/consent procedures.
5. **External Identifiers.** Never guess DOIs, arXiv IDs, statute numbers, or dataset URLs from memory. Fetch and verify via [`orx-paper-crawler`](../../orx-paper-crawler/SKILL.md) or [`fetch_bibtex.sh`](../../latex-compiler/scripts/fetch_bibtex.sh).

## 2. `Draft` vs. `Final` Mode Boundary and Zero-Placeholder Rule

### Experimental Evidence Gates (`D0` through `D5`)

| Gate | Verification Question | Required Action When Gate Is Unmet |
|---|---|---|
| **`D0` Data Boundary** | Are dataset names, sample sizes, and train/dev/test splits provided in `L0`? | Describe the evaluation protocol design rather than completed findings |
| **`D1` Metric Definition** | Are evaluation metrics and aggregation formulas explicitly defined? | Define the metric role without claiming empirical superiority |
| **`D2` Baseline Coverage** | Are baseline models and ablation variants explicitly specified? | Frame the contribution as architectural motivation rather than empirical dominance |
| **`D3` Results Provenance** | Do numbers come from confirmed `L0` experimental runs? | In `draft` mode, use `--` in table value cells and hedged prose (`"preliminary runs indicate"`). In `final` mode, block submission |
| **`D4` Split Sequestration** | Are planning or synthetic numbers separated from held-out test results? | Keep design-target numbers in a dedicated design table, never inside main results prose |
| **`D5` Scope Boundary** | Are conclusions restricted to the evaluated regimes and datasets? | Bound every conclusion clause to the tested datasets and operating windows |

### Zero Bracketed Placeholders (`--check-evidence-hygiene`)

Delivered manuscript prose must contain **zero bracketed placeholder tags** (`[citation needed]`, `[to be verified]`, `[to be confirmed]`, `[TODO]`, `[?]`, `[TBD]`, `[insert ...]`) and **zero leaked scaffolding labels** (`Paragraph 1:`, `Claim:`, `Evidence:`, `Following the CER structure`).
- **Resolution Path for Missing Citations.** (1) Query [`orx-paper-crawler`](../../orx-paper-crawler/SKILL.md), [`fetch_bibtex.sh`](../../latex-compiler/scripts/fetch_bibtex.sh), or Exa MCP (`web_search_exa`) across three query variants. (2) If verified, weave in the real `\cite{key}` or `[N]` reference at its permitted `L1/L2/L3` level. (3) If unfound after three queries, rewrite the sentence to remove the unsupported claim or delete the sentence entirely.
- **`Draft` Mode vs. `Final` Mode.** In `--mode draft`, structural tables may hold `--` in unconfirmed numeric cells while prose stays 100% free of bracketed tags. In `--mode final`, `prose_outline_audit.py --check-evidence-hygiene <draft> --mode final` fails if any `--` table cell, bracketed tag, scaffolding label, or `[N]` reference mismatch remains.

## 3. Section-by-Section Drafting Contracts

| Section | Structural Formula and Voice Contract | Reference Density Target |
|---|---|---|
| **Title & Abstract** | Title uses `Method/System Name` + `Action/Mechanism` + `Target Problem`. Abstract (`180-250` words, written last) follows the 5-sentence formula, (1) task context and stakes, (2) prior limitation, (3) core challenge and key idea, (4) methodology modules matched to challenges, and (5) concrete datasets and metric gains. Zero citations, zero undefined acronyms, zero hype adjectives. | `0` citations |
| **Introduction (`§1`)** | Follow the 6-paragraph STEM Flowchart (`P1` Background + `Fig 1` -> `P2` Limitations -> `P3` Goal + Constraints -> `P4` Challenges -> `P5` Solution Overview -> `P6` `3-4` Section-Mapped Contributions). See [`intro-and-case-studies.md`](intro-and-case-studies.md). | `15-25` citations |
| **Related Work (`§2` or `§6`)** | Place in `§2` if readers need prior formalisms to understand `§3`, or in the penultimate section (`§6`) if `§3` is self-contained. Group into 2 to 4 thematic methodology clusters (never a chronological list), pairing Macro Intro citations (surveys/foundational works) cleanly with Micro Related Work cluster queries (`limitation_hypothesis` -> `bridge_to_ours`). Enforce `research_cutoff`: frame works published after `research_cutoff` as concurrent work, and never claim superiority over a cited paper unless it appears in `L0` experimental comparisons. Never copy sentences from prior papers. | `15-30` citations |
| **Problem Formulation & Methods (`§3`)** | Follow overall-to-detail ordering. Open with the `<25`-word framework topic sentence and `Figure 2` Solution Overview (`component_boxes` matching `\subsection{...}` titles verbatim). Walk `running_example_anchor` through the modules. Include only user-supplied or essential mechanistic equations (never invent decorative equations). Ban irreproducible boilerplate (`"under standard conditions"`, `"using routine methods"`, `"data were analyzed statistically"`). | `3-8` citations |
| **Experiments & Results (`§4`)** | Open with setup (`datasets`, `metrics`, `baselines`, `hyperparameters`). Inspect rendered Stage 4 figure PNGs alongside `paper_data.json` so every trend, curve crossing, and peak matches visual evidence. Follow `describe-then-interpret` for every figure (`Fig 1 -> Fig N` in causal order) using `written_narrative_role` (`why_interesting`, `why_this_experiment`, `what_we_conclude`, `transition_to_next_figure`) without copying `visual_takeaway` verbatim. Separate observation (`"we observe"`) from inference (`"this indicates"`). Include `All / -A / -B / -C` component ablations. | `5-12` citations |
| **Discussion (`§5`)** | Organize into three layers, (1) *Mechanistic explanation* linking empirical gains back to the `Key Idea`, (2) *Comparison to prior literature*, and (3) *Concrete scope limitations and next experiments* (`2-3` specific untested regimes). Calibrate epistemic verbs (`"shows"` for `L0` direct data, `"indicates/suggests"` for indirect inference, `"we hypothesize"` for untested mechanisms). | `5-15` citations |
| **Conclusion (`§7`)** | Write 1 or 2 paragraphs in simple past or simple present tense (`"we presented"`, `"this paper shows"`, avoiding stacked perfect auxiliaries per [`prose`](../../prose/SKILL.md) `academic-stage6.md`). Synthesize contributions for a reader who has finished the technical sections without copying the Abstract verbatim, and close with 2 concrete future directions. For non-STEM paragraphs, follow `CER` (`Claim -> Evidence -> Reasoning -> Role`). | `0-3` citations (`20-40` total across full paper) |

## 4. Three-Tier Independent Citation Verification Ladder

Trigger an independent citation verification pass whenever a draft is a full paper, runs in `final` mode, or contains $\ge 3$ citations.

### Verification Capability Tiers

1. **Tier 1 (Fresh-Context Subagent Verifier, Preferred).** Spawn a read-only `research` or `self` subagent (`Model: "inherit"`) passing only the manuscript text, `.bib` / reference list, and Stage 1 `<RUN>/papers.json` + `<RUN>/texts/` paths. Withholding the writer's drafting rationales prevents confirmation bias.
2. **Tier 2 (Same-Context Deterministic Retrieval).** Run [`latex_citation_extract.sh`](../../latex-compiler/scripts/latex_citation_extract.sh), [`pipeline.py check`](../../orx-paper-crawler/SKILL.md), and Exa MCP (`web_search_exa`) across three query forms per reference (`exact title`, `author + year + keywords`, `core technical keywords`). Disclose Tier 2 in the delivery note.
3. **Tier 3 (Closed-Book User Artifacts Only).** When offline with zero search tools, cite exclusively `L0/L1` works supplied by the user at citation level and disclose that external verification was skipped.

### Five Citation Status Grades and Resolution Routes

| Grade | Diagnostic Criterion | Mandatory Resolution |
|---|---|---|
| **`VERIFIED`** | Reference exists in retrieval or `L1` corpus, metadata (`author, year, venue`) matches, and prose claim stays within `L1/L2/L3` bounds | Keep as written |
| **`METADATA_MISMATCH`** | Work exists, but author spelling, publication year, or venue differs from retrieval | Update `.bib` or reference entry from verified CrossRef/DBLP metadata |
| **`OVERCLAIM`** | Work is real, but prose cites specific numbers, equations, or internal steps from an `L2` (abstract-only) or `L3` (metadata-only) source | Rewrite the sentence down to directional (`L2`) or topic-attribution (`L3`) level |
| **`NOT_FOUND`** | Normal retrieval returns zero hits across all 3 query variants (`title`, `author+year`, `keywords`) | Delete the citation and rewrite or remove the sentence (or replace with a verified retrieved paper) |
| **`INCONCLUSIVE`** | API timeout, rate limit, or network error prevented search execution | Never delete a reference on a tool error. Retry retrieval or flag the entry in the delivery note for user confirmation |

## 5. Quantitative Evidence Map, Post-Hoc Ranking, and Citation Gap Weaving

### 5.1 Five-Namespace Quantitative Evidence Registry (`--verify-evidence-map`)

Bind every quantitative manuscript claim to `paper_data.json` via inline `@evidence[[target#locator]]` tokens or a companion `.prov.json` / `claims_grounding.json` file, verified by `prose_outline_audit.py --verify-evidence-map <draft.md|.tex> --paper-data <paper_data.json>`:
- **Five Typed Namespaces.** Every `grounding_sources` key and `@evidence[[...]]` locator must belong to one of five namespaces: `result.*` (search/campaign metrics and replicate statistics), `ablation.*` (component isolation studies and control comparisons), `posthoc.*` (post-hoc mechanistic analyses), `final.*` (held-out evaluation and qualification states), or `study.*` (investigation context and baseline deltas).
- **SHA-256 Integrity & Rounding Tolerance.** When `source_sha256` appears in `paper_data.json` (or `paper_data_sha256` in `.prov.json` / `claims_grounding.json`), the auditor checks cryptographic hash parity first. It then checks that every prose number tied to `@evidence[[...]]` matches `paper_data.json` within rounding tolerance (`0.5 * 10^-d`).
- **Outcome Framing (`outcome_framing`).** When `outcome_framing` is `"completed_no_winner"`, `"degraded"`, or `"unqualified"`, the manuscript must adopt diagnostic or negative-result framing. The auditor blocks positive superiority claims (`"outperforms baseline"`, `"state-of-the-art"`) and rejects leaked internal search harness jargon (`program_0`, `worker_1`, `bfts`, `combined_score`, `RSI_STATE`, `attempt_001`) in visible text.

### 5.2 Post-Hoc Analysis Bundle & Thesis-Conditioned Ranking (`--audit-posthoc-bundle` & `--check-posthoc-ranking`)

- **Analysis-Only Candidate Gate (`storyboard_audit.py --audit-posthoc-bundle <bundle.json>`).** Every post-hoc candidate must declare `requires_retrain: false`, use a non-ablation family (`family.lower() != "ablation"`), and exclude `"retrain"` or `"evaluate.py"` execution tokens from its plan text. It must point to existing on-disk `required_artifacts` and satisfy the one-per-family `seen_families` diversity gate. Verify checkpoint files without unsafe code execution via `validate_checkpoint_loadable` (`pickletools.genops` blocking `GLOBAL`/`STACK_GLOBAL`/`REDUCE` calls to `os`, `subprocess`, `sys`, `builtins`, `posix`, `nt`, `np.load(..., allow_pickle=False)` for `.npy`/`.npz`, and 8-byte header + JSON metadata checks for `.safetensors`).
- **Contiguous Section Routing & Self-Rubric Discounting (`prose_outline_audit.py --check-posthoc-ranking <ranking.json>`).** Rank all valid post-hoc analyses with contiguous integers `1..N` and assign each a section route in `{"main_results", "supporting", "appendix", "skip"}`. Discount noisy self-assessed `self_interestingness_score` values. Any item routed to `"main_results"` must carry empirical verification (`grounded: true` and `reran_evaluator: false`) in its manifest and align with the paper's central thesis.

### 5.3 Upfront `citation_hints` (`P0`/`P1`) & Post-Draft Gap Detection (`--detect-reference-gaps`)

Record upfront `citation_hints` in `storyboard.json` during Stage 3 for every baseline, dataset, metric, optimizer, and backbone (`P0` Must-Have vs `P1` background); when authors are unknown, emit the anti-hallucination query `"research paper introducing '[Exact Name]'"` instead of guessing author names. Run `prose_outline_audit.py --detect-reference-gaps <draft.md|.tex> [--bib <refs.bib>] [--provenance <references_provenance.json>] [--out <gaps.json>]` after initial drafting:
- **Paragraph-Anchored Rewrite Targets (`1..3`) with `P0`/`P1` Triage.** Scan manuscript paragraphs for comparative, baseline, benchmark, architectural, or methodological attribution statements lacking `\cite{...}` or `[@...]` markers. Tag `baseline_comparator`, `core_method`, and `benchmark_context` gaps as `citation_priority: "P0"` (and remaining gaps as `"P1"`), emitting `1..3` prioritized `rewrite_targets` in the 5 query categories (`core_method`, `baseline_comparator`, `benchmark_context`, `architectural_shift`, `result_driven_theme`).
- **BibTeX Provenance Bijection (`bib_keys == provenance_keys`).** When you pass `--bib` and a provenance JSON, enforce exact set equality between `.bib` entry keys and verified retrieval provenance keys (`bib_keys == provenance_keys`).

## 6. Private `N-id` Number Ledger, Argument Hierarchy, and 13 Protected Spans

Track every manuscript number in a private `N-id` ledger with five columns (`value`, `unit`, `denominator_population`, `direction`, `derived_formula`). Bind each paragraph to one primary claim and state each limitation in one section only. Run `prose_outline_audit.py --verify-polish-diff <before> <after>` to check all 13 priority-ordered protected span categories. The auditor also locks non-prose LaTeX macro arguments (`\textcolor{color}{prose}`, `\colorbox{color}{prose}`, `\vspace{len}`, `\hspace{len}`).

| Priority | Category Key | Protected Construct | Polish Contract |
|---|---|---|---|
| `1..5` | `yaml_frontmatter`, `fenced_code`, `blockquotes`, `markdown_tables`, `headings` | Frontmatter, fenced code, blockquotes, pipe tables, headings | Keep `yaml_frontmatter`, `fenced_code`, `blockquotes`, `markdown_tables`, and `headings` byte-identical |
| `6..8` | `inline_code`, `urls`, `paths` | Backtick code spans, HTTP(S) URLs, file paths | Keep 100% immutable during prose polish |
| `9..10` | `latex_references`, `numeric_citations` | `\cite`, `[@key]`, `\ref`, `\eqref`, `\autoref`, `\cref`, `\label`, `[1, 2]` | Never drop, add without `--gaps`, or mutate reference keys or labels |
| `11..13` | `display_math`, `inline_math`, `quoted_text` | Display equations, `$...$` / `\(...\)`, verbatim quotes ($\ge 4$ chars) | Keep 100% immutable including subscripts and operators |
