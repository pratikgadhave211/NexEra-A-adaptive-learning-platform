from typing import Literal
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn

from config import DEFAULT_COURSE_ID, DEFAULT_USER_ID, FASTAPI_PORT, NVIDIA_API_KEY, NVIDIA_MODEL
from db import (
    get_roadmap_for_user,
    get_topics_for_user,
    reset_adapted_topics,
    save_topic_feedback,
    save_video_feedback,
)
from graph import nexera_graph
from roadmap_manager import COURSES, build_roadmap_v1

app = FastAPI(title="NexeraAI Adaptive Learning Service", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class FeedbackRequest(BaseModel):
    courseId: str = DEFAULT_COURSE_ID
    topicId: str
    feedback: Literal["Too easy", "Right", "Too hard"] | None = None
    note: str = ""
    userId: str = DEFAULT_USER_ID


class AnalyzeRequest(BaseModel):
    courseId: str = DEFAULT_COURSE_ID
    userId: str = DEFAULT_USER_ID


class VideoFeedbackRequest(BaseModel):
    courseId: str = DEFAULT_COURSE_ID
    topicId: str
    videoId: str
    helpful: bool
    userId: str = DEFAULT_USER_ID


@app.get("/health")
def health():
    return {
        "status": "ok",
        "nvidiaConfigured": bool(NVIDIA_API_KEY),
        "model": NVIDIA_MODEL,
    }


@app.get("/api/nexera/courses")
def list_courses(userId: str = DEFAULT_USER_ID):
    enriched = []
    for c in COURSES:
        bundle = get_topics_for_user(user_id=userId, course_id=c["id"])
        adapted_count = sum(1 for t in bundle["topics"] if t.get("version", 1) > 1)
        enriched.append({**c, "adaptedCount": adapted_count})
    return {"courses": enriched}


@app.get("/api/nexera/roadmap/{course_id}")
def fetch_roadmap(course_id: str, userId: str = DEFAULT_USER_ID, completed: str = ""):
    bundle = get_topics_for_user(user_id=userId, course_id=course_id)
    user_dna = bundle.get("userDna")
    saved = get_roadmap_for_user(user_id=userId, course_id=course_id)
    expected_core = len(bundle["topics"])

    if saved:
        saved_core = sum(1 for n in saved.get("nodes", []) if n.get("isCore", True))
        if saved_core == expected_core and saved.get("phases"):
            return {**saved, "userDna": user_dna}

    # First load (or curriculum upgraded from 4 -> 24 topics): preserve completed topics
    completed_ids = [cid.strip() for cid in completed.split(",") if cid.strip()]
    for cid in (user_dna or {}).get("completedTopicIds", []):
        if cid not in completed_ids:
            completed_ids.append(cid)
    roadmap = build_roadmap_v1(course_id=course_id, topics=bundle["topics"], completed_ids=completed_ids)
    return {**roadmap, "userDna": user_dna}


@app.get("/api/nexera/topics/{course_id}")
def fetch_topics(course_id: str, userId: str = DEFAULT_USER_ID):
    return get_topics_for_user(user_id=userId, course_id=course_id)


@app.post("/api/nexera/feedback")
def record_feedback(payload: FeedbackRequest):
    return save_topic_feedback(
        user_id=payload.userId,
        course_id=payload.courseId,
        topic_id=payload.topicId,
        feedback=payload.feedback,
        note=payload.note,
    )


@app.post("/api/nexera/analyze-and-adapt")
def analyze_and_adapt(payload: AnalyzeRequest):
    final_state = nexera_graph.invoke(
        {
            "user_id": payload.userId,
            "course_id": payload.courseId,
        }
    )
    updated_bundle = get_topics_for_user(
        user_id=payload.userId,
        course_id=payload.courseId,
    )
    return {
        "llmMode": final_state.get("llm_mode"),
        "llmModel": final_state.get("llm_model"),
        "analysis": final_state.get("evaluator_output"),
        "userDna": final_state.get("user_dna"),
        "roadmap": final_state.get("roadmap"),
        "validationVerdict": final_state.get("validation_verdict"),
        "a2aTrace": final_state.get("a2a_messages", []),
        "metrics": final_state.get("deterministic_metrics"),
        "adaptedCount": len(final_state.get("adapted_topics", [])),
        "errors": final_state.get("errors", []),
        "topics": updated_bundle["topics"],
    }


@app.post("/api/nexera/video-feedback")
def record_video_feedback(payload: VideoFeedbackRequest):
    result = save_video_feedback(
        user_id=payload.userId,
        course_id=payload.courseId,
        topic_id=payload.topicId,
        video_id=payload.videoId,
        helpful=payload.helpful,
    )
    updated_bundle = get_topics_for_user(user_id=payload.userId, course_id=payload.courseId)
    return {**result, "topics": updated_bundle["topics"]}


@app.post("/api/nexera/reset/{course_id}")
def reset_course(course_id: str, userId: str = DEFAULT_USER_ID):
    result = reset_adapted_topics(user_id=userId, course_id=course_id)
    updated_bundle = get_topics_for_user(user_id=userId, course_id=course_id)
    return {
        **result,
        "topics": updated_bundle["topics"],
    }


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=FASTAPI_PORT, reload=True)
