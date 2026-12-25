from typing import Any


def _blend_average(previous_value: float | None, latest_value: float, new_weight: float = 0.4) -> float:
    """Smoothly mix 60% past average + 40% latest value so 1 quiz never swings DNA wildly."""
    if previous_value is None:
        return round(latest_value, 2)
    return round((1.0 - new_weight) * previous_value + new_weight * latest_value, 2)


def _classify_theory_vs_code(
    quiz_correct: int,
    quiz_total: int,
    scenario_correct: int,
    scenario_total: int,
    previous_label: str,
    has_new_scores: bool,
) -> str:
    """Compare conceptual quiz accuracy vs applied scenario accuracy."""
    if quiz_total > 0 and scenario_total > 0:
        quiz_accuracy = quiz_correct / quiz_total
        scenario_accuracy = scenario_correct / scenario_total
        if quiz_accuracy - scenario_accuracy >= 0.25:
            return "theory_strong_code_needs_practice"
        if scenario_accuracy - quiz_accuracy >= 0.25:
            return "hands_on_needs_theory"
    return previous_label if not has_new_scores else "balanced"


def _classify_pace_habit(avg_pace: float, avg_score: float) -> str:
    """Determine whether the student is rushing, fast & accurate, slow, or steady."""
    if avg_pace < 0.55 and avg_score < 0.65:
        return "fast_but_rushed"
    if avg_pace < 0.65 and avg_score >= 0.80:
        return "fast_and_accurate"
    if avg_pace > 1.10:
        return "needs_extra_time"
    return "steady"


def _classify_sureness(
    new_overconfident: int,
    total_overconfident: int,
    new_underconfident: int,
    total_underconfident: int,
    avg_score: float,
) -> str:
    """Compare how sure the student felt vs whether they got questions right."""
    if new_overconfident > 0 or (total_overconfident >= 2 and avg_score < 0.80):
        return "overconfident"
    if new_underconfident > 0 or (total_underconfident >= 2 and avg_score >= 0.75):
        return "underconfident"
    return "calibrated"


def _pick_best_teaching_format(concept_vs_code: str, support_need: str) -> str:
    """Choose the best default teaching format for future lessons."""
    if concept_vs_code == "theory_strong_code_needs_practice":
        return "code_walkthrough"
    if support_need == "high":
        return "short_video_clip"
    if concept_vs_code == "hands_on_needs_theory":
        return "visual_diagram"
    return "concise_text"


def _evolve_verdict(
    previous_verdict: dict[str, str],
    llm_verdict: dict[str, str],
    has_new_scores: bool,
    concept_vs_code: str,
    support_need: str,
    avg_score: float,
    pace_habit: str,
    sureness_profile: str,
    best_format: str,
) -> dict[str, str]:
    """Keep existing verdict calm if no new scores; otherwise use evolved LLM text or plain fallback."""
    has_llm_text = any(
        llm_verdict.get(field)
        for field in ("technicalSummary", "mentalSummary", "behavioralSummary", "teachingAdvice")
    )

    if not has_new_scores and previous_verdict:
        return dict(previous_verdict)

    if has_llm_text:
        return {
            "technicalSummary": llm_verdict.get("technicalSummary") or previous_verdict.get("technicalSummary", ""),
            "mentalSummary": llm_verdict.get("mentalSummary") or previous_verdict.get("mentalSummary", ""),
            "behavioralSummary": llm_verdict.get("behavioralSummary") or previous_verdict.get("behavioralSummary", ""),
            "teachingAdvice": llm_verdict.get("teachingAdvice") or previous_verdict.get("teachingAdvice", ""),
        }

    return {
        "technicalSummary": f"Technical profile is {concept_vs_code.replace('_', ' ')}.",
        "mentalSummary": f"Reasoning support level is {support_need} with avg mastery {avg_score}.",
        "behavioralSummary": f"Pacing is {pace_habit.replace('_', ' ')} with {sureness_profile} sureness.",
        "teachingAdvice": f"Lead future lessons with {best_format.replace('_', ' ')} examples.",
    }


def build_user_dna(
    user_id: str,
    course_id: str,
    metrics: list[dict[str, Any]],
    evaluator_output: dict[str, Any],
    prev_dna: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Create or smoothly evolve the student's User DNA across evaluations:
    1. Keep past skills, traps, and completed topics so per-topic quizzes don't wipe history.
    2. Collect new accuracy, speed, mistake, and sureness signals from attempted topics.
    3. Blend numeric averages smoothly and evolve the plain-English verdict.
    """
    previous = prev_dna or {}
    previous_tech = previous.get("technicalAbility") or {}
    previous_mental = previous.get("mentalAbility") or {}
    diagnosis_by_topic = {d["topicId"]: d for d in evaluator_output.get("topics", [])}

    # 1. Start from previous history so untouched topics stay preserved
    skills: dict[str, dict[str, Any]] = dict(previous_tech.get("skills") or {})
    recurring_traps: list[str] = list(previous_tech.get("recurringTraps") or [])
    completed_topic_ids: list[str] = list(previous.get("completedTopicIds") or [])

    quiz_correct = quiz_total = scenario_correct = scenario_total = 0
    topic_scores: list[float] = []
    topic_paces: list[float] = []
    too_hard_count = 0
    new_overconfident = 0
    new_underconfident = 0

    # 2. Read fresh signals from each topic in this evaluation
    for topic_metric in metrics:
        topic_id = topic_metric["topicId"]
        was_attempted = (topic_metric.get("quizTotal", 0) + topic_metric.get("scenarioTotal", 0)) > 0
        diagnosis = diagnosis_by_topic.get(topic_id, {})
        layer = diagnosis.get("recommendedLayer", topic_metric.get("baseLayer", topic_metric["currentLayer"]))

        if was_attempted or topic_id not in skills:
            skills[topic_id] = {
                "layer": layer,
                "skillScore": topic_metric.get("skillScore"),
                "trustLevel": topic_metric.get("trustLevel", 0.0),
            }

        if not was_attempted:
            continue

        quiz_correct += topic_metric.get("quizCorrect", 0)
        quiz_total += topic_metric.get("quizTotal", 0)
        scenario_correct += topic_metric.get("scenarioCorrect", 0)
        scenario_total += topic_metric.get("scenarioTotal", 0)

        if topic_metric.get("skillScore") is not None:
            score_value = float(topic_metric["skillScore"])
            topic_scores.append(score_value)
            if score_value >= 0.72 and topic_id not in completed_topic_ids:
                completed_topic_ids.append(topic_id)

        if topic_metric.get("avgPaceRatio") is not None:
            topic_paces.append(float(topic_metric["avgPaceRatio"]))
        if topic_metric.get("userFeedback") == "Too hard":
            too_hard_count += 1

        # Move most recent mistakes to the front of recurring_traps
        for mistake in topic_metric.get("mistakesHit", []):
            if mistake in recurring_traps:
                recurring_traps.remove(mistake)
            recurring_traps.insert(0, mistake)

        for question in topic_metric.get("questions", []):
            if not question.get("attempted"):
                continue
            sureness = question.get("sureness")
            if sureness == "high" and question.get("isCorrect") is False:
                new_overconfident += 1
            elif sureness == "low" and question.get("isCorrect") is True:
                new_underconfident += 1

    # 3. Blend scores/pace smoothly and derive technical, mental & style traits
    has_new_scores = len(topic_scores) > 0
    latest_avg_score = (sum(topic_scores) / len(topic_scores)) if has_new_scores else previous_mental.get("avgScore", 0.5)
    latest_avg_pace = (sum(topic_paces) / len(topic_paces)) if topic_paces else previous_mental.get("avgPace", 0.7)

    avg_score = _blend_average(previous_mental.get("avgScore"), latest_avg_score)
    avg_pace = _blend_average(previous_mental.get("avgPace"), latest_avg_pace)

    concept_vs_code = _classify_theory_vs_code(
        quiz_correct, quiz_total, scenario_correct, scenario_total,
        previous_tech.get("conceptVsCode", "balanced"), has_new_scores,
    )
    pace_habit = _classify_pace_habit(avg_pace, avg_score)

    total_overconfident = int(previous_mental.get("overconfidentMisses", 0)) + new_overconfident
    total_underconfident = int(previous_mental.get("underconfidentWins", 0)) + new_underconfident
    sureness_profile = _classify_sureness(
        new_overconfident, total_overconfident, new_underconfident, total_underconfident, avg_score
    )

    if avg_score < 0.50 or too_hard_count >= 2:
        support_need = "high"
    elif avg_score >= 0.85 and too_hard_count == 0:
        support_need = "low"
    else:
        support_need = "medium"

    best_format = _pick_best_teaching_format(concept_vs_code, support_need)

    # 4. Evolve plain-English verdict and keep last 5 versions in history
    verdict = _evolve_verdict(
        previous_verdict=previous.get("verdict") or {},
        llm_verdict=evaluator_output.get("userDnaVerdict") or {},
        has_new_scores=has_new_scores,
        concept_vs_code=concept_vs_code,
        support_need=support_need,
        avg_score=avg_score,
        pace_habit=pace_habit,
        sureness_profile=sureness_profile,
        best_format=best_format,
    )

    next_version = int(previous.get("evaluationsCount", 0)) + 1
    verdict_history = list(previous.get("verdictHistory") or [])
    verdict_history.append({"dnaVersion": next_version, **verdict})

    return {
        "userId": user_id,
        "courseId": course_id,
        "dnaVersion": next_version,
        "evaluationsCount": next_version,
        "completedTopicIds": completed_topic_ids,
        "verdict": verdict,
        "verdictHistory": verdict_history[-5:],
        "technicalAbility": {
            "skills": skills,
            "conceptVsCode": concept_vs_code,
            "recurringTraps": recurring_traps[:5],
        },
        "mentalAbility": {
            "avgScore": avg_score,
            "avgPace": avg_pace,
            "paceHabit": pace_habit,
            "surenessProfile": sureness_profile,
            "supportNeed": support_need,
            "overconfidentMisses": total_overconfident,
            "underconfidentWins": total_underconfident,
        },
        "learningStyle": {
            "bestFormat": best_format,
        },
    }
