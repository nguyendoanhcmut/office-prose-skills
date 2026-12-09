# Paper Logic Skeleton and Figure Paradigms

Use this guide in Stage 3 (`storyboard.json`) to position the paper type, lock the 4-edge bipartite logic skeleton, and select Figure 1 and Methodology Overview topologies before plotting or drafting.

## 1. Paper-Type Positioning Cascade

Run these four questions in order. The first positive match sets `logic_skeleton.paper_type` in `storyboard.json`.

1. **Benchmark Track (`benchmark`).** Does the paper primarily contribute a new dataset, evaluation suite, or capability leaderboard? Set `--domain benchmark_ml` and follow [`benchmark-track-guide.md`](benchmark-track-guide.md).
2. **New Problem or Setting (`new_problem`).** Does the paper formulate a new task or operational constraint that prior work has not studied? The `Our Goal` cell carries the narrative weight, and Contribution 1 claims the problem formulation.
3. **Cross-Domain Technique (`cross_domain`).** Does the paper transfer a mature mechanism from source field A into target field B? The `Key Idea` cell names both the source mechanism and the domain-gap transfer mechanism.
4. **Technique Paper (`technique`).** Does the paper introduce a new algorithm or architecture on an established problem with known benchmarks? The `Key Idea` cell carries the narrative weight, and the `Goal` is a one-sentence bridge.

| Skeleton Cell | `technique` (Existing Problem) | `new_problem` (New Setting) | `cross_domain` (Field A to B) |
|---|---|---|---|
| **Background** | Concrete scenario showing the task and deployment stakes (`60-100` words, `3-5` citations) | Concrete scenario exposing the unmodeled real-world constraint | Concrete scenario linking target field B to source field A |
| **Limitations (`1..3`)** | Specific failure modes of prior methods on the shared task | Why existing problem framings miss the new constraint | Why field B lacks the guarantees achieved in field A |
| **Key Idea / Goal** | Load-bearing `Key Idea` sentence naming the core mechanism | Load-bearing `Our Goal` (`1-2` sentences) defining the new setting | `Key Idea` naming the source mechanism and transfer bridge |
| **Challenges (`1..3`)** | Obstacles that break a naive implementation of the `Key Idea` | Obstacles that block realizing the new setting under hard constraints | Obstacles caused by structural mismatch across the domain gap |
| **Methodology (`1..3`)** | Framework topic sentence (`<25` words) + modules realizing the `Key Idea` | Framework topic sentence + modules enforcing the new setting | Framework topic sentence + modules adapting the transferred mechanism |
| **Contributions (`3..4`)** | `C1` framework/method, `C2-C3` core techniques, `C4` evaluation | `C1` problem formulation, `C2-C3` framework and method, `C4` evaluation | `C1` cross-domain formulation, `C2-C3` transfer modules, `C4` evaluation |

## 2. The 4-Edge Bipartite Logic Skeleton

Every technical `storyboard.json` defines a top-level `logic_skeleton` object that links six cells through four directed consistency edges. Ground quantitative baseline bottlenecks and naive-patch failures using [`mode-2-problem-statement.md`](../../first-principles/references/mode-2-problem-statement.md).

```text
Limitations [1..3] --(Edge 1)--> Key Idea / Goal (1 sentence)
                                        |
                                     (Edge 2)
                                        v
Challenges [1..3] <--(Edge 3: 1-to-1 bijection)--> Methodology Modules [1..3]
                                                            |
                                                         (Edge 4)
                                                            v
                                            Section-Mapped Contributions [3..4]
```

### Cell Contracts and Four Directed Checks

1. **Edge 1 (`Limitations -> Key Idea / Goal`).** State 1 to 3 specific prior-work limitations (`"prior method X fails under condition Y"`). Two limitations suffice when framed as a `Category A` versus `Category B` dichotomy. Every limitation must connect to the `Key Idea` or `Goal`. Drop any limitation that the paper does not resolve.
2. **Edge 2 (`Key Idea / Goal -> Challenges`).** State 1 to 3 mechanism-level challenges. Each challenge must explain why a naive extension of prior work fails when implementing the `Key Idea` or `Goal`. Do not invent generic challenges (`"labeling data is expensive"`) that do not arise from the `Key Idea`.
3. **Edge 3 (`Challenges <-> Methodology Modules` Bijection).** Write one opening topic sentence (`<25` words) naming the framework, followed by 1 to 3 named modules in `methodology_modules`. Each module must set `addresses_challenge_id` to form a 1-to-1 bijection with `challenges`. Every module becomes a numbered subsection in Section 3 using the module summary as its opening sentence.
4. **Edge 4 (`Methodology Modules -> Section-Mapped Contributions`).** List 3 or 4 numbered contributions in `contributions`. Each entry must cite an explicit `section_ref` (`"Section 3.2"` or `"Sections 4-5"`) and name a concrete mechanism, proof, dataset, or metric gain. `storyboard_audit.py --audit` rejects vague filler such as `"extensive experiments"`, `"comprehensive analysis"`, or `"state-of-the-art performance"`.

### Five Canonical Chain-Break Anti-Patterns

- **Invented Challenges (Breaks Edge 2).** A challenge is added to justify a pre-existing code module rather than derived from the `Key Idea`.
- **Orphan Modules or Challenges (Breaks Edge 3).** A methodology module has no matching challenge in the Introduction, or a stated challenge has no delivering module in Section 3.
- **Vague or Unmapped Contributions (Breaks Edge 4).** A contribution claims credit for expected work (`"extensive experiments"`) or cites a section that does not deliver the claim.
- **Key Idea Drift (Breaks Edges 1-3).** The `Key Idea` stated in the Introduction differs from the actual mechanism developed in Section 3.
- **Limitation-Contribution Short-Circuit (Breaks Edges 1 & 4).** The final contributions solve a different problem from the limitations motivated in Paragraph 2.

## 3. Figure 1 (Motivated Example) and Solution Overview Paradigms

Set `teaser_paradigm`, `overview_paradigm`, `running_example_anchor`, `component_boxes`, and panel-level `renderer` inside `storyboard.json`.

### Three Figure 1 (Motivated Example) Paradigms (`is_teaser: true`)

| `teaser_paradigm` Value | Visual Layout | When to Select |
|---|---|---|
| `running_example_failure_case` | 2 or 3 panels showing (a) real domain input, (b) prior method failure highlighted in `rose`/`red`, and (c) proposed correct output in `emerald`/`blue` | Tasks with tangible inputs and inspectable failure modes (Text-to-SQL, code synthesis, reactor control, agent workflows) |
| `existing_vs_ours_contrast` | Two-column structural comparison showing prior internal workflow (left, annotated bottleneck) versus proposed mechanism (right, annotated fix) | Architectural or operator-graph innovations where the novelty lies in internal structure (such as ICLR 2025 AFlow) |
| `chalkboard_teaser` / `performance_teaser` | Mechanistic schematic paired with the primary quantitative trajectory or benchmark gain in a single view (`chalkboard_structure`) | Papers where a large empirical regime shift or Pareto improvement is the headline hook |

### Three Methodology Overview Topologies (Section 3 Overview Figure)

| `overview_paradigm` Value | Visual Layout | When to Select |
|---|---|---|
| `pipeline` | Wide canvas (`2:1` to `3:1`) with 3 to 5 sequential left-to-right stage boxes, sub-module boxes inside each stage, and data-type labels on connecting arrows | Multi-stage transformations where each stage processes the previous stage's output sequentially |
| `system_architecture` | Outer system-boundary rectangle containing 4 to 8 concurrent component boxes grouped by role, with explicit forward data arrows and feedback-loop arrows | Multi-agent systems, MCTS search loops (such as ICML 2025 Alpha-SQL), or closed-loop controllers |
| `multi_layer` | Canvas split horizontally into 2 or 3 phase rows (such as `Offline Setup` above `Online Selection`, or `Training` above `Inference`) connected by cross-layer arrows | Methods that separate preprocessing or indexing from runtime execution (such as VLDB 2026 LEAD) |

### Cross-Section Continuity and Renderer Routing Rules

- **Real Entities Only.** Populate `semantic_hue_map`, `entities`, and `running_example_anchor` with real domain names, queries, and metrics. Once `sketch_status` advances past `"pre_experiment"`, `storyboard_audit.py --audit` rejects placeholder tokens (`Proposed_Method`, `Baseline_A`, `Ablation_Variant`, `Module A`, `Entity1`, `X%`).
- **Running-Example Continuity.** The exact entity named in `running_example_anchor` on Figure 1 must reappear in the Introduction, the Section 3 Methodology walkthrough, and the Section 4/5 Experiments case study (`prose_outline_audit.py --check-figure-sync`).
- **Subsection-to-Box Verbatim Parity.** Every primary box name listed in `component_boxes` on the Methodology Overview figure must match a Section 3 subsection heading verbatim (`\subsection{...}` or `### ...`).
- **Stage 3 to Stage 4 Renderer Routing.** Assign each panel a `renderer` from `scientific-figure-making` (quantitative Matplotlib plots via `q1_style.py`), `diagram-design` (HTML/SVG architecture and flow diagrams), `drawio-reconstruction` (editable `.drawio` vector schematics), or `anatomy` (isometric SVG/WebGL technical dissectors).
