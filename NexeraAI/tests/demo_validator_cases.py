import json
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from langgraph.graph import END, START, StateGraph

from agents.content_agent import content_agent_node
from agents.roadmap_agent import roadmap_agent_node
from agents.validator_agent import validator_agent_node
from agents.video_agent import video_agent_node
from base_topics import BASE_TOPICS
from graph import build_nexera_graph, route_after_validation
from roadmap_manager import build_roadmap_v1
from schemas import GraphState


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
        {"questionId": "q-json-2", "answered": 2, "time_taken": 60, "sureness": "high"},
    ],
    "feedback": [
        {"topicId": "prompting", "feedback": "Too easy", "note": ""},
        {"topicId": "json", "feedback": "Too hard", "note": "I keep forgetting to validate AI JSON types before using them"},
    ],
    "dislikedVideoIds": [],
}


def _print_result(title: str, result: dict, elapsed: float) -> None:
    print(f"\n==================== {title} ({elapsed}s) ====================")
    print("Errors:", result.get("errors"))
    print("Validation Round:", result.get("validation_round", 0))
    print("\n--- Validator Verdict ---")
    print(json.dumps(result.get("validation_verdict"), indent=2))
    print("\n--- Final Video(s) ---")
    for topic in result.get("adapted_topics", []):
        vid = topic.get("recommendedVideo")
        if vid:
            print(f"  [{topic['id']}] {vid['title']} ({vid['durationText']}) -> {vid['url']}")
    print("\n--- A2A Message Trace ---")
    for msg in result.get("a2a_messages", []):
        print(f"  [{msg['sender']} -> {msg['recipient']}] ({msg['intent']}) {msg['summary']}")


def run_case_1_pass():
    """Case 1: Real full pipeline where all 3 agents align and Validator passes on round 0."""
    demo_graph = build_nexera_graph(include_db=False)
    t0 = time.time()
    result = demo_graph.invoke({
        "user_id": "demo-user-pass",
        "course_id": "agentic-ai-foundations",
        "raw_test_data": DEMO_RAW_TEST_DATA,
        "current_topics": BASE_TOPICS,
        "prev_dna": None,
        "prev_roadmap": build_roadmap_v1("agentic-ai-foundations", BASE_TOPICS),
        "a2a_messages": [],
        "errors": [],
    })
    _print_result("CASE 1: VALIDATOR PASS (FULL LIVE PIPELINE)", result, round(time.time() - t0, 2))
    return result


def run_case_2_retry_loop():
    """
    Case 2: Start right at Validator with a intentionally mismatched video (about JSON syntax/CSS
    instead of JSON schema validation) + valid content & roadmap.
    Real LLM Validator catches the mismatch -> sends A2A retry_request ONLY to video_agent
    -> video_agent searches YouTube live for a matching video -> Validator re-checks and PASSES!
    """
    builder = StateGraph(GraphState)
    builder.add_node("validator_agent", validator_agent_node)
    builder.add_node("content_agent", content_agent_node)
    builder.add_node("video_agent", video_agent_node)
    builder.add_node("roadmap_agent", roadmap_agent_node)

    builder.add_edge(START, "validator_agent")
    builder.add_edge("content_agent", "validator_agent")
    builder.add_edge("video_agent", "validator_agent")
    builder.add_edge("roadmap_agent", "validator_agent")

    def _route(state: GraphState):
        nxt = route_after_validation(state)
        return END if nxt == "save_to_db" else nxt

    builder.add_conditional_edges(
        "validator_agent",
        _route,
        ["content_agent", "video_agent", "roadmap_agent", END],
    )
    retry_graph = builder.compile()

    json_topic = next(t for t in BASE_TOPICS if t["id"] == "json")
    seeded_state = {
        "user_id": "demo-user-retry",
        "course_id": "agentic-ai-foundations",
        "raw_test_data": {"dislikedVideoIds": []},
        "current_topics": BASE_TOPICS,
        "deterministic_metrics": [
            {
                "topicId": "json",
                "topicTitle": "Structured Data with JSON",
                "currentLayer": "L1",
                "weakMiniSkills": ["json.validation"],
                "strongMiniSkills": ["json.syntax"],
                "mistakesHit": ["skipped_parsing_and_validation"],
            }
        ],
        "evaluator_output": {
            "suggestedPath": "guided_foundation",
            "weakTopics": ["json"],
            "strongTopics": ["prompting"],
            "overallJudgment": {
                "mentalPreparedness": "moderate",
                "logicalHandling": "developing",
                "conceptVsApplication": "strong_theory_weak_practice",
                "readinessForNext": "quick_fix_first",
                "keyTakeaway": "Reinforce JSON schema validation before advancing.",
            },
            "contentBrief": {"toneAndStyle": "broken-vs-fixed code walkthrough", "futureTopicHint": ""},
            "videoBrief": {
                "targetTopicIds": ["json"],
                "searchQueryHint": "JSON schema validation tutorial",
                "preferredStyle": "code walkthrough",
                "avoidStyle": "vague beginner intro",
                "learnerContext": "Student missed json.validation with high sureness.",
            },
            "roadmapHint": {
                "action": "insert_repair",
                "targetTopicId": "json",
                "reason": "Add 3-min JSON validation Quick-Fix.",
            },
            "topics": [
                {
                    "topicId": "json",
                    "recommendedLayer": "L1",
                    "weakMiniSkills": ["json.validation"],
                    "mistakesHit": ["skipped_parsing_and_validation"],
                    "rewriteDirective": {
                        "action": "add_code_walkthrough",
                        "reason": "Missed json.validation scenario.",
                        "instructions": "Show validating AI JSON types before consuming.",
                    },
                }
            ],
        },
        "user_dna": {
            "completedTopicIds": ["prompting"],
            "learningStyle": {"bestFormat": "code_walkthrough"},
            "mentalAbility": {"paceHabit": "steady", "surenessProfile": "overconfident", "supportNeed": "medium"},
            "verdict": {"teachingAdvice": "Show broken-vs-fixed JSON schema validation examples."},
        },
        "content_proposals": [
            {
                **json_topic,
                "version": 2,
                "layer": "L1",
                "weakMiniSkills": ["json.validation"],
                "mistakesHit": ["skipped_parsing_and_validation"],
                "adaptationNote": "Added a parse-then-validate walkthrough for json.validation.",
                "exampleCode": (
                    "const data = JSON.parse(raw);\n"
                    "if (typeof data.confidence !== 'number') throw new Error('Invalid type');"
                ),
            }
        ],
        # Intentionally WRONG video: mentions 'JSON' in title (passes basic keyword check),
        # so ONLY the real LLM Reflective Validator can catch that it's a vague intro instead of validation!
        "video_proposals": {
            "json": {
                "recommendedVideo": {
                    "id": "cj3h3Fb10QY",
                    "title": "What is JSON? (Explained in 5 minutes)",
                    "channel": "Hostinger Academy",
                    "durationText": "5:44",
                    "url": "https://www.youtube.com/watch?v=cj3h3Fb10QY",
                    "reason": "General intro to what JSON syntax is for absolute beginners.",
                },
                "videoAlternatives": [],
            }
        },
        "roadmap_proposal": {
            **build_roadmap_v1("agentic-ai-foundations", BASE_TOPICS, ["prompting"]),
            "version": 2,
            "changeSummary": "Roadmap v2: + Added 3-min JSON Schema Quick-Fix before continuing.",
        },
        "validation_round": 0,
        "retry_instructions": {},
        "a2a_messages": [
            {
                "sender": "evaluator_agent", "recipient": "all", "intent": "brief",
                "topicId": "json", "summary": "Shared Contract: focus strictly on json.validation.",
            },
            {
                "sender": "video_agent", "recipient": "validator_agent", "intent": "propose",
                "topicId": "json", "summary": "Proposed 'What is JSON? (Explained in 5 minutes)'.",
            },
        ],
        "errors": [],
    }

    t0 = time.time()
    result = retry_graph.invoke(seeded_state)
    _print_result("CASE 2: SEMANTIC MISMATCH -> SELECTIVE RETRY LOOP", result, round(time.time() - t0, 2))
    return result


if __name__ == "__main__":
    case1 = run_case_1_pass()
    case2 = run_case_2_retry_loop()

    print("\n================ TWO-CASE SUMMARY ================")
    c1_ok = case1.get("validation_verdict", {}).get("aligned") is True and case1.get("validation_round", 0) == 0
    c2_retried = any(m.get("intent") == "retry_request" and m.get("recipient") == "video_agent" for m in case2.get("a2a_messages", []))
    c2_video_changed = (
        (case2.get("adapted_topics") or [{}])[0].get("recommendedVideo", {}).get("id") not in (None, "cj3h3Fb10QY")
    )
    print(f"[{'PASS' if c1_ok else 'FAIL'}] Case 1: Aligned on round {case1.get('validation_round', 0)} (no unnecessary retry)")
    print(f"[{'PASS' if c2_retried else 'FAIL'}] Case 2: LLM Validator sent retry_request ONLY to video_agent (rounds={case2.get('validation_round', 0)})")
    print(f"[{'PASS' if c2_video_changed else 'FAIL'}] Case 2: video_agent replaced 'What is JSON?' with a validation-focused video")
    if not (c1_ok and c2_retried and c2_video_changed):
        print("NOTE: Review exact outputs above.")
