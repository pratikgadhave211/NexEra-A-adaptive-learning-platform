from collections import defaultdict
import json
import time
from typing import Any

from agents.fallbacks import fallback_evaluate
from config import NVIDIA_MODEL
from dna_manager import build_user_dna
from layer_manager import apply_llm_delta, calculate_base_layer
from llm import llm
from schemas import EvaluatorOutput, GraphState

EVALUATOR_SYSTEM_PROMPT = (
    "You are NexEra's Evaluator-Orchestrator Agent.\n"
    "Analyze per-topic Quiz (conceptual) vs Scenario (applied) accuracy, paceRatio, sureness, "
    "userFeedback ('Too easy', 'Right', 'Too hard'), and userNote. Diagnose skill-by-skill.\n"
    "Layer Rules: Anchor on the rule-calculated 'baseLayer'. Set 'layerDelta' to 0 unless "
    "feedback/userNote justifies a -1 or +1 step tweak, and explain briefly in 'deltaReason'.\n"
    "Adaptation Rules:\n"
    "- Quiz right + Scenario wrong => gapType='applied', action='add_code_walkthrough'.\n"
    "- Quiz wrong + Scenario wrong => gapType='prerequisite'/'conceptual', action='simplify_scaffolding'.\n"
    "- Fast (paceRatio < 0.4) + wrong => gapType='rushed'.\n"
    "- Both right + 'Too easy' => contentVerdict='too_basic', action='raise_challenge'.\n"
    "- Both right + steady => action='keep'.\n"
    "Fill 'overallJudgment' (mentalPreparedness, logicalHandling, conceptVsApplication, readinessForNext, keyTakeaway), "
    "'contentBrief', 'videoBrief' (targetTopicIds + crisp 4-8 word searchQueryHint), 'roadmapHint', and 'futureTopicHint'.\n"
    "Also fill 'userDnaVerdict' (1 concise sentence each). If Current User DNA is provided, EVOLVE its existing verdict "
    "incrementally instead of resetting it from scratch."
)


def _find_matching_video_chapter(
    topic: dict[str, Any],
    weak_mini_skills: list[str],
) -> tuple[int | None, str]:
    """Find the video chapter timestamp matching the first missed mini-skill."""
    chapters = (topic.get("video") or {}).get("chapters", [])
    for weak_skill_id in weak_mini_skills:
        for chapter in chapters:
            if chapter.get("miniSkillId") == weak_skill_id:
                return int(chapter.get("seconds", 0)), chapter.get("label", "")
    return None, ""


def compute_deterministic_metrics(
    raw_test_data: dict[str, Any],
    current_topics: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """
    Turn raw MongoDB quizzes, attempts, and feedback into clean per-topic facts:
    - Quiz & scenario accuracy, speed (paceRatio), sureness
    - Weak/strong mini-skills and exact mistake tags
    - Matching video chapter timestamp and rule-calculated baseLayer
    """
    feedback_docs = raw_test_data.get("feedback", [])
    feedback_by_topic = {doc["topicId"]: doc.get("feedback") for doc in feedback_docs}
    note_by_topic = {doc["topicId"]: (doc.get("note") or "") for doc in feedback_docs}

    # Attempts arrive newest-first; keep only the latest attempt for each question
    latest_attempt_by_question: dict[str, dict[str, Any]] = {}
    for attempt in raw_test_data.get("attempts", []):
        question_id = attempt.get("questionId")
        if question_id and question_id not in latest_attempt_by_question:
            latest_attempt_by_question[question_id] = attempt

    quizzes_by_topic: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for quiz in raw_test_data.get("quizzes", []):
        quizzes_by_topic[quiz["topicId"]].append(quiz)

    all_topic_metrics: list[dict[str, Any]] = []

    for topic in current_topics:
        topic_id = topic["id"]
        quiz_correct = quiz_total = 0
        scenario_correct = scenario_total = 0
        pace_ratios: list[float] = []
        question_details: list[dict[str, Any]] = []
        weak_mini_skills: list[str] = []
        strong_mini_skills: list[str] = []
        mistakes_hit: list[str] = []

        for quiz in quizzes_by_topic.get(topic_id, []):
            metadata = quiz.get("metadata") or {}
            question_kind = metadata.get("kind", "quiz")
            mini_skill_id = metadata.get("miniSkillId", "")
            option_mistakes = metadata.get("optionMistakes") or {}

            latest_attempt = latest_attempt_by_question.get(quiz["_id"])
            time_limit = max(1.0, float(quiz.get("timeRequiredSeconds", 60)))

            is_correct = time_taken = pace_ratio = mistake_tag = None

            if latest_attempt is not None:
                selected_answer = latest_attempt.get("answered")
                is_correct = selected_answer == quiz.get("ans")
                time_taken = float(latest_attempt.get("time_taken", 0))
                pace_ratio = round(time_taken / time_limit, 2)
                pace_ratios.append(pace_ratio)

                if question_kind == "scenario":
                    scenario_total += 1
                    scenario_correct += int(is_correct)
                else:
                    quiz_total += 1
                    quiz_correct += int(is_correct)

                if mini_skill_id:
                    target_list = strong_mini_skills if is_correct else weak_mini_skills
                    if mini_skill_id not in target_list:
                        target_list.append(mini_skill_id)

                if not is_correct and selected_answer is not None:
                    mistake_tag = option_mistakes.get(str(selected_answer)) or option_mistakes.get(selected_answer)
                    if mistake_tag and mistake_tag not in mistakes_hit:
                        mistakes_hit.append(mistake_tag)

            question_details.append({
                "kind": question_kind,
                "miniSkillId": mini_skill_id,
                "question": quiz.get("question"),
                "attempted": latest_attempt is not None,
                "isCorrect": is_correct,
                "mistakeTag": mistake_tag,
                "sureness": latest_attempt.get("sureness") if latest_attempt else None,
                "timeTakenSeconds": time_taken,
                "timeRequiredSeconds": time_limit,
                "paceRatio": pace_ratio,
            })

        video_seconds, video_label = _find_matching_video_chapter(topic, weak_mini_skills)
        avg_pace = round(sum(pace_ratios) / len(pace_ratios), 2) if pace_ratios else None

        topic_metric: dict[str, Any] = {
            "topicId": topic_id,
            "topicTitle": topic["title"],
            "currentLayer": topic["layer"],
            "userFeedback": feedback_by_topic.get(topic_id),
            "userNote": note_by_topic.get(topic_id, ""),
            "quizCorrect": quiz_correct,
            "quizTotal": quiz_total,
            "scenarioCorrect": scenario_correct,
            "scenarioTotal": scenario_total,
            "avgPaceRatio": avg_pace,
            "weakMiniSkills": weak_mini_skills,
            "strongMiniSkills": strong_mini_skills,
            "mistakesHit": mistakes_hit,
            "recommendedVideoSeconds": video_seconds,
            "recommendedVideoLabel": video_label,
            "questions": question_details,
        }
        # Attach deterministic skillScore, trustLevel, and baseLayer
        topic_metric.update(calculate_base_layer(topic_metric))
        all_topic_metrics.append(topic_metric)

    return all_topic_metrics


def _lock_diagnoses_with_guardrails(
    evaluator_output: EvaluatorOutput,
    metrics: list[dict[str, Any]],
) -> None:
    """Enforce clamped +/-1 delta, measured mini-skills, and strong/weak topic lists."""
    metrics_by_topic = {item["topicId"]: item for item in metrics}
    strong_topics: list[str] = []
    weak_topics: list[str] = []

    # Ensure every topic in metrics has a diagnosis (backfill if LLM dropped one)
    present_topic_ids = {d.topicId for d in evaluator_output.topics}
    missing_metrics = [m for m in metrics if m["topicId"] not in present_topic_ids]
    if missing_metrics:
        evaluator_output.topics.extend(fallback_evaluate(missing_metrics).topics)

    for diagnosis in evaluator_output.topics:
        topic_metric = metrics_by_topic.get(diagnosis.topicId)
        if not topic_metric:
            continue

        locked = apply_llm_delta(
            base_layer=topic_metric["baseLayer"],
            current_layer=topic_metric["currentLayer"],
            delta=diagnosis.layerDelta,
            trust_level=topic_metric["trustLevel"],
            user_feedback=topic_metric.get("userFeedback"),
            user_note=topic_metric.get("userNote", ""),
        )
        diagnosis.recommendedLayer = locked["finalLayer"]
        diagnosis.evidenceConfidence = topic_metric["trustLevel"]
        diagnosis.weakMiniSkills = list(topic_metric["weakMiniSkills"])
        diagnosis.mistakesHit = list(topic_metric["mistakesHit"])
        if locked["guardrailNote"]:
            diagnosis.deltaReason = f"{diagnosis.deltaReason} ({locked['guardrailNote']})".strip()

        score = topic_metric.get("skillScore")
        if score is not None:
            if score >= 0.72:
                strong_topics.append(diagnosis.topicId)
            else:
                weak_topics.append(diagnosis.topicId)

    evaluator_output.strongTopics = strong_topics
    evaluator_output.weakTopics = weak_topics

    # Normalize videoBrief.targetTopicIds to valid topic IDs (e.g. 'json.validation' -> 'json')
    normalized_targets: list[str] = []
    for raw_id in evaluator_output.videoBrief.targetTopicIds:
        base_id = str(raw_id).split(".")[0]
        if base_id in metrics_by_topic and base_id not in normalized_targets:
            normalized_targets.append(base_id)
    for tid in weak_topics or evaluator_output.priorityTopics:
        if tid in metrics_by_topic and tid not in normalized_targets:
            normalized_targets.append(tid)
    evaluator_output.videoBrief.targetTopicIds = normalized_targets


def evaluator_feedback_agent_node(state: GraphState) -> dict[str, Any]:
    """
    LangGraph node:
    1. Measure deterministic metrics & baseLayer per topic.
    2. Ask NVIDIA LLM (or fallback rules) for diagnosis, rewrite actions & evolved DNA verdict.
    3. Lock final L0-L4 layers with guardrails and update User DNA.
    """
    metrics = compute_deterministic_metrics(
        state.get("raw_test_data", {}),
        state.get("current_topics", []),
    )
    errors: list[str] = []
    llm_mode, llm_model = "fallback", "deterministic-rules"
    start_time = time.time()

    if llm:
        try:
            previous_dna = state.get("prev_dna")
            dna_context = (
                f"Current User DNA (evolve this incrementally):\n{json.dumps(previous_dna, indent=2)}\n\n"
                if previous_dna
                else "No prior User DNA yet; create the initial verdict.\n\n"
            )
            evaluator_llm = llm.with_structured_output(EvaluatorOutput)
            evaluator_output = evaluator_llm.invoke([
                ("system", EVALUATOR_SYSTEM_PROMPT),
                ("human", f"{dna_context}Learner metrics per topic:\n{json.dumps(metrics, indent=2)}"),
            ])
            llm_mode, llm_model = "nvidia", NVIDIA_MODEL
            print(f"[EvaluatorAgent] Completed via {NVIDIA_MODEL} in {time.time() - start_time:.2f}s", flush=True)
        except Exception as exc:
            errors.append(f"Evaluator LLM error (used fallback): {exc}")
            evaluator_output = fallback_evaluate(metrics)
    else:
        errors.append("NVIDIA_API_KEY not set (used fallback evaluator).")
        evaluator_output = fallback_evaluate(metrics)

    _lock_diagnoses_with_guardrails(evaluator_output, metrics)

    eval_dict = evaluator_output.model_dump()
    user_dna = build_user_dna(
        user_id=state.get("user_id", ""),
        course_id=state.get("course_id", ""),
        metrics=metrics,
        evaluator_output=eval_dict,
        prev_dna=state.get("prev_dna"),
    )

    a2a_brief = {
        "sender": "evaluator_agent",
        "recipient": "all",
        "intent": "brief",
        "topicId": ",".join(eval_dict.get("weakTopics", [])),
        "summary": (
            f"Shared Contract published: strong={eval_dict.get('strongTopics', [])}, "
            f"weak={eval_dict.get('weakTopics', [])}, roadmap={eval_dict.get('roadmapHint', {}).get('action', 'no_change')}."
        ),
    }

    return {
        "deterministic_metrics": metrics,
        "evaluator_output": eval_dict,
        "user_dna": user_dna,
        "validation_round": 0,
        "retry_instructions": {},
        "a2a_messages": [a2a_brief],
        "llm_mode": llm_mode,
        "llm_model": llm_model,
        "errors": errors,
    }
