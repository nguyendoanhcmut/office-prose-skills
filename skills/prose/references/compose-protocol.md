# Multi-Agent Composition Protocol (`SECTION_CONTRACT.json` & Cold-Reader Pass)

Load this reference in **Mode 2 (`compose`)** when deciding between a single drafter (`Mode 2A`) and parallel section writers (`Mode 2B`).

## 1. Quantitative Fan-Out Threshold (`Mode 2A` vs. `Mode 2B` `C3_hybrid_pareto`)

Parallel section fan-out trades single-context voice unity against multi-section depth. Below 1,800 effective words (or `<= 3` sections), single-drafter `Mode 2A` wins cleanly without seam overhead. At or above 1,800 effective words across `4..8` independent sections, `C3_hybrid_pareto` (Spine + Cold-Reader/Stitcher with parallel Section Writers, defaulting all roles to `Model: "inherit"` per [`AGENTS.md`](file:///~/.gemini/config/AGENTS.md) and [`pstack-models.md`](file:///~/.gemini/config/rules/pstack-models.md), and using lower-tier leaf writers only when explicitly requested) eliminates late-section compression decay.

- **Vietnamese effective-word scaling:** Multiply Vietnamese whitespace token counts by 0.72 (1,800 English words equals roughly 2,500 Vietnamese whitespace tokens).
- **Survey override (`orx-paper-crawler`):** MECE literature surveys may trigger `Mode 2B` at `>= 1,500` effective words across `>= 3` thematic branches.
- **Stay Single-Drafter (`Mode 2A`, `K = 1`)** whenever **any** condition holds:
  1. Target length is `< 1,800` English words (`< 2,500` Vietnamese whitespace tokens) or `< 4` sections (unless the user explicitly requests multi-agent `C3` fan-out across `>= 3` sections, or the task triggers the `orx-paper-crawler` survey override).
  2. Sequential derivation coupling is high (sections depend on intermediate equations or stateful diffs derived step-by-step in the preceding section, such as coupled `Methods §3` derivations).
  3. Document is an intimate first-person memoir under 2,000 words, runs solo on a low-tier model, or requires latency under 25 seconds.
- **Trigger `C3_hybrid_pareto` Fan-Out (`Mode 2B`, `4 <= K <= 8`, or `>= 3` for surveys)** when **all** hold:
  1. Target length is `>= 1,800` English words (`>= 2,500` Vietnamese whitespace tokens) across `4` to `8` structurally independent sections (350 to 900 effective words per writer), or `>= 1,500` words / `>= 3` branches under the `orx-paper-crawler` survey override.
  2. `SECTION_CONTRACT.json` (authored directly or projected in 0 LLM tokens from Stage 5 `prose_outline.json` via `python scripts/prose_verify.py adapt-outline <outline.json> [--storyboard <sb.json>] -o SECTION_CONTRACT.json`) passes `validate-contract` before any writer spawns.

## 1b. Execution Workflows (`Mode 2A` vs. `Mode 2B`)

- **Mode 2A (`K = 1` single-drafter):** Lock a private spine (`global_thesis`, exact `pronoun_lock` + banned pronouns, single-expansion acronyms, per-section word target), draft in one unified pass without staged section-end teasers or formatting shifts, verify length against the prompt window, run `python scripts/prose_verify.py candidates <final_file>` with the mandatory context-blind triage subagent (per [polish-catalog.md](polish-catalog.md)) whenever candidates are non-empty, apply minimal fixes to confirmed flags, and pass `python scripts/prose_verify.py lint <final_file>` (`exit 0`).
- **Mode 2B (`C3_hybrid_pareto` writer dispatch):**
  1. Author and validate `SECTION_CONTRACT.json` via `validate-contract` (`0` exit code before spawning).
  2. Spawn `K` parallel writers (`Model: "inherit"`) owning `sections/sec_01.md .. sections/sec_0K.md`, passing each writer **only** [`../SKILL.md`](../SKILL.md) (Mode 2 positive drafting spine), `SECTION_CONTRACT.json`, and its slice sources; never share writable files.
  3. Do not pre-load negative slop lists during drafting; load them only during post-draft polish -> [polish-catalog.md](polish-catalog.md).
  4. Expand locked terms only in `introduced_in_section`, use `subsequent_form` elsewhere, and close cleanly without pre-echoing the next section's `bridge_from_prev_token`.
  5. Run Section 4 verification (`sync` -> Pass C1 Cold-Reader -> Pass C2 surgical stitch -> `diff` & `lint`).

## 2. Six Seam-Eliminating Invariants in `SECTION_CONTRACT.json`

Validate every contract against [section-contract.schema.json](section-contract.schema.json):

1. **`global_thesis` (`Step 1a`):** One declarative sentence (`<= 45` effective words) with a causal or evaluative verb. Meta-descriptions (`"This guide covers X and Y"`) fail validation.
2. **`register_profile` + `voice_exemplar_sentences`:** Locks `pronoun_lock`, `banned_pronouns` (blocking Vietnamese shifts from `tôi` to `chúng ta`, `ta`, or `mình`), `target_cv_band`, and 2 to 3 concrete exemplar sentences written in the target cadence.
3. **`reader_profile.assumed_terms`:** Lists domain vocabulary that writers use directly without household analogies or textbook throat-clearing.
4. **Single-definition `glossary_lock` (`sec_01..sec_08`):** Assigns each recurring technical term or acronym one `canonical` expansion, one `subsequent_form`, one `introduced_in_section` owner, and `forbidden_variants`. Later sections use `subsequent_form` without re-defining the acronym.
5. **Same-state `shared_quantities`, `recurring_motifs` & disjoint `required_anchors`:** Binds shared metrics to one `canonical_value` and `same_state_denominator`, lists cross-cutting running examples or straddler survey `[PID]`s in `recurring_motifs`, and keeps all remaining `sections[*].required_anchors` pairwise-disjoint.
6. **Adjacent `opening_move` diversity & `bridge_from_prev_token`:** Adjacent sections select distinct `opening_move` values, and `sec_i` (`i > 1`) picks up `bridge_from_prev_token` in its opening two sentences without meta-transitions (`"In the next section..."`, `"Trong phần tiếp theo..."`).

## 3. Worked Minimal `SECTION_CONTRACT.json` Example

```json
{
  "contract_version": "1.0",
  "global_thesis": "Sạc nhanh làm chai pin liti-ion chủ yếu vì tốc độ bơm dòng vượt ngưỡng khuếch tán ở cực âm than chì, ép liti kim loại kết tủa vĩnh viễn trên bề mặt.",
  "governing_relation": "j_pump > D_Li * (c_max - c_surf) / delta => phi_anode < 0 V vs Li/Li+",
  "reader_profile": {
    "target_domain_floor": "practitioner_engineer",
    "assumed_terms": ["cực âm than chì", "gradient nồng độ", "điện thế quá mức"]
  },
  "register_profile": {
    "language": "vi",
    "pronoun_lock": { "author": "tôi", "reader": "bạn" },
    "banned_pronouns": ["mình", "chúng ta", "độc giả", "người viết"],
    "allow_em_dash": false,
    "target_cv_band": [0.32, 0.68],
    "voice_exemplar_sentences": [
      "Nhiệt độ cao không phải thủ phạm đầu tiên giết dung lượng pin khi sạc nhanh.",
      "Khi dòng sạc vượt ngưỡng khuếch tán của mạng tinh thể than chì, các ion liti ùn ứ ngay sát bề mặt cực âm và kéo điện thế cục bộ tụt xuống dưới 0 V."
    ]
  },
  "glossary_lock": [
    {
      "canonical": "mạ liti kim loại (lithium plating)",
      "subsequent_form": "mạ liti",
      "introduced_in_section": "sec_01",
      "forbidden_variants": ["bám liti bề mặt", "đóng cặn liti"]
    }
  ],
  "shared_quantities": [
    {
      "metric_key": "dòng sạc",
      "canonical_value": "3 C",
      "same_state_denominator": "cùng nhiệt độ buồng 25 °C và mức SOC 20%-80%"
    }
  ],
  "sections": [
    {
      "id": "sec_01",
      "heading": "Khi dòng bơm ion vượt tốc độ khuếch tán trong than chì",
      "governing_claim": "Dòng sạc 3 C dựng lên gradient nồng độ bão hòa tại biên hạt than chì trước khi lõi hạt kịp lấp đầy.",
      "word_budget": [450, 650],
      "opening_move": "concrete_anomaly",
      "bridge_from_prev_token": null,
      "required_anchors": ["gradient nồng độ", "3 C", "mạ liti kim loại (lithium plating)"],
      "must_not_restate": ["cảm biến điện thế tham chiếu", "xung nghỉ định kỳ"],
      "transition_out_hook": "sự tụt điện thế cục bộ của cực âm xuống dưới ngưỡng 0 V"
    },
    {
      "id": "sec_02",
      "heading": "Ngưỡng 0 V biến dòng sạc thành lớp vỏ liti chết",
      "governing_claim": "Khi điện thế cực âm tụt xuống dưới 0 V so với Li/Li+, phản ứng khử kim loại thắng thế và khóa chặt liti khả hồi.",
      "word_budget": [450, 650],
      "opening_move": "mechanism_step",
      "bridge_from_prev_token": "0 V",
      "required_anchors": ["0 V", "3 C", "SEI thứ cấp"],
      "must_not_restate": ["xung nghỉ định kỳ"],
      "transition_out_hook": "bài toán phát hiện điện thế cực âm thực bên trong viên pin đóng kín"
    },
    {
      "id": "sec_03",
      "heading": "Đo điện thế tham chiếu và làm mát xung để tránh vùng mạ",
      "governing_claim": "Cảm biến điện thế tham chiếu kết hợp xung nghỉ định kỳ xả bớt gradient bề mặt mà không đánh đổi quá 12% thời gian sạc.",
      "word_budget": [450, 650],
      "opening_move": "numerical_contrast",
      "bridge_from_prev_token": "điện thế",
      "required_anchors": ["cảm biến điện thế tham chiếu", "xung nghỉ định kỳ", "12%"],
      "must_not_restate": [],
      "transition_out_hook": null
    }
  ]
}
```

## 4. Two-Pass Verification & Author-vs-Stitcher Boundary

Run verification in strict order so the Cold-Reader never anchors on the planner's outline:

1. **Deterministic Contract & Seam Check (`0` LLM tokens):**
   ```bash
   python scripts/prose_verify.py sync SECTION_CONTRACT.json sections/sec_01.md sections/sec_02.md sections/sec_03.md
   ```
   If any section misses a `required_anchor`, uses a `banned_pronoun`, re-expands a locked glossary term, or leaks a `must_not_restate` topic, bounce the JSON error list back to the owning `@writer-k` once.
2. **Pass C1: Stateless Cold-Reader Probe (`fresh_eyes` + `slots`):**
   Concatenate clean sections into `draft_merged.md`, extract structural slots via `python scripts/prose_verify.py slots draft_merged.md`, and pass **only** the user prompt, `draft_merged.md`, and the `slots` summary to a fresh read-only Cold-Reader (withholding `SECTION_CONTRACT.json` and writer briefs). The Cold-Reader outputs:
   - `reconstructed_thesis`: One sentence stating what the merged text actually argues.
   - `ghost_or_orphan_refs`: Sentences with undefined terms, orphaned demonstratives (`"this tradeoff"`), or implicit assumptions from unseen drafts.
   - `cross_section_clashes`: Numeric, causal, or epistemic-hedge contradictions across sections.
   - `seam_patches`: Boundary lines where tone or rhythm jumps.
3. **Pass C2: Surgical Seam Stitch (`<= 15%` Line Edit Cap) & `--diff` Proof:**
   - Compare `reconstructed_thesis` against `global_thesis`.
   - Route substantive domain gaps back to `@writer-k`; never let the stitcher invent domain facts.
   - Smooth boundary transitions and document-wide `--reuse` tics inside `final_composed.md` while editing at most `15%` of lines, run `python scripts/prose_verify.py candidates final_composed.md` with the mandatory context-blind triage subagent (per [polish-catalog.md](polish-catalog.md)) to resolve flagged slices, then prove zero claim loss via:
     ```bash
     python scripts/prose_verify.py diff draft_merged.md final_composed.md
     python scripts/prose_verify.py lint final_composed.md
     ```
