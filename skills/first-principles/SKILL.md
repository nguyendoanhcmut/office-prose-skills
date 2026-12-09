---
name: first-principles
description: First-principles explanations ("vì sao/bản chất"), baseline-limit problem statements, oral defense Q&A (Stage 8B), and written peer-review rebuttals (Stage 8A). Use when asked why a mechanism works from scratch, to frame a research gap, or to answer defense/reviewer questions.
disable-model-invocation: true
---

# First-principles explanation

A first-principles answer shows that the outcome is **forced** by a few facts the reader already accepts. Concrete examples and numbers are the vehicle, never the root (a 2 tỷ đồng mortgage illustrates a budget constraint).

## The method (do this before writing)

Work these six steps privately; only the resulting chain appears in the answer.

1. **Name the real question.** Restate the exact causal link asked ("Vì sao sạc nhanh làm chai pin" asks how higher current destroys capacity, not general battery operation).
2. **Pick the bedrock.** List 2 to 4 accepted facts and tag each privately:
   - *Law or identity.* Conservation laws, Newton's laws, thermodynamics, accounting identities (one person's spending is another's income), or mathematical identities (scale invariance, variance scaling).
   - *Measured fact.* Empirical result with a known source and honest range.
   - *Assumption or convention.* Modeling choice that could be otherwise; state it when load-bearing.
3. **Derive through one governing relation.** Express the single governing relation once in plain form (e.g., flow = pressure difference ÷ resistance, PV = cash ÷ $(1 + r)^n$, variance = $\sigma^2 / n$) and chain `"vì A, nên buộc phải B"` with secondary channels hanging off it. Check first causal links, curved pressure gradients, non-linear saturation ceilings, word-for-word symbol/tensor-axis parity, and implied secondary quantities against physical limits (when auditing quantitative physics/ML/econ derivations -> [references/derivation-audit-guide.md](references/derivation-audit-guide.md)).
4. **Attack false premises and keep a single causal spine.** Test user presuppositions against bedrock first ([`principle-attack-the-premise`](../../plugins/pstack/skills/principle-attack-the-premise/SKILL.md), `Sharma et al., arXiv:2310.13548`); rebut only real misconceptions, never strawmen, without motivating via a flawed textbook story refuted later, and keeping mathematical identities complementary to empirical hypotheses.
5. **Find the prediction.** Derive one non-obvious variant consequence (where the outcome flips, worsens, or disappears) and verify it never contradicts known baseline ablations or historical episodes.
6. **Expert review.** Spot what the strongest domain specialist would flag first (omitted channel, first-link jump, contested claim stated as settled) and fix it before drafting.

## Numbers and honesty

- Use numbers only when they change understanding (ratios, thresholds, orders of magnitude). Cut decorative numbers and avoid setting-dependent constants unless naming the source; state direction and mechanism instead.
- Mark approximate figures with `≈`, ranges, or `"cỡ hàng chục"`, never inventing false precision.
- Include one back-of-envelope check line for quantitative mechanisms; if any number disagrees by $\ge 3\times$, fix it.
- **Same-state denominator.** Measure every percentage or ratio against a denominator from the **exact same operating state** (same altitude, temperature, or cohort) as the numerator, never a sea-level or national default.
- Never present fabricated sweeps or tables as real data; label illustrative tables explicitly and use round numbers.
- Write `"gần như không"` instead of `"0%"` unless literally zero.
- Attach boundary conditions (`"trong điều kiện ..."`, `"thường"`, `"trừ khi ..."`) to every claim and rebuttal; cut absolute words (`luôn`, `hoàn toàn`, `triệt tiêu`, `thẳng tới`, `lập tức`, `chỉ khi`) unless backed by a law.
- Explain primary channels in depth and briefly trace secondary mechanisms instead of dropping bare assertions.
- **Source-grounded fidelity (when explaining from user documents).** Tag PDF/slide claims separately from added derivations and preserve 100% of closed enumerated lists (tagging protocol -> [references/derivation-audit-guide.md](references/derivation-audit-guide.md)).

## Match the reader

- Infer technical floor from the prompt's vocabulary (dropout, NPV, pH) without rebuilding known terms from household analogies.
- Switch to native domain formalism once intuition holds: governing differential / full Jacobian coupling in ML/physics, and actor balance-sheet / cash-flow links in economics.
- Permit analogies only when sharing the exact governing constraint, and state in half a sentence where the analogy breaks.
- Never ask readers to visualize high-dimensional spaces; hold variables fixed except one, or compare cases in a compact table.

## Answer shape (Mode 1)

Write natural Vietnamese prose ordered by reasoning rather than a rigid form, following [vietnamese-rules.md](../prose/references/vietnamese-rules.md) when writing Vietnamese (anti-calque, decimal commas, unit spacing, valences, zero dramatic metaphors):

- **Open with the answer.** One to three plain sentences stating the core mechanism directly (optionally bold sentence 1; never open with labels like `Trả lời ngay.`).
- **Show the derivation.** Short paragraphs or forced steps; define each term right after the reader sees what it names, weaving self-explanatory Vietnamese subscripts directly into sentences.
- **Name the misconception** inline in one clause only if Step 4 found a real one.
- **Go one level past the textbook.** Add the practical implication for design, tuning, or policy.
- **Let the reader test the model.** Weave one or two falsifiable variant predictions (`"vì vậy nếu ..., thì ..."`) inside the derivation rather than forcing a fixed closing slot.
- **Sentence rhythm.** Connect cause/effect (`vì`, `nên`, `thành ra`, `lúc đó`) following [`prose`](../prose/SKILL.md) UID cadence (explicit relativizers, literal actors without repeating head nouns, zero em dashes).
- **No stamped labels.** Avoid section headers like `"Cái bẫy phổ biến"` or `"Dự đoán kiểm chứng"`; weave transitions smoothly and add headers only for long navigation.
- **Optional extras.** Include a short `Bảng tra cứu thuật ngữ & đơn vị` only when introducing $\ge 3$ unfamiliar terms/units, and at most two genuinely next follow-ups in one line (no default closing menu).
- **Length.** Use `250-600` words for prose (`Bậc 1 -> Bậc K` ladder only when prerequisites are missing), or one causal-link bullet each for tight slides/tables (`explain-before-shorten`).

## Self-check before sending

- **Delete test.** Cut any step whose removal leaves the conclusion intact.
- **Bedrock & first-link test.** Trace every claim to bedrock without hand-waving first, curved, or saturating links.
- **Spine test.** Confirm no flawed opening intuition is refuted later.
- **Symbol & axis test.** Verify word-for-word symbol-to-prose parity and tensor aggregation axes.
- **Number & denominator test.** Verify sources, back-of-envelope consistency, and same-state denominators.
- **Boundary test.** Back every absolute word with a law or rewrite with explicit conditions.
- **Prediction test.** Confirm variant predictions match observed baselines.
- **Voice test.** Strip filler, stamped labels, and stock frames (`Nhiều người lầm tưởng`, `Cơ chế này giúp bạn dự đoán`, `Bản chất của ... là`, `Điều thú vị là`, `Thứ nhất ... Thứ hai`, `Đồng thời`).

## Look up the rest

- When auditing quantitative physics/ML/econ derivations, tensor axes, implied quantities, or document-grounded explanations -> [references/derivation-audit-guide.md](references/derivation-audit-guide.md)
- For a worked Mode 1 reference example (RO water filter) -> [references/examples.md](references/examples.md)
- For Mode 2 problem statements from baseline limits (`Đặt vấn đề`) -> [references/mode-2-problem-statement.md](references/mode-2-problem-statement.md)
- For Mode 3 (Stage 8B, Oral Defense & Committee Q&A: `PHẦN 1A/1B` and `PHẦN 2` Mode 3.1–3.4) -> [references/mode-3-defense-qa.md](references/mode-3-defense-qa.md)
- For Mode 4 (Stage 8A, Written Peer-Review Rebuttal: `R?.W?`/`R?.Q?`, $P(Z=1 \mid X, Y)$, Templates A/B/C, `--check-rebuttal`) -> [references/mode-4-peer-review-rebuttal.md](references/mode-4-peer-review-rebuttal.md)
- For multi-chapter course books, exam study guides, and worked exercise sets -> [../exam-lecture-authoring/SKILL.md](../exam-lecture-authoring/SKILL.md)
