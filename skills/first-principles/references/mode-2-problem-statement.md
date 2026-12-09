# Mode 2. Problem Statement from Baseline Limits

Use for the introduction, motivation, or `Đặt vấn đề` of a paper, thesis, slide deck, or proposal. Write 180 to 350 words of cohesive academic prose (no bullet-point form-filling unless requested):

1. **Operating baseline and what it already solves.** State what clinics, factories, engineers, or standard baseline models actually run today and why that baseline works in routine cases, using defensible operating numbers or ranges (never invented exact stats).
2. **Exact structural bottleneck and naive-patch failure.** Pinpoint the measurable constraint (context-window dilution, retrieval precision-recall trade-off, latency ceiling, pore/pressure limit, or capital/staffing constraint) where the baseline breaks down, and state its scaling relation (how lookup time, error rate, or cost grows as a function of $k$ interacting conditions, $N$ documents, or sequence length $L$). Show in one sentence why naive patches (such as simply scaling model size, stuffing raw documents into a long prompt, or raising pressure) hit the same governing constraint.
3. **Forced derivation and honest marginal trade-off.** Show how that exact bottleneck forces the architecture of the proposed topic, and state the new operational cost or failure boundary **specific to the proposed method** (such as chunk-boundary splitting, retrieval `Recall@M`, calibration drift, or membrane fouling, rather than costs already shared by the baseline) with honest numbers.

**Done when** the statement names the real baseline, proves why naive fixes hit the same governing constraint, derives the proposed architecture as the forced response, and states its trade-off without macro clichés (`Trong kỷ nguyên số...`, `đóng vai trò then chốt`).
