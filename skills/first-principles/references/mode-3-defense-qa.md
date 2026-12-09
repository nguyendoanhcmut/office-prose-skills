# Mode 3. Classroom Defense Q&A and Lookup Handbook

Use for classroom Q&A sheets, peer questions, or seminar defense guides. Apply the 6-step first-principles derivation method and number honesty ([`SKILL.md`](../SKILL.md)) to every answer:

1. **Natural spoken questions (one target per question).** Each question is one casual spoken sentence (15 to 30 words) tied to a specific slide or visual component, testing **one** component or counterfactual at a time (never bundle two separate failures into one question). Vary the openers (`"Cho mình hỏi ở Slide X xíu..."`, `"Nhóm ơi ở Slide Y mình thấy..."`, `"Nhìn sơ đồ ở Slide Z..."`). Keep parameter specs (such as `5 µm` or `0.0001 µm`) and answer hints out of the question text.
2. **Two-tier ordering.** `PHẦN 1A (Câu hỏi chính trên lớp)` goes from visible hardware and daily use to core process mechanisms (covering the key slides evenly). `PHẦN 1B (Câu hỏi dự phòng giảng viên hỏi xoáy)` covers counterfactual component removal, failure modes, and system trade-offs (where fixing one metric worsens another).
3. **Derived, concise answers (130 to 220 words per answer).**
   - Open with `**Trả lời ngay.**` (one sentence giving the immediate outcome and quantitative magnitude), followed by `**Đi từ gốc bản chất:**` and 2 to 3 tight numbered causal steps (`1.`, `2.`, `3.`).
   - Inside those steps, derive the outcome from the governing physical/chemical/economic relation (for example, osmotic vs. hydraulic pressure $\Delta P - \Delta \pi$ and solution-diffusion transport in dense RO membranes rather than the "sieve with 0.0001 µm holes" myth, or Boyle's law $P_1 V_1 = P_2 V_2$ in bladder tanks).
   - Check numbers against the same operating state, state the boundary condition or trade-off, and keep each answer between 130 and 220 words so the speaker can deliver it under live classroom pressure.
4. **Categorized Part 2 lookup handbook.** Put units, quality indices, and acronyms in `PHẦN 2 (Bảng tra cứu riêng các đơn vị đo, chỉ số & chữ viết tắt)` split into `Nhóm 2.1 (Đơn vị đo & quy đổi tương đương)`, `Nhóm 2.2 (Chỉ số chất lượng & ngưỡng quy chuẩn trước/sau)`, and `Nhóm 2.3 (Chữ viết tắt linh kiện, hoạt chất & thuật toán)`. Every entry must give the physical meaning of the unit or component rather than a dictionary translation.

**Done when** every question is one spoken sentence without specs ordered across `PHẦN 1A` and `PHẦN 1B`, every answer derives the mechanism accurately from bedrock laws without physical myths, and all units and acronyms sit in the 3-group `PHẦN 2`.
