# Stage 5 Micro-Writing Patterns (Abstract, Introduction, Method, Tables, Conclusion)

Load this guide on demand in Stage 5 when drafting or revising specific manuscript sections. Section-level writing templates and clarity heuristics below are adapted from the MIT-licensed `research-paper-writing` skill in [`poco-ai/Agentero`](https://github.com/poco-ai/Agentero) (copyright Master-cai).

## 1. Abstract Templates (Select by Contribution Shape)

Write the Abstract last (`180-250` words) using self-contained technical names instead of low-level implementation steps. Pick one of three logical skeletons:

- **V1 (`Challenge -> Contribution`).** (1) Task context, (2) prior technical challenge, (3) 1-2 sentences introducing the technical contribution that resolves it, (4) concrete benefits, (5) experiment summary.
- **V2 (`Challenge -> Insight -> Contribution`).** (1) Task context, (2) prior challenge, (3) 1 sentence stating the core technical insight, (4) 1-2 sentences naming the contribution implementing that insight, (5) benefits, (6) experiment summary.
- **V3 (`Multiple Contributions`).** (1) Task context, (2) optional 1-sentence prior contrast, (3) one sentence per major contribution pairing **Contribution $k$ + Technical Advantage $k$**, (4) experiment summary.

**Quality check.** Verify that a first-pass reader can extract task, challenge, insight or contribution, and headline metrics without undefined acronyms or mixed messages per sentence.

## 2. Introduction Framing (`Backward-First` & Anti-Incremental Patching)

Before drafting forward (`Task -> Prior Failure -> Solution -> Experiments -> Contributions`), answer four backward questions privately:
1. What specific technical problem do we solve, and why is no solution well established?
2. What are the pipeline contributions (new task, metric, problem formulation, or technique)?
3. Why does our method work, and what new insight does it reveal?
4. How do prior methods lead the reader directly to the challenge we solve?

- **Anti-Incremental-Patching Trap.** Never present a naive baseline solution first and describe your method as patching it. Frame prior work around the unresolved technical obstacle so your design reads as a principled solution rather than a minor patch.
- **Classical-Insight Pattern.** When your insight appeared in earlier classical methods, use that classical line as conceptual backing, state why it was insufficient, and show why recent methods still hit the unresolved bottleneck.

## 3. Method Section (`Module Triad` & 3-Level Clarity Check)

Draft Section 3 in strict sequence: (1) sketch the `Figure 2` pipeline, (2) map each module 1-to-1 to a numbered subsection (`\subsection`), (3) write **Module Design** first to lock the technical backbone, and (4) add **Motivation** and **Technical Advantage** afterward.

- **Module Design.** Define representations, network/data structures, and the strict forward execution order (`Given [input], first ..., then ..., producing [output] for ...`).
- **Motivation.** State problem-driven cause (`Because obstacle X occurs, we design module Y`).
- **Technical Advantage.** Explain why the module beats alternatives and tie it to measurable behavior.

### Three-Level Method Clarity & Reverse Outlining

1. **Logic level.** Re-summarize the Section 3 flow after drafting to confirm every module connects smoothly.
2. **Paragraph level.** Keep one message per paragraph with the message stated in sentence 1; run reverse outlining (`Thesis -> Paragraph Topic Sentence -> Supporting Evidence`) and cut or rewrite unmapped paragraphs.
3. **Sentence-level motivation.** Check every sentence inside Section 3 so the reader always sees *why* that detail is needed at that exact point. Keep terms and symbols stable across sections.

## 4. Experiments LaTeX Table Craft (`booktabs` & Readability)

Treat tables as core scientific communication rather than decoration:
- Place `\caption{...}` **above** `\begin{tabular}` (before `\label{...}`).
- Ban vertical rules (`|`), double rules, and row-by-row `\hline` stacks; use `booktabs` (`\toprule`, `\midrule`, `\bottomrule`) and group multi-dataset headers with `\multicolumn` + `\cmidrule`.
- State metric directions (`PSNR ↑`, `LPIPS ↓`) and units in headers, align numbers consistently (`siunitx` when useful), keep decimal precision uniform within each metric column, and apply restrained best/second-best emphasis.
- Enforce **one table, one message**; encode ablation attributes explicitly in row labels or dedicated columns, and prefer placing single-column floats in the **right column** of two-column venues so readers enter pages from top-left text cleanly.

## 5. Conclusion Limitation Framing (`Scope` vs. `Technical Defect`)

Close with solved problem, key insight, main empirical gains, explicit limitations, and concrete future work without copying the Abstract verbatim:
- **Scope Limitations (Include Honestly).** Bound the method by data regime, modeling assumptions, or sensor/deployment setup where performance remains competitive against SOTA within the stated setting.
- **Technical Defects (Fix Before Submission).** Do not frame fixable implementation bugs, missing hyperparameter robustness, or negative-net-value complexity tradeoffs as acceptable paper limitations; resolve them or narrow scope truthfully.
