from agents.evaluator_agent import compute_deterministic_metrics
from agents.fallbacks import fallback_rewrite
from base_topics import BASE_TOPICS


def test_miniskill_mistakes_and_smart_video_jump():
    json_topic = next(t for t in BASE_TOPICS if t["id"] == "json")

    raw_test_data = {
        "quizzes": [
            {
                "_id": "q-json-syntax",
                "topicId": "json",
                "question": "In valid JSON, how must object keys be formatted?",
                "ans": 2,
                "timeRequiredSeconds": 45,
                "metadata": {
                    "kind": "quiz",
                    "miniSkillId": "json.syntax",
                    "optionMistakes": {
                        "0": "used_single_quotes_for_json_keys",
                    },
                },
            },
            {
                "_id": "q-json-validation",
                "topicId": "json",
                "question": "Which JSON practice prevents this runtime failure?",
                "ans": 0,
                "timeRequiredSeconds": 75,
                "metadata": {
                    "kind": "scenario",
                    "miniSkillId": "json.validation",
                    "optionMistakes": {},
                },
            },
        ],
        "attempts": [
            {
                "questionId": "q-json-syntax",
                "answered": 0,  # wrong -> used_single_quotes_for_json_keys
                "time_taken": 30,
            },
            {
                "questionId": "q-json-validation",
                "answered": 0,  # right
                "time_taken": 40,
            },
        ],
        "feedback": [],
    }

    metrics = compute_deterministic_metrics(raw_test_data, [json_topic])
    assert len(metrics) == 1
    m = metrics[0]

    assert m["weakMiniSkills"] == ["json.syntax"], m
    assert m["strongMiniSkills"] == ["json.validation"], m
    assert m["mistakesHit"] == ["used_single_quotes_for_json_keys"], m
    # Chapter for json.syntax is at 02:15 (135 seconds)
    assert m["recommendedVideoSeconds"] == 135, m
    assert "Valid JSON syntax" in m["recommendedVideoLabel"], m

    diagnosis = {
        "topicId": "json",
        "recommendedLayer": "L1",
        "rewriteDirective": {
            "action": "simplify_scaffolding",
            "reason": "Missed JSON key syntax.",
            "instructions": "Show double-quoted keys clearly.",
        },
    }
    rewritten = fallback_rewrite(json_topic, diagnosis, m)
    leads = [c.lead for c in rewritten.concepts]
    assert any("Simplified Focus" in lead and "Key-Value" in lead for lead in leads), leads
    assert any("(Strong ✓)" in lead and "Schema Validation" in lead for lead in leads), leads
    assert "used single quotes for json keys" in rewritten.adaptationNote, rewritten.adaptationNote


if __name__ == "__main__":
    test_miniskill_mistakes_and_smart_video_jump()
    print("Step 2 mini-skill & smart video jump test passed!")
