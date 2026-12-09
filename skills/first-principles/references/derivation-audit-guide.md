# Quantitative Derivation & Document-Grounding Audit Guide

Load this guide on demand when auditing Step 3-5 derivations in physics, ML/statistics, or economics/finance, or when explaining user-supplied PDFs, textbooks, and slides.

## 1. Auditing Step 3 Causal Links (`First`, `Curved`, `Saturating`)

Check the three places where mechanism derivations most often hand-wave:

1. **First causal link.** Trace from the exact lever named in the question to the first actor or boundary that responds (for example, how a policy rate shift changes a bank's marginal funding floor, or how higher charging current creates a Li-ion concentration gradient at an electrode surface).
2. **Curved or direction-changing link.** State the explicit normal force or pressure gradient $\partial P / \partial n = \rho v^2 / R$ that bends a curved flow instead of hand-waving with *"bị kéo giãn"* or *"nhờ độ nhớt"*.
3. **Non-linear saturating boundary.** Never collapse a saturation limit (such as electrode surface concentration approaching $c_{\max}$ in Nernst/Butler-Volmer kinetics, or queue utilization $\rho \to 1$) into a constant linear resistor $I \cdot R$. Show why resistance or delay steepens near the ceiling.

## 2. Symbol Parity, Aggregation Axes & Implied Secondary Quantities

- **Word-for-word symbol matching.** Every term in a formula must match its prose label identically (for example, $r \cdot D$ is interest cost only, while principal repayment is separate).
- **Tensor dimensions & sample independence.** When writing a vector, matrix, or statistical reduction (mean, variance, norm), check exact dimensions and specify aggregated axes: 1D batch-only $(m)$ in an MLP vs. 2D spatial-plus-batch $(m, H, W)$ in a CNN. Distinguish total elements $N = m \cdot H \cdot W$ from independent sample count $m$ when spatial pixels correlate.
- **Implied secondary quantity cross-checks.** For every stated input number, compute the secondary quantity it implies and verify physical/computational consistency before drafting:
  - *Aerodynamics / momentum:* Given mass flow $\dot{m}$ and deflection speed $w$ (capture area $\sim \frac{\pi}{4}b^2$), verify that implied deflection angle $\arctan(w/v)$ does not exceed geometric angle of attack and implied kinetic power $\frac{1}{2}\dot{m}w^2$ does not exceed engine thrust power.
  - *LLM inference / systems:* Given prompt length $L$, verify it fits context limits and $\mathcal{O}(L^2)$ prefill latency budgets.
  - If an implied secondary quantity contradicts reality, fix the input numbers before writing.

## 3. Domain Depth, Flawed Motivating Stories & Counterfactual Checks

- **Never motivate with a story you later refute.** If a textbook narrative is flawed (such as equal-transit-time lift), do not teach it in the first half to build intuition and contradict it in the second half; start from the true bedrock on line 1.
- **Separate mathematical identities from empirical hypotheses.** When a mechanism combines an exact identity (scale invariance, Jacobian coupling) and an empirical geometric effect (loss-surface or Hessian conditioning), present them as complementary layers rather than claiming one *"refutes"* the other; calibrate partial truths (`"chưa đủ"`, `"chỉ là phần phụ"`).
- **Native domain math & balance sheets.** ML and physics explanations require the governing differential or full matrix/Jacobian coupling when off-diagonal terms carry the mechanism (rather than a heuristic shortcut like $Q_{10}$ or diagonal-only terms). Economics explanations require explicit balance-sheet or cash-flow links between named actors.
- **Baseline counterfactual check (Step 5).** Verify every derived prediction against known baselines (original paper ablations or historical episodes); never invent a counterfactual prediction contradicted by baseline experiments.

## 4. Source-Grounded Fidelity & Tight Slide/Table Format

- **Document explanations.** Tag claims drawn from a user PDF, textbook, or slide deck (`[Theo tài liệu · Trang/Slide X]`) separately from added first-principles mechanism explanations (`[Bổ sung cơ chế gốc]`). Preserve 100% of items in closed enumerated lists (*"4 điều kiện"*, *"3 giai đoạn"*) without dropping or merging items.
- **Tight slides and comparison tables (`explain-before-shorten`).** Use one bullet per causal link (`zenn.dev/microsoft/articles/explain-before-shorten`):
  1. Driving input, rate mismatch, and physical site.
  2. Named governing law and baseline contrast.
  3. Boundary threshold, irreversible outcome, or required action.
