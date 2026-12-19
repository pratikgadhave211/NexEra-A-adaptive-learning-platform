from layer_manager import apply_llm_delta, calculate_base_layer


def test_fairness_guardrail_blocks_demotion_on_single_question():
    """1 wrong question (low trust = 0.25) should NOT demote a learner without explicit feedback."""
    res = calculate_base_layer(
        {
            "currentLayer": "L3",
            "quizCorrect": 0,
            "quizTotal": 1,
            "scenarioCorrect": 0,
            "scenarioTotal": 0,
            "avgPaceRatio": 0.8,
            "userFeedback": None,
            "userNote": "",
        }
    )
    assert res["trustLevel"] == 0.25
    assert res["baseLayer"] == "L3", f"Expected L3, got {res}"


def test_quiz_right_scenario_wrong_lands_on_L2_guided_practice():
    """Quiz right + Scenario wrong at L2 stays at L2 (or moves cleanly to L2 from L3)."""
    res = calculate_base_layer(
        {
            "currentLayer": "L3",
            "quizCorrect": 1,
            "quizTotal": 1,
            "scenarioCorrect": 0,
            "scenarioTotal": 1,
            "avgPaceRatio": 0.75,
            "userFeedback": "Right",
            "userNote": "",
        }
    )
    assert res["trustLevel"] == 0.50
    assert res["skillScore"] == 0.45
    assert res["baseLayer"] == "L2", f"Expected L2 (clamped 1 step from L3), got {res}"


def test_strong_score_and_too_easy_promotes_to_L4():
    """Strong accuracy + 'Too easy' promotes L3 -> L4."""
    res = calculate_base_layer(
        {
            "currentLayer": "L3",
            "quizCorrect": 2,
            "quizTotal": 2,
            "scenarioCorrect": 1,
            "scenarioTotal": 1,
            "avgPaceRatio": 0.55,
            "userFeedback": "Too easy",
            "userNote": "",
        }
    )
    assert res["skillScore"] == 1.0
    assert res["baseLayer"] == "L4", f"Expected L4, got {res}"


def test_both_failed_with_trust_routes_to_L0():
    """Both quiz and scenario completely failed with trust >= 0.50 routes to L0 recovery."""
    res = calculate_base_layer(
        {
            "currentLayer": "L2",
            "quizCorrect": 0,
            "quizTotal": 1,
            "scenarioCorrect": 0,
            "scenarioTotal": 1,
            "avgPaceRatio": 1.1,
            "userFeedback": "Too hard",
            "userNote": "",
        }
    )
    assert res["baseLayer"] == "L0", f"Expected L0, got {res}"


def test_llm_delta_allowed_when_learner_leaves_confusion_note():
    """LLM proposing -1 is allowed even at low trust if the learner asked for help."""
    locked = apply_llm_delta(
        base_layer="L2",
        current_layer="L2",
        delta=-1,
        trust_level=0.25,
        user_feedback="Right",
        user_note="I forgot how nested JSON arrays work.",
    )
    assert locked["finalLayer"] == "L1", f"Expected L1, got {locked}"
    assert locked["deltaApplied"] is True


def test_llm_delta_blocked_on_low_trust_without_feedback():
    """LLM proposing -1 is blocked when trust is low and learner did not report difficulty."""
    locked = apply_llm_delta(
        base_layer="L2",
        current_layer="L2",
        delta=-1,
        trust_level=0.25,
        user_feedback="Right",
        user_note="",
    )
    assert locked["finalLayer"] == "L2", f"Expected L2, got {locked}"
    assert locked["deltaApplied"] is False
    assert locked["guardrailNote"] != ""


if __name__ == "__main__":
    test_fairness_guardrail_blocks_demotion_on_single_question()
    test_quiz_right_scenario_wrong_lands_on_L2_guided_practice()
    test_strong_score_and_too_easy_promotes_to_L4()
    test_both_failed_with_trust_routes_to_L0()
    test_llm_delta_allowed_when_learner_leaves_confusion_note()
    test_llm_delta_blocked_on_low_trust_without_feedback()
    print("All 6 layer_manager tests passed!")
