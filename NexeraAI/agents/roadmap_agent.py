from typing import Any

from roadmap_manager import apply_roadmap_delta
from schemas import GraphState


def roadmap_agent_node(state: GraphState) -> dict[str, Any]:
    """
    Parallel worker node: computes the calm small-delta roadmap proposal
    using roadmap_manager rules while preserving completed and core topics.
    Also logs any Validator retry_instruction when re-run selectively.
    """
    course_id = state.get("course_id", "")
    current_topics = state.get("current_topics", [])
    evaluator_output = state.get("evaluator_output", {})
    user_dna = state.get("user_dna", {})
    prev_roadmap = state.get("prev_roadmap")
    retry_instruction = (state.get("retry_instructions") or {}).get("roadmap_agent", "")

    roadmap_proposal = apply_roadmap_delta(
        course_id=course_id,
        topics=current_topics,
        evaluator_output=evaluator_output,
        user_dna=user_dna,
        prev_roadmap=prev_roadmap,
    )

    summary = roadmap_proposal.get("changeSummary", "Prepared roadmap proposal.")
    if retry_instruction:
        summary = f"{summary} (Re-checked after Validator feedback: {retry_instruction})"

    a2a_msg = {
        "sender": "roadmap_agent",
        "recipient": "validator_agent",
        "intent": "propose",
        "topicId": (evaluator_output.get("roadmapHint") or {}).get("targetTopicId", ""),
        "summary": summary,
    }
    print(f"[RoadmapAgent] Proposed {summary}", flush=True)
    return {"roadmap_proposal": roadmap_proposal, "a2a_messages": [a2a_msg], "errors": []}
