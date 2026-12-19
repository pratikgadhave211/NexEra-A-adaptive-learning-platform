import json
import time
from typing import Any

from config import NVIDIA_API_KEY, NVIDIA_MODEL
from layer_manager import apply_llm_delta, calculate_base_layer
from llm import invoke_structured_nvidia
from schemas import EvaluatorOutput, GraphState, TopicDiagnosis, TopicRewriteDirective


def compute_deterministic_metrics(
    raw_test_data: dict[str, Any],
    current_topics: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    quizzes = raw_test_data.get("quizzes", [])
    attempts = raw_test_data.get("attempts", [])
    feedback_docs = raw_test_data.get("feedback", [])

    feedback_by_topic = {f["topicId"]: f.get("feedback") for f in feedback_docs}
    note_by_topic = {f["topicId"]: (f.get("note") or "") for f in feedback_docs}

    # Pick the latest attempt per questionId (attempts are already sorted newest-first)
    latest_attempt_by_q: dict[str, dict[str, Any]] = {}
    for attempt in attempts:
        qid = attempt.get("questionId")
        if qid and qid not in latest_attempt_by_q:
            latest_attempt_by_q[qid] = attempt

    quizzes_by_topic: dict[str, list[dict[str, Any]]] = {}
    for q in quizzes:
        quizzes_by_topic.setdefault(q["topicId"], []).append(q)

    metrics: list[dict[str, Any]] = []
    for topic in current_topics:
        tid = topic["id"]
        topic_quizzes = quizzes_by_topic.get(tid, [])

        quiz_total = 0
        quiz_correct = 0
        scenario_total = 0
        scenario_correct = 0
        pace_ratios: list[float] = []
        question_details: list[dict[str, Any]] = []

        for q in topic_quizzes:
            kind = q.get("metadata", {}).get("kind", "quiz")
            latest = latest_attempt_by_q.get(q["_id"])
            time_limit = max(1, float(q.get("timeRequiredSeconds", 60)))

            is_correct = None
            time_taken = None
            pace_ratio = None

            if latest is not None:
                is_correct = latest.get("answered") == q.get("ans")
                time_taken = float(latest.get("time_taken", 0))
                pace_ratio = round(time_taken / time_limit, 2)
                pace_ratios.append(pace_ratio)

                if kind == "scenario":
                    scenario_total += 1
                    scenario_correct += 1 if is_correct else 0
                else:
                    quiz_total += 1
                    quiz_correct += 1 if is_correct else 0

            question_details.append(
                {
                    "kind": kind,
                    "question": q.get("question"),
                    "attempted": latest is not None,
                    "isCorrect": is_correct,
                    "timeTakenSeconds": time_taken,
                    "timeRequiredSeconds": time_limit,
                    "paceRatio": pace_ratio,
                }
            )

        avg_pace_ratio = (
            round(sum(pace_ratios) / len(pace_ratios), 2) if pace_ratios else None
        )
        metric_entry: dict[str, Any] = {
            "topicId": tid,
            "topicTitle": topic["title"],
            "currentLayer": topic["layer"],
            "userFeedback": feedback_by_topic.get(tid),
            "userNote": note_by_topic.get(tid, ""),
            "quizCorrect": quiz_correct,
            "quizTotal": quiz_total,
            "scenarioCorrect": scenario_correct,
            "scenarioTotal": scenario_total,
            "avgPaceRatio": avg_pace_ratio,
            "questions": question_details,
        }
        layer_info = calculate_base_layer(metric_entry)
        metric_entry.update(layer_info)
        metrics.append(metric_entry)

    return metrics


def _fallback_evaluate(metrics: list[dict[str, Any]]) -> EvaluatorOutput:
    diagnoses: list[TopicDiagnosis] = []
    priority_topics: list[str] = []

    for m in metrics:
        tid = m["topicId"]
        q_ok = m["quizTotal"] == 0 or m["quizCorrect"] == m["quizTotal"]
        s_ok = m["scenarioTotal"] == 0 or m["scenarioCorrect"] == m["scenarioTotal"]
        attempted = (m["quizTotal"] + m["scenarioTotal"]) > 0
        pace_ratio = m["avgPaceRatio"] or 0.7
        fb = m["userFeedback"]
        base_layer = m["baseLayer"]
        trust_level = m["trustLevel"]

        if not attempted:
            diagnoses.append(
                TopicDiagnosis(
                    topicId=tid,
                    recommendedLayer=base_layer,
                    layerDelta=0,
                    deltaReason=m.get("baseReason", ""),
                    gapType="none",
                    learnerPace="steady",
                    contentVerdict="effective",
                    evidenceConfidence=trust_level,
                    rewriteDirective=TopicRewriteDirective(
                        action="keep",
                        reason="No test attempts recorded yet for this topic.",
                        instructions="Keep current content unchanged.",
                    ),
                )
            )
            continue

        if q_ok and s_ok:
            action = "raise_challenge" if fb == "Too easy" or pace_ratio < 0.5 else "keep"
            verdict = "too_basic" if fb == "Too easy" else "effective"
            diagnoses.append(
                TopicDiagnosis(
                    topicId=tid,
                    recommendedLayer=base_layer,
                    layerDelta=0,
                    deltaReason=m.get("baseReason", ""),
                    gapType="none",
                    learnerPace="fast" if pace_ratio < 0.65 else "steady",
                    contentVerdict=verdict,
                    evidenceConfidence=max(0.3, trust_level),
                    rewriteDirective=TopicRewriteDirective(
                        action=action,
                        reason="Passed both conceptual quiz and scenario questions.",
                        instructions=(
                            "Make the example more advanced with edge cases."
                            if action == "raise_challenge"
                            else "Keep current content as-is."
                        ),
                    ),
                )
            )
        elif q_ok and not s_ok:
            priority_topics.append(tid)
            diagnoses.append(
                TopicDiagnosis(
                    topicId=tid,
                    recommendedLayer=base_layer,
                    layerDelta=0,
                    deltaReason=m.get("baseReason", ""),
                    gapType="applied",
                    learnerPace="needs_support" if pace_ratio > 0.9 else "steady",
                    contentVerdict="theory_ok_needs_examples",
                    evidenceConfidence=max(0.3, trust_level),
                    rewriteDirective=TopicRewriteDirective(
                        action="add_code_walkthrough",
                        reason="Passed the quiz but missed the applied scenario question.",
                        instructions=(
                            "Keep theory brief and rewrite concepts + exampleCode as a "
                            "step-by-step broken-vs-fixed walkthrough addressing the missed scenario."
                        ),
                    ),
                )
            )
        else:
            priority_topics.append(tid)
            gap = "rushed" if pace_ratio < 0.4 else "conceptual"
            diagnoses.append(
                TopicDiagnosis(
                    topicId=tid,
                    recommendedLayer=base_layer,
                    layerDelta=0,
                    deltaReason=m.get("baseReason", ""),
                    gapType=gap,
                    learnerPace="fast" if gap == "rushed" else "needs_support",
                    contentVerdict="too_dense" if fb == "Too hard" else "theory_ok_needs_examples",
                    evidenceConfidence=max(0.3, trust_level),
                    rewriteDirective=TopicRewriteDirective(
                        action="simplify_scaffolding",
                        reason="Missed conceptual quiz questions; foundational scaffolding is needed.",
                        instructions=(
                            "Simplify the summary and core concepts with plain-language intuition "
                            "and an easy step-by-step example."
                        ),
                    ),
                )
            )

    suggested_path = (
        "fast_track"
        if not priority_topics
        else ("guided_foundation" if len(priority_topics) >= 2 else "project_first")
    )
    pattern = (
        "Strong conceptual and applied mastery across all topics."
        if not priority_topics
        else f"Needs targeted reinforcement on: {', '.join(priority_topics)}."
    )

    return EvaluatorOutput(
        suggestedPath=suggested_path,
        patternSummary=pattern,
        priorityTopics=priority_topics,
        topics=diagnoses,
    )


def evaluator_feedback_agent_node(state: GraphState) -> dict[str, Any]:
    raw_test_data = state.get("raw_test_data", {})
    current_topics = state.get("current_topics", [])
    errors = list(state.get("errors", []))

    metrics = compute_deterministic_metrics(raw_test_data, current_topics)

    system_prompt = (
        "You are LearnFlow's Evaluator and Feedback Analysis Agent.\n"
        "Analyze per-topic Quiz (conceptual) vs Scenario (applied) accuracy, "
        "paceRatio (time_taken / timeRequiredSeconds), learner feedback "
        "('Too easy', 'Right', 'Too hard'), and userNote.\n"
        "Never label the whole student with one 'slow/fast' label; diagnose skill-by-skill.\n"
        "Layer Rules (CRITICAL):\n"
        "- Each topic already has a rule-calculated 'baseLayer', 'skillScore', and 'trustLevel'.\n"
        "- Do NOT invent an arbitrary layer. Start from 'baseLayer' and set 'layerDelta' to 0 unless "
        "qualitative evidence (like userFeedback or userNote) justifies a -1 or +1 step tweak.\n"
        "- Set 'deltaReason' briefly explaining why layerDelta is -1, 0, or +1.\n"
        "Adaptation Rules:\n"
        "- Quiz right + Scenario wrong => gapType='applied', action='add_code_walkthrough'.\n"
        "- Quiz wrong + Scenario wrong => gapType='prerequisite' or 'conceptual', action='simplify_scaffolding'.\n"
        "- Fast (paceRatio < 0.4) + wrong => gapType='rushed'.\n"
        "- Both right + 'Too easy' => contentVerdict='too_basic', action='raise_challenge'.\n"
        "- Both right + steady => action='keep'.\n"
        "Only prioritize topics that need adaptation in priorityTopics."
    )

    user_prompt = (
        "Here are the learner's measured metrics per topic:\n"
        f"{json.dumps(metrics, indent=2)}"
    )

    llm_mode = "fallback"
    llm_model = "deterministic-rules"
    evaluator_output: EvaluatorOutput
    t0 = time.time()
    print(f"[EvaluatorAgent] Running diagnosis across {len(metrics)} topics...", flush=True)

    if NVIDIA_API_KEY:
        try:
            evaluator_output = invoke_structured_nvidia(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                schema_model=EvaluatorOutput,
            )
            llm_mode = "nvidia"
            llm_model = NVIDIA_MODEL
            print(
                f"[EvaluatorAgent] Completed via {NVIDIA_MODEL} in {time.time() - t0:.2f}s",
                flush=True,
            )
        except Exception as exc:
            err_msg = f"Evaluator LLM error (used fallback): {exc}"
            print(f"[EvaluatorAgent] {err_msg}", flush=True)
            errors.append(err_msg)
            evaluator_output = _fallback_evaluate(metrics)
    else:
        print("[EvaluatorAgent] NVIDIA_API_KEY not set, using fallback.", flush=True)
        errors.append("NVIDIA_API_KEY not set (used fallback evaluator).")
        evaluator_output = _fallback_evaluate(metrics)

    # Enforce deterministic baseLayer + clamped +/-1 LLM delta for every topic
    metrics_by_id = {m["topicId"]: m for m in metrics}
    for diag in evaluator_output.topics:
        m = metrics_by_id.get(diag.topicId)
        if not m:
            continue
        locked = apply_llm_delta(
            base_layer=m["baseLayer"],
            current_layer=m["currentLayer"],
            delta=diag.layerDelta,
            trust_level=m["trustLevel"],
            user_feedback=m.get("userFeedback"),
            user_note=m.get("userNote", ""),
        )
        diag.recommendedLayer = locked["finalLayer"]
        diag.evidenceConfidence = m["trustLevel"]
        if locked["guardrailNote"]:
            diag.deltaReason = (
                f"{diag.deltaReason} ({locked['guardrailNote']})".strip()
            )

    return {
        "deterministic_metrics": metrics,
        "evaluator_output": evaluator_output.model_dump(),
        "llm_mode": llm_mode,
        "llm_model": llm_model,
        "errors": errors,
    }
