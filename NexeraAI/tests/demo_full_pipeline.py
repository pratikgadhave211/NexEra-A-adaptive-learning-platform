import json
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from base_topics import BASE_TOPICS
from graph import build_nexera_graph
from roadmap_manager import build_roadmap_v1


DEMO_RAW_TEST_DATA = {
    "quizzes": [
        {
            "_id": "q-prompt-1", "topicId": "prompting", "ans": 1, "timeRequiredSeconds": 45,
            "question": "Which prompting technique provides 2-3 input/output pairs for consistent tone?",
            "metadata": {"kind": "quiz", "miniSkillId": "prompting.few_shot", "optionMistakes": {}},
        },
        {
            "_id": "q-prompt-2", "topicId": "prompting", "ans": 1, "timeRequiredSeconds": 75,
            "question": "What should you add to bound output length reliably?",
            "metadata": {"kind": "scenario", "miniSkillId": "prompting.constraints", "optionMistakes": {}},
        },
        {
            "_id": "q-json-1", "topicId": "json", "ans": 2, "timeRequiredSeconds": 45,
            "question": "In valid JSON, how must object keys be formatted?",
            "metadata": {"kind": "quiz", "miniSkillId": "json.syntax", "optionMistakes": {"0": "used_single_quotes_for_json_keys"}},
        },
        {
            "_id": "q-json-2", "topicId": "json", "ans": 0, "timeRequiredSeconds": 75,
            "question": "Which JSON practice prevents runtime type crashes from AI payloads?",
            "metadata": {
                "kind": "scenario", "miniSkillId": "json.validation",
                "optionMistakes": {"2": "skipped_parsing_and_validation"},
            },
        },
    ],
    "attempts": [
        {"questionId": "q-prompt-1", "answered": 1, "time_taken": 20, "sureness": "high"},
        {"questionId": "q-prompt-2", "answered": 1, "time_taken": 35, "sureness": "high"},
        {"questionId": "q-json-1", "answered": 2, "time_taken": 25, "sureness": "high"},
        {"questionId": "q-json-2", "answered": 2, "time_taken": 60, "sureness": "high"},  # wrong + high sureness!
    ],
    "feedback": [
        {"topicId": "prompting", "feedback": "Too easy", "note": ""},
        {"topicId": "json", "feedback": "Too hard", "note": "I keep forgetting to validate AI JSON types before using them"},
    ],
    "dislikedVideoIds": [],
}


if __name__ == "__main__":
    demo_graph = build_nexera_graph(include_db=False)
    t0 = time.time()
    result = demo_graph.invoke({
        "user_id": "demo-user",
        "course_id": "agentic-ai-foundations",
        "raw_test_data": DEMO_RAW_TEST_DATA,
        "current_topics": BASE_TOPICS,
        "prev_dna": None,
        "prev_roadmap": build_roadmap_v1("agentic-ai-foundations", BASE_TOPICS),
        "a2a_messages": [],
        "errors": [],
    })
    elapsed = round(time.time() - t0, 2)

    print(f"\n================ FULL PIPELINE DEMO ({elapsed}s) ================")
    print("LLM Mode:", result.get("llm_mode"), "| Model:", result.get("llm_model"))
    print("Errors:", result.get("errors"))

    ev = result.get("evaluator_output", {})
    print("\n--- 1. EVALUATOR JUDGMENT ---")
    print("Strong:", ev.get("strongTopics"), "| Weak:", ev.get("weakTopics"), "| Path:", ev.get("suggestedPath"))
    print("Overall Judgment:", json.dumps(ev.get("overallJudgment"), indent=2))
    print("Content Brief:", json.dumps(ev.get("contentBrief"), indent=2))
    print("Video Brief:", json.dumps(ev.get("videoBrief"), indent=2))
    print("Roadmap Hint:", json.dumps(ev.get("roadmapHint"), indent=2))

    dna = result.get("user_dna", {})
    print("\n--- 2. EVOLVING USER DNA (v" + str(dna.get("dnaVersion")) + ") ---")
    print("Completed:", dna.get("completedTopicIds"))
    print("Mental:", json.dumps(dna.get("mentalAbility"), indent=2))
    print("Verdict:", json.dumps(dna.get("verdict"), indent=2))

    print("\n--- 3. ADAPTED TOPICS (CONTENT + VIDEO MERGED) ---")
    for t in result.get("adapted_topics", []):
        vid = t.get("recommendedVideo") or {}
        print(f"• {t['id']} (v{t['version']}, {t['layer']}): {t.get('adaptationNote')}")
        print(f"  Concepts: {[c['lead'] for c in t.get('concepts', [])]}")
        if vid:
            print(f"  Video: {vid.get('title')} ({vid.get('durationText')}) -> {vid.get('url')}")
            print(f"  Video Reason: {vid.get('reason')}")

    rm = result.get("roadmap", {})
    print(f"\n--- 4. ROADMAP (v{rm.get('version')}) ---")
    print("Summary:", rm.get("changeSummary"))
    for n in rm.get("nodes", []):
        print(f"  {n['step']}. [{n['status']}] {n['shortTitle']} ({n['layer']}, {n['duration']}) - {n['reason']}")

    print("\n--- 5. VALIDATOR VERDICT & A2A TRACE ---")
    print(json.dumps(result.get("validation_verdict"), indent=2))
    for msg in result.get("a2a_messages", []):
        print(f"  [{msg['sender']} -> {msg['recipient']}] ({msg['intent']}) {msg['summary']}")

    # --- 6. EXPECTED vs ACTUAL TEST CASE COMPARISON ---
    adapted_by_id = {t["id"]: t for t in result.get("adapted_topics", [])}
    json_topic = adapted_by_id.get("json", {})
    json_video = json_topic.get("recommendedVideo") or {}
    api_topic = adapted_by_id.get("api-basics", {})
    roadmap_nodes = rm.get("nodes", [])
    core_ids_present = {n["topicId"] for n in roadmap_nodes if n.get("isCore")}

    checks = [
        ("Evaluator strongTopics == ['prompting']", ["prompting"], ev.get("strongTopics"), ev.get("strongTopics") == ["prompting"]),
        ("Evaluator weakTopics == ['json']", ["json"], ev.get("weakTopics"), ev.get("weakTopics") == ["json"]),
        ("VideoBrief targets valid topic 'json'", ["json"], ev.get("videoBrief", {}).get("targetTopicIds"), "json" in (ev.get("videoBrief", {}).get("targetTopicIds") or [])),
        ("User DNA detects overconfident (misses=1)", "overconfident", dna.get("mentalAbility", {}).get("surenessProfile"), dna.get("mentalAbility", {}).get("surenessProfile") == "overconfident" and dna.get("mentalAbility", {}).get("overconfidentMisses") == 1),
        ("Completed topic 'prompting' frozen (not rewritten)", False, "prompting" in adapted_by_id, "prompting" not in adapted_by_id),
        ("Weak topic 'json' rewritten to v2 (L1)", "v2/L1", f"v{json_topic.get('version')}/{json_topic.get('layer')}", json_topic.get("version") == 2 and json_topic.get("layer") == "L1"),
        ("Weak topic 'json' has live YouTube video", "youtube.com/watch", json_video.get("url", "MISSING"), "youtube.com/watch" in str(json_video.get("url", ""))),
        ("Upcoming 'api-basics' has full small-delta tip", "len > 25", api_topic.get("adaptationNote", ""), len(api_topic.get("adaptationNote", "")) > 25),
        ("Roadmap v2 keeps all 4 core topics + repair node", "v2 + 4 core + repair", f"v{rm.get('version')} + {len(core_ids_present)} core", rm.get("version") == 2 and len(core_ids_present) == 4 and any(n.get("status") == "repair" for n in roadmap_nodes)),
        ("Validator aligned within <= 3 rounds", "aligned=True (<=3)", f"aligned={result.get('validation_verdict', {}).get('aligned')} (round {result.get('validation_verdict', {}).get('roundNumber')})", result.get("validation_verdict", {}).get("aligned") is True and int(result.get("validation_verdict", {}).get("roundNumber", 99)) <= 3),
    ]

    print("\n================ EXPECTED vs ACTUAL SCORECARD ================")
    passed = 0
    for name, expected, actual, ok in checks:
        status = "PASS" if ok else "FAIL"
        passed += int(ok)
        print(f"[{status}] {name}")
        print(f"       Expected: {expected} | Actual: {actual}")
    print(f"\nScore: {passed}/{len(checks)} checks passed.")
    if passed != len(checks):
        raise SystemExit(1)
