"""PaperBanana-Interact Multi-Turn Figure Refinement & Anti-Forgetting Ledger
(paperbanana_critic.py, based on Wu et al., arXiv:2608.30241).

Prevents the two primary failure modes of multi-turn scientific figure generation:
1. Quality Drift (progressive layout/aesthetic degradation across turns).
2. Requirement Forgetting (overwriting 14-23% of previously satisfied user requests).

Implements:
- 3x2 Requirement Taxonomy (Content, Organization, Visual_Representation x
  Critical, Communicative, Stylistic).
- Figure Mode routing (code_data_plot vs generative_conceptual with Appendix A AI disclosure).
- Structured Compact Interaction History Summarizer (M_t) with context_diagram and context_user_turn.
- Multi-Objective Critic with intra-turn iteration awareness (tau == 1 Listing 5 vs tau > 1 Listing 6).
- Positive-Specific Refiner verification (hard error on negations unless --allow-negations, quantitative anchor check).
- Turn-by-turn status tracking and Req / Req_pt / Forget evaluation metrics.

CLI Usage:
    python paperbanana_critic.py --init <ledger.json> --figure-id Fig1 --figure-mode code_data_plot
    python paperbanana_critic.py --add-turn <ledger.json> --turn 1 --request "..." --category Organization --severity Communicative
    python paperbanana_critic.py --critique-template <ledger.json> --tau 1
    python paperbanana_critic.py --verify-critique <ledger.json> --critique-json <critique.json> --tau 1
    python paperbanana_critic.py --update-status <ledger.json> --turn 1 --satisfied R0_vector_fonttype42,R0_no_embedded_caption,R0_collision_free_labels,R1_organization
    python paperbanana_critic.py --metrics <ledger.json>
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

CATEGORIES = {"Content", "Organization", "Visual_Representation"}
SEVERITIES = {"Critical", "Communicative", "Stylistic"}
FIGURE_MODES = {"code_data_plot", "generative_conceptual"}

NEGATIVE_PHRASES = [
    r"\bdo not\b",
    r"\bdon't\b",
    r"\bavoid\b",
    r"\bwithout\b",
    r"\bnever\b",
    r"\bno\s+(?:more|longer|overlapping|clipping|labels|lines|text|grid)\b",
    r"\bremove\b",
]

QUANTITATIVE_ANCHOR_PATTERN = re.compile(
    r"(?:#[0-9a-fA-F]{3,8}\b|\b\d+(?:\.\d+)?\s*(?:pt|px|mm|cm|in|inch|inches|dpi|%)\b|\b(?:x|y|r|wspace|hspace|pad|lw|s|fontsize|alpha|zorder)\s*=\s*-?\d+(?:\.\d+)?|\(\s*-?\d+(?:\.\d+)?\s*,\s*-?\d+(?:\.\d+)?\s*\)|\b\d+\.\d+\b)",
    flags=re.IGNORECASE,
)

COVER_VERB_PATTERN = re.compile(
    r"\b(?:handle|handles|handling|manage|manages|managing|decouple|decouples|decoupling|optimize|optimizes|optimizing)\b",
    flags=re.IGNORECASE,
)


def init_ledger(
    figure_id: str,
    source_context: str = "",
    figure_mode: str = "code_data_plot",
) -> dict[str, Any]:
    """Create a new PaperBanana-Interact multi-turn refinement ledger."""
    if figure_mode not in FIGURE_MODES:
        raise ValueError(f"Invalid figure_mode '{figure_mode}'. Choose from {sorted(FIGURE_MODES)}")

    requirements: list[dict[str, Any]] = [
        {
            "req_id": "R0_vector_fonttype42",
            "turn_introduced": 0,
            "category": "Visual_Representation",
            "severity": "Critical",
            "description": "Export with TrueType font embedding (pdf.fonttype=42) and 300 DPI PNG.",
            "status": "satisfied",
            "status_by_turn": {"0": "satisfied"},
        },
        {
            "req_id": "R0_no_embedded_caption",
            "turn_introduced": 0,
            "category": "Content",
            "severity": "Communicative",
            "description": "Keep figure caption text ('Figure 1: ...') outside the rendered canvas.",
            "status": "satisfied",
            "status_by_turn": {"0": "satisfied"},
        },
        {
            "req_id": "R0_collision_free_labels",
            "turn_introduced": 0,
            "category": "Organization",
            "severity": "Communicative",
            "description": "Ensure panel badges (A)-(D), axis labels, and callout boxes have zero text overlap.",
            "status": "satisfied",
            "status_by_turn": {"0": "satisfied"},
        },
    ]

    if figure_mode == "generative_conceptual":
        requirements.append({
            "req_id": "R0_ai_disclosure",
            "turn_introduced": 0,
            "category": "Content",
            "severity": "Critical",
            "description": (
                "Include explicit AI-generation disclosure in the figure caption and methodology section "
                "per PaperBanana-Interact Appendix A ethical guidelines."
            ),
            "status": "satisfied",
            "status_by_turn": {"0": "satisfied"},
        })

    return {
        "figure_id": figure_id,
        "figure_mode": figure_mode,
        "source_context": source_context or "Grounded on experimental dataset and manuscript methodology.",
        "compact_memory_Mt": [],
        "requirements": requirements,
        "turns": [],
    }


def _normalize_diagram_memory(
    diagram_summary: str | dict[str, Any],
    depiction: str = "",
    delta_from_previous: str = "",
    accepted_elements_to_preserve: str = "",
) -> dict[str, str]:
    if isinstance(diagram_summary, dict):
        return {
            "depiction": str(diagram_summary.get("depiction", "")).strip() or "Current rendered multi-panel scientific figure.",
            "delta_from_previous": str(diagram_summary.get("delta_from_previous", "")).strip() or "Initial or updated layout state.",
            "accepted_elements_to_preserve": str(diagram_summary.get("accepted_elements_to_preserve", "")).strip()
            or "Preserve verified panel layout, palette, and non-overlapping typography.",
        }
    summary_str = str(diagram_summary).strip()
    return {
        "depiction": depiction.strip() or summary_str or "Current rendered scientific figure state.",
        "delta_from_previous": delta_from_previous.strip() or (summary_str if summary_str else "Applied previous turn layout adjustments."),
        "accepted_elements_to_preserve": accepted_elements_to_preserve.strip()
        or "All previously satisfied R0..Rt-1 visual, content, and organization requirements.",
    }


def _normalize_user_turn_memory(
    user_request: str,
    target_location: str = "",
    visual_defect: str = "",
    required_fix: str = "",
) -> dict[str, str]:
    req_clean = user_request.strip()
    return {
        "target_location": target_location.strip() or "Specified panel / figure region in user request",
        "visual_defect": visual_defect.strip() or f"Unmet refinement target: {req_clean}",
        "required_fix": required_fix.strip() or req_clean,
    }


def add_turn(
    ledger: dict[str, Any],
    turn_idx: int,
    user_request: str,
    category: str = "Visual_Representation",
    severity: str = "Communicative",
    diagram_summary: str | dict[str, Any] = "",
    depiction: str = "",
    delta_from_previous: str = "",
    accepted_elements_to_preserve: str = "",
    target_location: str = "",
    visual_defect: str = "",
    required_fix: str = "",
) -> dict[str, Any]:
    """Register a new user refinement turn and update structured compact memory M_t."""
    if category not in CATEGORIES:
        raise ValueError(f"Invalid category '{category}'. Choose from {sorted(CATEGORIES)}")
    if severity not in SEVERITIES:
        raise ValueError(f"Invalid severity '{severity}'. Choose from {sorted(SEVERITIES)}")

    req_id = f"R{turn_idx}_{category.lower()}"
    existing_ids = {r["req_id"] for r in ledger.get("requirements", [])}
    if req_id in existing_ids:
        suffix = 2
        while f"{req_id}_{suffix}" in existing_ids:
            suffix += 1
        req_id = f"{req_id}_{suffix}"

    ledger.setdefault("requirements", []).append({
        "req_id": req_id,
        "turn_introduced": turn_idx,
        "category": category,
        "severity": severity,
        "description": user_request,
        "status": "pending",
        "status_by_turn": {str(turn_idx): "pending"},
    })
    ledger.setdefault("turns", []).append({
        "turn": turn_idx,
        "req_id": req_id,
        "user_request": user_request,
        "category": category,
        "severity": severity,
    })

    ctx_diag = _normalize_diagram_memory(
        diagram_summary=diagram_summary,
        depiction=depiction,
        delta_from_previous=delta_from_previous,
        accepted_elements_to_preserve=accepted_elements_to_preserve,
    )
    ctx_user = _normalize_user_turn_memory(
        user_request=user_request,
        target_location=target_location,
        visual_defect=visual_defect,
        required_fix=required_fix,
    )

    ledger.setdefault("compact_memory_Mt", []).append({
        "turn": turn_idx,
        "context_diagram": ctx_diag,
        "context_user_turn": ctx_user,
    })
    return ledger


def build_critique_schema(ledger: dict[str, Any], tau: int = 1) -> dict[str, Any]:
    """Generate the required Multi-Objective Critic JSON template for the current turn and intra-turn step tau."""
    if tau < 1:
        raise ValueError("tau must be >= 1")

    turns = ledger.get("turns", [])
    latest_turn = turns[-1]["turn"] if turns else 1
    prior_turns = [t["turn"] for t in turns[:-1]]

    if tau == 1:
        critique_mode = "tau_1_prioritize_latest_turn"
        mode_instruction = (
            f"[Listing 5: tau=1] Prioritize latest turn {latest_turn}; assume unmentioned prior turns remain "
            "satisfied by user acceptance unless broken by new edits."
        )
    else:
        critique_mode = "tau_gt_1_equal_weight_all_turns"
        mode_instruction = (
            f"[Listing 6: tau={tau}>1] User has NOT seen revision [Diagram {latest_turn}.{tau - 1}] yet; "
            "verify ALL turns and source context with equal priority."
        )

    schema: dict[str, Any] = {
        "tau": tau,
        "critique_mode": critique_mode,
        "critique_instruction": mode_instruction,
        "critique_latest_turn": f"[Turn {latest_turn}] Diagnose exact visual state and how to satisfy latest request.",
    }
    for pt in prior_turns:
        if tau == 1:
            schema[f"critique_prior_turn{pt}"] = (
                f"[Turn {pt} Anti-Forgetting Check (tau=1)] Verify Turn {pt} requirement is preserved while prioritizing Turn {latest_turn}."
            )
        else:
            schema[f"critique_prior_turn{pt}"] = (
                f"[Turn {pt} Equal-Weight Audit (tau={tau}>1)] Independently verify Turn {pt} requirement on [Diagram {latest_turn}.{tau - 1}] with equal priority."
            )

    schema["critique_source_content"] = (
        "[Fidelity, Text QA & Caption Exclusion] Verify numerical accuracy, units, formulas, and absence of figure captions inside the image."
    )
    schema["critique_presentation"] = (
        "[Anti-Quality-Drift Check] Verify whitespace balance, color harmony, legend conciseness, and zero text collision."
    )
    schema["needs_revision"] = "yes_or_no"
    schema["critic_suggestions"] = "Actionable synthesis balancing all prior and current constraints."
    schema["revised_description"] = (
        "Affirmative, concrete specification with quantitative visual anchors (exact coordinates, hex colors like #2563EB, font sizes in pt, or spacing in px/mm; zero negative phrasing)."
    )
    return schema


def verify_critique(
    ledger: dict[str, Any],
    critique: dict[str, Any],
    tau: int = 1,
    allow_negations: bool = False,
    allow_label_compression: bool = False,
) -> dict[str, Any]:
    """Validate that a critique JSON satisfies PaperBanana-Interact's Multi-Objective & Positive Refiner rules."""
    if tau < 1:
        raise ValueError("tau must be >= 1")

    errors: list[str] = []
    warnings: list[str] = []

    expected_mode = "tau_1_prioritize_latest_turn" if tau == 1 else "tau_gt_1_equal_weight_all_turns"
    actual_mode = critique.get("critique_mode")
    if actual_mode is not None and actual_mode != expected_mode:
        errors.append(
            f"Critique mode mismatch for tau={tau}: expected '{expected_mode}', got '{actual_mode}'."
        )

    required_keys = ["critique_latest_turn", "critique_source_content", "critique_presentation", "revised_description"]
    for k in required_keys:
        if k not in critique or not str(critique[k]).strip():
            errors.append(f"Missing required Multi-Objective Critic field: '{k}'")

    turns = ledger.get("turns", [])
    for t in turns[:-1]:
        pt_key = f"critique_prior_turn{t['turn']}"
        if pt_key not in critique or not str(critique[pt_key]).strip():
            errors.append(
                f"Anti-Forgetting Violation: Missing '{pt_key}' verifying preservation of Turn {t['turn']} ('{t['user_request']}')."
            )

    rev_desc = str(critique.get("revised_description", "")).strip()
    for pat in NEGATIVE_PHRASES:
        match = re.search(pat, rev_desc, flags=re.IGNORECASE)
        if match:
            msg = (
                f"Positive-Specific Refiner Rule: Found negative phrasing '{match.group(0)}' (pattern '{pat}') in "
                "'revised_description'. State affirmatively what the figure SHOULD contain."
            )
            if allow_negations:
                warnings.append(msg)
            else:
                errors.append(msg)

    has_quant_anchor = bool(QUANTITATIVE_ANCHOR_PATTERN.search(rev_desc))
    if not has_quant_anchor:
        errors.append(
            "Positive-Specific Refiner Rule: 'revised_description' lacks a concrete quantitative/visual anchor "
            "(number, coordinate, hex color '#...', or unit 'pt'/'px'/'mm'/'inch')."
        )

    cover_match = COVER_VERB_PATTERN.search(rev_desc)
    if cover_match:
        warnings.append(
            f"Explain-Before-Shorten (M1) Warning: Found vague cover verb '{cover_match.group(0)}' in 'revised_description'; "
            "specify concrete runtime mechanisms, thresholds, and units instead."
        )

    if not allow_label_compression:
        for mem in ledger.get("compact_memory_Mt", []):
            preserve_str = str(mem.get("context_diagram", {}).get("accepted_elements_to_preserve", ""))
            for quoted_lbl in re.findall(r"['\"]([^'\"]{3,60})['\"]", preserve_str):
                if quoted_lbl.lower() not in rev_desc.lower():
                    warnings.append(
                        f"Label-Survival (M8) Warning: Pinned label '{quoted_lbl}' in accepted_elements_to_preserve "
                        "is absent from 'revised_description' (pass --allow-label-compression if intentional)."
                    )

    return {
        "passed": len(errors) == 0,
        "tau": tau,
        "critique_mode": expected_mode,
        "has_quantitative_anchor": has_quant_anchor,
        "prior_turns_checked": max(0, len(turns) - 1),
        "total_requirements_tracked": len(ledger.get("requirements", [])),
        "errors": errors,
        "warnings": warnings,
    }


def update_status(
    ledger: dict[str, Any],
    turn_idx: int,
    satisfied_ids: set[str],
) -> dict[str, Any]:
    """Update requirement satisfaction status for a specific turn."""
    turn_key = str(turn_idx)
    for req in ledger.get("requirements", []):
        intro_turn = int(req.get("turn_introduced", 0))
        if intro_turn > turn_idx:
            continue
        status_map = req.setdefault("status_by_turn", {})
        is_sat = req["req_id"] in satisfied_ids
        new_status = "satisfied" if is_sat else "unsatisfied"
        status_map[turn_key] = new_status
        req["status"] = new_status
    return ledger


def compute_metrics(ledger: dict[str, Any]) -> dict[str, Any]:
    """Compute PaperBanana-Interact metrics: req_satisfaction_rate (Req), per_turn_satisfaction_rate (Req_pt), and forgetting_rate (Forget)."""
    reqs = ledger.get("requirements", [])
    if not reqs:
        return {
            "total_requirements": 0,
            "req_satisfaction_rate": 1.0,
            "per_turn_satisfaction_rate": 1.0,
            "forgetting_rate": 0.0,
        }

    # Determine all evaluated turns across requirements
    all_turns: set[int] = {0}
    for t in ledger.get("turns", []):
        all_turns.add(int(t["turn"]))
    for r in reqs:
        for tk in r.get("status_by_turn", {}).keys():
            all_turns.add(int(tk))
    sorted_turns = sorted(all_turns)
    final_turn = sorted_turns[-1]

    # 1. Overall final requirement satisfaction rate (Req)
    satisfied_final = 0
    for r in reqs:
        status_map: dict[str, str] = r.get("status_by_turn", {})
        if str(final_turn) in status_map:
            final_state = status_map[str(final_turn)]
        else:
            final_state = r.get("status", "pending")
        if final_state == "satisfied":
            satisfied_final += 1
    req_rate = satisfied_final / len(reqs)

    # 2. Per-turn satisfaction rate (Req_pt: fraction satisfied in the turn introduced)
    intro_satisfied = 0
    for r in reqs:
        t_intro = str(r.get("turn_introduced", 0))
        status_map = r.get("status_by_turn", {})
        state_at_intro = status_map.get(t_intro, r.get("status", "pending"))
        if state_at_intro == "satisfied":
            intro_satisfied += 1
    req_pt_rate = intro_satisfied / len(reqs)

    # 3. Forgetting rate (Forget: fraction of previously satisfied requirements that became unsatisfied at a later turn)
    previously_satisfied_count = 0
    forgotten_count = 0
    forgotten_ids: list[str] = []

    for r in reqs:
        status_map = r.get("status_by_turn", {})
        t_intro = int(r.get("turn_introduced", 0))
        relevant_turns = [t for t in sorted_turns if t >= t_intro and str(t) in status_map]
        if not relevant_turns:
            continue

        was_satisfied = False
        forgot_later = False
        for t in relevant_turns:
            st = status_map[str(t)]
            if st == "satisfied":
                was_satisfied = True
            elif was_satisfied and st != "satisfied":
                forgot_later = True

        # Only requirements that were satisfied prior to the final turn (or had a chance to be forgotten at a later turn)
        first_sat_turns = [t for t in relevant_turns if status_map[str(t)] == "satisfied"]
        if first_sat_turns and first_sat_turns[0] < final_turn:
            previously_satisfied_count += 1
            if forgot_later:
                forgotten_count += 1
                forgotten_ids.append(r["req_id"])

    forget_rate = (forgotten_count / previously_satisfied_count) if previously_satisfied_count > 0 else 0.0

    return {
        "figure_id": ledger.get("figure_id", ""),
        "figure_mode": ledger.get("figure_mode", "code_data_plot"),
        "final_turn": final_turn,
        "total_requirements": len(reqs),
        "satisfied_at_final_turn": satisfied_final,
        "satisfied_at_intro_turn": intro_satisfied,
        "previously_satisfied_eligible": previously_satisfied_count,
        "forgotten_count": forgotten_count,
        "forgotten_req_ids": forgotten_ids,
        "req_satisfaction_rate": round(req_rate, 4),
        "per_turn_satisfaction_rate": round(req_pt_rate, 4),
        "forgetting_rate": round(forget_rate, 4),
    }


def _sha256_file(path: Path) -> str:
    import hashlib
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _extract_manifest_quality(files: list[Path], manifest_path: str | Path | None = None) -> dict[str, Any]:
    """Read collisions_detected and budget_violations from an explicit or discovered .manifest.json file."""
    candidates: list[Path] = []
    if manifest_path:
        mp = Path(manifest_path)
        if not mp.is_file():
            raise FileNotFoundError(f"Manifest file not found: {mp}")
        candidates.append(mp)
    for f in files:
        if f.name.endswith(".manifest.json") or f.name == "figure_manifest.json":
            candidates.append(f)
        else:
            sidecar = f.with_name(f"{f.stem}.manifest.json")
            if sidecar.is_file():
                candidates.append(sidecar)

    for c in candidates:
        if c.is_file():
            try:
                data = json.loads(c.read_text(encoding="utf-8-sig"))
            except json.JSONDecodeError as exc:
                raise ValueError(f"Invalid manifest JSON in '{c}': {exc}") from exc
            if not isinstance(data, dict):
                raise ValueError(f"Expected JSON object in manifest '{c}', got {type(data).__name__}")
            return {
                "manifest_path": str(c.resolve()),
                "collisions_detected": int(data.get("collisions_detected", 0)),
                "budget_violations": list(data.get("budget_violations", [])),
                "passed": bool(data.get("passed", True)),
            }
    return {
        "manifest_path": None,
        "collisions_detected": 0,
        "budget_violations": [],
        "passed": True,
    }


def snapshot_turn(
    turn: int,
    files: list[str | Path],
    state_dir: str | Path,
    ledger_path: str | Path | None = None,
    manifest_path: str | Path | None = None,
) -> dict[str, Any]:
    """Snapshot plotting scripts, PDF/PNG outputs, and manifest JSON into <state-dir>/turn_<N>/ with SHA-256 digests."""
    import shutil
    from datetime import datetime, timezone

    state_root = Path(state_dir)
    turn_dir = state_root / f"turn_{turn}"
    turn_dir.mkdir(parents=True, exist_ok=True)

    resolved_files: list[Path] = []
    for raw in files:
        for part in (str(raw).split(",") if "," in str(raw) and not Path(raw).exists() else [str(raw)]):
            part_clean = part.strip()
            if part_clean:
                resolved_files.append(Path(part_clean))

    # Auto-include sidecar <stem>.manifest.json if present alongside a .pdf or .png
    seen_resolved: set[str] = {str(p.resolve()) for p in resolved_files if p.exists()}
    for p in list(resolved_files):
        if p.exists() and p.suffix.lower() in (".pdf", ".png"):
            sidecar = p.with_name(f"{p.stem}.manifest.json")
            if sidecar.is_file() and str(sidecar.resolve()) not in seen_resolved:
                resolved_files.append(sidecar)
                seen_resolved.add(str(sidecar.resolve()))

    records: list[dict[str, Any]] = []
    for idx, src in enumerate(resolved_files):
        if not src.is_file():
            raise FileNotFoundError(f"Cannot snapshot missing artifact: {src}")
        digest = _sha256_file(src)
        backup_name = f"{idx:02d}_{src.name}"
        dst = turn_dir / backup_name
        shutil.copy2(src, dst)
        if _sha256_file(dst) != digest:
            raise RuntimeError(f"Snapshot SHA-256 verification failed for {src} -> {dst}")
        records.append({
            "original_path": str(src.resolve()),
            "filename": src.name,
            "backup_path": str(dst.resolve()),
            "sha256": digest,
            "bytes": src.stat().st_size,
        })

    qual = _extract_manifest_quality(resolved_files, manifest_path=manifest_path)
    forget_rate = 0.0
    req_rate = 1.0
    if ledger_path:
        lp = Path(ledger_path)
        if not lp.is_file():
            raise FileNotFoundError(f"Ledger file not found: {lp}")
        try:
            ledger_data = json.loads(lp.read_text(encoding="utf-8-sig"))
        except json.JSONDecodeError as exc:
            raise ValueError(f"Invalid ledger JSON in '{lp}': {exc}") from exc
        if not isinstance(ledger_data, dict):
            raise ValueError(f"Expected JSON object in ledger '{lp}', got {type(ledger_data).__name__}")
        m = compute_metrics(ledger_data)
        forget_rate = float(m.get("forgetting_rate", 0.0))
        req_rate = float(m.get("req_satisfaction_rate", 1.0))

    meta: dict[str, Any] = {
        "turn": int(turn),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "state_dir": str(state_root.resolve()),
        "turn_dir": str(turn_dir.resolve()),
        "files": records,
        "collisions_detected": qual["collisions_detected"],
        "budget_violations": qual["budget_violations"],
        "budget_violations_count": len(qual["budget_violations"]),
        "forgetting_rate": forget_rate,
        "req_satisfaction_rate": req_rate,
    }
    (turn_dir / "snapshot_meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")

    index_path = state_root / "snapshots_index.json"
    index_data: dict[str, Any] = {"turns": {}}
    if index_path.is_file():
        try:
            loaded = json.loads(index_path.read_text(encoding="utf-8-sig"))
        except json.JSONDecodeError as exc:
            raise ValueError(f"Invalid JSON in '{index_path}': {exc}") from exc
        if not isinstance(loaded, dict) or not isinstance(loaded.get("turns"), dict):
            raise ValueError(f"Malformed snapshots index '{index_path}': expected object with 'turns' dict")
        index_data = loaded
    index_data["turns"][str(turn)] = meta
    index_path.write_text(json.dumps(index_data, indent=2, ensure_ascii=False), encoding="utf-8")
    return meta


def _load_all_snapshot_metas(state_root: Path) -> list[dict[str, Any]]:
    index_path = state_root / "snapshots_index.json"
    all_metas: dict[int, dict[str, Any]] = {}
    if index_path.is_file():
        try:
            index_data = json.loads(index_path.read_text(encoding="utf-8-sig"))
        except json.JSONDecodeError as exc:
            raise ValueError(f"Invalid JSON in '{index_path}': {exc}") from exc
        if not isinstance(index_data, dict):
            raise ValueError(f"Expected JSON object in '{index_path}', got {type(index_data).__name__}")
        for t_str, meta in (index_data.get("turns") or {}).items():
            if isinstance(meta, dict):
                all_metas[int(t_str)] = meta
    for td in sorted(state_root.glob("turn_*")):
        meta_file = td / "snapshot_meta.json"
        if meta_file.is_file():
            try:
                meta = json.loads(meta_file.read_text(encoding="utf-8-sig"))
            except json.JSONDecodeError as exc:
                raise ValueError(f"Invalid JSON in '{meta_file}': {exc}") from exc
            if not isinstance(meta, dict):
                raise ValueError(f"Expected JSON object in '{meta_file}', got {type(meta).__name__}")
            t_val = int(meta.get("turn", 0))
            all_metas.setdefault(t_val, meta)
    return [all_metas[k] for k in sorted(all_metas.keys())]


def _select_best_prior_turn(state_root: Path, exclude_turn: int | None = None) -> int:
    """Select the best prior snapshotted turn minimizing (forgetting_rate, collisions_detected, budget_violations_count, -turn)."""
    all_metas = _load_all_snapshot_metas(state_root)
    if not all_metas:
        raise FileNotFoundError(f"No prior turn snapshots found in {state_root}")
    if len(all_metas) == 1:
        return int(all_metas[0].get("turn", 1))

    effective_exclude = (
        exclude_turn
        if exclude_turn is not None
        else max(int(m.get("turn", 0)) for m in all_metas)
    )
    candidates = [m for m in all_metas if int(m.get("turn", 0)) < effective_exclude]
    if not candidates:
        candidates = list(all_metas)

    candidates.sort(
        key=lambda m: (
            float(m.get("forgetting_rate", 0.0)),
            int(m.get("collisions_detected", 0)),
            int(m.get("budget_violations_count", 0)),
            -float(m.get("req_satisfaction_rate", 1.0)),
            -int(m.get("turn", 0)),
        )
    )
    return int(candidates[0]["turn"])


def rollback_turn(to_turn: int | None, state_dir: str | Path, current_turn: int | None = None) -> dict[str, Any]:
    """Atomically restore snapshotted artifacts from <state-dir>/turn_<N>/ and verify SHA-256 integrity."""
    import os
    import shutil

    state_root = Path(state_dir)
    target_turn = int(to_turn) if to_turn is not None else _select_best_prior_turn(state_root, exclude_turn=current_turn)
    turn_dir = state_root / f"turn_{target_turn}"
    meta_file = turn_dir / "snapshot_meta.json"
    if not meta_file.is_file():
        raise FileNotFoundError(f"Snapshot metadata not found for turn {target_turn}: {meta_file}")

    meta = json.loads(meta_file.read_text(encoding="utf-8-sig"))
    restored: list[dict[str, Any]] = []
    for rec in meta.get("files", []):
        backup_path = Path(rec["backup_path"])
        orig_path = Path(rec["original_path"])
        expected_sha = str(rec["sha256"])
        if not backup_path.is_file():
            raise FileNotFoundError(f"Backup artifact missing during rollback: {backup_path}")
        backup_sha = _sha256_file(backup_path)
        if backup_sha != expected_sha:
            raise RuntimeError(
                f"Backup SHA-256 mismatch for {backup_path}: expected {expected_sha}, got {backup_sha}"
            )
        orig_path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = orig_path.with_name(f".{orig_path.name}.rollback_tmp")
        shutil.copy2(backup_path, tmp_path)
        os.replace(tmp_path, orig_path)
        restored_sha = _sha256_file(orig_path)
        if restored_sha != expected_sha:
            raise RuntimeError(
                f"Restored file SHA-256 mismatch for {orig_path}: expected {expected_sha}, got {restored_sha}"
            )
        restored.append({
            "original_path": str(orig_path),
            "sha256": restored_sha,
            "verified": True,
        })

    return {
        "rolled_back_to_turn": target_turn,
        "state_dir": str(state_root.resolve()),
        "restored_count": len(restored),
        "restored_files": restored,
        "verified_sha256": True,
    }


def check_regression_and_rollback(
    ledger: dict[str, Any],
    state_dir: str | Path,
    manifest_path: str | Path | None = None,
    to_turn: int | None = None,
) -> dict[str, Any]:
    """Detect Forget > 0, increased collisions_detected, or new budget_violations and auto-rollback to best prior turn."""
    state_root = Path(state_dir)
    metrics = compute_metrics(ledger)
    final_turn = int(metrics.get("final_turn", 0))
    all_metas = _load_all_snapshot_metas(state_root)
    max_snap_turn = max((int(m.get("turn", 0)) for m in all_metas), default=0)
    effective_current_turn = max(final_turn, max_snap_turn)

    prior_turn = to_turn
    if prior_turn is None:
        try:
            prior_turn = _select_best_prior_turn(
                state_root,
                exclude_turn=effective_current_turn if effective_current_turn > 0 else None,
            )
        except FileNotFoundError:
            prior_turn = None

    prior_meta: dict[str, Any] = {}
    if prior_turn is not None:
        pm_file = state_root / f"turn_{prior_turn}" / "snapshot_meta.json"
        if pm_file.is_file():
            prior_meta = json.loads(pm_file.read_text(encoding="utf-8-sig"))

    # Inspect current working files from prior_meta or explicit manifest_path
    tracked_files = [Path(r["original_path"]) for r in prior_meta.get("files", []) if "original_path" in r]
    curr_qual = _extract_manifest_quality(tracked_files, manifest_path=manifest_path)

    prev_collisions = int(prior_meta.get("collisions_detected", 0))
    curr_collisions = int(curr_qual.get("collisions_detected", 0))
    prev_violations = set(prior_meta.get("budget_violations", []))
    curr_violations = list(curr_qual.get("budget_violations", []))
    new_violations = [v for v in curr_violations if v not in prev_violations]

    reasons: list[str] = []
    if float(metrics.get("forgetting_rate", 0.0)) > 0.0 or int(metrics.get("forgotten_count", 0)) > 0:
        reasons.append(
            f"Forget={metrics['forgetting_rate']} (forgotten_req_ids={metrics.get('forgotten_req_ids', [])})"
        )
    if curr_collisions > prev_collisions:
        reasons.append(f"collisions_detected increased from {prev_collisions} to {curr_collisions}")
    if new_violations or len(curr_violations) > len(prev_violations):
        reasons.append(f"new budget_violations detected: {new_violations or curr_violations}")

    regression_detected = len(reasons) > 0
    rollback_report = None
    if regression_detected and prior_turn is not None:
        rollback_report = rollback_turn(to_turn=prior_turn, state_dir=state_root, current_turn=effective_current_turn)
        # Also restore requirement statuses in ledger to prior_turn
        for req in ledger.get("requirements", []):
            status_map = req.get("status_by_turn", {})
            if str(prior_turn) in status_map:
                req["status"] = status_map[str(prior_turn)]

    return {
        "regression_detected": regression_detected,
        "reasons": reasons,
        "prior_turn": prior_turn,
        "current_collisions_detected": curr_collisions,
        "prior_collisions_detected": prev_collisions,
        "current_budget_violations": curr_violations,
        "rollback": rollback_report,
    }


def _run_self_test() -> dict[str, Any]:
    """Run deterministic self-tests for snapshot-turn, rollback-turn, and --auto-rollback-on-regression."""
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        state_dir = tmp_dir / "pb_state"
        script_f = tmp_dir / "plot_fig1.py"
        pdf_f = tmp_dir / "fig1.pdf"
        png_f = tmp_dir / "fig1.png"
        manifest_f = tmp_dir / "fig1.manifest.json"
        ledger_f = tmp_dir / "ledger.json"

        # Turn 1: Clean figure state
        script_f.write_text("# Turn 1 clean script\nx = [1, 2, 3]\n", encoding="utf-8")
        pdf_f.write_bytes(b"%PDF-1.4\n% Turn 1 clean vector PDF\n")
        png_f.write_bytes(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x05\xdc\x00\x00\x03\x84\x08\x02\x00\x00\x00")
        manifest_f.write_text(
            json.dumps({"figure_id": "fig1", "collisions_detected": 0, "budget_violations": [], "passed": True}),
            encoding="utf-8",
        )

        ledger = init_ledger("fig1", figure_mode="code_data_plot")
        ledger = add_turn(ledger, 1, "Add panel badges (a) and (b)", category="Organization", severity="Communicative")
        ledger = update_status(
            ledger,
            1,
            {"R0_vector_fonttype42", "R0_no_embedded_caption", "R0_collision_free_labels", "R1_organization"},
        )
        ledger_f.write_text(json.dumps(ledger, indent=2), encoding="utf-8")

        snap1 = snapshot_turn(
            turn=1,
            files=[script_f, pdf_f, png_f, manifest_f],
            state_dir=state_dir,
            ledger_path=ledger_f,
            manifest_path=manifest_f,
        )
        t1_script_sha = _sha256_file(script_f)
        t1_pdf_sha = _sha256_file(pdf_f)
        assert snap1["turn"] == 1 and len(snap1["files"]) == 4

        # Turn 2: Mutate files with regression (Forget > 0 and collisions_detected = 2) and snapshot Turn 2
        script_f.write_text("# Turn 2 broken script with overlapping annotations\n", encoding="utf-8")
        pdf_f.write_bytes(b"%PDF-1.4\n% Turn 2 degraded PDF\n")
        manifest_f.write_text(
            json.dumps({
                "figure_id": "fig1",
                "collisions_detected": 2,
                "budget_violations": ["n_panels (5) exceeds max_panels (4)"],
                "passed": False,
            }),
            encoding="utf-8",
        )
        ledger = add_turn(ledger, 2, "Increase legend font size to 10pt", category="Visual_Representation", severity="Stylistic")
        # Forget R1_organization on Turn 2
        ledger = update_status(
            ledger,
            2,
            {"R0_vector_fonttype42", "R0_no_embedded_caption", "R2_visual_representation"},
        )
        ledger_f.write_text(json.dumps(ledger, indent=2), encoding="utf-8")
        snapshot_turn(
            turn=2,
            files=[script_f, pdf_f, png_f, manifest_f],
            state_dir=state_dir,
            ledger_path=ledger_f,
            manifest_path=manifest_f,
        )
        reg = check_regression_and_rollback(ledger, state_dir=state_dir, manifest_path=manifest_f)
        assert reg["regression_detected"] is True, f"Expected regression_detected=True, got {reg}"
        assert reg["rollback"] is not None and reg["rollback"]["rolled_back_to_turn"] == 1
        assert _sha256_file(script_f) == t1_script_sha, "Expected script_f SHA-256 to match Turn 1 after rollback"
        assert _sha256_file(pdf_f) == t1_pdf_sha, "Expected pdf_f SHA-256 to match Turn 1 after rollback"

        # Corrupted manifest/ledger JSON must fail loudly with ValueError
        bad_manifest = tmp_dir / "corrupt.manifest.json"
        bad_manifest.write_text("{corrupted json", encoding="utf-8")
        caught_bad_mf = False
        try:
            snapshot_turn(turn=3, files=[script_f], state_dir=state_dir, manifest_path=bad_manifest)
        except ValueError:
            caught_bad_mf = True
        assert caught_bad_mf, "Expected snapshot_turn to fail loudly on corrupted manifest JSON"

        bad_ledger = tmp_dir / "corrupt_ledger.json"
        bad_ledger.write_text("{corrupted ledger", encoding="utf-8")
        caught_bad_led = False
        try:
            snapshot_turn(turn=3, files=[script_f], state_dir=state_dir, ledger_path=bad_ledger)
        except ValueError:
            caught_bad_led = True
        assert caught_bad_led, "Expected snapshot_turn to fail loudly on corrupted ledger JSON"

    return {
        "passed": True,
        "tests_run": [
            "snapshot_turn_sha256",
            "rollback_turn_restore",
            "auto_rollback_on_forget_and_collision",
            "corrupted_json_fail_closed",
        ],
    }


def main() -> None:
    raw_argv = sys.argv[1:]
    subcmd = None
    if raw_argv and raw_argv[0] in ("snapshot-turn", "rollback-turn", "self-test"):
        subcmd = raw_argv[0]
        raw_argv = raw_argv[1:]

    parser = argparse.ArgumentParser(description="PaperBanana-Interact Multi-Turn Figure Critic & Ledger")
    parser.add_argument("--init", type=str, help="Initialize a new multi-turn ledger JSON file")
    parser.add_argument("--figure-id", type=str, default="Fig1", help="Figure identifier")
    parser.add_argument(
        "--figure-mode",
        type=str,
        default="code_data_plot",
        choices=sorted(FIGURE_MODES),
        help="Figure generation paradigm (code_data_plot or generative_conceptual)",
    )
    parser.add_argument("--add-turn", type=str, help="Path to ledger JSON to append a user turn")
    parser.add_argument("--turn", type=int, default=1, help="Turn number")
    parser.add_argument("--request", type=str, help="User refinement request")
    parser.add_argument("--category", type=str, default="Visual_Representation", choices=sorted(CATEGORIES))
    parser.add_argument("--severity", type=str, default="Communicative", choices=sorted(SEVERITIES))
    parser.add_argument("--summary", type=str, default="", help="Compact summary of previous diagram state")
    parser.add_argument("--depiction", type=str, default="", help="Diagram memory: overall depiction")
    parser.add_argument("--delta", type=str, default="", help="Diagram memory: delta from previous turn")
    parser.add_argument("--preserve", type=str, default="", help="Diagram memory: accepted elements to preserve")
    parser.add_argument("--target-location", type=str, default="", help="User turn memory: target location")
    parser.add_argument("--visual-defect", type=str, default="", help="User turn memory: visual defect")
    parser.add_argument("--required-fix", type=str, default="", help="User turn memory: required fix")
    parser.add_argument("--critique-template", type=str, help="Print required Multi-Objective Critic JSON schema for ledger")
    parser.add_argument("--verify-critique", type=str, help="Ledger JSON path to validate against --critique-json")
    parser.add_argument("--critique-json", type=str, help="Critique JSON file path")
    parser.add_argument("--tau", type=int, default=1, help="Intra-turn refinement iteration index (default: 1)")
    parser.add_argument("--allow-negations", action="store_true", help="Downgrade negative phrases in revised_description to warnings")
    parser.add_argument("--allow-label-compression", action="store_true", help="Allow shortening or omitting quoted labels from accepted_elements_to_preserve")
    parser.add_argument("--update-status", type=str, help="Path to ledger JSON to update requirement statuses at --turn")
    parser.add_argument("--satisfied", type=str, default="", help="Comma-separated requirement IDs satisfied at --turn")
    parser.add_argument("--metrics", type=str, help="Compute Req, Req_pt, and Forget metrics for ledger JSON")
    parser.add_argument("--snapshot-turn", action="store_true", help="Snapshot turn artifacts into --state-dir")
    parser.add_argument("--rollback-turn", action="store_true", help="Rollback turn artifacts from --state-dir")
    parser.add_argument("--to-turn", type=int, default=None, help="Target turn number to restore during rollback-turn")
    parser.add_argument("--files", nargs="+", default=[], help="Files to snapshot (script, .pdf, .png, .manifest.json)")
    parser.add_argument("--state-dir", type=str, default=".paperbanana_snapshots", help="Directory for turn snapshots")
    parser.add_argument("--ledger", type=str, default=None, help="Optional ledger JSON path for snapshot-turn")
    parser.add_argument("--manifest", type=str, default=None, help="Optional figure manifest JSON path for regression check")
    parser.add_argument(
        "--auto-rollback-on-regression",
        action="store_true",
        help="Automatically restore best prior turn if Forget > 0, collisions_detected increases, or new budget_violations occur",
    )
    parser.add_argument("--self-test", action="store_true", help="Run built-in self-tests for snapshot and rollback")
    args = parser.parse_args(raw_argv)

    if subcmd == "self-test" or args.self_test:
        print(json.dumps(_run_self_test(), indent=2))
        return

    if subcmd == "snapshot-turn" or args.snapshot_turn:
        if not args.files:
            raise SystemExit("snapshot-turn requires --files <file1> [<file2> ...]")
        meta = snapshot_turn(
            turn=args.turn,
            files=args.files,
            state_dir=args.state_dir,
            ledger_path=args.ledger,
            manifest_path=args.manifest,
        )
        print(json.dumps(meta, indent=2, ensure_ascii=False))
        return

    if subcmd == "rollback-turn" or args.rollback_turn:
        rep = rollback_turn(to_turn=args.to_turn, state_dir=args.state_dir)
        print(json.dumps(rep, indent=2, ensure_ascii=False))
        return

    if args.init:
        p = Path(args.init)
        p.parent.mkdir(parents=True, exist_ok=True)
        ledger = init_ledger(args.figure_id, figure_mode=args.figure_mode)
        p.write_text(json.dumps(ledger, indent=2, ensure_ascii=False), encoding="utf-8")
        print(
            json.dumps(
                {
                    "initialized": str(p),
                    "figure_id": args.figure_id,
                    "figure_mode": args.figure_mode,
                    "total_reqs": len(ledger["requirements"]),
                },
                indent=2,
            )
        )
        return

    if args.add_turn:
        p = Path(args.add_turn)
        ledger = json.loads(p.read_text(encoding="utf-8-sig"))
        ledger = add_turn(
            ledger,
            args.turn,
            args.request or "",
            args.category,
            args.severity,
            diagram_summary=args.summary,
            depiction=args.depiction,
            delta_from_previous=args.delta,
            accepted_elements_to_preserve=args.preserve,
            target_location=args.target_location,
            visual_defect=args.visual_defect,
            required_fix=args.required_fix,
        )
        p.write_text(json.dumps(ledger, indent=2, ensure_ascii=False), encoding="utf-8")
        print(json.dumps({"updated": str(p), "turn": args.turn, "total_reqs": len(ledger["requirements"])}, indent=2))
        return

    if args.critique_template:
        p = Path(args.critique_template)
        ledger = json.loads(p.read_text(encoding="utf-8-sig"))
        print(json.dumps(build_critique_schema(ledger, tau=args.tau), indent=2, ensure_ascii=False))
        return

    if args.verify_critique and args.critique_json:
        ledger_path = Path(args.verify_critique)
        ledger = json.loads(ledger_path.read_text(encoding="utf-8-sig"))
        critique = json.loads(Path(args.critique_json).read_text(encoding="utf-8-sig"))
        report = verify_critique(
            ledger,
            critique,
            tau=args.tau,
            allow_negations=args.allow_negations,
            allow_label_compression=args.allow_label_compression,
        )
        if args.auto_rollback_on_regression:
            reg = check_regression_and_rollback(
                ledger, state_dir=args.state_dir, manifest_path=args.manifest, to_turn=args.to_turn
            )
            report["regression_check"] = reg
            if reg["regression_detected"]:
                ledger_path.write_text(json.dumps(ledger, indent=2, ensure_ascii=False), encoding="utf-8")
        print(json.dumps(report, indent=2, ensure_ascii=False))
        if not report["passed"]:
            sys.exit(1)
        return

    if args.update_status:
        p = Path(args.update_status)
        ledger = json.loads(p.read_text(encoding="utf-8-sig"))
        sat_set = {s.strip() for s in args.satisfied.split(",") if s.strip()}
        ledger = update_status(ledger, args.turn, sat_set)
        out_payload: dict[str, Any] = {
            "updated_status": str(p),
            "turn": args.turn,
            "satisfied_count": len(sat_set),
        }
        if args.auto_rollback_on_regression:
            reg = check_regression_and_rollback(
                ledger, state_dir=args.state_dir, manifest_path=args.manifest, to_turn=args.to_turn
            )
            out_payload["regression_check"] = reg
        p.write_text(json.dumps(ledger, indent=2, ensure_ascii=False), encoding="utf-8")
        print(json.dumps(out_payload, indent=2, ensure_ascii=False))
        return

    if args.metrics:
        p = Path(args.metrics)
        ledger = json.loads(p.read_text(encoding="utf-8-sig"))
        metrics_out = compute_metrics(ledger)
        if args.auto_rollback_on_regression:
            reg = check_regression_and_rollback(
                ledger, state_dir=args.state_dir, manifest_path=args.manifest, to_turn=args.to_turn
            )
            metrics_out["regression_check"] = reg
            if reg["regression_detected"]:
                p.write_text(json.dumps(ledger, indent=2, ensure_ascii=False), encoding="utf-8")
        print(json.dumps(metrics_out, indent=2, ensure_ascii=False))
        return

    if args.auto_rollback_on_regression:
        if args.ledger:
            lp = Path(args.ledger)
            if not lp.is_file():
                raise FileNotFoundError(f"Ledger file not found: {lp}")
            ledger_data = json.loads(lp.read_text(encoding="utf-8-sig"))
        else:
            ledger_data = init_ledger(args.figure_id, figure_mode=args.figure_mode)
        reg = check_regression_and_rollback(
            ledger_data, state_dir=args.state_dir, manifest_path=args.manifest, to_turn=args.to_turn
        )
        if args.ledger and reg["regression_detected"]:
            Path(args.ledger).write_text(json.dumps(ledger_data, indent=2, ensure_ascii=False), encoding="utf-8")
        print(json.dumps(reg, indent=2, ensure_ascii=False))
        return

    parser.print_help()


if __name__ == "__main__":
    main()
