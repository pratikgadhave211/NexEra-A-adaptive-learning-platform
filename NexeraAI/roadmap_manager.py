from typing import Any

from courses import (
    COURSES,
    get_phases_for_course,
    get_prerequisites_for_course,
)

# Backwards-compatible alias for existing imports
PREREQUISITES: dict[str, list[str]] = get_prerequisites_for_course("agentic-ai-foundations")


def build_roadmap_v1(
    course_id: str,
    topics: list[dict[str, Any]],
    completed_ids: list[str] | None = None,
) -> dict[str, Any]:
    """Create the initial v1 roadmap from the course's core topics."""
    completed_set = set(completed_ids or [])
    prerequisites_map = get_prerequisites_for_course(course_id)
    phases = get_phases_for_course(course_id)
    nodes: list[dict[str, Any]] = []
    current_level_assigned = False

    for step_number, topic in enumerate(topics, start=1):
        topic_id = topic["id"]

        if topic_id in completed_set:
            status = "completed"
        elif not current_level_assigned:
            status = "current"
            current_level_assigned = True
        else:
            status = "upcoming"

        nodes.append({
            "id": f"node-{topic_id}",
            "step": step_number,
            "topicId": topic_id,
            "phaseId": topic.get("phaseId", "phase-0"),
            "code": topic["code"],
            "title": topic["title"],
            "shortTitle": topic["shortTitle"],
            "layer": topic["layer"],
            "layerLabel": topic["layerLabel"],
            "duration": topic["duration"],
            "version": topic.get("version", 1),
            "status": status,
            "isCore": True,
            "prerequisites": prerequisites_map.get(topic_id, []),
            "reason": topic.get("adaptationNote") or "Core milestone on your learning path.",
        })

    return {
        "courseId": course_id,
        "version": 1,
        "suggestedPath": "project_first",
        "changeSummary": "Roadmap v1: Complete each milestone on your path to unlock adaptive upgrades.",
        "phases": phases,
        "nodes": nodes,
        "skippedNodes": [],
    }


def _find_topic_needing_repair(
    topic_diagnoses: list[dict[str, Any]],
    user_skills: dict[str, Any],
    completed_ids: list[str],
) -> tuple[str, str] | None:
    """Return (topic_id, reason) if an unfinished topic landed at L0/L1 with enough trust."""
    for diagnosis in topic_diagnoses:
        topic_id = diagnosis["topicId"]
        recommended_layer = diagnosis.get("recommendedLayer")
        trust_level = float(user_skills.get(topic_id, {}).get("trustLevel", 0.0))

        is_weak = recommended_layer in ("L0", "L1")
        has_enough_trust = trust_level >= 0.50
        not_finished_yet = topic_id not in completed_ids

        if is_weak and has_enough_trust and not_finished_yet:
            reason = diagnosis.get("rewriteDirective", {}).get(
                "reason", "Targeted 3-min fix before moving on."
            )
            return topic_id, reason

    return None


def _is_ready_for_bonus_challenge(topic_diagnoses: list[dict[str, Any]]) -> bool:
    """Return True if the student hit L4 and the evaluator recommended a harder challenge."""
    for diagnosis in topic_diagnoses:
        is_mastered = diagnosis.get("recommendedLayer") == "L4"
        wants_harder = diagnosis.get("rewriteDirective", {}).get("action") == "raise_challenge"
        if is_mastered and wants_harder:
            return True
    return False


def _make_repair_node(topic_node: dict[str, Any], reason: str) -> dict[str, Any]:
    """Create a short 3-minute Quick-Fix node to insert before a weak topic."""
    return {
        "id": f"repair-{topic_node['topicId']}",
        "step": 0,
        "topicId": topic_node["topicId"],
        "phaseId": topic_node.get("phaseId", "phase-0"),
        "code": "FX",
        "title": f"{topic_node['shortTitle']} Quick-Fix",
        "shortTitle": f"{topic_node['shortTitle']} Fix",
        "layer": topic_node["layer"],
        "layerLabel": "L0 · Prerequisite Recovery",
        "duration": "3 min",
        "version": topic_node.get("version", 1),
        "status": "repair",
        "isCore": False,
        "prerequisites": [],
        "reason": reason,
    }


def _make_bonus_node() -> dict[str, Any]:
    """Create an optional L4 Bonus Challenge node at the end of the roadmap."""
    return {
        "id": "bonus-agent-challenge",
        "step": 0,
        "topicId": "tool-calling",
        "phaseId": "phase-5",
        "code": "★",
        "title": "Optional L4 Agent Edge-Case Challenge",
        "shortTitle": "Bonus Challenge",
        "layer": "L4",
        "layerLabel": "L4 · Mastery & Transfer",
        "duration": "6 min",
        "version": 1,
        "status": "bonus",
        "isCore": False,
        "prerequisites": ["tool-calling"],
        "reason": "Unlocked optional challenge for your L4 pace — all core topics stay intact.",
    }


def apply_roadmap_delta(
    course_id: str,
    topics: list[dict[str, Any]],
    evaluator_output: dict[str, Any],
    user_dna: dict[str, Any],
    prev_roadmap: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Update the roadmap calmly using small deltas:
    - Core topics are NEVER auto-skipped; completed topics stay completed.
    - Good steady progress -> no roadmap change.
    - Struggling on a topic (L0/L1 with trust >= 0.50) -> add 1 short Quick-Fix node.
    - Excelling (L4 + raise_challenge) -> unlock 1 optional Bonus Challenge at the end.
    """
    completed_ids = list(user_dna.get("completedTopicIds") or [])
    user_skills = (user_dna.get("technicalAbility") or {}).get("skills") or {}
    topic_diagnoses = evaluator_output.get("topics", [])

    previous_version = int((prev_roadmap or {}).get("version", 1))
    previous_nodes = (prev_roadmap or {}).get("nodes") or []
    already_has_bonus = any(node.get("status") == "bonus" for node in previous_nodes)

    # 1. Start from the clean core path so no core topic is ever lost
    roadmap = build_roadmap_v1(course_id, topics, completed_ids)
    nodes = roadmap["nodes"]

    # 2. Update each core node's L0-L4 badge from the latest User DNA
    for node in nodes:
        skill = user_skills.get(node["topicId"])
        if skill:
            node["layer"] = skill["layer"]

    # 3. Decide if 1 small delta is needed (calm by default)
    roadmap_changed = False
    change_summary = "Steady progress — roadmap kept calm and unchanged."

    repair_info = _find_topic_needing_repair(topic_diagnoses, user_skills, completed_ids)
    ready_for_bonus = _is_ready_for_bonus_challenge(topic_diagnoses)

    if repair_info is not None:
        weak_topic_id, repair_reason = repair_info
        for index, node in enumerate(nodes):
            if node["topicId"] == weak_topic_id:
                nodes.insert(index, _make_repair_node(node, repair_reason))
                roadmap_changed = True
                change_summary = f"+ Added 3-min {node['shortTitle']} Quick-Fix before continuing."
                break
    elif ready_for_bonus or already_has_bonus:
        nodes.append(_make_bonus_node())
        if not already_has_bonus:
            roadmap_changed = True
            change_summary = "+ Unlocked optional L4 Bonus Challenge (all core topics preserved)."

    # 4. Renumber all levels 1, 2, 3...
    for step_number, node in enumerate(nodes, start=1):
        node["step"] = step_number

    next_version = previous_version + 1 if roadmap_changed else previous_version
    return {
        "courseId": course_id,
        "version": next_version,
        "suggestedPath": evaluator_output.get("suggestedPath", "project_first"),
        "changeSummary": f"Roadmap v{next_version}: {change_summary}",
        "phases": roadmap["phases"],
        "nodes": nodes,
        "skippedNodes": [],
    }
