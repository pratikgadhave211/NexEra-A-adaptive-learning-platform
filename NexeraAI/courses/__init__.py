from typing import Any

from courses.agentic_ai import (
    COURSE_META as AGENTIC_AI_META,
    PHASES as AGENTIC_AI_PHASES,
    PREREQUISITES as AGENTIC_AI_PREREQUISITES,
    TOPICS as AGENTIC_AI_TOPICS,
)

COURSE_REGISTRY: dict[str, dict[str, Any]] = {
    AGENTIC_AI_META["id"]: {
        "meta": AGENTIC_AI_META,
        "phases": AGENTIC_AI_PHASES,
        "prerequisites": AGENTIC_AI_PREREQUISITES,
        "topics": AGENTIC_AI_TOPICS,
    }
}

COURSES: list[dict[str, Any]] = [entry["meta"] for entry in COURSE_REGISTRY.values()]


def get_course(course_id: str) -> dict[str, Any] | None:
    return COURSE_REGISTRY.get(course_id)


def get_topics_for_course(course_id: str) -> list[dict[str, Any]]:
    course = COURSE_REGISTRY.get(course_id)
    return course["topics"] if course else AGENTIC_AI_TOPICS


def get_prerequisites_for_course(course_id: str) -> dict[str, list[str]]:
    course = COURSE_REGISTRY.get(course_id)
    return course["prerequisites"] if course else AGENTIC_AI_PREREQUISITES


def get_phases_for_course(course_id: str) -> list[dict[str, Any]]:
    course = COURSE_REGISTRY.get(course_id)
    return course["phases"] if course else AGENTIC_AI_PHASES
