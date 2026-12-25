from base_topics import BASE_TOPICS
from dna_manager import build_user_dna
from roadmap_manager import apply_roadmap_delta, build_roadmap_v1


def test_user_dna_evolves_across_evaluations():
    # Evaluation 1: missed json scenario with high sureness
    m1 = [
        {
            "topicId": "json", "currentLayer": "L1", "baseLayer": "L2",
            "skillScore": 0.45, "trustLevel": 0.50,
            "quizCorrect": 1, "quizTotal": 1, "scenarioCorrect": 0, "scenarioTotal": 1,
            "avgPaceRatio": 0.70, "userFeedback": "Right",
            "mistakesHit": ["skipped_parsing_and_validation"],
            "questions": [
                {"attempted": True, "isCorrect": True, "sureness": "high"},
                {"attempted": True, "isCorrect": False, "sureness": "high"},
            ],
        }
    ]
    dna1 = build_user_dna("u1", "agentic-ai-foundations", m1, {"topics": [{"topicId": "json", "recommendedLayer": "L2"}]})
    assert dna1["dnaVersion"] == 1
    assert dna1["mentalAbility"]["surenessProfile"] == "overconfident"
    assert dna1["learningStyle"]["bestFormat"] == "code_walkthrough"

    # Evaluation 2: aced prompting -> json skill is preserved, dnaVersion -> 2, avgScore smoothly blended
    m2 = [
        {
            "topicId": "prompting", "currentLayer": "L3", "baseLayer": "L4",
            "skillScore": 1.0, "trustLevel": 0.50,
            "quizCorrect": 1, "quizTotal": 1, "scenarioCorrect": 1, "scenarioTotal": 1,
            "avgPaceRatio": 0.55, "userFeedback": "Too easy", "mistakesHit": [],
            "questions": [{"attempted": True, "isCorrect": True, "sureness": "high"}],
        }
    ]
    dna2 = build_user_dna(
        "u1", "agentic-ai-foundations", m2,
        {"topics": [{"topicId": "prompting", "recommendedLayer": "L4"}]},
        prev_dna=dna1,
    )
    assert dna2["dnaVersion"] == 2
    assert "json" in dna2["technicalAbility"]["skills"]
    assert "prompting" in dna2["completedTopicIds"]
    # EMA blend: 0.6 * 0.45 + 0.4 * 1.0 = 0.67
    assert dna2["mentalAbility"]["avgScore"] == 0.67, dna2


def test_calm_roadmap_deltas():
    v1 = build_roadmap_v1("agentic-ai-foundations", BASE_TOPICS)

    # 1. Steady good progress -> 0 mutations, stays v1, all 4 core topics kept
    steady_dna = {
        "completedTopicIds": ["prompting"],
        "technicalAbility": {"skills": {"prompting": {"layer": "L3", "trustLevel": 0.5}}},
    }
    r_steady = apply_roadmap_delta(
        "agentic-ai-foundations", BASE_TOPICS,
        {"suggestedPath": "project_first", "topics": [{"topicId": "prompting", "recommendedLayer": "L3", "rewriteDirective": {"action": "keep"}}]},
        steady_dna, prev_roadmap=v1,
    )
    assert r_steady["version"] == 1
    assert len(r_steady["nodes"]) == len(BASE_TOPICS)

    # 2. Negative trigger (json L0, trust >= 0.50) -> v2 with +1 Repair node, all 4 core topics kept
    weak_dna = {
        "completedTopicIds": ["prompting"],
        "technicalAbility": {"skills": {"json": {"layer": "L0", "trustLevel": 0.5}}},
    }
    r_repair = apply_roadmap_delta(
        "agentic-ai-foundations", BASE_TOPICS,
        {"suggestedPath": "guided_foundation", "topics": [{"topicId": "json", "recommendedLayer": "L0", "rewriteDirective": {"action": "simplify_scaffolding", "reason": "Missed basics."}}]},
        weak_dna, prev_roadmap=v1,
    )
    assert r_repair["version"] == 2
    assert len(r_repair["nodes"]) == len(BASE_TOPICS) + 1
    assert any(n["status"] == "repair" for n in r_repair["nodes"])

    # 3. Positive trigger (L4 + raise_challenge) -> unlocks optional Bonus, NEVER skips core topics
    fast_dna = {
        "completedTopicIds": ["prompting"],
        "technicalAbility": {"skills": {"prompting": {"layer": "L4", "trustLevel": 0.5}}},
    }
    r_bonus = apply_roadmap_delta(
        "agentic-ai-foundations", BASE_TOPICS,
        {"suggestedPath": "fast_track", "topics": [{"topicId": "prompting", "recommendedLayer": "L4", "rewriteDirective": {"action": "raise_challenge"}}]},
        fast_dna, prev_roadmap=v1,
    )
    assert r_bonus["version"] == 2
    assert len(r_bonus["nodes"]) == len(BASE_TOPICS) + 1
    assert r_bonus["nodes"][-1]["status"] == "bonus"
    assert len(r_bonus["skippedNodes"]) == 0


if __name__ == "__main__":
    test_user_dna_evolves_across_evaluations()
    test_calm_roadmap_deltas()
    print("All evolving User DNA & calm roadmap tests passed!")
