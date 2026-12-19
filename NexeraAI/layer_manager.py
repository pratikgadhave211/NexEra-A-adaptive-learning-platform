from typing import Any, Literal

LayerType = Literal["L0", "L1", "L2", "L3", "L4"]

LAYER_ORDER: list[LayerType] = ["L0", "L1", "L2", "L3", "L4"]

LAYER_LABELS: dict[str, str] = {
    "L0": "L0 · Prerequisite Recovery",
    "L1": "L1 · Foundation Learning",
    "L2": "L2 · Guided Practice",
    "L3": "L3 · Independent Application",
    "L4": "L4 · Mastery & Transfer",
}


def _layer_index(layer: str) -> int:
    if layer in LAYER_ORDER:
        return LAYER_ORDER.index(layer)  # type: ignore[arg-type]
    return 1  # Default to L1 if unknown


def _index_to_layer(idx: int) -> LayerType:
    clamped = max(0, min(len(LAYER_ORDER) - 1, idx))
    return LAYER_ORDER[clamped]


def calculate_base_layer(metric: dict[str, Any]) -> dict[str, Any]:
    """
    Deterministically calculate skillScore, trustLevel, and baseLayer (L0-L4)
    from a topic's measured quiz/scenario accuracy, pace, and learner feedback.
    """
    current_layer: str = metric.get("currentLayer", "L1")
    current_idx = _layer_index(current_layer)

    quiz_total = int(metric.get("quizTotal", 0))
    quiz_correct = int(metric.get("quizCorrect", 0))
    scenario_total = int(metric.get("scenarioTotal", 0))
    scenario_correct = int(metric.get("scenarioCorrect", 0))
    total_attempted = quiz_total + scenario_total

    user_feedback = metric.get("userFeedback")
    user_note = (metric.get("userNote") or "").strip()
    pace_ratio = metric.get("avgPaceRatio")

    if total_attempted == 0:
        return {
            "skillScore": None,
            "trustLevel": 0.0,
            "baseLayer": _index_to_layer(current_idx),
            "baseLayerLabel": LAYER_LABELS[_index_to_layer(current_idx)],
            "baseReason": "No test attempts recorded yet; keeping current layer.",
        }

    # 1. Weighted accuracy: Scenario (applied) counts slightly more than Quiz (conceptual)
    if quiz_total > 0 and scenario_total > 0:
        quiz_acc = quiz_correct / quiz_total
        scenario_acc = scenario_correct / scenario_total
        accuracy = 0.45 * quiz_acc + 0.55 * scenario_acc
    elif scenario_total > 0:
        accuracy = scenario_correct / scenario_total
    else:
        accuracy = quiz_correct / quiz_total

    # 2. Small pace adjustment (reward fast+accurate, gently flag very slow)
    pace_bonus = 0.0
    if pace_ratio is not None:
        if pace_ratio < 0.65 and accuracy >= 0.8:
            pace_bonus = 0.08
        elif pace_ratio > 1.2:
            pace_bonus = -0.05

    skill_score = round(max(0.0, min(1.0, accuracy + pace_bonus)), 2)

    # 3. Trust level grows with number of attempted questions (4+ questions = full trust)
    trust_level = round(min(1.0, total_attempted / 4.0), 2)

    # 4. Map skill_score to a raw target layer (L0-L4)
    both_failed = (
        quiz_total > 0
        and scenario_total > 0
        and quiz_correct == 0
        and scenario_correct == 0
    )
    if skill_score < 0.30 and both_failed:
        target_idx = 0  # L0
    elif skill_score < 0.50:
        target_idx = 1  # L1
    elif skill_score < 0.72:
        target_idx = 2  # L2
    elif skill_score < 0.90:
        target_idx = 3  # L3
    else:
        is_fast_or_easy = user_feedback == "Too easy" or (
            pace_ratio is not None and pace_ratio < 0.65
        )
        target_idx = 4 if is_fast_or_easy else 3

    # 5. Fairness Guardrail:
    # - Never demote when trust_level < 0.50 unless learner explicitly asked for help
    # - Never move more than +/-1 step per checkpoint (except dropping to L0 when both failed with trust >= 0.50)
    explicit_help_requested = user_feedback == "Too hard" or bool(user_note)
    reason = f"Skill score {skill_score:.2f} (trust {trust_level:.2f})."

    if target_idx < current_idx:
        if trust_level < 0.50 and not explicit_help_requested:
            final_idx = current_idx
            reason = (
                f"Fairness guardrail: kept {current_layer} because trust is low "
                f"({trust_level:.2f}) from only {total_attempted} question(s)."
            )
        elif target_idx == 0 and both_failed and trust_level >= 0.50:
            final_idx = 0
            reason = (
                "Both conceptual quiz and applied scenario missed; "
                "routing to L0 prerequisite recovery."
            )
        else:
            final_idx = max(current_idx - 1, target_idx)
    elif target_idx > current_idx:
        if trust_level < 0.50 and user_feedback != "Too easy":
            final_idx = current_idx
            reason = (
                f"Kept {current_layer} until more evidence is collected "
                f"(trust {trust_level:.2f})."
            )
        else:
            final_idx = min(current_idx + 1, target_idx)
    else:
        final_idx = current_idx

    base_layer = _index_to_layer(final_idx)
    return {
        "skillScore": skill_score,
        "trustLevel": trust_level,
        "baseLayer": base_layer,
        "baseLayerLabel": LAYER_LABELS[base_layer],
        "baseReason": reason,
    }


def apply_llm_delta(
    base_layer: str,
    current_layer: str,
    delta: int,
    trust_level: float,
    user_feedback: str | None = None,
    user_note: str = "",
) -> dict[str, Any]:
    """
    Apply a bounded (-1, 0, +1) adjustment proposed by the Evaluator LLM
    on top of base_layer, enforcing the Fairness Guardrail and step limits.
    """
    clamped_delta = max(-1, min(1, int(delta or 0)))
    base_idx = _layer_index(base_layer)
    current_idx = _layer_index(current_layer)
    explicit_help = user_feedback == "Too hard" or bool((user_note or "").strip())

    applied_delta = 0
    guardrail_note = ""

    if clamped_delta == -1:
        if trust_level >= 0.50 or explicit_help:
            applied_delta = -1
        else:
            guardrail_note = (
                "Blocked -1 delta: low evidence trust and no explicit difficulty feedback."
            )
    elif clamped_delta == 1:
        if trust_level >= 0.50 and user_feedback != "Too hard":
            applied_delta = 1
        else:
            guardrail_note = (
                "Blocked +1 delta: insufficient trust or learner marked topic 'Too hard'."
            )

    candidate_idx = base_idx + applied_delta

    # Keep total movement within +/-1 of current_layer unless base_layer already routed to L0
    if base_idx != 0:
        min_allowed = max(0, current_idx - 1)
        max_allowed = min(len(LAYER_ORDER) - 1, current_idx + 1)
        if candidate_idx < min_allowed or candidate_idx > max_allowed:
            candidate_idx = max(min_allowed, min(max_allowed, candidate_idx))
            guardrail_note = (
                "Clamped final layer to stay within 1 step of current layer."
            )

    final_layer = _index_to_layer(candidate_idx)
    return {
        "finalLayer": final_layer,
        "finalLayerLabel": LAYER_LABELS[final_layer],
        "deltaApplied": final_layer != base_layer,
        "guardrailNote": guardrail_note,
    }
