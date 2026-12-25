from copy import deepcopy
import json
import re
from typing import Any

from config import NVIDIA_MODEL
from llm import llm
from schemas import AgentCheckResult, GraphState, ValidationVerdict, WorkerAgentName

MAX_VALIDATION_RETRIES = 3
WORKER_AGENTS: tuple[WorkerAgentName, ...] = ("content_agent", "video_agent", "roadmap_agent")

VALIDATOR_SYSTEM_PROMPT = (
    "You are NexEra's Reflective Validator Agent.\n"
    "Review the Evaluator's Shared Contract, the learner's User DNA, and the proposals from "
    "3 parallel specialist agents: content_agent, video_agent, and roadmap_agent.\n"
    "Check true semantic alignment across ALL 3 together:\n"
    "1. content_agent: Did it rewrite weak topics to fix the exact weakMiniSkills & mistakesHit "
    "in a tone matching User DNA? Did it keep completed topics frozen and code practical?\n"
    "2. video_agent: Does the chosen YouTube video genuinely teach the exact concept that "
    "content_agent wrote (not just a vague intro or unrelated topic), within the time bound?\n"
    "3. roadmap_agent: Do all core topics stay on the roadmap? Does any Quick-Fix or Bonus node "
    "agree with the Evaluator's judgment and content_agent's adaptation?\n\n"
    "Rules:\n"
    "- Return exactly 3 entries in 'checks' (one for content_agent, one for video_agent, one for roadmap_agent).\n"
    "- Set status='passed' if an agent's work is good and aligned (do NOT nitpick or force useless retries).\n"
    "- Set status='retry' ONLY for an agent that has a real error or mismatch.\n"
    "- For every 'retry' agent, write a clear 'issue' and an actionable 'fixInstruction'.\n"
    "- For video_agent retries, make 'fixInstruction' include a crisp 4-8 word YouTube search focus.\n"
    "- Set aligned=true only when all 3 agents have status='passed'."
)


# ---------------------------------------------------------------------------
# 1. Fast deterministic helpers (hard guardrails + offline backup)
# ---------------------------------------------------------------------------

def _extract_focus_keywords(topic: dict[str, Any]) -> set[str]:
    raw_terms = list(topic.get("weakMiniSkills") or []) + [topic.get("shortTitle", ""), topic.get("title", "")]
    return {
        word.lower()
        for text in raw_terms
        for word in re.split(r"[._\s\-]+", str(text))
        if len(word) > 2
    }


def _video_matches_keywords(video: dict[str, Any], keywords: set[str]) -> bool:
    if not keywords:
        return True
    searchable = f"{video.get('title', '')} {video.get('reason', '')}".lower()
    return any(word in searchable for word in keywords)


def _check_content_guardrails(
    content_proposals: list[dict[str, Any]],
    completed_ids: set[str],
) -> AgentCheckResult:
    """Hard rule: never touch completed topics, and keep concepts + exampleCode non-empty."""
    for topic in content_proposals:
        if topic["id"] in completed_ids:
            return AgentCheckResult(
                agent="content_agent",
                status="retry",
                issue=f"Completed topic '{topic['id']}' was modified instead of staying frozen.",
                fixInstruction=f"Do not modify completed topic '{topic['id']}'; keep it untouched.",
            )
        if not topic.get("concepts") or not (topic.get("exampleCode") or "").strip():
            return AgentCheckResult(
                agent="content_agent",
                status="retry",
                issue=f"Adapted topic '{topic['id']}' is missing concepts or exampleCode.",
                fixInstruction=f"Provide 3 concise concepts and a runnable exampleCode for '{topic['id']}'.",
            )
    return AgentCheckResult(agent="content_agent", status="passed")


def _check_video_guardrails(
    content_proposals: list[dict[str, Any]],
    video_proposals: dict[str, dict[str, Any]],
    a2a_notes: list[dict[str, Any]],
) -> tuple[AgentCheckResult, dict[str, dict[str, Any]]]:
    """Hard rule: weak topics need a matching video (auto-swap from backups before retrying)."""
    aligned_videos = deepcopy(video_proposals)

    for topic in content_proposals:
        topic_id = topic["id"]
        bundle = aligned_videos.get(topic_id)
        if not bundle or not bundle.get("recommendedVideo"):
            if topic.get("weakMiniSkills"):
                weak_label = " ".join(topic["weakMiniSkills"]).replace(".", " ")
                return AgentCheckResult(
                    agent="video_agent",
                    status="retry",
                    issue=f"Weak adapted topic '{topic_id}' has no recommended video.",
                    fixInstruction=f"{topic['shortTitle']} {weak_label} tutorial",
                ), aligned_videos
            continue

        keywords = _extract_focus_keywords(topic)
        selected = bundle["recommendedVideo"]
        if _video_matches_keywords(selected, keywords):
            continue

        # Instant fix: check backup alternatives before spending a retry round
        alternatives = list(bundle.get("videoAlternatives") or [])
        better_alt = next((alt for alt in alternatives if _video_matches_keywords(alt, keywords)), None)
        if better_alt:
            remaining_alts = [alt for alt in alternatives if alt["id"] != better_alt["id"]]
            remaining_alts.append(selected)
            better_alt["reason"] = f"Realigned by Validator to match content focus on {topic['shortTitle']}."
            aligned_videos[topic_id] = {
                "recommendedVideo": better_alt,
                "videoAlternatives": remaining_alts[:2],
            }
            a2a_notes.append({
                "sender": "validator_agent",
                "recipient": "video_agent",
                "intent": "realign",
                "topicId": topic_id,
                "summary": f"Swapped video to '{better_alt['title']}' to match content_agent's focus.",
            })
        else:
            weak_label = " ".join(topic.get("weakMiniSkills") or [topic["shortTitle"]]).replace(".", " ")
            return AgentCheckResult(
                agent="video_agent",
                status="retry",
                issue=f"Selected video '{selected.get('title')}' does not match content focus on '{weak_label}'.",
                fixInstruction=f"{topic['shortTitle']} {weak_label} tutorial",
            ), aligned_videos

    return AgentCheckResult(agent="video_agent", status="passed"), aligned_videos


def _check_roadmap_guardrails(
    content_proposals: list[dict[str, Any]],
    roadmap_proposal: dict[str, Any],
    current_topics: list[dict[str, Any]],
) -> tuple[AgentCheckResult, dict[str, Any]]:
    """Hard rule: keep all core topics on the roadmap and sync Quick-Fix notes with content."""
    aligned_roadmap = deepcopy(roadmap_proposal or {})
    nodes = aligned_roadmap.get("nodes") or []
    core_ids = {t["id"] for t in current_topics}
    present_ids = {n.get("topicId") for n in nodes}

    missing_core = core_ids - present_ids
    if missing_core:
        return AgentCheckResult(
            agent="roadmap_agent",
            status="retry",
            issue=f"Core topic(s) missing from roadmap: {sorted(missing_core)}.",
            fixInstruction="Keep all core topics on the roadmap; never auto-skip core topics.",
        ), aligned_roadmap

    content_by_id = {t["id"]: t for t in content_proposals}
    for node in nodes:
        if node.get("status") == "repair" and node["topicId"] in content_by_id:
            adapted = content_by_id[node["topicId"]]
            node["layer"] = adapted["layer"]
            if adapted.get("adaptationNote"):
                node["reason"] = adapted["adaptationNote"]

    return AgentCheckResult(agent="roadmap_agent", status="passed"), aligned_roadmap


# ---------------------------------------------------------------------------
# 2. Real LLM Reflective Review (semantic alignment across all 3 agents)
# ---------------------------------------------------------------------------

def _build_validator_prompt(
    evaluator_output: dict[str, Any],
    user_dna: dict[str, Any],
    content_proposals: list[dict[str, Any]],
    video_proposals: dict[str, dict[str, Any]],
    roadmap_proposal: dict[str, Any],
    round_number: int,
) -> str:
    """Keep the prompt compact by sending only the meaningful fields from each agent."""
    compact_content = [
        {
            "id": t["id"],
            "layer": t.get("layer"),
            "weakMiniSkills": t.get("weakMiniSkills", []),
            "mistakesHit": t.get("mistakesHit", []),
            "adaptationNote": t.get("adaptationNote", ""),
            "conceptLeads": [c.get("lead", "") for c in (t.get("concepts") or [])],
            "exampleCodeSnippet": (t.get("exampleCode") or "")[:300],
        }
        for t in content_proposals
    ]
    compact_videos = {
        tid: {
            "title": (bundle.get("recommendedVideo") or {}).get("title"),
            "durationText": (bundle.get("recommendedVideo") or {}).get("durationText"),
            "reason": (bundle.get("recommendedVideo") or {}).get("reason"),
        }
        for tid, bundle in video_proposals.items()
    }
    compact_roadmap = {
        "version": roadmap_proposal.get("version"),
        "changeSummary": roadmap_proposal.get("changeSummary"),
        "nodes": [
            {
                "step": n.get("step"),
                "topicId": n.get("topicId"),
                "status": n.get("status"),
                "layer": n.get("layer"),
                "reason": n.get("reason"),
            }
            for n in (roadmap_proposal.get("nodes") or [])
        ],
    }

    return json.dumps({
        "validationRound": round_number,
        "evaluatorContract": {
            "weakTopics": evaluator_output.get("weakTopics", []),
            "strongTopics": evaluator_output.get("strongTopics", []),
            "overallJudgment": evaluator_output.get("overallJudgment", {}),
            "contentBrief": evaluator_output.get("contentBrief", {}),
            "videoBrief": evaluator_output.get("videoBrief", {}),
            "roadmapHint": evaluator_output.get("roadmapHint", {}),
        },
        "userDna": {
            "completedTopicIds": user_dna.get("completedTopicIds", []),
            "learningStyle": user_dna.get("learningStyle", {}),
            "mentalAbility": user_dna.get("mentalAbility", {}),
            "teachingAdvice": (user_dna.get("verdict") or {}).get("teachingAdvice", ""),
        },
        "agentProposals": {
            "content_agent": compact_content,
            "video_agent": compact_videos,
            "roadmap_agent": compact_roadmap,
        },
    }, indent=2)


def _merge_guardrail_and_llm_checks(
    hard_checks: dict[WorkerAgentName, AgentCheckResult],
    llm_verdict: ValidationVerdict | None,
) -> list[AgentCheckResult]:
    """Always keep all 3 agents in the verdict; hard guardrails win if they failed."""
    llm_by_agent = {c.agent: c for c in (llm_verdict.checks if llm_verdict else [])}
    merged: list[AgentCheckResult] = []

    for agent_name in WORKER_AGENTS:
        hard = hard_checks[agent_name]
        if hard.status == "retry":
            merged.append(hard)
        elif agent_name in llm_by_agent:
            merged.append(llm_by_agent[agent_name])
        else:
            merged.append(hard)
    return merged


# ---------------------------------------------------------------------------
# 3. Main LangGraph Node
# ---------------------------------------------------------------------------

def validator_agent_node(state: GraphState) -> dict[str, Any]:
    """
    Reflective Validator LLM node (with deterministic hard guardrails):
    1. Run fast hard guardrails (frozen topics, backup video swap, core roadmap check).
    2. Call the Validator LLM to semantically review all 3 agents against the Evaluator contract.
    3. Merge verdicts: hard guardrails override if violated; every agent gets passed/retry.
    4. If any agent failed and round < 3 -> send targeted A2A retry_request ONLY to failed agent(s).
    5. Otherwise -> merge aligned videos onto adapted_topics and emit A2A consensus.
    """
    round_number = int(state.get("validation_round", 0))
    evaluator_output = state.get("evaluator_output") or {}
    user_dna = state.get("user_dna") or {}
    content_proposals = deepcopy(state.get("content_proposals") or [])
    video_proposals = state.get("video_proposals") or {}
    roadmap_proposal = state.get("roadmap_proposal") or {}
    current_topics = state.get("current_topics") or []
    completed_ids = set(user_dna.get("completedTopicIds") or [])

    new_a2a: list[dict[str, Any]] = []
    new_errors: list[str] = []

    # Step 1: Hard deterministic guardrails (auto-swap backup video, sync Quick-Fix note)
    content_hard = _check_content_guardrails(content_proposals, completed_ids)
    video_hard, aligned_videos = _check_video_guardrails(content_proposals, video_proposals, new_a2a)
    roadmap_hard, aligned_roadmap = _check_roadmap_guardrails(content_proposals, roadmap_proposal, current_topics)
    hard_checks: dict[WorkerAgentName, AgentCheckResult] = {
        "content_agent": content_hard,
        "video_agent": video_hard,
        "roadmap_agent": roadmap_hard,
    }

    # Step 2: Real LLM semantic reflection across all 3 proposals
    llm_verdict: ValidationVerdict | None = None
    if llm and content_proposals:
        try:
            prompt = _build_validator_prompt(
                evaluator_output, user_dna, content_proposals, aligned_videos, aligned_roadmap, round_number
            )
            validator_llm = llm.with_structured_output(ValidationVerdict)
            llm_verdict = validator_llm.invoke([
                ("system", VALIDATOR_SYSTEM_PROMPT),
                ("human", prompt),
            ])
            print(f"[ValidatorAgent] LLM review ({NVIDIA_MODEL}) completed: aligned={llm_verdict.aligned}", flush=True)
        except Exception as exc:
            err = f"Validator LLM error (used deterministic guardrails): {exc}"
            print(f"[ValidatorAgent] {err}", flush=True)
            new_errors.append(err)

    # Step 3: Merge checks (all 3 agents guaranteed; hard guardrails always enforced)
    checks = _merge_guardrail_and_llm_checks(hard_checks, llm_verdict)
    failed_checks = [c for c in checks if c.status == "retry"]
    all_aligned = len(failed_checks) == 0

    # Step 4: Selective retry ONLY for failed agent(s) (max 3 rounds)
    if not all_aligned and round_number < MAX_VALIDATION_RETRIES:
        retry_instructions: dict[str, str] = {}
        for check in failed_checks:
            retry_instructions[check.agent] = check.fixInstruction
            new_a2a.append({
                "sender": "validator_agent",
                "recipient": check.agent,
                "intent": "retry_request",
                "topicId": "",
                "summary": f"Retry {check.agent}: {check.issue} -> {check.fixInstruction}",
            })
        next_round = round_number + 1
        summary = (
            llm_verdict.summary
            if llm_verdict and llm_verdict.summary
            else f"Mismatch detected in {[c.agent for c in failed_checks]}; retrying only failed agent(s)."
        )
        verdict = ValidationVerdict(aligned=False, roundNumber=next_round, summary=summary, checks=checks)
        print(f"[ValidatorAgent] Round {next_round}/{MAX_VALIDATION_RETRIES}: {summary}", flush=True)
        return {
            "validation_verdict": verdict.model_dump(),
            "validation_round": next_round,
            "retry_instructions": retry_instructions,
            "video_proposals": aligned_videos,
            "roadmap_proposal": aligned_roadmap,
            "a2a_messages": new_a2a,
            "errors": new_errors,
        }

    # Step 5: Consensus reached (or max 3 retries reached) -> merge & finalize
    for topic in content_proposals:
        video_bundle = aligned_videos.get(topic["id"])
        if video_bundle:
            topic["recommendedVideo"] = video_bundle["recommendedVideo"]
            topic["videoAlternatives"] = video_bundle["videoAlternatives"]

    if all_aligned:
        summary = (
            llm_verdict.summary
            if llm_verdict and llm_verdict.summary
            else "All 3 agents aligned (content, video, roadmap consensus reached)."
        )
    else:
        summary = f"Finalized after max {MAX_VALIDATION_RETRIES} validation rounds (remaining notes logged)."

    verdict = ValidationVerdict(aligned=all_aligned, roundNumber=round_number, summary=summary, checks=checks)
    new_a2a.append({
        "sender": "validator_agent",
        "recipient": "all",
        "intent": "consensus",
        "topicId": "",
        "summary": summary,
    })
    print(f"[ValidatorAgent] {summary}", flush=True)

    return {
        "validation_verdict": verdict.model_dump(),
        "retry_instructions": {},
        "adapted_topics": content_proposals,
        "roadmap": aligned_roadmap,
        "a2a_messages": new_a2a,
        "errors": new_errors,
    }
