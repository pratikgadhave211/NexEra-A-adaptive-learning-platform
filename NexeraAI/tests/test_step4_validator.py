from unittest.mock import MagicMock, patch

from agents.validator_agent import MAX_VALIDATION_RETRIES, validator_agent_node
from base_topics import BASE_TOPICS
from graph import nexera_graph, route_after_validation
from roadmap_manager import build_roadmap_v1
from schemas import AgentCheckResult, ValidationVerdict


def _base_state(round_number: int = 0) -> dict:
    return {
        "validation_round": round_number,
        "current_topics": BASE_TOPICS,
        "evaluator_output": {
            "weakTopics": ["json"],
            "strongTopics": ["prompting"],
            "overallJudgment": {"readinessForNext": "quick_fix_first"},
        },
        "user_dna": {"completedTopicIds": ["prompting"]},
        "content_proposals": [
            {
                "id": "json", "shortTitle": "JSON Schema", "title": "Structured Data with JSON",
                "layer": "L1", "weakMiniSkills": ["json.validation"],
                "concepts": [{"lead": "Validation", "detail": "Check required fields."}],
                "exampleCode": '{ "ok": true }',
                "adaptationNote": "Focused on JSON schema validation.",
            }
        ],
        "video_proposals": {
            "json": {
                "recommendedVideo": {"id": "good1", "title": "JSON Schema Validation in 6 Min", "reason": "Matches"},
                "videoAlternatives": [],
            }
        },
        "roadmap_proposal": build_roadmap_v1("agentic-ai-foundations", BASE_TOPICS, ["prompting"]),
    }


def test_validator_auto_swaps_mismatched_video_from_alternatives():
    state = _base_state()
    state["video_proposals"] = {
        "json": {
            "recommendedVideo": {"id": "bad1", "title": "Cooking Pasta Basics", "reason": "Unrelated"},
            "videoAlternatives": [
                {"id": "good1", "title": "JSON Schema Validation in 6 Min", "reason": "Matches"},
            ],
        }
    }
    with patch("agents.validator_agent.llm", None):
        out = validator_agent_node(state)
    assert out["validation_verdict"]["aligned"] is True, out
    assert out["retry_instructions"] == {}
    assert out["adapted_topics"][0]["recommendedVideo"]["id"] == "good1"
    assert any(m["intent"] == "realign" for m in out["a2a_messages"])


def test_validator_retries_only_video_agent_when_no_backup_matches():
    state = _base_state()
    state["video_proposals"] = {
        "json": {
            "recommendedVideo": {"id": "bad1", "title": "Cooking Pasta Basics", "reason": "Unrelated"},
            "videoAlternatives": [],
        }
    }
    with patch("agents.validator_agent.llm", None):
        out = validator_agent_node(state)
    assert out["validation_verdict"]["aligned"] is False
    checks = {c["agent"]: c["status"] for c in out["validation_verdict"]["checks"]}
    assert checks == {"content_agent": "passed", "video_agent": "retry", "roadmap_agent": "passed"}
    assert list(out["retry_instructions"].keys()) == ["video_agent"]

    sends = route_after_validation({**state, **out})
    assert len(sends) == 1 and sends[0].node == "video_agent"


def test_validator_llm_semantic_retry_only_failed_agent():
    state = _base_state()
    mocked_verdict = ValidationVerdict(
        aligned=False,
        roundNumber=1,
        summary="Content example does not show runtime type checking.",
        checks=[
            AgentCheckResult(
                agent="content_agent",
                status="retry",
                issue="Example lacks a broken-vs-fixed type check.",
                fixInstruction="Show a string confidence failing validation and the fixed numeric check.",
            ),
            AgentCheckResult(agent="video_agent", status="passed"),
            AgentCheckResult(agent="roadmap_agent", status="passed"),
        ],
    )
    fake_llm = MagicMock()
    fake_llm.with_structured_output.return_value.invoke.return_value = mocked_verdict
    with patch("agents.validator_agent.llm", fake_llm):
        out = validator_agent_node(state)

    assert out["validation_verdict"]["aligned"] is False
    assert out["validation_round"] == 1
    assert list(out["retry_instructions"].keys()) == ["content_agent"]
    assert any(m["recipient"] == "content_agent" and m["intent"] == "retry_request" for m in out["a2a_messages"])


def test_hard_guardrail_overrides_llm_for_completed_topic():
    state = _base_state()
    state["content_proposals"] = [
        {
            "id": "prompting", "shortTitle": "Prompting", "title": "Prompting",
            "layer": "L3", "concepts": [{"lead": "Role", "detail": "Role"}], "exampleCode": "x",
        }
    ]
    state["video_proposals"] = {}
    llm_says_ok = ValidationVerdict(
        aligned=True,
        roundNumber=0,
        summary="Looks fine.",
        checks=[
            AgentCheckResult(agent="content_agent", status="passed"),
            AgentCheckResult(agent="video_agent", status="passed"),
            AgentCheckResult(agent="roadmap_agent", status="passed"),
        ],
    )
    fake_llm = MagicMock()
    fake_llm.with_structured_output.return_value.invoke.return_value = llm_says_ok
    with patch("agents.validator_agent.llm", fake_llm):
        out = validator_agent_node(state)

    checks = {c["agent"]: c["status"] for c in out["validation_verdict"]["checks"]}
    assert checks == {"content_agent": "retry", "video_agent": "passed", "roadmap_agent": "passed"}


def test_validator_stops_at_max_retries():
    state = _base_state(round_number=MAX_VALIDATION_RETRIES)
    state["video_proposals"] = {
        "json": {
            "recommendedVideo": {"id": "bad1", "title": "Unrelated Clip", "reason": "Wrong"},
            "videoAlternatives": [],
        }
    }
    with patch("agents.validator_agent.llm", None):
        out = validator_agent_node(state)
    assert out["retry_instructions"] == {}
    assert "adapted_topics" in out
    assert route_after_validation({**state, **out}) == "save_to_db"


if __name__ == "__main__":
    test_validator_auto_swaps_mismatched_video_from_alternatives()
    test_validator_retries_only_video_agent_when_no_backup_matches()
    test_validator_llm_semantic_retry_only_failed_agent()
    test_hard_guardrail_overrides_llm_for_completed_topic()
    test_validator_stops_at_max_retries()
    print("Compiled graph nodes:", list(nexera_graph.nodes.keys()))
    print("All Step 4 LLM Reflective Validator & selective-retry tests passed!")
