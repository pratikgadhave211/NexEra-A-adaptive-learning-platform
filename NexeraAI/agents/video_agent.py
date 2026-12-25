from concurrent.futures import ThreadPoolExecutor
import json
import re
import time
import urllib.parse
import urllib.request
from typing import Any
from pydantic import BaseModel, Field

from llm import llm
from schemas import GraphState


class VideoSearchPlan(BaseModel):
    query: str = Field(description="Concise YouTube search query (4-8 words)")
    focusReason: str = Field(description="1-line reason why this query targets the learner's gap")


class VideoPickDecision(BaseModel):
    selectedVideoId: str = Field(description="Exact videoId chosen from the candidate list")
    reason: str = Field(description="1 clear sentence explaining why this video best fits the learner")
    suggestedFocusTip: str = Field(description="Short tip on what to pay attention to while watching")


def _parse_duration_seconds(duration_text: str) -> int | None:
    """Convert '8:42' or '1:02:15' into total seconds."""
    parts = [part for part in (duration_text or "").strip().split(":") if part.isdigit()]
    if len(parts) == 2:
        return int(parts[0]) * 60 + int(parts[1])
    if len(parts) == 3:
        return int(parts[0]) * 3600 + int(parts[1]) * 60 + int(parts[2])
    return None


def _parse_view_count(view_text: str) -> int:
    digits_only = re.sub(r"[^\d]", "", view_text or "")
    return int(digits_only) if digits_only else 0


def search_youtube_live(query: str, max_results: int = 12) -> list[dict[str, Any]]:
    """Search YouTube live without an API key and return real video metadata."""
    search_url = "https://www.youtube.com/results?search_query=" + urllib.parse.quote_plus(query)
    request = urllib.request.Request(
        search_url,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Accept-Language": "en-US,en;q=0.9",
        },
    )
    with urllib.request.urlopen(request, timeout=10) as response:
        html = response.read().decode("utf-8", errors="ignore")

    match = re.search(r"var ytInitialData = (\{.*?\});</script>", html, re.DOTALL)
    if not match:
        return []

    payload = json.loads(match.group(1))
    sections = (
        payload.get("contents", {})
        .get("twoColumnSearchResultsRenderer", {})
        .get("primaryContents", {})
        .get("sectionListRenderer", {})
        .get("contents", [])
    )

    videos: list[dict[str, Any]] = []
    for section in sections:
        items = section.get("itemSectionRenderer", {}).get("contents", [])
        for item in items:
            renderer = item.get("videoRenderer")
            if not renderer or not renderer.get("videoId"):
                continue

            duration_text = (renderer.get("lengthText") or {}).get("simpleText", "")
            duration_seconds = _parse_duration_seconds(duration_text)
            if duration_seconds is None:
                continue  # Skip livestreams or Shorts without a standard duration

            title = "".join(r.get("text", "") for r in (renderer.get("title") or {}).get("runs", [])).strip()
            channel = "".join(r.get("text", "") for r in (renderer.get("ownerText") or {}).get("runs", [])).strip()
            snippet_runs = (
                (renderer.get("detailedMetadataSnippets") or [{}])[0]
                .get("snippetText", {})
                .get("runs", [])
            )
            snippet = "".join(r.get("text", "") for r in snippet_runs).strip()
            views = _parse_view_count((renderer.get("viewCountText") or {}).get("simpleText", ""))

            videos.append({
                "videoId": renderer["videoId"],
                "title": title,
                "channel": channel,
                "durationText": duration_text,
                "durationSeconds": duration_seconds,
                "views": views,
                "snippet": snippet,
                "url": f"https://www.youtube.com/watch?v={renderer['videoId']}",
            })
            if len(videos) >= max_results:
                return videos
    return videos


def _filter_and_rank_candidates(
    raw_videos: list[dict[str, Any]],
    weak_mini_skills: list[str],
    mistakes_hit: list[str],
    min_minutes: int,
    max_minutes: int,
    disliked_ids: set[str],
) -> list[dict[str, Any]]:
    """Filter by time bound & dislikes, then sort by traction + keyword relevance + views."""
    min_seconds, max_seconds = min_minutes * 60, max_minutes * 60
    filtered = [
        video for video in raw_videos
        if min_seconds <= video["durationSeconds"] <= max_seconds
        and video["videoId"] not in disliked_ids
    ]

    keywords = {
        word.lower()
        for text in (*weak_mini_skills, *mistakes_hit)
        for word in re.split(r"[._\s]+", text)
        if len(word) > 2
    }

    def _quality_score(video: dict[str, Any]) -> tuple[int, int, int]:
        searchable_text = f"{video['title']} {video['snippet']}".lower()
        keyword_hits = sum(1 for kw in keywords if kw in searchable_text)
        has_traction = 1 if video["views"] >= 1000 else 0
        return (has_traction, keyword_hits, video["views"])

    filtered.sort(key=_quality_score, reverse=True)
    return filtered[:6]


def recommend_video_for_learner(
    topic_title: str,
    recommended_layer: str,
    weak_mini_skills: list[str],
    mistakes_hit: list[str],
    user_dna: dict[str, Any],
    max_minutes: int = 10,
    min_minutes: int = 2,
    disliked_ids: list[str] | None = None,
    query_hint: str = "",
    validator_feedback: str = "",
) -> dict[str, Any]:
    """
    1. Use Evaluator's query_hint (or craft a sharp query if Validator asked for a retry).
    2. Search YouTube live and filter strictly within [min_minutes, max_minutes].
    3. Ask NVIDIA LLM to pick the single best real videoId from the filtered list.
    """
    best_format = (user_dna.get("learningStyle") or {}).get("bestFormat", "code_walkthrough")
    sureness = (user_dna.get("mentalAbility") or {}).get("surenessProfile", "calibrated")

    # 1. Build targeted search query
    short_hint = query_hint.strip()
    is_short_query = bool(short_hint) and len(short_hint.split()) <= 8
    fallback_query = f"{topic_title} {' '.join(weak_mini_skills[:1])} {best_format.replace('_', ' ')} tutorial".strip()
    if is_short_query and not validator_feedback:
        search_plan = VideoSearchPlan(query=short_hint, focusReason="Targeted query from Evaluator.")
    elif validator_feedback and len(validator_feedback.split()) <= 8:
        search_plan = VideoSearchPlan(query=validator_feedback.strip(), focusReason="Targeted retry query from Validator.")
    else:
        search_plan = VideoSearchPlan(query=fallback_query, focusReason="Deterministic query from weak mini-skill and style.")
        if llm:
            try:
                query_llm = llm.with_structured_output(VideoSearchPlan)
                search_plan = query_llm.invoke([
                    ("system", (
                        "You are NexEra's Video Recommendation Agent.\n"
                        "Create one crisp YouTube search query (4-8 words) to fix the learner's exact gap.\n"
                        "Match their layer (L0/L1 = beginner/visual, L2 = code walkthrough, L3/L4 = advanced/edge cases), "
                        "bestFormat, and any validatorFeedback. Do NOT include quotes or operators."
                    )),
                    ("human", json.dumps({
                        "topicTitle": topic_title, "layer": recommended_layer,
                        "weakMiniSkills": weak_mini_skills, "mistakesHit": mistakes_hit,
                        "bestFormat": best_format, "surenessProfile": sureness,
                        "maxMinutes": max_minutes, "validatorFeedback": validator_feedback,
                    }, indent=2)),
                ])
            except Exception as exc:
                print(f"[VideoAgent] Query LLM fallback: {exc}", flush=True)

    # 2. Live YouTube search + time-bound filter
    raw_videos = search_youtube_live(search_plan.query, max_results=15)
    top_candidates = _filter_and_rank_candidates(
        raw_videos, weak_mini_skills, mistakes_hit, min_minutes, max_minutes, set(disliked_ids or [])
    )

    if not top_candidates:
        return {
            "query": search_plan.query,
            "focusReason": search_plan.focusReason,
            "selected": None,
            "alternatives": [],
            "reason": f"No YouTube videos found within {min_minutes}-{max_minutes} min for '{search_plan.query}'.",
        }

    # 3. Pick the best real videoId from the filtered candidates
    chosen_video = top_candidates[0]
    pick_reason = f"Selected top-ranked clip within your {max_minutes} min limit."
    watch_tip = "Pause and try writing the example yourself as you watch."

    if llm:
        try:
            rank_llm = llm.with_structured_output(VideoPickDecision)
            decision = rank_llm.invoke([
                ("system", (
                    "You are NexEra's Video Recommendation Agent.\n"
                    "Pick the SINGLE best videoId from the provided real YouTube candidates.\n"
                    "You MUST choose an exact videoId from the list. Prefer clear teaching matching "
                    "the learner's layer, weakMiniSkills, mistakesHit, bestFormat, validatorFeedback, and time bound."
                )),
                ("human", json.dumps({
                    "learner": {
                        "topicTitle": topic_title, "layer": recommended_layer,
                        "weakMiniSkills": weak_mini_skills, "mistakesHit": mistakes_hit,
                        "bestFormat": best_format, "surenessProfile": sureness,
                        "timeBoundMinutes": f"{min_minutes}-{max_minutes} min",
                        "validatorFeedback": validator_feedback,
                    },
                    "candidates": top_candidates,
                }, indent=2)),
            ])
            matched = next((v for v in top_candidates if v["videoId"] == decision.selectedVideoId), None)
            if matched:
                chosen_video = matched
                pick_reason = decision.reason
                watch_tip = decision.suggestedFocusTip
        except Exception as exc:
            print(f"[VideoAgent] Rank LLM fallback: {exc}", flush=True)

    alternatives = [v for v in top_candidates if v["videoId"] != chosen_video["videoId"]][:2]
    return {
        "query": search_plan.query,
        "focusReason": search_plan.focusReason,
        "timeBoundMinutes": f"{min_minutes}-{max_minutes} min",
        "selected": chosen_video,
        "reason": pick_reason,
        "suggestedFocusTip": watch_tip,
        "alternatives": alternatives,
    }


def _format_for_ui(video: dict[str, Any], reason: str = "", tip: str = "", time_bound: str = "") -> dict[str, Any]:
    """Convert a YouTube candidate into the compact shape expected by content.jsx."""
    return {
        "id": video["videoId"],
        "title": video["title"],
        "channel": video["channel"],
        "durationText": video.get("durationText", ""),
        "url": video["url"],
        "reason": reason,
        "suggestedFocusTip": tip,
        "timeBoundMinutes": time_bound,
    }


def _pick_max_minutes_from_dna(user_dna: dict[str, Any]) -> int:
    """Choose the video duration cap based on the learner's pace & support needs."""
    mental = user_dna.get("mentalAbility", {})
    if mental.get("paceHabit") == "fast_and_accurate":
        return 6
    if mental.get("supportNeed") == "high":
        return 8
    return 10


def video_agent_node(state: GraphState) -> dict[str, Any]:
    """
    Parallel worker node: runs independently of content_agent using Evaluator's videoBrief
    (or Validator's retry_instructions on a targeted retry) and writes to video_proposals.
    """
    evaluator_output = state.get("evaluator_output", {})
    video_brief = evaluator_output.get("videoBrief") or {}
    retry_instruction = (state.get("retry_instructions") or {}).get("video_agent", "")
    user_dna = state.get("user_dna", {})
    completed_ids = set(user_dna.get("completedTopicIds") or [])

    topics_by_id = {t["id"]: t for t in state.get("current_topics", [])}
    metrics_by_topic = {m["topicId"]: m for m in state.get("deterministic_metrics", [])}
    diagnoses_by_topic = {d["topicId"]: d for d in evaluator_output.get("topics", [])}

    # Pick topics needing video picks (from videoBrief or non-keep diagnoses, skipping frozen completed topics)
    target_ids = list(video_brief.get("targetTopicIds") or [])
    if not target_ids:
        target_ids = [
            d["topicId"] for d in evaluator_output.get("topics", [])
            if (d.get("rewriteDirective") or {}).get("action", "keep") != "keep"
        ]
    target_ids = [tid for tid in target_ids if tid in topics_by_id and tid not in completed_ids]

    if not target_ids:
        a2a_msg = {
            "sender": "video_agent", "recipient": "validator_agent", "intent": "propose",
            "topicId": "", "summary": "No weak topics needed a new YouTube search.",
        }
        return {"video_proposals": {}, "a2a_messages": [a2a_msg], "errors": []}

    max_minutes = _pick_max_minutes_from_dna(user_dna)
    disliked_ids = list(state.get("raw_test_data", {}).get("dislikedVideoIds", []))
    prev_proposals = state.get("video_proposals") or {}
    query_hint = video_brief.get("searchQueryHint", "")

    def _search_for_topic(topic_id: str) -> tuple[str, dict[str, Any] | None, str | None]:
        topic = topics_by_id[topic_id]
        topic_metric = metrics_by_topic.get(topic_id, {})
        diagnosis = diagnoses_by_topic.get(topic_id, {})
        avoid_ids = list(disliked_ids)
        if retry_instruction:
            prev_vid_id = ((prev_proposals.get(topic_id) or {}).get("recommendedVideo") or {}).get("id")
            if prev_vid_id and prev_vid_id not in avoid_ids:
                avoid_ids.append(prev_vid_id)
        try:
            recommendation = recommend_video_for_learner(
                topic_title=topic["title"],
                recommended_layer=diagnosis.get("recommendedLayer", topic["layer"]),
                weak_mini_skills=topic_metric.get("weakMiniSkills", []),
                mistakes_hit=topic_metric.get("mistakesHit", []),
                user_dna=user_dna,
                max_minutes=max_minutes,
                disliked_ids=avoid_ids,
                query_hint=query_hint if len(target_ids) == 1 else "",
                validator_feedback=retry_instruction,
            )
            if recommendation.get("selected"):
                return topic_id, {
                    "recommendedVideo": _format_for_ui(
                        recommendation["selected"],
                        recommendation.get("reason", ""),
                        recommendation.get("suggestedFocusTip", ""),
                        recommendation.get("timeBoundMinutes", ""),
                    ),
                    "videoAlternatives": [_format_for_ui(alt) for alt in recommendation.get("alternatives", [])],
                }, None
            return topic_id, None, None
        except Exception as exc:
            return topic_id, None, f"VideoAgent error on '{topic_id}': {exc}"

    start_time = time.time()
    with ThreadPoolExecutor(max_workers=max(1, len(target_ids))) as pool:
        results = list(pool.map(_search_for_topic, target_ids))

    proposals: dict[str, dict[str, Any]] = {}
    new_errors: list[str] = []
    for tid, video_bundle, err in results:
        if err:
            new_errors.append(err)
        if video_bundle:
            proposals[tid] = video_bundle

    a2a_msg = {
        "sender": "video_agent",
        "recipient": "validator_agent",
        "intent": "propose",
        "topicId": ",".join(proposals.keys()),
        "summary": f"Proposed {len(proposals)} time-bounded video pick(s) (<= {max_minutes} min).",
    }
    print(f"[VideoAgent] Proposed {len(proposals)} video(s) in {time.time() - start_time:.2f}s", flush=True)
    return {"video_proposals": proposals, "a2a_messages": [a2a_msg], "errors": new_errors}
