"""
Scrape real YouTube video transcripts (youtube-transcript-api + yt-dlp fallback),
convert them into deep structured lessons with NVIDIA LLM, and save into SQLite.

Usage:
  python scripts/scrape_video_content.py --topic json
  python scripts/scrape_video_content.py --phase phase-0
  python scripts/scrape_video_content.py --all
"""

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from typing import Any
from pydantic import BaseModel, Field

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from content_store import get_lessons_for_course, init_schema, upsert_topic_lesson, upsert_video
from courses import get_topics_for_course
from llm import llm

COURSE_ID = "agentic-ai-foundations"


class LessonConcept(BaseModel):
    miniSkillId: str
    lead: str
    detail: str = Field(description="Deep, clear explanation grounded directly in the video transcript (2-3 sentences).")


class LessonSection(BaseModel):
    heading: str
    time: str = Field(description="MM:SS timestamp from the transcript where this section begins.")
    seconds: int = Field(description="Start time in integer seconds matching the transcript.")
    explanation: str = Field(description="Thorough, accurate explanation of what the speaker teaches here (3-5 sentences).")
    keyTakeaway: str = Field(description="One crisp takeaway line the student must remember.")


class LessonChapter(BaseModel):
    miniSkillId: str
    label: str
    time: str
    seconds: int


class ScrapedLesson(BaseModel):
    summary: str = Field(description="Rich 2-3 sentence summary reflecting the actual video content.")
    concepts: list[LessonConcept] = Field(description="3-4 detailed mini-skill concepts.")
    sections: list[LessonSection] = Field(description="3-6 deep lesson sections with real MM:SS timestamps.")
    chapters: list[LessonChapter] = Field(description="3-5 real timestamped chapters.")
    exampleLabel: str
    exampleCode: str = Field(description="Practical, runnable-looking code or worked example matching the video.")


def _fmt_time(seconds: float) -> str:
    total = max(0, int(seconds))
    mins, secs = divmod(total, 60)
    return f"{mins:02d}:{secs:02d}"


def _fetch_transcript_with_api(video_id: str) -> list[dict[str, Any]]:
    from youtube_transcript_api import YouTubeTranscriptApi

    api = YouTubeTranscriptApi()
    fetched = api.fetch(video_id, languages=["en", "en-US", "en-GB"])
    return [
        {"text": s.text.strip(), "start": round(float(s.start), 2), "duration": round(float(s.duration), 2)}
        for s in fetched
        if getattr(s, "text", "").strip()
    ]


def _fetch_transcript_with_ytdlp(video_id: str) -> list[dict[str, Any]]:
    """Fallback: download auto-generated English VTT subtitles using yt-dlp."""
    url = f"https://www.youtube.com/watch?v={video_id}"
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(
            [
                sys.executable, "-m", "yt_dlp",
                "--skip-download", "--write-auto-sub", "--write-sub",
                "--sub-lang", "en", "--sub-format", "vtt",
                "-o", str(Path(tmp) / "%(id)s.%(ext)s"), url,
            ],
            check=False,
            capture_output=True,
            text=True,
            timeout=60,
        )
        vtt_files = list(Path(tmp).glob("*.vtt"))
        if not vtt_files:
            return []
        lines = vtt_files[0].read_text(encoding="utf-8", errors="ignore").splitlines()

    segments: list[dict[str, Any]] = []
    current_start = 0.0
    seen_texts: set[str] = set()
    ts_re = re.compile(r"(\d{2}):(\d{2}):(\d{2})\.\d{3}\s*-->")
    for raw in lines:
        match = ts_re.search(raw)
        if match:
            h, m, s = map(int, match.groups())
            current_start = h * 3600 + m * 60 + s
            continue
        clean = re.sub(r"<[^>]+>", "", raw).strip()
        if not clean or clean.startswith(("WEBVTT", "Kind:", "Language:")) or clean in seen_texts:
            continue
        seen_texts.add(clean)
        segments.append({"text": clean, "start": current_start, "duration": 3.0})
    return segments


def fetch_video_transcript(video_id: str) -> list[dict[str, Any]]:
    try:
        segs = _fetch_transcript_with_api(video_id)
        if segs:
            return segs
    except Exception as exc:
        print(f"  [api fallback] {exc}", flush=True)
    return _fetch_transcript_with_ytdlp(video_id)


def _format_timestamped_transcript(segments: list[dict[str, Any]], max_chars: int = 18000) -> str:
    """Group segments into readable [MM:SS] lines capped cleanly for LLM context."""
    chunks: list[str] = []
    bucket_start = segments[0]["start"]
    bucket_words: list[str] = []
    for seg in segments:
        if seg["start"] - bucket_start >= 25 and bucket_words:
            chunks.append(f"[{_fmt_time(bucket_start)}] {' '.join(bucket_words)}")
            bucket_start = seg["start"]
            bucket_words = []
        bucket_words.append(seg["text"])
    if bucket_words:
        chunks.append(f"[{_fmt_time(bucket_start)}] {' '.join(bucket_words)}")
    joined = "\n".join(chunks)
    return joined[:max_chars]


def _build_lesson_from_transcript(topic: dict[str, Any], segments: list[dict[str, Any]]) -> tuple[ScrapedLesson | None, str]:
    timestamped = _format_timestamped_transcript(segments)
    mini_skills = [c["miniSkillId"] for c in topic.get("concepts", [])]

    if llm:
        system_prompt = (
            "You are NexEra's Curriculum Author.\n"
            "Turn this REAL YouTube video transcript into deep, crystal-clear, high-quality study content.\n"
            "Rules:\n"
            "- Stay faithful to what the speaker ACTUALLY teaches in the transcript (no generic fluff).\n"
            "- Use REAL MM:SS timestamps and integer seconds from the transcript for sections & chapters.\n"
            "- Reuse the topic's exact miniSkillIds on concepts and chapters.\n"
            "- Write thorough, practical explanations (3-5 sentences per section) and a concrete exampleCode.\n"
            "- Prefer showing real pitfalls / 'watch it break' nuances mentioned in the video."
        )
        user_prompt = json.dumps({
            "topicId": topic["id"],
            "title": topic["title"],
            "videoTitle": topic["video"]["title"],
            "channel": topic["video"]["channel"],
            "miniSkillIds": mini_skills,
            "timestampedTranscript": timestamped,
        }, indent=2)
        # Pass a compact example shape (avoids NVIDIA's guided_json 400 and $defs echo)
        example_shape = (
            '{\n'
            '  "summary": "2-3 sentence summary of the video",\n'
            '  "concepts": [{"miniSkillId": "id", "lead": "Heading", "detail": "2-3 sentences from video"}],\n'
            '  "sections": [{"heading": "Section", "time": "MM:SS", "seconds": 0, "explanation": "3-5 sentences", "keyTakeaway": "1 line"}],\n'
            '  "chapters": [{"miniSkillId": "id", "label": "Chapter", "time": "MM:SS", "seconds": 0}],\n'
            '  "exampleLabel": "Example Title",\n'
            '  "exampleCode": "runnable code example matching the video"\n'
            '}'
        )
        response = llm.invoke([
            ("system", f"{system_prompt}\n\nRespond with ONLY a valid JSON object using this exact shape:\n{example_shape}"),
            ("human", user_prompt),
        ])
        raw = response.content if isinstance(response.content, str) else str(response.content)
        fenced = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", raw, re.IGNORECASE)
        candidate = fenced.group(1).strip() if fenced else raw.strip()
        start, end = candidate.find("{"), candidate.rfind("}")
        parsed = json.loads(candidate[start : end + 1])
        lesson = ScrapedLesson.model_validate(parsed)
        return lesson, "nvidia_transcript"

    return None, "transcript_raw"


def scrape_topic(topic: dict[str, Any], force: bool = False, existing: dict[str, Any] | None = None) -> bool:
    if not force and existing and topic["id"] in existing and existing[topic["id"]].get("sections"):
        print(f"[SKIP] {topic['code']} {topic['id']} already scraped in SQL.", flush=True)
        return True

    vid = topic["video"]
    video_id = vid["id"]
    print(f"[Scrape] {topic['code']} {topic['id']} -> YouTube {video_id} ({vid['title']})", flush=True)

    try:
        segments = fetch_video_transcript(video_id)
        if not segments:
            print(f"  [SKIP] No English transcript available for {video_id}.", flush=True)
            return False

        now = datetime.now(timezone.utc).isoformat()
        raw_text = " ".join(seg["text"] for seg in segments)
        duration_sec = int(segments[-1]["start"] + segments[-1]["duration"])

        upsert_video({
            "video_id": video_id,
            "title": vid["title"],
            "channel": vid["channel"],
            "duration_sec": duration_sec,
            "transcript_raw": raw_text,
            "transcript_segments": segments,
            "scraped_at": now,
        })

        lesson, source = _build_lesson_from_transcript(topic, segments)
        if lesson:
            upsert_topic_lesson({
                "topic_id": topic["id"],
                "course_id": COURSE_ID,
                "phase_id": topic.get("phaseId", "phase-0"),
                "video_id": video_id,
                "summary": lesson.summary,
                "concepts": [c.model_dump() for c in lesson.concepts],
                "sections": [s.model_dump() for s in lesson.sections],
                "chapters": [ch.model_dump() for ch in lesson.chapters],
                "example_label": lesson.exampleLabel,
                "example_code": lesson.exampleCode,
                "quality_source": source,
                "updated_at": now,
            })
        else:
            upsert_topic_lesson({
                "topic_id": topic["id"],
                "course_id": COURSE_ID,
                "phase_id": topic.get("phaseId", "phase-0"),
                "video_id": video_id,
                "summary": topic["summary"],
                "concepts": topic["concepts"],
                "sections": [],
                "chapters": vid.get("chapters", []),
                "example_label": topic["exampleLabel"],
                "example_code": topic["exampleCode"],
                "quality_source": source,
                "updated_at": now,
            })

        print(f"  [SAVED] {topic['id']}: {len(segments)} lines, {len(raw_text)} chars -> SQL ({source})", flush=True)
        return True
    except Exception as exc:
        print(f"  [ERROR] {topic['id']} ({video_id}): {exc}", flush=True)
        return False


def main() -> None:
    parser = argparse.ArgumentParser(description="Scrape YouTube transcripts into NexEra SQLite content store.")
    parser.add_argument("--topic", help="Single topicId to scrape (e.g. json)")
    parser.add_argument("--phase", help="Single phaseId to scrape (e.g. phase-0)")
    parser.add_argument("--all", action="store_true", help="Scrape all 24 topics")
    parser.add_argument("--force", action="store_true", help="Re-scrape topics already saved in SQL")
    parser.add_argument("--workers", type=int, default=4, help="Parallel workers")
    args = parser.parse_args()

    init_schema()
    topics = get_topics_for_course(COURSE_ID)
    existing = get_lessons_for_course(COURSE_ID)

    if args.topic:
        selected = [t for t in topics if t["id"] == args.topic]
    elif args.phase:
        selected = [t for t in topics if t.get("phaseId") == args.phase]
    elif args.all:
        selected = topics
    else:
        parser.error("Provide --topic <id>, --phase <phase-0>, or --all")
        return

    with ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
        results = list(pool.map(lambda t: scrape_topic(t, force=args.force, existing=existing), selected))
    ok = sum(1 for r in results if r)
    print(f"\nDone: {ok}/{len(selected)} topic(s) scraped and saved to SQLite.", flush=True)


if __name__ == "__main__":
    main()
