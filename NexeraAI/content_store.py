"""Normalized SQLite content store linking YouTube transcripts to deep topic lessons."""

import json
from pathlib import Path
import sqlite3
from typing import Any

DB_PATH = Path(__file__).resolve().parent / "data" / "nexera_content.db"


def get_connection() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_schema() -> None:
    """Create normalized relational tables: videos <-> topic_lessons."""
    with get_connection() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS videos (
                video_id        TEXT PRIMARY KEY,
                title           TEXT NOT NULL,
                channel         TEXT NOT NULL,
                duration_sec    INTEGER,
                transcript_raw  TEXT NOT NULL,
                transcript_json TEXT NOT NULL,
                scraped_at      TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS topic_lessons (
                topic_id        TEXT PRIMARY KEY,
                course_id       TEXT NOT NULL,
                phase_id        TEXT NOT NULL,
                video_id        TEXT NOT NULL REFERENCES videos(video_id) ON DELETE CASCADE,
                summary         TEXT NOT NULL,
                concepts_json   TEXT NOT NULL,
                sections_json   TEXT NOT NULL,
                chapters_json   TEXT NOT NULL,
                example_label   TEXT NOT NULL,
                example_code    TEXT NOT NULL,
                quality_source  TEXT NOT NULL,
                updated_at      TEXT NOT NULL
            );

            CREATE INDEX IF NOT EXISTS idx_lessons_course ON topic_lessons(course_id);
            CREATE INDEX IF NOT EXISTS idx_lessons_phase ON topic_lessons(phase_id);
            """
        )


def upsert_video(video: dict[str, Any]) -> None:
    """Insert or update a scraped YouTube video and its full word-for-word transcript."""
    init_schema()
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO videos (
                video_id, title, channel, duration_sec,
                transcript_raw, transcript_json, scraped_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(video_id) DO UPDATE SET
                title = excluded.title,
                channel = excluded.channel,
                duration_sec = excluded.duration_sec,
                transcript_raw = excluded.transcript_raw,
                transcript_json = excluded.transcript_json,
                scraped_at = excluded.scraped_at
            """,
            (
                video["video_id"],
                video["title"],
                video["channel"],
                video.get("duration_sec"),
                video["transcript_raw"],
                json.dumps(video["transcript_segments"]),
                video["scraped_at"],
            ),
        )


def upsert_topic_lesson(lesson: dict[str, Any]) -> None:
    """Insert or update a deep topic lesson linked to videos.video_id."""
    init_schema()
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO topic_lessons (
                topic_id, course_id, phase_id, video_id,
                summary, concepts_json, sections_json, chapters_json,
                example_label, example_code, quality_source, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(topic_id) DO UPDATE SET
                course_id = excluded.course_id,
                phase_id = excluded.phase_id,
                video_id = excluded.video_id,
                summary = excluded.summary,
                concepts_json = excluded.concepts_json,
                sections_json = excluded.sections_json,
                chapters_json = excluded.chapters_json,
                example_label = excluded.example_label,
                example_code = excluded.example_code,
                quality_source = excluded.quality_source,
                updated_at = excluded.updated_at
            """,
            (
                lesson["topic_id"],
                lesson["course_id"],
                lesson["phase_id"],
                lesson["video_id"],
                lesson["summary"],
                json.dumps(lesson["concepts"]),
                json.dumps(lesson["sections"]),
                json.dumps(lesson["chapters"]),
                lesson["example_label"],
                lesson["example_code"],
                lesson["quality_source"],
                lesson["updated_at"],
            ),
        )


def get_lessons_for_course(course_id: str) -> dict[str, dict[str, Any]]:
    """Fetch all scraped topic lessons joined with their source video via SQL."""
    if not DB_PATH.exists():
        return {}
    init_schema()
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT
                l.topic_id,
                l.video_id,
                l.summary,
                l.concepts_json,
                l.sections_json,
                l.chapters_json,
                l.example_label,
                l.example_code,
                l.quality_source,
                l.updated_at,
                v.title AS video_title,
                v.channel AS video_channel,
                v.duration_sec,
                v.transcript_raw
            FROM topic_lessons l
            INNER JOIN videos v ON l.video_id = v.video_id
            WHERE l.course_id = ?
            """,
            (course_id,),
        ).fetchall()

    lessons: dict[str, dict[str, Any]] = {}
    for row in rows:
        lessons[row["topic_id"]] = {
            "videoId": row["video_id"],
            "videoTitle": row["video_title"],
            "videoChannel": row["video_channel"],
            "durationSec": row["duration_sec"],
            "summary": row["summary"],
            "concepts": json.loads(row["concepts_json"]),
            "sections": json.loads(row["sections_json"]),
            "chapters": json.loads(row["chapters_json"]),
            "exampleLabel": row["example_label"],
            "exampleCode": row["example_code"],
            "transcriptRaw": row["transcript_raw"],
            "qualitySource": row["quality_source"],
            "scrapedAt": row["updated_at"],
        }
    return lessons
