from copy import deepcopy
from datetime import datetime, timezone
from typing import Any
from pymongo import MongoClient, DESCENDING

from config import MONGODB_URL
from content_store import get_lessons_for_course
from courses import get_phases_for_course, get_topics_for_course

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
    disliked_video_ids = [
        d["videoId"]
        for d in db["video_feedback"].find(
            {"userId": user_id, "courseId": course_id, "helpful": False},
            {"videoId": 1},
        )
    ]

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
        "dislikedVideoIds": disliked_video_ids,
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
    disliked_video_ids = [
        d["videoId"]
        for d in db["video_feedback"].find(
            {"userId": user_id, "courseId": course_id, "helpful": False},
            {"videoId": 1},
        )
    ]
    feedback_by_id = {doc["topicId"]: doc.get("feedback") for doc in feedback_docs}
    note_by_id = {doc["topicId"]: doc.get("note", "") for doc in feedback_docs}

    user_dna = db["user_dna"].find_one(
        {"userId": user_id, "courseId": course_id},
        {"_id": 0},
    )

    latest_analysis = db["learner_analyses"].find_one(
        {"userId": user_id, "courseId": course_id},
        sort=[("createdAt", DESCENDING)],
    )
    if latest_analysis:
        latest_analysis["_id"] = str(latest_analysis["_id"])

    base_topics = get_topics_for_course(course_id)
    sql_lessons = get_lessons_for_course(course_id)
    topics: list[dict[str, Any]] = []
    for base in base_topics:
        base_copy = deepcopy(base)
        base_copy["version"] = 1
        base_copy["adaptationNote"] = ""
        base_copy["changesApplied"] = []

        # Overlay deep transcript-grounded lesson fetched via SQL JOIN (videos <-> topic_lessons)
        sql_lesson = sql_lessons.get(base["id"])
        if sql_lesson:
            base_copy["summary"] = sql_lesson["summary"]
            base_copy["concepts"] = sql_lesson["concepts"]
            base_copy["sections"] = sql_lesson["sections"]
            base_copy["exampleLabel"] = sql_lesson["exampleLabel"]
            base_copy["exampleCode"] = sql_lesson["exampleCode"]
            base_copy["transcriptRaw"] = sql_lesson["transcriptRaw"]
            base_copy["contentSource"] = sql_lesson["qualitySource"]
            if sql_lesson.get("chapters"):
                base_copy["video"]["chapters"] = sql_lesson["chapters"]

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
                "weakMiniSkills",
                "mistakesHit",
                "recommendedVideoSeconds",
                "recommendedVideoLabel",
                "recommendedVideo",
                "videoAlternatives",
            ):
                if key in adapted:
                    adapted_copy[key] = adapted[key]
            adapted_copy["original"] = base_copy
            topics.append(adapted_copy)
        else:
            topics.append(base_copy)

    return {
        "courseId": course_id,
        "phases": get_phases_for_course(course_id),
        "topics": topics,
        "feedbackByTopic": feedback_by_id,
        "noteByTopic": note_by_id,
        "userDna": user_dna,
        "latestAnalysis": latest_analysis,
    }


def get_roadmap_for_user(user_id: str, course_id: str) -> dict[str, Any] | None:
    db = get_db()
    return db["roadmaps"].find_one({"userId": user_id, "courseId": course_id}, {"_id": 0})


def save_analysis_and_adapted_topics(
    user_id: str,
    course_id: str,
    analysis_record: dict[str, Any],
    adapted_topics: list[dict[str, Any]],
    user_dna: dict[str, Any] | None = None,
    roadmap: dict[str, Any] | None = None,
) -> None:
    db = get_db()
    now = datetime.now(timezone.utc)

    if user_dna:
        db["user_dna"].update_one(
            {"userId": user_id, "courseId": course_id},
            {"$set": {**user_dna, "updatedAt": now}, "$setOnInsert": {"createdAt": now}},
            upsert=True,
        )

    if roadmap:
        db["roadmaps"].update_one(
            {"userId": user_id, "courseId": course_id},
            {"$set": {**roadmap, "userId": user_id, "courseId": course_id, "updatedAt": now}, "$setOnInsert": {"createdAt": now}},
            upsert=True,
        )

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
                    "weakMiniSkills": topic.get("weakMiniSkills", []),
                    "mistakesHit": topic.get("mistakesHit", []),
                    "recommendedVideoSeconds": topic.get("recommendedVideoSeconds"),
                    "recommendedVideoLabel": topic.get("recommendedVideoLabel", ""),
                    "recommendedVideo": topic.get("recommendedVideo"),
                    "videoAlternatives": topic.get("videoAlternatives", []),
                    "updatedAt": now,
                },
                "$setOnInsert": {"createdAt": now},
            },
            upsert=True,
        )


def save_video_feedback(
    user_id: str,
    course_id: str,
    topic_id: str,
    video_id: str,
    helpful: bool,
) -> dict[str, Any]:
    db = get_db()
    now = datetime.now(timezone.utc)
    db["video_feedback"].update_one(
        {"userId": user_id, "courseId": course_id, "topicId": topic_id, "videoId": video_id},
        {"$set": {"helpful": helpful, "updatedAt": now}, "$setOnInsert": {"createdAt": now}},
        upsert=True,
    )

    swapped = False
    if not helpful:
        doc = db["adapted_topics"].find_one({"userId": user_id, "courseId": course_id, "id": topic_id})
        alts = (doc or {}).get("videoAlternatives") or []
        if alts:
            next_vid = {**alts[0], "reason": "Swapped to next best time-bounded video based on your feedback."}
            db["adapted_topics"].update_one(
                {"userId": user_id, "courseId": course_id, "id": topic_id},
                {"$set": {"recommendedVideo": next_vid, "videoAlternatives": alts[1:], "updatedAt": now}},
            )
            swapped = True

    return {"topicId": topic_id, "videoId": video_id, "helpful": helpful, "swapped": swapped}


def reset_adapted_topics(user_id: str, course_id: str) -> dict[str, int]:
    db = get_db()
    topics_res = db["adapted_topics"].delete_many(
        {"userId": user_id, "courseId": course_id}
    )
    analyses_res = db["learner_analyses"].delete_many(
        {"userId": user_id, "courseId": course_id}
    )
    roadmaps_res = db["roadmaps"].delete_many(
        {"userId": user_id, "courseId": course_id}
    )
    dna_res = db["user_dna"].delete_many(
        {"userId": user_id, "courseId": course_id}
    )
    return {
        "deletedAdaptedTopics": topics_res.deleted_count,
        "deletedAnalyses": analyses_res.deleted_count,
        "deletedRoadmaps": roadmaps_res.deleted_count,
        "deletedUserDna": dna_res.deleted_count,
    }
