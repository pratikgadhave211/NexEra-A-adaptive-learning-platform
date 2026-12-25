from typing import Any
from langgraph.graph import END, START, StateGraph
from langgraph.types import Send

from agents.content_agent import content_agent_node
from agents.evaluator_agent import evaluator_feedback_agent_node
from agents.roadmap_agent import roadmap_agent_node
from agents.validator_agent import validator_agent_node
from agents.video_agent import video_agent_node
from db import (
    get_roadmap_for_user,
    get_test_data,
    get_topics_for_user,
    save_analysis_and_adapted_topics,
)
from schemas import GraphState


def load_test_data_node(state: GraphState) -> dict[str, Any]:
    user_id = state["user_id"]
    course_id = state["course_id"]
    print(f"[LangGraph] load_test_data user={user_id} course={course_id}", flush=True)
    raw_test_data = get_test_data(user_id=user_id, course_id=course_id)
    topics_bundle = get_topics_for_user(user_id=user_id, course_id=course_id)
    prev_roadmap = get_roadmap_for_user(user_id=user_id, course_id=course_id)
    return {
        "raw_test_data": raw_test_data,
        "current_topics": topics_bundle["topics"],
        "prev_dna": topics_bundle.get("userDna"),
        "prev_roadmap": prev_roadmap,
        "a2a_messages": [],
        "errors": [],
    }


def route_after_validation(state: GraphState) -> str | list[Send]:
    """Re-run ONLY the specific agent(s) flagged 'retry' by Validator; otherwise save."""
    retry_instructions = state.get("retry_instructions") or {}
    if retry_instructions:
        return [Send(agent_name, state) for agent_name in retry_instructions.keys()]
    return "save_to_db"


def save_to_db_node(state: GraphState) -> dict[str, Any]:
    user_id = state["user_id"]
    course_id = state["course_id"]
    evaluator_output = state.get("evaluator_output", {})
    adapted_topics = state.get("adapted_topics", [])
    roadmap = state.get("roadmap")

    analysis_record = {
        "mode": state.get("llm_mode", "fallback"),
        "provider": "nvidia" if state.get("llm_mode") == "nvidia" else "deterministic",
        "model": state.get("llm_model", "deterministic-rules"),
        "suggestedPath": evaluator_output.get("suggestedPath", "project_first"),
        "patternSummary": evaluator_output.get("patternSummary", ""),
        "priorityTopics": evaluator_output.get("priorityTopics", []),
        "topics": evaluator_output.get("topics", []),
        "metrics": state.get("deterministic_metrics", []),
        "validationVerdict": state.get("validation_verdict"),
        "a2aTrace": state.get("a2a_messages", []),
    }

    save_analysis_and_adapted_topics(
        user_id=user_id,
        course_id=course_id,
        analysis_record=analysis_record,
        adapted_topics=adapted_topics,
        user_dna=state.get("user_dna"),
        roadmap=roadmap,
    )
    print(
        f"[LangGraph] saved analysis ({analysis_record['mode']}) + {len(adapted_topics)} adapted topics "
        f"+ roadmap v{(roadmap or {}).get('version', 1)} + {len(analysis_record['a2aTrace'])} A2A msgs",
        flush=True,
    )
    return {}


def build_nexera_graph(include_db: bool = True):
    """Build the production NexEra graph (or without DB nodes when testing in-memory)."""
    builder = StateGraph(GraphState)

    builder.add_node("evaluator_feedback_agent", evaluator_feedback_agent_node)
    builder.add_node("content_agent", content_agent_node)
    builder.add_node("video_agent", video_agent_node)
    builder.add_node("roadmap_agent", roadmap_agent_node)
    builder.add_node("validator_agent", validator_agent_node)

    # 1. Start -> (optional load_test_data) -> Evaluator (Orchestrator)
    if include_db:
        builder.add_node("load_test_data", load_test_data_node)
        builder.add_node("save_to_db", save_to_db_node)
        builder.add_edge(START, "load_test_data")
        builder.add_edge("load_test_data", "evaluator_feedback_agent")
    else:
        builder.add_edge(START, "evaluator_feedback_agent")

    # 2. Parallel fan-out: Content, Video, and Roadmap run simultaneously
    builder.add_edge("evaluator_feedback_agent", "content_agent")
    builder.add_edge("evaluator_feedback_agent", "video_agent")
    builder.add_edge("evaluator_feedback_agent", "roadmap_agent")

    # 3. Join barrier: all 3 converge at LLM Reflective Validator (+ hard guardrails)
    builder.add_edge("content_agent", "validator_agent")
    builder.add_edge("video_agent", "validator_agent")
    builder.add_edge("roadmap_agent", "validator_agent")

    # 4. Selective retry ONLY for failed agent(s) (max 3 rounds), or proceed to save_to_db / END
    if include_db:
        builder.add_conditional_edges(
            "validator_agent",
            route_after_validation,
            ["content_agent", "video_agent", "roadmap_agent", "save_to_db"],
        )
        builder.add_edge("save_to_db", END)
    else:
         
         
        def _route_no_db(state: GraphState):
            nxt = route_after_validation(state)
            return END if nxt == "save_to_db" else nxt

        builder.add_conditional_edges(
            "validator_agent",
            _route_no_db,
            ["content_agent", "video_agent", "roadmap_agent", END],
        )

    return builder.compile()


nexera_graph = build_nexera_graph(include_db=True)
