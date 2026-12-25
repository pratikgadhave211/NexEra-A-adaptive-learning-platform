from typing import Any

from layer_manager import LAYER_LABELS
from schemas import (
    EvaluatorOutput,
    RewrittenTopicFields,
    TopicDiagnosis,
    TopicRewriteDirective,
)


def fallback_evaluate(metrics: list[dict[str, Any]]) -> EvaluatorOutput:
    """Rule-based backup evaluator used when NVIDIA LLM is offline or fails."""
    diagnoses: list[TopicDiagnosis] = []
    priority_topics: list[str] = []

    for topic_metric in metrics:
        topic_id = topic_metric["topicId"]
        user_feedback = topic_metric["userFeedback"]
        quiz_passed = topic_metric["quizTotal"] == 0 or topic_metric["quizCorrect"] == topic_metric["quizTotal"]
        scenario_passed = topic_metric["scenarioTotal"] == 0 or topic_metric["scenarioCorrect"] == topic_metric["scenarioTotal"]
        was_attempted = (topic_metric["quizTotal"] + topic_metric["scenarioTotal"]) > 0
        pace_ratio = topic_metric["avgPaceRatio"] or 0.7

        if not was_attempted:
            gap, pace, verdict, action = "none", "steady", "effective", "keep"
            reason = "No test attempts yet."
            instructions = "Keep current content unchanged."
        elif quiz_passed and scenario_passed:
            ready_for_harder = user_feedback == "Too easy" or pace_ratio < 0.5
            gap = "none"
            pace = "fast" if pace_ratio < 0.65 else "steady"
            verdict = "too_basic" if user_feedback == "Too easy" else "effective"
            action = "raise_challenge" if ready_for_harder else "keep"
            reason = "Passed both conceptual quiz and scenario questions."
            instructions = "Add advanced edge cases." if ready_for_harder else "Keep current content as-is."
        elif quiz_passed and not scenario_passed:
            priority_topics.append(topic_id)
            gap, verdict, action = "applied", "theory_ok_needs_examples", "add_code_walkthrough"
            pace = "needs_support" if pace_ratio > 0.9 else "steady"
            reason = "Passed the quiz but missed the applied scenario question."
            instructions = "Keep theory brief and add a broken-vs-fixed walkthrough for the missed scenario."
        else:
            priority_topics.append(topic_id)
            gap = "rushed" if pace_ratio < 0.4 else "conceptual"
            pace = "fast" if gap == "rushed" else "needs_support"
            verdict = "too_dense" if user_feedback == "Too hard" else "theory_ok_needs_examples"
            action = "simplify_scaffolding"
            reason = "Missed conceptual quiz questions; foundational scaffolding needed."
            instructions = "Simplify concepts with plain-language intuition and a step-by-step example."

        diagnoses.append(TopicDiagnosis(
            topicId=topic_id,
            recommendedLayer=topic_metric["baseLayer"],
            layerDelta=0,
            deltaReason=topic_metric.get("baseReason", ""),
            gapType=gap,
            learnerPace=pace,
            contentVerdict=verdict,
            evidenceConfidence=topic_metric["trustLevel"],
            rewriteDirective=TopicRewriteDirective(action=action, reason=reason, instructions=instructions),
        ))

    if not priority_topics:
        suggested_path = "fast_track"
        summary = "Strong mastery across all topics."
    elif len(priority_topics) >= 2:
        suggested_path = "guided_foundation"
        summary = f"Needs targeted reinforcement on: {', '.join(priority_topics)}."
    else:
        suggested_path = "project_first"
        summary = f"Needs targeted reinforcement on: {', '.join(priority_topics)}."

    return EvaluatorOutput(
        suggestedPath=suggested_path,
        patternSummary=summary,
        priorityTopics=priority_topics,
        topics=diagnoses,
    )


def _rewrite_concepts_surgically(
    base_concepts: list[dict[str, Any]],
    weak_mini_skills: set[str],
    prefix: str,
    mistake_text: str,
    instructions: str,
) -> list[dict[str, str]]:
    """Expand only missed mini-skills and mark strong mini-skills concise."""
    rewritten: list[dict[str, str]] = []
    for concept in base_concepts[:3]:
        mini_skill_id = concept.get("miniSkillId", "")
        if weak_mini_skills and mini_skill_id in weak_mini_skills:
            rewritten.append({
                "miniSkillId": mini_skill_id,
                "lead": f"{prefix} · {concept['lead']}",
                "detail": f"{concept['detail']}{mistake_text} {instructions}",
            })
        elif weak_mini_skills:
            rewritten.append({
                "miniSkillId": mini_skill_id,
                "lead": f"{concept['lead']} (Strong ✓)",
                "detail": concept["detail"],
            })
        else:
            rewritten.append({
                "miniSkillId": mini_skill_id,
                "lead": concept["lead"],
                "detail": concept["detail"],
            })
    return rewritten


def fallback_rewrite(
    topic: dict[str, Any],
    diagnosis: dict[str, Any],
    metric: dict[str, Any] | None = None,
) -> RewrittenTopicFields:
    """Rule-based backup content rewriter used when NVIDIA LLM is offline or fails."""
    directive = diagnosis["rewriteDirective"]
    action = directive["action"]
    target_layer = diagnosis["recommendedLayer"]
    target_label = LAYER_LABELS.get(target_layer, topic["layerLabel"])

    topic_metric = metric or {}
    weak_mini_skills = set(topic_metric.get("weakMiniSkills", []))
    mistakes = topic_metric.get("mistakesHit", [])
    mistake_text = (
        f" Watch out for: {', '.join(m.replace('_', ' ') for m in mistakes)}."
        if mistakes
        else ""
    )

    if action == "add_code_walkthrough":
        return RewrittenTopicFields(
            layer=target_layer,
            layerLabel=target_label,
            duration=topic["duration"],
            title=topic["title"],
            summary=f"{topic['summary']} (Adapted: focus on turning the missed mini-skill into a working step-by-step pattern.)",
            concepts=_rewrite_concepts_surgically(
                topic["concepts"], weak_mini_skills, "Focus Fix", mistake_text, directive["instructions"]
            ),
            exampleLabel=f"Guided Walkthrough · {topic['exampleLabel']}",
            exampleCode=f"// Guided Focus: {directive['reason']}{mistake_text}\n{topic['exampleCode']}",
            adaptationNote=f"{directive['reason']}{mistake_text}",
            changesApplied=["Kept strong mini-skills concise", "Targeted missed mini-skill walkthrough"],
        )

    if action == "raise_challenge":
        return RewrittenTopicFields(
            layer=target_layer,
            layerLabel=target_label,
            duration=topic["duration"],
            title=topic["title"],
            summary=f"{topic['summary']} Ready for edge cases and production constraints.",
            concepts=[
                *topic["concepts"][:2],
                {
                    "miniSkillId": topic["concepts"][-1].get("miniSkillId", ""),
                    "lead": "Production Edge-Case Check",
                    "detail": "Handle malformed inputs, strict validation, and failure recovery.",
                },
            ],
            exampleLabel=f"Advanced · {topic['exampleLabel']}",
            exampleCode=topic["exampleCode"],
            adaptationNote=directive["reason"],
            changesApplied=["Elevated skill layer", "Added production edge-case focus"],
        )

    return RewrittenTopicFields(
        layer=target_layer,
        layerLabel=target_label,
        duration=topic["duration"],
        title=topic["title"],
        summary=f"Simplified Core Idea: {topic['summary']}",
        concepts=_rewrite_concepts_surgically(
            topic["concepts"], weak_mini_skills, "Simplified Focus", mistake_text, directive["instructions"]
        ),
        exampleLabel=f"Step-by-Step · {topic['exampleLabel']}",
        exampleCode=f"// Step-by-Step Fix:{mistake_text}\n{topic['exampleCode']}" if mistake_text else topic["exampleCode"],
        adaptationNote=f"{directive['reason']}{mistake_text}",
        changesApplied=["Targeted missed mini-skill scaffolding", "Kept strong concepts brief"],
    )
