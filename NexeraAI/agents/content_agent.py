from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import json
import time
from typing import Any

from agents.fallbacks import fallback_rewrite
from layer_manager import LAYER_LABELS
from llm import llm
from schemas import GraphState, RewrittenTopicFields

CONTENT_SYSTEM_PROMPT = (
    "You are NexEra's Content Adaptation Agent.\n"
    "Rewrite a topic's theory card directly into the exact UI JSON schema "
    "(layer, layerLabel, duration, title, summary, concepts, exampleLabel, exampleCode, "
    "adaptationNote, changesApplied).\n"
    "Surgical Adaptation Guidelines:\n"
    "- Match the evaluator's rewriteDirective, subTopicActions, and contentBrief.\n"
    "- Preserve each concept's miniSkillId.\n"
    "- Keep strongMiniSkills concise (the learner already knows them).\n"
    "- Focus deeper explanation and exampleCode on weakMiniSkills and mistakesHit.\n"
    "- Match User DNA (bestFormat, surenessProfile): if 'overconfident', show a 'watch it break' counter-example.\n"
    "- Keep concepts to 3 concise {miniSkillId, lead, detail} items.\n"
    "- Write adaptationNote in 1 clear sentence explaining which mini-skill was updated and why."
)

TOPIC_FIELDS_FOR_PROMPT = (
    "id", "title", "layer", "layerLabel", "duration",
    "summary", "concepts", "exampleLabel", "exampleCode",
)


def _build_rewrite_prompt(
    topic: dict[str, Any],
    diagnosis: dict[str, Any],
    topic_metric: dict[str, Any],
    user_dna: dict[str, Any],
    content_brief: dict[str, Any],
    retry_instruction: str,
) -> str:
    """Build the rewrite prompt with topic, diagnosis, brief, DNA, and any validator fix note."""
    current_fields = {key: topic[key] for key in TOPIC_FIELDS_FOR_PROMPT}
    retry_block = f"VALIDATOR FIX INSTRUCTION (MUST FOLLOW):\n{retry_instruction}\n\n" if retry_instruction else ""
    return (
        f"{retry_block}"
        f"Content Brief from Evaluator:\n{json.dumps(content_brief, indent=2)}\n\n"
        f"Current Topic Content:\n{json.dumps(current_fields, indent=2)}\n\n"
        f"Evaluator Diagnosis:\n{json.dumps(diagnosis, indent=2)}\n\n"
        f"Weak Mini-Skills to Fix: {json.dumps(topic_metric.get('weakMiniSkills', []))}\n"
        f"Strong Mini-Skills to Keep Short: {json.dumps(topic_metric.get('strongMiniSkills', []))}\n"
        f"Exact Mistakes Hit: {json.dumps(topic_metric.get('mistakesHit', []))}\n"
        f"Learner User DNA: {json.dumps(user_dna, indent=2)}"
    )


def _apply_small_future_patch(
    topic: dict[str, Any],
    future_hint: str,
    user_dna: dict[str, Any],
) -> dict[str, Any]:
    """Calm small-delta patch for an upcoming topic: keep 80% base intact, add 1 DNA tip."""
    patched = deepcopy(topic)
    advice = (user_dna.get("verdict") or {}).get("teachingAdvice", "")
    tip = future_hint or advice
    patched["adaptationNote"] = f"Upcoming DNA Tip: {tip}"
    patched["exampleCode"] = f"// DNA Watch-Out: {tip}\n{topic['exampleCode']}"
    patched["changesApplied"] = ["Small-delta future tip (core content kept intact)"]
    patched["version"] = int(topic.get("version", 1)) + 1
    return patched


def _adapt_single_topic(
    topic: dict[str, Any],
    diagnosis: dict[str, Any] | None,
    topic_metric: dict[str, Any],
    user_dna: dict[str, Any],
    content_brief: dict[str, Any],
    retry_instruction: str,
) -> tuple[dict[str, Any] | None, str | None]:
    """Rewrite one weak topic surgically and lock its validated L0-L4 layer."""
    if not diagnosis:
        return None, None
    if diagnosis.get("rewriteDirective", {}).get("action", "keep") == "keep":
        return None, None

    topic_id = topic["id"]
    start_time = time.time()
    error_message: str | None = None

    if llm:
        try:
            content_llm = llm.with_structured_output(RewrittenTopicFields)
            rewritten = content_llm.invoke([
                ("system", CONTENT_SYSTEM_PROMPT),
                ("human", _build_rewrite_prompt(
                    topic, diagnosis, topic_metric, user_dna, content_brief, retry_instruction
                )),
            ])
            print(f"[ContentAgent] Rewrote '{topic_id}' via NVIDIA in {time.time() - start_time:.2f}s", flush=True)
        except Exception as exc:
            error_message = f"Content LLM error on '{topic_id}' (used fallback): {exc}"
            print(f"[ContentAgent] {error_message}", flush=True)
            rewritten = fallback_rewrite(topic, diagnosis, topic_metric)
    else:
        rewritten = fallback_rewrite(topic, diagnosis, topic_metric)

    updated_topic = deepcopy(topic)
    updated_topic.update(rewritten.model_dump(exclude={"concepts"}))
    locked_layer = diagnosis["recommendedLayer"]
    updated_topic["layer"] = locked_layer
    updated_topic["layerLabel"] = LAYER_LABELS.get(locked_layer, updated_topic["layerLabel"])
    updated_topic["concepts"] = [concept.model_dump() for concept in rewritten.concepts]
    updated_topic["weakMiniSkills"] = list(topic_metric.get("weakMiniSkills", []))
    updated_topic["mistakesHit"] = list(topic_metric.get("mistakesHit", []))
    updated_topic["recommendedVideoSeconds"] = topic_metric.get("recommendedVideoSeconds")
    updated_topic["recommendedVideoLabel"] = topic_metric.get("recommendedVideoLabel", "")
    updated_topic["version"] = int(topic.get("version", 1)) + 1
    return updated_topic, error_message


def content_agent_node(state: GraphState) -> dict[str, Any]:
    """
    Parallel worker node:
    1. Freeze completed topics so past work stays 100% intact.
    2. Surgically rewrite weak topics in parallel.
    3. Optionally apply 1 calm small-delta tip to the next upcoming topic when futureTopicHint is set.
    """
    evaluator_output = state.get("evaluator_output", {})
    current_topics = state.get("current_topics", [])
    user_dna = state.get("user_dna", {})
    content_brief = evaluator_output.get("contentBrief") or {}
    retry_instruction = (state.get("retry_instructions") or {}).get("content_agent", "")

    completed_ids = set(user_dna.get("completedTopicIds") or [])
    metrics_by_topic = {m["topicId"]: m for m in state.get("deterministic_metrics", [])}
    diagnoses_by_topic = {d["topicId"]: d for d in evaluator_output.get("topics", [])}

    # Skip frozen completed topics so previous content stays intact
    eligible_topics = [t for t in current_topics if t["id"] not in completed_ids]

    def _run_for_topic(topic: dict[str, Any]) -> tuple[dict[str, Any] | None, str | None]:
        topic_id = topic["id"]
        return _adapt_single_topic(
            topic=topic,
            diagnosis=diagnoses_by_topic.get(topic_id),
            topic_metric=metrics_by_topic.get(topic_id, {}),
            user_dna=user_dna,
            content_brief=content_brief,
            retry_instruction=retry_instruction,
        )

    start_time = time.time()
    with ThreadPoolExecutor(max_workers=max(1, len(eligible_topics))) as pool:
        results = list(pool.map(_run_for_topic, eligible_topics))

    proposals: list[dict[str, Any]] = []
    new_errors: list[str] = []
    adapted_ids: set[str] = set()

    for updated_topic, error_message in results:
        if error_message:
            new_errors.append(error_message)
        if updated_topic is not None:
            proposals.append(updated_topic)
            adapted_ids.add(updated_topic["id"])

    # Calm small-delta patch on at most 1 upcoming unattempted topic if Evaluator gave a futureTopicHint
    future_hint = (content_brief.get("futureTopicHint") or evaluator_output.get("futureTopicHint") or "").strip()
    if future_hint:
        for topic in eligible_topics:
            tid = topic["id"]
            metric = metrics_by_topic.get(tid, {})
            unattempted = (metric.get("quizTotal", 0) + metric.get("scenarioTotal", 0)) == 0
            if unattempted and tid not in adapted_ids:
                proposals.append(_apply_small_future_patch(topic, future_hint, user_dna))
                break

    a2a_msg = {
        "sender": "content_agent",
        "recipient": "validator_agent",
        "intent": "propose",
        "topicId": ",".join(p["id"] for p in proposals),
        "summary": f"Proposed {len(proposals)} topic adaptation(s); kept {len(completed_ids)} completed topic(s) frozen.",
    }
    print(f"[ContentAgent] Proposed {len(proposals)} topic(s) in {time.time() - start_time:.2f}s", flush=True)
    return {"content_proposals": proposals, "a2a_messages": [a2a_msg], "errors": new_errors}
