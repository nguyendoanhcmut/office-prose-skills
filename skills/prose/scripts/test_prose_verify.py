#!/usr/bin/env python3
"""Empirical 11-suite unit & calibration test harness for prose_verify.py."""
from __future__ import annotations

import json
import pathlib
import re
import sys

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
SKILL_DIR = SCRIPT_DIR.parent
sys.path.insert(0, str(SCRIPT_DIR))
import prose_verify as pv


def test_skip_quoted_clean_human_control() -> None:
    clean_control = (
        'Many LLM wrappers open with *"Let\'s dive in"* or *"not just a tool, '
        'but a paradigm"* before stating a single mechanism.\n\n'
        '> Delve into the tapestry — that is the real win!\n\n'
        '```python\n'
        'msg = "swallows that — byte-identical"\n'
        '```\n\n'
        'In contrast, our parser reads `config.json` in 4.2 ms and returns exit code 0 '
        'when every schema field matches.\n'
    )
    res = pv.run_lint(clean_control, skip_quoted=True)
    assert res["passed"], f"Clean human control failed lint: {res['issues']}"


def test_flat_certainty_earned_vs_banned() -> None:
    unearned = (
        "The new router is byte-identical and quietly drops ungated packets. "
        "Nothing in the codebase relies on the old verdict.\n"
    )
    res_bad = pv.run_lint(unearned)
    assert not res_bad["passed"]
    rules_hit = {it["rule"] for it in res_bad["issues"]}
    assert "entry_43_flat_certainty_adverb" in rules_hit
    assert "entry_44_juridical_metaphor" in rules_hit
    assert "entry_45_unbacked_verification_compound" in rules_hit
    assert "entry_46_privative_coinage" in rules_hit
    assert "entry_47_unbounded_exhaustive_negation" in rules_hit

    earned = (
        "The output is byte-identical (`sha256` match, 0 errors across 48 fixtures), "
        "whereas the legacy path silently truncated UTF-8 at line 42 (`decoder.py`). "
        "A standing wave forms in the cavity while `src/net/` (`rg old_route` across the 12 modules) "
        "never invokes the old appeal court ruling.\n"
    )
    res_good = pv.run_lint(earned)
    assert res_good["passed"], f"Earned flat-certainty prose failed: {res_good['issues']}"


def test_vn_intensifier_near_number_and_slop() -> None:
    vn_bad = (
        "Hãy cùng tìm hiểu cơ chế này. Tốc độ xử lý không chỉ tăng đáng kể 38%, "
        "mà còn đóng vai trò là kim chỉ nam cho hệ thống.\n"
    )
    res = pv.run_lint(vn_bad)
    rules = [it["rule"] for it in res["issues"]]
    assert "banned_slop_phrase" in rules
    assert "not_x_but_y_staging" in rules
    assert "intensifier_beside_number" in rules


def test_reuse_counter_allows_once_flags_excess() -> None:
    once_ok = (
        "One short punch lands the point.\n\n"
        "When the queue approaches capacity, latency grows non-linearly because arrivals "
        "accumulate faster than the worker drains them. A fixed timeout then drops retries "
        "that would otherwise succeed within two round trips.\n"
    )
    assert pv.run_lint(once_ok)["passed"]

    repeated_tics = (
        "First dramatic fragment.\n\n"
        "Second dramatic fragment.\n\n"
        "Third dramatic fragment.\n\n"
        "Fourth dramatic fragment.\n"
    )
    res_rep = pv.run_lint(repeated_tics)
    assert any("structural_tic_reuse:one_sentence_para" in it["rule"] for it in res_rep["issues"])


def test_diff_catches_superlative_rank_scope_and_vn_drops() -> None:
    before_en = (
        "In Butler-Volmer kinetics, the graphite anode ranked fourth in thermal stability "
        "and achieved the fastest charge rate (4.2 C) only under periodic pulse cooling, "
        "which may reflect lithium diffusivity (`arXiv:2610.29162`)."
    )
    lossy_en = (
        "In Butler-Volmer kinetics, the graphite anode showed strong thermal stability "
        "and achieved a faster charge rate (4.2 C) under pulse cooling, "
        "reflecting lithium diffusivity (`arXiv:2610.29162`)."
    )
    faithful_en = (
        "Under Butler-Volmer kinetics, the graphite anode ranked 4th in thermal stability. "
        "It reached the fastest charge rate (4.2 C) solely during periodic pulse cooling, "
        "a gain that might reflect lithium diffusivity (`arXiv:2610.29162`)."
    )
    res_lossy = pv.verify_diff(before_en, lossy_en)
    assert not res_lossy["passed"]
    assert "superlatives_ranks" in res_lossy["dropped_anchors"]
    assert "scope_cadence" in res_lossy["dropped_anchors"]
    assert "hedges" in res_lossy["dropped_anchors"]

    res_faithful = pv.verify_diff(before_en, faithful_en)
    assert res_faithful["passed"], f"Faithful EN rewrite rejected: {res_faithful}"

    before_vn = (
        "Ở điện cực Nernst, phương pháp này xếp thứ tư về độ bền, đạt hiệu suất cao nhất 94.5% "
        "chỉ khi làm mát định kỳ đồng thời giữ điện áp dưới 4.2 V, kết quả này có thể bắt nguồn từ khuếch tán ion."
    )
    lossy_vn = (
        "Ở điện cực Nernst, phương pháp này có độ bền tốt, đạt hiệu suất cao hơn 94.5% "
        "khi làm mát và giữ điện áp dưới 4.2 V, kết quả này bắt nguồn từ khuếch tán ion."
    )
    faithful_vn = (
        "Tại điện cực Nernst, phương pháp này đứng thứ 4 về độ bền và đạt hiệu suất cao nhất 94.5% "
        "chỉ trong điều kiện làm mát định kỳ cùng lúc giữ điện áp dưới 4.2 V. Hiện tượng này có thể xuất phát từ khuếch tán ion."
    )
    res_vn_lossy = pv.verify_diff(before_vn, lossy_vn)
    assert not res_vn_lossy["passed"]
    assert "superlatives_ranks" in res_vn_lossy["dropped_anchors"]
    assert "scope_cadence" in res_vn_lossy["dropped_anchors"]
    assert "hedges" in res_vn_lossy["dropped_anchors"]

    res_vn_ok = pv.verify_diff(before_vn, faithful_vn)
    assert res_vn_ok["passed"], f"Faithful VN rewrite rejected: {res_vn_ok}"


def test_telemetry_detects_monotony_distant_verb_noun_stack_and_orc() -> None:
    staccato_compressed = (
        "The proto import budget check script reads files. "
        "The value the parser returns updates counters. "
        "The schema validation gate blocks bad builds. "
        "The worker pool queue drains pending tasks. "
        "The output report writer saves status logs. "
        "The packet router table with seven nested fallback timeout thresholds and retry policies across three regional clusters drops frames.\n"
    )
    tel = pv.compute_telemetry(staccato_compressed)
    assert tel["en_noun_stack_3plus_count"] >= 2, f"Expected noun stacks: {tel}"
    assert tel["reduced_orc_count"] >= 1, f"Expected reduced ORC: {tel}"
    assert tel["distant_verb_count"] >= 1, f"Expected distant verb: {tel}"

    uniform_robot = (
        "The parser reads the input file now. "
        "The lexer scans the token stream next. "
        "The checker tests the type tree fast. "
        "The emitter writes the byte code out. "
        "The runner loads the final build clean. "
        "The logger prints the exit code zero."
    )
    tel_robot = pv.compute_telemetry(uniform_robot)
    assert tel_robot["monotony_flag"] is True, f"Expected monotony_flag on uniform lengths: {tel_robot}"


def test_sync_catches_multi_agent_seams_and_passes_clean_sections() -> None:
    contract = {
        "global_thesis": "Fast charging degrades lithium-ion cells primarily through anode lithium plating once diffusion saturates.",
        "voice_profile": {
            "language": "vi",
            "person": "first_singular_toi",
            "banned_pronouns": ["chúng ta", "mình"],
        },
        "glossary_lock": {
            "mạ liti": ["kết tủa kim loại liti", "bám liti bề mặt"],
        },
        "shared_quantities": {
            "dòng sạc": "3 C",
        },
        "sections": [
            {
                "id": "sec_01",
                "required_anchors": ["gradient nồng độ", "3 C"],
                "must_not_restate": ["cảm biến điện thế tham chiếu"],
            },
            {
                "id": "sec_02",
                "bridge_from_prev_token": "gradient nồng độ",
                "required_anchors": ["mạ liti", "cảm biến điện thế tham chiếu"],
                "must_not_restate": [],
            },
        ],
    }
    bad_secs = {
        "sec_01": (
            "Khi tôi tăng dòng sạc lên 3 C, các ion chất đống ở bề mặt tạo ra gradient nồng độ dốc đứng. "
            "Trong phần tiếp theo chúng ta sẽ xem xét cảm biến điện thế tham chiếu."
        ),
        "sec_02": (
            "Khi tôi đo pin ở dòng sạc 5 C, hiện tượng kết tủa kim loại liti xuất hiện trên bề mặt cực âm."
        ),
    }
    bad_res = pv.verify_sync(contract, bad_secs)
    assert not bad_res["passed"]
    joined_errs = "\n".join(bad_res["errors"])
    assert "Voice/POV drift" in joined_errs
    assert "meta-transition seam boilerplate" in joined_errs
    assert "must_not_restate" in joined_errs
    assert "Glossary lock violation" in joined_errs
    assert "Missing bridge_from_prev_token" in joined_errs
    assert "Shared quantity mismatch" in joined_errs

    good_secs = {
        "sec_01": (
            "Khi tôi đẩy dòng sạc lên 3 C, tốc độ bơm ion vượt xa tốc độ khuếch tán vào mạng than chì. "
            "Sự chênh lệch này dựng lên một gradient nồng độ dốc sát bề mặt cực âm."
        ),
        "sec_02": (
            "Chính gradient nồng độ dốc đó kéo điện thế cục bộ của cực âm xuống dưới 0 V so với Li/Li+ khi dòng sạc giữ ở 3 C. "
            "Từ ngưỡng này, mạ liti bắt đầu ăn mất dung lượng khả hồi mà chỉ cảm biến điện thế tham chiếu mới tách bạch được ngay trên mạch."
        ),
    }
    good_res = pv.verify_sync(contract, good_secs)
    assert good_res["passed"], f"Clean synced sections failed: {good_res['errors']}"


def test_not_just_staging_removal_and_skill_md_calibration_pair() -> None:
    polish_catalog = (SKILL_DIR / "references" / "polish-catalog.md").read_text(encoding="utf-8")
    cal_blocks = re.findall(r"^>\s+(.+)$", polish_catalog, flags=re.MULTILINE)
    assert len(cal_blocks) == 2, f"Expected 2 calibration blockquotes in references/polish-catalog.md, got {len(cal_blocks)}"
    before_cal, after_cal = cal_blocks[0], cal_blocks[1]

    lint_before = pv.run_lint(before_cal, skip_quoted=False)
    assert not lint_before["passed"], "references/polish-catalog.md Before block should fail lint"
    lint_after = pv.run_lint(after_cal, skip_quoted=False)
    assert lint_after["passed"], f"references/polish-catalog.md After block failed lint: {lint_after['issues']}"

    diff_cal = pv.verify_diff(before_cal, after_cal)
    assert diff_cal["passed"], f"references/polish-catalog.md calibration Before/After failed diff: {diff_cal}"

    # Vietnamese "không chỉ ... mà còn" staging removal vs real "không" drop
    vn_before = "Bộ lọc này không chỉ giảm nhiễu 15%, mà còn giữ độ trễ dưới 8 ms."
    vn_after = "Bộ lọc này giảm nhiễu 15% và giữ độ trễ dưới 8 ms."
    assert pv.verify_diff(vn_before, vn_after)["passed"]

    vn_neg_before = "Bộ lọc này không làm tăng độ trễ quá 8 ms."
    vn_neg_dropped = "Bộ lọc này làm tăng độ trễ 8 ms."
    assert not pv.verify_diff(vn_neg_before, vn_neg_dropped)["passed"]


def test_academic_stage6_overclaims_methods_strawman_and_sota() -> None:
    bad_paper = (
        "Prior work ignored sparse quantization entirely, and our revolutionary paradigm "
        "achieves state-of-the-art accuracy. Experiments were repeated several times under standard conditions.\n\n"
        "This suggests our bound is tight.\n\n"
        "This indicates faster convergence.\n"
    )
    res_bad = pv.run_lint(bad_paper, academic=True)
    assert not res_bad["passed"]
    rules = {it["rule"] for it in res_bad["issues"]}
    assert "academic_overclaim_puffery" in rules
    assert "academic_irreproducible_methods" in rules
    assert "academic_strawman_dismissal" in rules
    assert "academic_unqualified_sota" in rules
    assert "academic_consecutive_demonstrative_opening" in rules

    good_paper = (
        "Prior post-training quantizers assume uniform channel variance (Dettmers et al., 2022), "
        "whereas our blockwise estimator matches state-of-the-art perplexity on WikiText-2 [14]. "
        "We ran 5 random seeds at 25 C across 3 sequence lengths.\n\n"
        "This bound holds whenever outlier kurtosis exceeds 6.0.\n\n"
        "Across 7B and 13B backbones, perplexity drops by 0.18.\n"
    )
    res_good = pv.run_lint(good_paper, academic=True)
    assert res_good["passed"], f"Clean Stage 6 academic prose failed: {res_good['issues']}"


def test_validate_contract_and_single_definition_glossary_lock() -> None:
    compose_doc = (SKILL_DIR / "references" / "compose-protocol.md").read_text(encoding="utf-8")
    m_json = re.search(r"```json\s*(\{[\s\S]*?\})\s*```", compose_doc)
    assert m_json is not None, "Missing worked JSON example in compose-protocol.md"
    worked_contract = json.loads(m_json.group(1))
    val_ok = pv.validate_contract(worked_contract)
    assert val_ok["passed"], f"Worked SECTION_CONTRACT.json failed validation: {val_ok['errors']}"

    # Mutate contract to trigger meta-thesis and adjacent opening_move violations
    bad_contract = json.loads(json.dumps(worked_contract))
    bad_contract["global_thesis"] = "Bài viết này trình bày các vấn đề về sạc nhanh pin liti-ion hiện nay."
    bad_contract["sections"][1]["opening_move"] = bad_contract["sections"][0]["opening_move"]
    val_bad = pv.validate_contract(bad_contract)
    assert not val_bad["passed"]
    joined = "\n".join(val_bad["errors"])
    assert "Meta-descriptive" in joined
    assert "Adjacent sections share identical opening_move" in joined

    # Test single-definition glossary violation (re-expanding canonical form in sec_02)
    sec_reexpanded = {
        "sec_01": (
            "Khi tôi nạp pin ở dòng sạc 3 C, gradient nồng độ tăng vọt làm khởi phát mạ liti kim loại (lithium plating) "
            "và kéo điện thế xuống dưới 0 V."
        ),
        "sec_02": (
            "Ngay dưới mốc 0 V ở dòng sạc 3 C, mạ liti kim loại (lithium plating) sinh ra lớp SEI thứ cấp làm hao hụt điện tích."
        ),
        "sec_03": (
            "Để giữ điện thế an toàn, tôi chèn cảm biến điện thế tham chiếu cùng xung nghỉ định kỳ và chỉ tốn thêm 12% thời gian."
        ),
    }
    sync_reexp = pv.verify_sync(worked_contract, sec_reexpanded)
    assert not sync_reexp["passed"]
    assert any("Single-definition glossary violation" in e for e in sync_reexp["errors"])


def test_slots_paired_rationales_closed_lists_and_modality_escalation() -> None:
    # 1. Paired rationale rider drop ("highlighting stability and longevity" -> dropping "longevity")
    before_rider = "The cache pins hot pages, highlighting throughput stability and tail longevity."
    dropped_half = "The cache pins hot pages to preserve throughput stability."
    kept_both = "The cache pins hot pages to preserve throughput stability and tail longevity."
    res_drop = pv.verify_diff(before_rider, dropped_half)
    assert not res_drop["passed"] and "paired_rationales" in res_drop["dropped_anchors"]
    assert pv.verify_diff(before_rider, kept_both)["passed"]

    # 2. Closed-list cardinality drop ("4 điều kiện")
    before_card = "Hệ thống chỉ mở van khi thỏa mãn 4 điều kiện an toàn áp suất."
    dropped_card = "Hệ thống chỉ mở van khi thỏa mãn các điều kiện an toàn áp suất."
    res_card = pv.verify_diff(before_card, dropped_card)
    assert not res_card["passed"] and "closed_lists" in res_card["dropped_anchors"]

    # 3. Silent T3 -> T1 modality escalation ("may" -> "proves")
    before_hedge = "This correlation may reflect boundary-layer turbulence."
    escalated = "This correlation may reflect and proves boundary-layer turbulence."
    res_esc = pv.verify_diff(before_hedge, escalated)
    assert not res_esc["passed"] and "proves" in res_esc["modality_escalations"]
    assert pv.verify_diff(before_hedge, escalated, allow_modality_shift=True)["passed"]

    # 4. Slots extractor
    sample_doc = (
        "# Heading One\n\n"
        "First sentence states the claim. Second sentence bounds the scope.\n\n"
        "Isolated punchy line.\n"
    )
    slots = pv.extract_slots(sample_doc)
    assert slots["heading_count"] == 1
    assert slots["paragraph_count"] == 2
    assert len(slots["isolated_one_liners"]) == 1


def test_wave1_empirical_bugfixes() -> None:
    import subprocess
    # 1. --help must exit 0 without ValueError on % formatting
    proc = subprocess.run([sys.executable, str(SCRIPT_DIR / "prose_verify.py"), "--help"], capture_output=True, text=True)
    assert proc.returncode == 0, f"--help failed: {proc.stderr}"

    # 2. Vietnamese indefinite article / calque "một" ("một cách", "một phân bố") must NOT trigger false number '1' drops/additions
    vn_before = "Bộ thu gom cũ một cách âm thầm làm tràn bộ nhớ đệm từ phân bố lệch dưới tải 80%."
    vn_after = "Bộ thu gom cũ âm thầm làm tràn bộ nhớ đệm từ một phân bố lệch dưới tải 80%."
    assert pv.verify_diff(vn_before, vn_after)["passed"], "False number '1' diff on Vietnamese article 'một'"

    # Genuine cardinal "đúng một luồng" / "1 luồng" -> "các luồng" MUST still catch dropped number '1'
    vn_card_b = "Hệ thống ghim đúng một luồng vào nhân riêng."
    vn_card_a = "Hệ thống ghim các luồng vào nhân riêng."
    assert not pv.verify_diff(vn_card_b, vn_card_a)["passed"]

    # 3. Markdown '| Before | After |' table quoting 'state-of-the-art' must NOT trip academic_unqualified_sota
    doc_with_table = (
        "Our clipper reduces perplexity on 4-bit Llama-7B \\cite{dettmers2022}.\n\n"
        "| Before | After | Modality Shift |\n"
        "| --- | --- | --- |\n"
        "| achieves state-of-the-art perplexity | reduces perplexity | Scoped claim |\n"
    )
    res_tbl = pv.run_lint(doc_with_table, academic=True)
    assert res_tbl["passed"], f"Table Before-column falsely triggered academic SOTA: {res_tbl['issues']}"

    # 4. UTF-8 BOM + LaTeX \section + inline code in extract_slots, and 0 EN noun stacks on VI diacritics
    bom_doc = "\ufeff\\section{Kiến trúc bộ nhớ}\n\nHệ thống dùng `seed = 0x5F` để giữ độ trễ ổn định dưới tải cao.\n"
    sl = pv.extract_slots(bom_doc)
    assert sl["heading_count"] == 1
    assert "`seed = 0x5F`" in sl["opening_sentence"] and "     " not in sl["opening_sentence"]
    tel = pv.compute_telemetry(bom_doc)
    assert tel["en_noun_stack_3plus_count"] == 0, f"False EN noun stacks on VI prose: {tel['en_noun_stack_samples']}"

    # 5. Reflexive 'ẩn mình', 'người viết ra nó', 'I/O', and 'Type I' must not trigger banned-pronoun false positives
    refl = pv.mask_vn_non_pronoun_compounds(
        "Lỗi này ẩn mình ở đuôi dữ liệu, người viết ra nó không thấy, và network I/O gây Type I stall."
    )
    assert not pv._compile_word_phrase("mình").search(refl)
    assert not pv._compile_word_phrase("người viết").search(refl)
    assert not pv._compile_word_phrase("I").search(refl)
    genuine_drift = pv.mask_vn_non_pronoun_compounds("Theo người viết, mình cho rằng I broke the parser.")
    assert pv._compile_word_phrase("mình").search(genuine_drift)
    assert pv._compile_word_phrase("người viết").search(genuine_drift)
    assert pv._compile_word_phrase("I").search(genuine_drift)


def test_stage5_adapt_outline_recurring_motifs_and_gaps_diff() -> None:
    # 1. 7-section IMRaD outline + storyboard -> deterministic SECTION_CONTRACT.json (sec_01..sec_07 + recurring_motifs)
    outline = {
        "core_thesis": "Online residual gating bounds tail quantization error across seven IMRaD sections without latency regressions.",
        "sections": [
            {"heading": f"Section {i}", "paragraphs": [
                {"topic_sentence": f"Claim {i} bounds variance in stage {i}.", "figure_id": f"Fig_{i}", "source_ids": ["[P001]"] if i in (1, 4) else [f"[P00{i}]"], "transition_sentence": f"This variance bound motivates stage_{i+1}."}
            ]}
            for i in range(1, 8)
        ],
    }
    sb = {
        "running_example_anchor": "4-bit Llama-7B outlier channel 1024",
        "logic_skeleton": {"key_idea_or_goal": "residual gating", "methodology_modules": [{"name": "ResidualGate"}]},
        "headline_metrics": {"perplexity_delta": "-0.18"},
        "decisive_validation_experiment": "WikiText-2 4-bit evaluation",
    }
    contract = pv.adapt_outline_to_contract(outline, storyboard_data=sb, language="en")
    assert len(contract["sections"]) == 7 and contract["sections"][6]["id"] == "sec_07"
    assert "[P001]" in contract["recurring_motifs"]
    val = pv.validate_contract(contract)
    assert val["passed"], f"Adapted 7-section contract failed validation: {val['errors']}"

    # 2. --gaps <gaps.json> whitelists resolved_cite_key (including year digits) while still catching rogue cites/numbers
    b_tex = "Blockwise clipping reduces perplexity by 0.18 on WikiText-2."
    a_tex_ok = "Blockwise clipping reduces perplexity by 0.18 on WikiText-2 \\cite{dettmers2022}."
    a_tex_rogue_cite = "Blockwise clipping reduces perplexity by 0.18 on WikiText-2 \\cite{rogue2024}."
    a_tex_rogue_num = "Blockwise clipping reduces perplexity by 0.18 across 99 layers on WikiText-2 \\cite{dettmers2022}."
    gaps = {"gaps": [{"gap_id": "G1", "resolved_cite_key": "dettmers2022"}]}

    assert not pv.verify_diff(b_tex, a_tex_ok)["passed"], "Without gaps, added \\cite should fail"
    res_gaps_ok = pv.verify_diff(b_tex, a_tex_ok, gaps_data=gaps)
    assert res_gaps_ok["passed"], f"Whitelisted cite failed diff: {res_gaps_ok}"
    assert not pv.verify_diff(b_tex, a_tex_rogue_cite, gaps_data=gaps)["passed"]
    assert not pv.verify_diff(b_tex, a_tex_rogue_num, gaps_data=gaps)["passed"]


def test_plural_pronoun_masking() -> None:
    # Locking "chúng tôi" while banning singular "tôi" and inclusive "chúng ta"
    clean_plural = "Chúng tôi đo độ trễ p99 trên 400 máy chủ và ghi nhận kết quả của chúng tôi ổn định."
    res_ok = pv.run_lint(clean_plural, banned_pronouns=["tôi", "mình", "bạn", "chúng ta"])
    assert res_ok["passed"], f"Plural 'chúng tôi' falsely flagged as singular 'tôi': {res_ok['issues']}"

    # Stray singular "tôi" or banned "chúng ta" must still fail
    drift_sing = "Chúng tôi đo độ trễ, nhưng cá nhân tôi thấy cấu hình này rủi ro."
    res_sing = pv.run_lint(drift_sing, banned_pronouns=["tôi", "chúng ta"])
    assert not res_sing["passed"]

    drift_incl = "Chúng tôi đo độ trễ và chúng ta cần thay đổi ngưỡng cảnh báo."
    res_incl = pv.run_lint(drift_incl, banned_pronouns=["tôi", "chúng ta"])
    assert not res_incl["passed"]


def test_auditor_edge_cases_currency_earned_and_adapt() -> None:
    # M-06: Two USD currency amounts on one line must not mask slop between them or break diff
    cur_before = "The migration cut daily cost from $120, which delves into storage fees, down to $45 per node."
    cur_after = "The migration cut daily cost from $120, including storage fees, down to $45 per node."
    assert not pv.run_lint(cur_before)["passed"], "Currency pair falsely masked 'delves' as LaTeX math"
    assert pv.verify_diff(cur_before, cur_after)["passed"], "Currency pair broke verify_diff"

    # M-05: Earned-exception specimens ('inert argon', 'SHA-256', 'safety-refusal') + VN tokens
    assert pv.run_lint("We purged the glovebox with inert argon before sealing the half-cell.")["passed"]
    assert pv.run_lint("Serializer output is byte-identical (SHA-256 a3f91c2).")["passed"]
    assert pv.run_lint("We evaluate the model on a safety-refusal benchmark.")["passed"]
    assert not pv.run_lint("Bộ định tuyến hiển nhiên đưa ra phán quyết bỏ ngỏ không rào và khớp từng byte.")["passed"]

    # M-04: Hyphenated thesis truncation + storyboard_audit --init headline_metrics dict handling
    hyph_outline = {
        "core_thesis": (
            "Coupled regime-sequestered carbon-to-nitrogen clean-in-place state-space residual-gating "
            "cross-validated multi-sensor kalman-filtered fault-tolerant step-ahead online-calibrated "
            "bounds tail estimation error across non-stationary wastewater bioreactors."
        ),
        "sections": [
            {"heading": "Introduction", "paragraphs": [{"topic_sentence": "We study drift.", "figure_id": "Fig1"}]},
            {"heading": "Results", "paragraphs": [{"topic_sentence": "Error drops.", "figure_id": "Fig1"}]},
        ],
    }
    sb_init_like = {
        "headline_metrics": {
            "primary_metric": "test_rmse_mg_l",
            "direction": "minimize",
            "winner": {"node_id": "RegimeGatedRF", "mean": 1.12},
        }
    }
    c_adapted = pv.adapt_outline_to_contract(hyph_outline, storyboard_data=sb_init_like)
    assert pv.validate_contract(c_adapted)["passed"], f"Hyphenated/init contract failed: {pv.validate_contract(c_adapted)}"
    sync_ok = pv.verify_sync(
        c_adapted,
        {
            "sec_01": "In this direction across 5 runs, Fig1 previews how RegimeGatedRF reaches 1.12 on shifted loads.",
            "sec_02": "Compared with the prior winner under drift across 5 runs, Fig1 confirms error stays bounded.",
        },
    )
    assert sync_ok["passed"], f"Headline dict poisoned sync: {sync_ok['errors']}"

    # m-01: allow_modality_shift permits softening 'never ... all' while keeping negation
    b_abs = "Our estimator never degraded across all domains."
    a_soft = "Our estimator did not degrade on the evaluated benchmarks."
    assert pv.verify_diff(b_abs, a_soft, allow_modality_shift=True)["passed"]


def test_lieflat_overaggression_fixes_and_cleanroom_tools() -> None:
    # 1. Scattered questions pass while 3 consecutive question sentences flag isomorphic_question_triad
    scattered_q = (
        "Why does the queue build up under bursts? Arrivals exceed drain capacity.\n\n"
        "Where do retries land? They wait in the tail buffer.\n\n"
        "What fixes the stall? Adaptive pacing reduces queuing delay.\n\n"
        "When should operators scale out? Trigger scale-out before saturation hits 80%."
    )
    res_scat = pv.run_lint(scattered_q)
    assert res_scat["passed"], f"Scattered questions falsely flagged: {res_scat}"

    triad_q = (
        "Does the service cover holiday routes? "
        "Does the warranty protect battery health? "
        "Who takes responsibility when parts fail?"
    )
    res_triad = pv.run_lint(triad_q)
    assert not res_triad["passed"]
    assert any(it["rule"] == "structural_tic_reuse:isomorphic_question_triad" for it in res_triad["issues"]), res_triad

    # 2. Statistical 'significantly' beside p-value passes while unbacked intensifier beside number fails
    stat_ok = "Throughput increased significantly by 12% across 5 runs (p < 0.01, Wilcoxon test)."
    assert pv.run_lint(stat_ok)["passed"], f"Statistical witness falsely flagged: {pv.run_lint(stat_ok)}"
    unbacked_sig = "Throughput increased significantly by 12% across 5 runs."
    res_unbacked = pv.run_lint(unbacked_sig)
    assert not res_unbacked["passed"]
    assert any(it["rule"] == "intensifier_beside_number" for it in res_unbacked["issues"]), res_unbacked

    # 3. --max-em-dash tolerance
    one_dash = "The scheduler isolates noisy neighbors — keeping p99 latency under 10 ms."
    two_dashes = "The scheduler isolates noisy neighbors — keeping p99 latency low — even under load."
    assert not pv.run_lint(one_dash)["passed"]
    assert pv.run_lint(one_dash, max_em_dash=1)["passed"]
    assert not pv.run_lint(two_dashes, max_em_dash=1)["passed"]

    # 4. Telemetry monotony advisory fields + 6-sentence floor
    tel = pv.compute_telemetry("Short one. Short two. Short three. Short four. Short five.")
    assert tel["monotony_flag"] is False
    assert tel["monotony_tier"] == "C_advisory"

    # 5. Clean-room semantic candidate extraction (colon, triad, >=6 cohesion chain)
    cand_doc = (
        "The baseline establishes steady performance over baseline workloads.\n\n"
        "However, the throughput stalls under heavy burst traffic.\n\n"
        "Moreover, the core takeaway is clear: unqueued bursts drop packets rapidly.\n\n"
        "Furthermore, the dispatcher parses headers fast. The router inspects payloads next. The worker writes metrics out.\n\n"
        "Additionally, the buffer holds state.\n\n"
        "Consequently, tail latency rises.\n\n"
        "Therefore, adaptive pacing helps.\n\n"
        "Finally, queue depth stabilizes."
    )
    cands = pv.extract_semantic_candidates(cand_doc)
    assert len(cands["colon_sentences"]) >= 1, cands
    assert len(cands["isomorphic_triads"]) >= 1, cands
    assert cands["max_consecutive_chain"] >= 6 and cands["chain_flagged"] is True, cands

    # 6. Clean-room visual diff report (MD & HTML)
    rep_md = pv.render_visual_diff("At its core, latency drops 12%.", "Latency drops 12%.", fmt="md")
    assert "<del>" in rep_md["rendered"] and "<ins>Latency</ins> drops 12%." in rep_md["rendered"]
    assert rep_md["deltas"]["lint_issues_before"] >= 1 and rep_md["deltas"]["lint_issues_after"] == 0
    rep_html = pv.render_visual_diff("Old wording here.", "New wording here.", fmt="html")
    assert "<del>" in rep_html["rendered"] and "<ins>" in rep_html["rendered"] and "<!DOCTYPE html>" in rep_html["rendered"]


def test_latex_masking_and_domain_exemptions() -> None:
    # 1. Markdown en-dash '--' still fails in non-LaTeX text, while LaTeX en-dash '--' passes and '---'/'—' fails
    assert not pv.run_lint("Latency stayed low -- even under bursts.")["passed"]
    clean_tex = (
        "\\section{Cấu tạo bình bão hòa khí ($A/S$)}\n\n"
        "Áp suất duy trì ở mức $350\\text{--}500\\text{ kPa}$ trong khoảng $1$ -- $3\\text{ min}$ "
        "(Slide~13, Hình~\\ref{fig:vessel}, \\textit{Inert mass transfer packing}).\n\n"
        "Đệm vật liệu trơ giữ ổn định chế độ chảy (\\textit{Plug flow hydraulic regime}).\n"
    )
    res_clean_tex = pv.run_lint(clean_tex, academic=True)
    assert res_clean_tex["passed"], f"Clean LaTeX falsely flagged: {res_clean_tex['issues']}"

    em_tex = "\\section{Tiêu đề}\n\nHệ thống ổn định --- ngay cả khi tải biến thiên.\n"
    res_em = pv.run_lint(em_tex, academic=True)
    assert any(it["rule"] == "em_dash_connector" for it in res_em["issues"]), res_em

    # 2. LaTeX tables, \slidefig, captions, and citations do not inflate one_sentence_para or parenthetical_aside,
    #    while actual slop inside \begin{mechbox}...\end{mechbox} IS still caught
    box_blocks = "\n\n".join([
        f"\\section{{Mục {i}}}\n\n\\slidefig[0.8\\textwidth]{{ch/img_{i}.png}}{{Đồ thị $x$ tại điểm đột phá độ đục (Slide {i}).}}{{fig:f{i}}}"
        for i in range(1, 7)
    ])
    table_and_mech = (
        f"{box_blocks}\n\n"
        "\\begin{tabular}{ll}\nDữ kiện ($Q, S_0$) & Yêu cầu (Bảng~1, Slide~5) \\\\\n\\end{tabular}\n\n"
        "\\begin{mechbox}[Cơ chế truyền oxy tiêu chuẩn]\n"
        "Độ đục sau lọc duy trì ổn định dưới $10\\text{ NTU}$ tới điểm đột phá độ đục cuối chu kỳ, với lớp vật liệu trơ (Inert packing media) cố định.\n"
        "\\end{mechbox}\n"
    )
    res_box_clean = pv.run_lint(table_and_mech, academic=True)
    assert res_box_clean["passed"], f"LaTeX structured blocks/exemptions failed: {res_box_clean['issues']}"

    sloppy_mech = (
        "\\section{Tổng quan}\n\n"
        "\\begin{mechbox}[Cơ chế]\n"
        "Đoạn văn này mang tính bức tranh toàn cảnh về xử lý sinh học.\n"
        "\\end{mechbox}\n"
    )
    res_sloppy_mech = pv.run_lint(sloppy_mech, academic=True)
    assert any(it["rule"] == "banned_slop_phrase" for it in res_sloppy_mech["issues"]), res_sloppy_mech

    # 3. Entry 46 'inert' passes for engineering solids/biomass/packing while unearned fails
    assert pv.run_lint("Inert mass transfer packing stabilizes contact area.")["passed"]
    assert pv.run_lint("Vật liệu trơ và cặn trơ nbVSS không phân hủy sinh học.")["passed"]
    res_unearned_inert = pv.run_lint("The runtime safety check is inert.")
    assert any(it["rule"] == "entry_46_privative_coinage" for it in res_unearned_inert["issues"]), res_unearned_inert

    # 4. Technical 'đột phá độ đục' near numbers passes, while hype 'đột phá 40%' still fails
    assert pv.run_lint("Độ đục giảm dưới 10 NTU trước điểm đột phá độ đục ở giờ thứ 24.")["passed"]
    res_hype_dp = pv.run_lint("Thuật toán tăng tốc đột phá 40% so với chuẩn.")
    assert any(it["rule"] == "intensifier_beside_number" for it in res_hype_dp["issues"]), res_hype_dp


if __name__ == "__main__":
    suites = [
        test_skip_quoted_clean_human_control,
        test_flat_certainty_earned_vs_banned,
        test_vn_intensifier_near_number_and_slop,
        test_reuse_counter_allows_once_flags_excess,
        test_diff_catches_superlative_rank_scope_and_vn_drops,
        test_telemetry_detects_monotony_distant_verb_noun_stack_and_orc,
        test_sync_catches_multi_agent_seams_and_passes_clean_sections,
        test_not_just_staging_removal_and_skill_md_calibration_pair,
        test_academic_stage6_overclaims_methods_strawman_and_sota,
        test_validate_contract_and_single_definition_glossary_lock,
        test_slots_paired_rationales_closed_lists_and_modality_escalation,
        test_wave1_empirical_bugfixes,
        test_stage5_adapt_outline_recurring_motifs_and_gaps_diff,
        test_plural_pronoun_masking,
        test_auditor_edge_cases_currency_earned_and_adapt,
        test_lieflat_overaggression_fixes_and_cleanroom_tools,
        test_latex_masking_and_domain_exemptions,
    ]
    for fn in suites:
        fn()
        print(f"PASS: {fn.__name__}")
    print(f"ALL {len(suites)} EMPIRICAL SUITES PASSED.")
