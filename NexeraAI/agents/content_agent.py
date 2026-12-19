import json
import time
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from typing import Any

from config import NVIDIA_API_KEY
from layer_manager import LAYER_LABELS
from llm import invoke_structured_nvidia
from schemas import GraphState, RewrittenTopicFields


def _fallback_rewrite(
    topic: dict[str, Any],
    diagnosis: dict[str, Any],
) -> RewrittenTopicFields:
    directive = diagnosis["rewriteDirective"]
    action = directive["action"]
    layer = diagnosis["recommendedLayer"]
    next_label = LAYER_LABELS.get(layer, topic["layerLabel"])

    if action == "add_code_walkthrough":
        return RewrittenTopicFields(
            layer=layer,
            layerLabel=next_label,
            duration=topic["duration"],
            title=topic["title"],
            summary=(
                f"{topic['summary']} (Adapted: focus on turning the concept into a "
                "working step-by-step pattern.)"
            ),
            concepts=[
                {
                    "lead": f"Step 1 · {topic['concepts'][0]['lead']}",
                    "detail": topic["concepts"][0]["detail"],
                },
                {
                    "lead": "Step 2 · Spot the Common Pitfall",
                    "detail": directive["reason"],
                },
                {
                    "lead": "Step 3 · Verify Before Submitting",
                    "detail": directive["instructions"],
                },
            ],
            exampleLabel=f"Guided Walkthrough · {topic['exampleLabel']}",
            exampleCode=f"// Guided Focus: {directive['reason']}\n{topic['exampleCode']}",
            adaptationNote=directive["reason"],
            changesApplied=["Kept theory brief", "Added guided walkthrough framing"],
        )

    if action == "raise_challenge":
        return RewrittenTopicFields(
            layer=layer,
            layerLabel=next_label,
            duration=topic["duration"],
            title=topic["title"],
            summary=f"{topic['summary']} Ready for edge cases and production constraints.",
            concepts=[
                *topic["concepts"][:2],
                {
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
        layer=layer,
        layerLabel=next_label,
        duration=topic["duration"],
        title=topic["title"],
        summary=f"Simplified Core Idea: {topic['summary']}",
        concepts=[
            {
                "lead": f"Plain Intuition · {c['lead']}",
                "detail": c["detail"],
            }
            for c in topic["concepts"][:3]
        ],
        exampleLabel=f"Step-by-Step · {topic['exampleLabel']}",
        exampleCode=topic["exampleCode"],
        adaptationNote=directive["reason"],
        changesApplied=["Added foundational scaffolding", "Simplified concept wording"],
    )


def content_agent_node(state: GraphState) -> dict[str, Any]:
    evaluator_output = state.get("evaluator_output", {})
    current_topics = state.get("current_topics", [])
    metrics_by_id = {
        m["topicId"]: m for m in state.get("deterministic_metrics", [])
    }
    diagnoses_by_id = {
        d["topicId"]: d for d in evaluator_output.get("topics", [])
    }
    errors = list(state.get("errors", []))
    adapted_topics: list[dict[str, Any]] = []

    system_prompt = (
        "You are LearnFlow's Content Adaptation Agent.\n"
        "Rewrite a topic's theory card directly into the exact UI JSON schema "
        "(layer, layerLabel, duration, title, summary, concepts, exampleLabel, exampleCode, "
        "adaptationNote, changesApplied).\n"
        "Guidelines:\n"
        "- Match the evaluator's rewriteDirective action and instructions.\n"
        "- Keep concepts to 3 concise {lead, detail} items.\n"
        "- Make exampleCode practical, runnable-looking, and directly tied to what the learner missed.\n"
        "- Write adaptationNote in 1 clear sentence explaining why the content was updated."
    )

    def _adapt_single_topic(topic: dict[str, Any]) -> tuple[dict[str, Any] | None, str | None]:
        tid = topic["id"]
        diagnosis = diagnoses_by_id.get(tid)
        if not diagnosis:
            return None, None

        action = diagnosis.get("rewriteDirective", {}).get("action", "keep")
        if action == "keep":
            return None, None

        metric = metrics_by_id.get(tid, {})
        user_prompt = (
            f"Current Topic Content:\n{json.dumps({k: topic[k] for k in ('id', 'title', 'layer', 'layerLabel', 'duration', 'summary', 'concepts', 'exampleLabel', 'exampleCode')}, indent=2)}\n\n"
            f"Evaluator Diagnosis:\n{json.dumps(diagnosis, indent=2)}\n\n"
            f"Learner Question Details:\n{json.dumps(metric.get('questions', []), indent=2)}"
        )

        t_topic = time.time()
        err: str | None = None
        rewritten: RewrittenTopicFields
        if NVIDIA_API_KEY:
            try:
                rewritten = invoke_structured_nvidia(
                    system_prompt=system_prompt,
                    user_prompt=user_prompt,
                    schema_model=RewrittenTopicFields,
                )
                print(
                    f"[ContentAgent] Rewrote '{tid}' via NVIDIA in {time.time() - t_topic:.2f}s",
                    flush=True,
                )
            except Exception as exc:
                err = f"Content LLM error on '{tid}' (used fallback): {exc}"
                print(f"[ContentAgent] {err}", flush=True)
                rewritten = _fallback_rewrite(topic, diagnosis)
        else:
            rewritten = _fallback_rewrite(topic, diagnosis)

        updated = deepcopy(topic)
        updated.update(rewritten.model_dump(exclude={"concepts"}))
        # Always lock layer & layerLabel to the validated diagnosis from layer_manager
        locked_layer = diagnosis["recommendedLayer"]
        updated["layer"] = locked_layer
        updated["layerLabel"] = LAYER_LABELS.get(locked_layer, updated["layerLabel"])
        updated["concepts"] = [c.model_dump() for c in rewritten.concepts]
        updated["version"] = int(topic.get("version", 1)) + 1
        return updated, err

    t0 = time.time()
    print(f"[ContentAgent] Adapting topics in parallel...", flush=True)
    with ThreadPoolExecutor(max_workers=max(1, len(current_topics))) as pool:
        results = list(pool.map(_adapt_single_topic, current_topics))

    for updated, err in results:
        if err:
            errors.append(err)
        if updated is not None:
            adapted_topics.append(updated)

    print(
        f"[ContentAgent] Adapted {len(adapted_topics)} topic(s) in {time.time() - t0:.2f}s",
        flush=True,
    )

    return {
        "adapted_topics": adapted_topics,
        "errors": errors,
    }
