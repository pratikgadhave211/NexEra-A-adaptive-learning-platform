from typing import Any
from langgraph.graph import END, START, StateGraph

from agents.content_agent import content_agent_node
from agents.evaluator_agent import evaluator_feedback_agent_node
from db import (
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
    return {
        "raw_test_data": raw_test_data,
        "current_topics": topics_bundle["topics"],
        "errors": [],
    }


def save_to_db_node(state: GraphState) -> dict[str, Any]:
    user_id = state["user_id"]
    course_id = state["course_id"]
    evaluator_output = state.get("evaluator_output", {})
    adapted_topics = state.get("adapted_topics", [])

    analysis_record = {
        "mode": state.get("llm_mode", "fallback"),
        "provider": "nvidia" if state.get("llm_mode") == "nvidia" else "deterministic",
        "model": state.get("llm_model", "deterministic-rules"),
        "suggestedPath": evaluator_output.get("suggestedPath", "project_first"),
        "patternSummary": evaluator_output.get("patternSummary", ""),
        "priorityTopics": evaluator_output.get("priorityTopics", []),
        "topics": evaluator_output.get("topics", []),
        "metrics": state.get("deterministic_metrics", []),
    }

    save_analysis_and_adapted_topics(
        user_id=user_id,
        course_id=course_id,
        analysis_record=analysis_record,
        adapted_topics=adapted_topics,
    )
    print(
        f"[LangGraph] saved analysis ({analysis_record['mode']}) + {len(adapted_topics)} adapted topics",
        flush=True,
    )
    return {}


def build_nexera_graph():
    builder = StateGraph(GraphState)

    builder.add_node("load_test_data", load_test_data_node)
    builder.add_node("evaluator_feedback_agent", evaluator_feedback_agent_node)
    builder.add_node("content_agent", content_agent_node)
    builder.add_node("save_to_db", save_to_db_node)

    builder.add_edge(START, "load_test_data")
    builder.add_edge("load_test_data", "evaluator_feedback_agent")
    builder.add_edge("evaluator_feedback_agent", "content_agent")
    builder.add_edge("content_agent", "save_to_db")
    builder.add_edge("save_to_db", END)

    return builder.compile()


nexera_graph = build_nexera_graph()
