from typing import Literal
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn

from config import DEFAULT_COURSE_ID, DEFAULT_USER_ID, FASTAPI_PORT, NVIDIA_API_KEY, NVIDIA_MODEL
from db import get_topics_for_user, reset_adapted_topics, save_topic_feedback
from graph import nexera_graph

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


@app.get("/health")
def health():
    return {
        "status": "ok",
        "nvidiaConfigured": bool(NVIDIA_API_KEY),
        "model": NVIDIA_MODEL,
    }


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
        "metrics": final_state.get("deterministic_metrics"),
        "adaptedCount": len(final_state.get("adapted_topics", [])),
        "errors": final_state.get("errors", []),
        "topics": updated_bundle["topics"],
    }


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
