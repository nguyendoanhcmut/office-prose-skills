# Academic Stage 6 Calibration & Section Conventions (`prose` Mode 3)

Use this bilingual (English + Vietnamese) reference when polishing Stage 6 academic `.tex`/`.md` manuscripts or MECE literature surveys (`prose_verify.py lint --academic`). Match every claim verb to the actual experimental design, sample size, and statistical proof. Never stack multiple connectives in one sentence.

## 1. Four-Tier Bilingual Epistemic Calibration (`paper-storyboard` + `orx-paper-crawler`)

| Evidence Tier | Condition | English Verbs & Frames | Vietnamese Verbs & Frames (`tiếng Việt`) |
| :--- | :--- | :--- | :--- |
| **T1: Strong** | Controlled ablation, multi-seed proof, or theorem | `show`, `establish`, `confirm`, `verify` (*"Ablation across 5 seeds shows Module A cuts tail latency by 18.4% (Table 2)."*) | `chứng minh`, `xác lập`, `khẳng định`, `kiểm chứng` (*"Thực nghiệm trên 5 hạt giống ngẫu nhiên xác lập Module A giảm 18,4% độ trễ đuôi."*) |
| **T2: Medium** | Bounded empirical pattern or plausible confounders | `suggest`, `indicate`, `be consistent with`, `point to` (*"These measurements indicate that outlier kurtosis tracks 4-bit perplexity loss."*) | `cho thấy`, `chỉ ra`, `gợi ý`, `phù hợp với` (*"Các phép đo này cho thấy độ nhọn ngoại lai bám sát mức suy giảm perplexity 4-bit."*) |
| **T3: Tentative** | Mechanistic hypothesis or out-of-regime extrapolation | `may reflect`, `could arise from`, `appears to`, `we hypothesize that` (*"This gap at 32k context may reflect first-layer quantization sensitivity."*) | `có thể phản ánh`, `dường như bắt nguồn từ`, `nhiều khả năng do`, `chúng tôi giả thuyết rằng` |
| **T4: No Evidence** | Unmeasured regime or open literature gap | `has not been quantified in [setting]`, `no verified study in our corpus examines X under Y`, `remains poorly understood` | `chưa được định lượng trong [bối cảnh]`, `chưa có nghiên cứu kiểm chứng nào khảo sát X dưới ràng buộc Y`, `vẫn chưa rõ` |

- **Modality preservation:** Never escalate `T3 -> T1` (`may -> proves/shows`). Never run `ste-lint.py` (`may -> can`) on manuscript prose. When softening an unbacked overclaim (`proves`, `unprecedented`, `achieves SOTA`), append a `Before | After | Modality Shift` table quoting the source `Before` span character-for-character verbatim and pass `--allow-modality-shift` to `prose_verify.py diff`.

## 2. Overclaim, Gap & Anti-Straw-Man Replacements

- **Overclaims & universal absolutes:**
  - Replace `proves that` / `conclusively demonstrates` with `shows` (`T1`) or `suggests` (`T2`) plus exact delta/CI.
  - Calibrate universal absolutes (`never degraded`, `always`, `across any domain`) to the tested scope (`did not degrade across the tested tasks`, `limits error on the evaluated benchmarks`) and log every softened claim in the `Before | After | Modality Shift` table.
  - Replace `unprecedented`, `revolutionary paradigm`, `transformative framework`, `paves the way for`, or `profound challenges` with the literal mechanism or measured bound.
  - Replace unqualified `first` with `to our knowledge, the first study to evaluate X under Y`, and replace unqualified `state-of-the-art` / `achieves SOTA` while preserving directional improvement (`reduces perplexity relative to prior baselines on WikiText-2 \cite{...}`, `outperforms tested baselines on [dataset]`, never flattening an improvement into `matches`).
- **Anti-straw-man prior work:** Never write `no one has ever studied`, `completely unknown`, `ignored by all previous work`, `previous methods all fail`, or `existing approaches cannot handle`. Credit what prior work achieved in its target regime before stating the open boundary (*"Although prior quantizers preserve accuracy on uniform channels \cite{...}, their variance under heavy-tailed activations remains unmeasured."*).
- **Paragraph openings:** Never open consecutive paragraphs with `This suggests` or `This indicates`; name the specific noun (`This latency gap...`, `Across the three cohorts...`).

## 3. Section Tense Profile & Five Banned Irreproducible Methods Phrases

- **Title & Abstract:** Concise noun or present-tense title without `A Study of...`. Self-contained `150–250` word Abstract: present tense for problem/scope (`We introduce...`), past tense for measured outcomes (`reduced error by 14.2%`), zero undefined acronyms or uncited SOTA claims.
- **Introduction & Related Work:** Present tense for enduring domain truths and signposting (`Section 3 formalizes...`); past or present-perfect for specific prior experiments (`Dettmers et al. [4] quantized...`). Group Related Work into `2–4` thematic families ending each theme on the exact boundary your work resolves.
- **Methods (Reproducibility Gate):** Past tense (active or passive where the sample/tensor is the *Given* topic) for executed procedures; present tense for mathematical invariants. Replace all **five banned boilerplate phrases** with exact parameters or an explicit `(add exact parameter here)` note:
  1. `under standard conditions` -> exact temperature, hardware, schedule, and seed.
  2. `using routine methods` -> named algorithm, assay, library version, or cited protocol.
  3. `data were analysed/analyzed statistically` -> exact test, alpha threshold, correction, and effect size.
  4. `appropriate controls were used` -> named negative/positive/ablation baseline and matching criteria.
  5. `experiments were repeated several times` / `repeated across multiple trials` -> exact run count (`n = 5` seeds) and error-bar type (`SD`, `95% CI`), or `(add exact trial count and error bar here)`.
- **Results, Discussion & Conclusion:** Results use past tense for observations (`Accuracy rose by 4.8%`) and present tense only for figure pointers (`Figure 3 shows...`), keeping speculation out of Results. Discussion uses present tense with `T2/T3` modals (`suggests`, `may reflect`) and ties `2–3` limitations to concrete dataset/hardware bounds. Conclusion (`1–2` paragraphs) states what experiments established (past) and what the formulation enables (present) with zero new numbers.
