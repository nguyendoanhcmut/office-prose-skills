# Mode 4. Written Peer-Review Rebuttal (Stage 8A)

> Empirical OpenReview rebuttal priors and concern taxonomies are adapted from [HKUSTDial/Supervisor-Skills](https://github.com/HKUSTDial/Supervisor-Skills) under CC BY-NC-SA 4.0.

Use for written conference or journal peer-review rebuttals (OpenReview, ICLR, NeurIPS, ICML, ACL, or IEEE/Elsevier point-by-point responses). Stage 8A maps `(review_comments.md, manuscript.tex, storyboard.json)` to `(rebuttal.md, manuscript_revised.tex)` through conditional persuasion $P(Z=1 \mid X, Y)$, where $X$ is the reviewer mindset cluster, $Y$ is the 10-dimension strategy vector, and $Z=1$ is a score increase or acceptance.

## 1. Seven-step conditional persuasion workflow

1. **Inventory concerns.** Extract every numbered Weakness (`R?.W?`) and Question (`R?.Q?`) into a tracking table with its `manuscript.tex` section or `storyboard.json` (`claim_id`, `figure_id`) anchor. Split compound comments that mix two issues into separate sub-items and answer the lead concern first.
2. **Classify each concern.** Assign one of the 9 concern types below. Answer a `Weakness` ("this has a flaw") with hard evidence and an inline manuscript revision. Answer a `Question` ("please confirm") in 2 to 3 direct sentences with an exact section, equation, or table pointer, without apologizing.
3. **Score reviewer signals and match mindset ($X$).** Rate the review from 1 (low) to 5 (high) across the 7 behavior signals below using quoted trigger phrases. Map the profile to one of the 6 empirical clusters and state confidence (`high` when $\ge 3$ signals align, `medium` with primary plus secondary cluster, or `low` when the review is brief).
4. **Select strategy priorities ($Y$) and apply quantitative gates.** Read the matched cluster's historical up-rate, rule-stat deltas ($\Delta$), and Cohen's $d > 0.8$ strategy dimensions. Apply the **Bare-Promise Penalty Gate** and **Low-Up-Rate Triage Gate** before drafting.
5. **Draft per-concern plan and grounded prose.** For each `R?.W?` and `R?.Q?`, emit a compact strategy header (`Concern type`, `Cluster & priority Y`, `Template A/B/C`, `Manuscript anchor`, `Action`) followed immediately by draft rebuttal prose. Never invent numbers. Mark any unrun measurement with `[TO VERIFY]`.
6. **Loop back to Stages 4, 6, and 7 for manuscript revisions.** When `Template B` adds data or `Template C` narrows a claim, update figures via [`scientific-figure-making`](../../scientific-figure-making/SKILL.md) (Stage 4), calibrate 4-tier epistemic modality and run `prose_verify.py lint --academic` via [`prose`](../../prose/SKILL.md) (Stage 6), and compile blue-highlighted (`\textcolor{blue}{...}`) text diffs via [`latex-compiler`](../../latex-compiler/SKILL.md) (Stage 7).
7. **Deliver the 4-part output and run the integrity audit.** Output (a) Reviewer Mindset Summary, (b) Global Strategy Priorities, (c) Per-Concern Plan and Draft Prose, and (d) Audit Highlights. Verify all claims against [`SKILL.md`](../SKILL.md) and run `prose_outline_audit.py --check-rebuttal`.

## 2. Nine-type concern classification table

| Concern type | Reviewer trigger signals | Priority strategy dimensions ($Y$) | Template |
|---|---|---|---|
| `misunderstanding` | `"seems"`, `"unclear whether"`, or claims that contradict the paper | `clarification_quality` + `paper_grounding` | Template A |
| `evidence_gap` | `"more experiments"`, `"ablation"`, `"only one dataset"`, missing metric | `new_experiment_strength` + `specific_evidence` | Template B |
| `novelty` | `"incremental"`, `"similar to X"`, `"limited contribution"`, `"marginal"` | `specific_evidence` + technical mechanism delta, or `controlled_concession` | Template A or C |
| `baseline_fairness` | `"unfair comparison"`, `"weak baseline"`, `"missing SOTA"`, tuning gap | `new_experiment_strength` + shared-protocol table | Template B |
| `scope_claim` | `"overclaim"`, `"overstated"`, `"not supported by evidence"`, `"generalize"` | `controlled_concession` + `paper_grounding` | Template C |
| `writing_clarity` | `"hard to follow"`, `"notation"`, `"organization"`, `"confusing"` | `clarification_quality` + inline rewritten text | Template A |
| `theory` | `"proof"`, `"theorem"`, `"assumption"`, `"bound"`, `"convergence"` | `paper_grounding` (appendix derivation) or `controlled_concession` | Template A or C |
| `efficiency` | `"complexity"`, `"scalability"`, `"runtime overhead"`, memory cost | `specific_evidence` (wall-clock / FLOPs table) + `new_experiment_strength` | Template B |
| `other` | Any concern outside the 8 categories above | Restate the core causal question and reclassify | Template A, B, or C |

## 3. Seven behavior signals and reconciled 6-cluster OpenReview lookup table ($N=1,000$ reviews)

| Signal (1 to 5) | High (5) trigger phrases | Low (1) trigger phrases |
|---|---|---|
| `Openness` | `"willing to raise"`, `"if addressed"`, `"open to"` | `"reject"`, `"not convincing"`, `"final decision"` |
| `Severity` | `"fundamental flaw"`, `"fatal issue"`, `"strong reject"` | `"minor concern"`, `"small issue"` |
| `Constructiveness` | `"I suggest"`, `"would strengthen if"`, `"recommend adding"` | Pure negation without an improvement path |
| `Specificity` | Cites `Table 2`, `Sec. 3`, or exact equation numbers | `"overall not convincing"` without section pointers |
| `Skepticism` | `"not convinced"`, `"insufficient evidence"`, `"doubtful"` | Neutral phrasing with no expressed doubt |
| `Harshness` | `"reject"`, `"misleading"`, `"wrong"`, `"unacceptable"` | Polite, collegial phrasing |
| `Actionability` | `"add experiment"`, `"compare to X"`, `"ablation needed"` | No executable experiment or revision request |

This lookup table reconciles the heuristic labels (`精准建设型`, `温和质疑型`, `实验导向型`, `高怀疑严厉型`, `强硬多质疑型`) with the 6 K-means clusters (`Clusters 0..5`).

| Confidence level | Alignment criterion | Strategy adjustment |
|---|---|---|
| `high` | At least 3 behavior signals match one cluster | Apply that cluster's top rule-stat $\Delta$ and Cohen's $d$ dimensions directly |
| `medium` | Signals split across two adjacent clusters | State primary plus secondary cluster and satisfy both sets of priority dimensions |
| `low` | Review is under 3 sentences or generic | Default to `direct_address` + `specific_evidence` + `paper_grounding` |

| Cluster ID & name | Share ($n$) | 7-signal profile & trigger cues | Up-rate % | Accept % | Top rule-stat $\Delta$ (success vs. fail) | Cohen's $d > 0.8$ dimensions (and top risk penalty) |
|---|---|---|---|---|---|---|
| **Cluster 0. Authoritative Negativist (`权威否定型` / `高怀疑严厉型`)** | 20.4% (204) | High `Skepticism` (4 to 5), `Specificity` (4 to 5), `Severity` (4 to 5). Short bulleted critiques citing prior work (`"studied in [1]"`). | 14.7% | 27.9% | Point-by-point quote `+13.8%`, New experiment `+6.8%`, Bare revision promise `-14.6%` | `clarification_quality` ($1.20$), `tone_confidence` ($1.18$), `direct_address` ($1.11$). Risk `vague_future_work` ($-0.80$). |
| **Cluster 1. Gentle Constructive (`温和建设型` / `实验导向型`)** | 34.5% (345) | High `Constructiveness` (4 to 5), `Openness` (4 to 5), low `Harshness` (1 to 2). Polite task requests (`"would be helpful if..."`). | 13.4% | 50.4% | New experiment `+9.9%`, Concession `-6.8%`, Text-only clarification `-8.1%` | `tone_confidence` ($1.04$), `direct_address` ($0.99$), `clarification_quality` ($0.96$). Risk `overpromise_risk` ($-0.64$). |
| **Cluster 2. Concise Affirmative (`简洁肯定型`)** | 5.3% (53) | High `Openness` (4 to 5), low `Severity` (1), low `Specificity` (1 to 2). Brief 1 to 2 sentence praise (`"rigorous"`, `"strong"`). | N/A (baseline high score) | 52.8% | Revision commitment `+14.1%`, Pure clarification `-15.7%`, Extra experiment `-16.9%` | `tone_confidence` ($1.14$), `clarification_quality` ($1.04$), `direct_address` ($1.01$). Risk `overpromise_risk` ($-0.65$). |
| **Cluster 3. Precise Constructive (`精准建设型`)** | 9.5% (95) | High `Constructiveness` (5), `Specificity` (5), `Actionability` (5). Cites exact equations or tables and asks for concrete forms. | 36.1% | 43.2% | Point-by-point quote `+10.6%`, New experiment `+9.9%`, Bare revision promise `-15.9%` | `structure_quality` ($1.11$), `paper_grounding` ($1.07$), `clarification_quality` ($1.07$). Risk `vague_future_work` ($-0.73$). |
| **Cluster 4. Mild Skeptic (`温和质疑型`)** | 20.5% (205) | Low `Severity` (2), low `Actionability` (1 to 2), medium `Skepticism` (3). Hedged confusion (`"I am confused"`, `"If I understand"`). | 18.7% | 47.3% | Revision commitment `+10.4%`, Unanchored clarification `-11.1%`, Over-concession `-11.7%` | `tone_confidence` ($1.25$), `clarification_quality` ($1.15$), `direct_address` ($1.12$). Risk `vague_future_work` ($-0.69$). |
| **Cluster 5. Harsh Dismissive (`严厉否定型` / `强硬多质疑型`)** | 9.8% (98) | High `Harshness` (5), `Severity` (5), low `Constructiveness` (1). Blunt negative labels (`"misleading"`, `"not well-written"`). | 13.8% | 27.6% | New experiment `+25.7%`, Pure clarification `-13.8%`, Bare revision promise `-16.7%` | `tone_confidence` ($1.31$), `direct_address` ($1.24$), `clarification_quality` ($1.21$). Risk `vague_future_work` ($-0.72$). |

### Quantitative decision gates

- **Bare-Promise Penalty Gate.** Promising manuscript edits without showing inline text or data lowers score-increase rates by $\Delta \in [-16.7\%, -14.6\%]$ in Clusters 0 (`-14.6%`), 3 (`-15.9%`), and 5 (`-16.7%`). Always paste the exact revised sentences or table rows inline inside the rebuttal block.
- **Low-Up-Rate Triage Gate.** When the matched cluster has historical $\text{up-rate} < 15\%$ (`Cluster 0` at `14.7%`, `Cluster 1` at `13.4%`, or `Cluster 5` at `13.8%`), long text explanations reduce success ($\Delta \in [-13.8\%, -8.1\%]$). Prioritize one decisive `Template B` experiment ($\Delta = +25.7\%$ in Cluster 5 and $+9.9\%$ in Cluster 1) plus concise 2 to 3 sentence factual clarifications written for the Area Chair (AC) and open-minded reviewers.

## 4. Ten strategy dimensions ($Y$) and response templates (A, B, C)

| Dimension | Target behavior (maximize 1 to 8, minimize 9 and 10) |
|---|---|
| 1. `direct_address` | Give every `R?.W?` and `R?.Q?` its own heading and answer the core question in sentence one. |
| 2. `specific_evidence` | Cite exact metrics, confidence intervals, and table cells instead of unbacked adverbs (`"significantly"`). |
| 3. `new_experiment_strength` | Run a focused ablation or baseline comparison that tests the reviewer's exact counterfactual. |
| 4. `clarification_quality` | Resolve misreadings in 2 to 4 sentences with exact section, equation, and table pointers. |
| 5. `controlled_concession` | Acknowledge a valid boundary limit and immediately show why the core contribution holds inside that regime. |
| 6. `structure_quality` | Use numbered headings, bold period-terminated lead-ins, and compact tables for fast AC triage. |
| 7. `tone_confidence` | Keep calm, factual authority and remove defensive phrases (`"you misunderstood"`, `"you missed"`) or apologies. |
| 8. `paper_grounding` | Anchor every claim to existing `manuscript.tex` labels (`Sec. X`, `Table Y`, `Appendix Z`) and `storyboard.json` IDs. |
| 9. `overpromise_risk` (minimize) | Avoid promising sweeping new architectures or unverified claims (`"fully solve"`) during the rebuttal window. |
| 10. `vague_future_work` (minimize) | Never punt an actionable critique to `"future work"` ($d \in [-0.80, -0.51]$ penalty across Clusters 0, 1, 3, 4, and 5). |

**High-synergy dimension pairs.** Combine `direct_address` + `specific_evidence`, `specific_evidence` + `paper_grounding`, `new_experiment_strength` + `specific_evidence`, and `tone_confidence` + low `overpromise_risk`.

### Written response templates

- **Template A (`paper_grounding` for `misunderstanding`, `writing_clarity`, `theory`).** Open with `**R?.W? / R?.Q? [Short title].**` and restate the point in one neutral sentence. Under `**Clarification.**`, explain the mechanism in 2 to 4 sentences pointing to `Sec. X`, `Eq. Y`, or `Table Z`. Under `**Evidence and inline revision.**`, quote the supporting metric from the manuscript and paste the exact blue-highlighted clarification sentence added to `Sec. X`.
- **Template B (`new_experiment_or_analysis` for `evidence_gap`, `baseline_fairness`, `efficiency`).** Open with `**R?.W? [Short title].**` and confirm that the evaluation strengthens the paper. Under `**New result.**`, include a compact Markdown table or bullet comparing `Method X` against `Baseline Y` on `Dataset D` (mark unrun cells as `[TO VERIFY]`). Under `**Takeaway and manuscript diff.**`, state in one sentence how the delta confirms the governing relation, loop back to Stage 4 ([`scientific-figure-making`](../../scientific-figure-making/SKILL.md)) and Stage 7 ([`latex-compiler`](../../latex-compiler/SKILL.md)), and paste the updated `Table N` or `Appendix M` rows inline.
- **Template C (`controlled_concession` for `scope_claim`, `novelty`, `theory`).** Open with `**R?.W? [Short title].**` and state the boundary condition where the assumption weakens. Under `**Scoped contribution.**`, narrow the claim to the verified regime while preserving all core Stage 3 contributions in `storyboard.json`. Under `**Inline revision.**`, paste the exact narrowed claim text inserted into `Abstract`, `Sec. 1`, or `Limitations`.

## 5. Deterministic verification (`--check-rebuttal`)

```bash
python "~/.gemini/config/skills/paper-storyboard/scripts/prose_outline_audit.py" --check-rebuttal <rebuttal.md> --manuscript <draft.tex|.md> [--storyboard <storyboard.json>]
```

**Done when** every `R?.W?` and `R?.Q?` has a classified strategy block and grounded Template A/B/C response, all cluster gates (`Bare-Promise Penalty` and `Low-Up-Rate Triage`) are enforced, unverified numbers carry `[TO VERIFY]`, and `prose_outline_audit.py --check-rebuttal` exits 0.
