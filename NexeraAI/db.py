from copy import deepcopy
from datetime import datetime, timezone
from typing import Any
from pymongo import MongoClient, DESCENDING

from base_topics import BASE_TOPICS
from config import MONGODB_URL

_client: MongoClient | None = None


def get_db():
    global _client
    if _client is None:
        _client = MongoClient(MONGODB_URL)
    return _client.get_default_database(default="nexera")


def get_test_data(user_id: str, course_id: str) -> dict[str, Any]:
    db = get_db()
    quizzes = list(db["quizzes"].find({"courseId": course_id}))
    attempts = list(
        db["attempts"]
        .find({"userId": user_id, "courseId": course_id})
        .sort("timestamp", DESCENDING)
    )
    feedback_docs = list(
        db["topic_feedback"].find({"userId": user_id, "courseId": course_id})
    )

    # Convert ObjectIds to strings for clean JSON / LangGraph state serialization
    for q in quizzes:
        q["_id"] = str(q["_id"])
    for a in attempts:
        a["_id"] = str(a["_id"])
        a["questionId"] = str(a["questionId"])
    for f in feedback_docs:
        f["_id"] = str(f["_id"])

    return {
        "quizzes": quizzes,
        "attempts": attempts,
        "feedback": feedback_docs,
    }


def save_topic_feedback(
    user_id: str,
    course_id: str,
    topic_id: str,
    feedback: str | None,
    note: str = "",
) -> dict[str, Any]:
    db = get_db()
    now = datetime.now(timezone.utc)
    db["topic_feedback"].update_one(
        {"userId": user_id, "courseId": course_id, "topicId": topic_id},
        {
            "$set": {
                "feedback": feedback,
                "note": note,
                "updatedAt": now,
            },
            "$setOnInsert": {"createdAt": now},
        },
        upsert=True,
    )
    return {
        "userId": user_id,
        "courseId": course_id,
        "topicId": topic_id,
        "feedback": feedback,
        "note": note,
    }


def get_topics_for_user(user_id: str, course_id: str) -> dict[str, Any]:
    db = get_db()
    adapted_docs = list(
        db["adapted_topics"].find({"userId": user_id, "courseId": course_id})
    )
    adapted_by_id = {doc["id"]: doc for doc in adapted_docs}

    feedback_docs = list(
        db["topic_feedback"].find({"userId": user_id, "courseId": course_id})
    )
    feedback_by_id = {doc["topicId"]: doc.get("feedback") for doc in feedback_docs}

    latest_analysis = db["learner_analyses"].find_one(
        {"userId": user_id, "courseId": course_id},
        sort=[("createdAt", DESCENDING)],
    )
    if latest_analysis:
        latest_analysis["_id"] = str(latest_analysis["_id"])

    topics: list[dict[str, Any]] = []
    for base in BASE_TOPICS:
        base_copy = deepcopy(base)
        base_copy["version"] = 1
        base_copy["adaptationNote"] = ""
        base_copy["changesApplied"] = []

        adapted = adapted_by_id.get(base["id"])
        if adapted:
            adapted_copy = deepcopy(base_copy)
            for key in (
                "title",
                "layer",
                "layerLabel",
                "duration",
                "summary",
                "concepts",
                "exampleLabel",
                "exampleCode",
                "version",
                "adaptationNote",
                "changesApplied",
            ):
                if key in adapted:
                    adapted_copy[key] = adapted[key]
            adapted_copy["original"] = base_copy
            topics.append(adapted_copy)
        else:
            topics.append(base_copy)

    return {
        "courseId": course_id,
        "topics": topics,
        "feedbackByTopic": feedback_by_id,
        "latestAnalysis": latest_analysis,
    }


def save_analysis_and_adapted_topics(
    user_id: str,
    course_id: str,
    analysis_record: dict[str, Any],
    adapted_topics: list[dict[str, Any]],
) -> None:
    db = get_db()
    now = datetime.now(timezone.utc)

    db["learner_analyses"].insert_one(
        {
            **analysis_record,
            "userId": user_id,
            "courseId": course_id,
            "createdAt": now,
        }
    )

    for topic in adapted_topics:
        db["adapted_topics"].update_one(
            {"userId": user_id, "courseId": course_id, "id": topic["id"]},
            {
                "$set": {
                    "userId": user_id,
                    "courseId": course_id,
                    "id": topic["id"],
                    "code": topic["code"],
                    "shortTitle": topic["shortTitle"],
                    "title": topic["title"],
                    "layer": topic["layer"],
                    "layerLabel": topic["layerLabel"],
                    "duration": topic["duration"],
                    "summary": topic["summary"],
                    "concepts": topic["concepts"],
                    "exampleLabel": topic["exampleLabel"],
                    "exampleCode": topic["exampleCode"],
                    "video": topic["video"],
                    "version": topic["version"],
                    "adaptationNote": topic.get("adaptationNote", ""),
                    "changesApplied": topic.get("changesApplied", []),
                    "updatedAt": now,
                },
                "$setOnInsert": {"createdAt": now},
            },
            upsert=True,
        )


def reset_adapted_topics(user_id: str, course_id: str) -> dict[str, int]:
    db = get_db()
    topics_res = db["adapted_topics"].delete_many(
        {"userId": user_id, "courseId": course_id}
    )
    analyses_res = db["learner_analyses"].delete_many(
        {"userId": user_id, "courseId": course_id}
    )
    return {
        "deletedAdaptedTopics": topics_res.deleted_count,
        "deletedAnalyses": analyses_res.deleted_count,
    }
