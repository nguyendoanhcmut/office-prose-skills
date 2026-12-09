# STEM Introduction Flowchart, Running Examples, and Published Case Studies

Use this guide in Stage 5 when drafting or auditing the Introduction (`Section 1`) of a technical paper. Every paragraph obeys [`prose`](../../prose/SKILL.md) UID and academic cadence rules (`4 to 6 sentences`, 4-tier calibrated epistemic verbs; never apply `ste-lint.py` to manuscript prose).

## 1. The Six-Paragraph STEM Introduction Flowchart

```text
Paragraph 1 (Background + Running Example / Figure 1)
   -> Paragraph 2 (Prior Limitations <= 3, or Category A vs. Category B Dichotomy)
      -> Paragraph 3 (Problem Essence + Hard Constraints + Our Goal / Key Idea)
         -> Paragraph 4 (Key Challenges <= 3, or AI-Venue Inline Folding into Paragraph 5)
            -> Paragraph 5 (Solution Overview with 1-to-1 Challenge-to-Module Mapping)
               -> Paragraph 6 (Section-Mapped Contributions [3..4])
```

| Paragraph | Core Role and Sentence Budget (`4-6` sentences, UID cadence per `prose`) | Common Failure Mode to Avoid |
|---|---|---|
| **P1. Background & Running Example** | Open with the real-world task and stakes (`3-5` citations), never the technique. Anchor the reader in `Figure 1` (`running_example_anchor`) so the problem is clear within 30 seconds. | Opening with `"We propose X"` or generic claims (`"Deep learning has revolutionized Y"`) without a concrete example. |
| **P2. Limitations of Prior Work** | Frame 2 or 3 specific capability gaps (`"prior method X fails when Y"`). Use a two-category dichotomy (`Category A` vs `Category B`) when prior methods split cleanly into two families. | Listing 4+ unfocused limitations or raising limitations that Paragraph 4 and Section 3 never address. |
| **P3. Problem Essence & Goal** | State hard operational constraints (latency, scale, dynamic drift, zero-overhead) and the core pivot. For `technique` papers, write a 1-sentence `Goal` bridge and lead with the `Key Idea`. For `new_problem` papers, make `Our Goal` the load-bearing research question (split P3 into two 5-sentence paragraphs if formal definitions require extra space). | Omitting hard constraints so Paragraph 4 challenges appear unmotivated, or writing a multi-goal laundry list. |
| **P4. Key Challenges (`1..3`)** | State 2 or 3 obstacles that break a naive extension of prior work (`1` sentence naming the obstacle + `1-2` sentences explaining the mechanism failure). In short AI-conference papers (`ICML`, `ICLR`, `NeurIPS`), you may fold challenges inline into Paragraph 5 (`First, to address [Challenge 1], we design [Module 1]`). | Stating `"the problem is hard"` without explaining why naive patches fail, or inventing challenges that do not map to Section 3 modules. |
| **P5. Solution Overview** | Open with a `<25`-word topic sentence naming the framework. Map each challenge 1-to-1 to a named module and forward-reference its subsection (`Section 3.1`, `Section 3.2`). | Dumping low-level equation details that belong in Section 3 or using module names that differ from Section 3 headings. |
| **P6. Contributions (`3..4`)** | List 3 or 4 numbered contributions (`1-2` sentences each), each citing its delivering section (`Section 3.2`, `Sections 4-5`) and stating specific mechanisms or metric gains. | Using vague filler (`"extensive experiments"`, `"comprehensive analysis"`) or claiming results not delivered in Section 4. |

### Pre-Submission Contribution Paragraph Audit (8 Checks)

Verify that (1) contribution count is 3 or 4, (2) each bullet is 1 to 2 sentences, (3) each names a concrete algorithm, proof, dataset, or metric delta, (4) each cites an explicit `(Section X)` pointer, (5) zero bullets rely on vague filler, (6) every Paragraph 4 challenge is covered, (7) every cited section actually delivers the claim, and (8) zero claims exceed the experimental scope.

## 2. Running Example Non-Fabrication and Continuity Rules

A running example is one real, concrete scenario introduced in Paragraph 1 (`Figure 1`), walked through step-by-step in Problem Formulation and Methodology (`Section 3`), and evaluated as a case study in Experiments (`Section 4/5`).

### Five Mandatory Principles

1. **Real (Non-Fabricated).** Draw the example from actual dataset samples, production logs, or physical reactor measurements supplied by the user. Never invent toy entities (`Entity1`, `Table_A`, `X`).
2. **Specific.** Name real SQL queries, table schemas, sensor channels (`DO`, `MLSS`, `TN`), or code snippets.
3. **Simple Yet Complete.** Fit the example inside `Figure 1` while preserving the exact structural constraint that breaks baseline methods.
4. **Recurring (`prose_outline_audit.py --check-figure-sync`).** Reuse the identical `running_example_anchor` across Introduction, Methodology, and Experiments instead of switching examples between sections.
5. **Failure-Revealing.** Show a concrete input where existing baselines produce a demonstrably wrong output.

### Two Running-Example Design Patterns

- **Pattern A (Real Scenario Plus Baseline Failure).** Present (1) the real input and user goal, (2) the expected ground-truth output, (3) the flawed output produced by prior work with the exact error highlighted (`missing JOIN`, `phase-shift overshoot`), and (4) how the proposed module resolves that error. Use for generation, prediction, and control papers.
- **Pattern B (Side-by-Side Correct vs. Incorrect Output).** Place two outputs for the same input side-by-side, annotate the single fidelity or structural dimension where they diverge, and show why prior scorers conflate them while your method separates them. Use for evaluation, verification, and judge papers.

## 3. Published Calibration Excerpts

For verbatim ICML 2025 (`Alpha-SQL`), ICLR 2025 (`AFlow`), and VLDB 2026 (`LEAD`) Introduction case studies -> [`intro-and-case-studies-part2.md`](intro-and-case-studies-part2.md).
