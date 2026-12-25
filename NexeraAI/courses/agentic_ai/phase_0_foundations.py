"""Phase 0 — Python & Engineering Foundations (Skippable via diagnostic for experienced devs)."""

from typing import Any

PHASE_0_TOPICS: list[dict[str, Any]] = [
    {
        "id": "python-essentials",
        "phaseId": "phase-0",
        "code": "01",
        "shortTitle": "Python for AI",
        "title": "Python Essentials for AI Engineering",
        "layer": "L1",
        "layerLabel": "L1 · Foundation Learning",
        "duration": "12 min",
        "summary": (
            "Master the exact Python patterns every AI app uses daily: dicts, list "
            "comprehensions, clean functions, virtual environments, and keeping API keys out of code."
        ),
        "concepts": [
            {
                "miniSkillId": "python.data_structures",
                "lead": "Dicts, Lists & Comprehensions",
                "detail": "Transform message histories, JSON payloads, and search hits cleanly with readable dict/list operations.",
            },
            {
                "miniSkillId": "python.functions",
                "lead": "Pure Functions & Early Returns",
                "detail": "Separate deterministic data prep from LLM calls so scoring and guards stay unit-testable.",
            },
            {
                "miniSkillId": "python.env_secrets",
                "lead": "Virtualenvs & .env Secrets",
                "detail": "Isolate packages with .venv and load API keys via os.getenv() instead of hardcoding secrets.",
            },
        ],
        "exampleLabel": "Watch It Break → Safe AI Config Pattern",
        "exampleCode": (
            "# BAD: Hardcoded key leaks into git history\n"
            '# api_key = "nvapi-secret-123"\n\n'
            "# GOOD: Load from .env and fail fast if missing\n"
            "import os\n"
            "from dotenv import load_dotenv\n\n"
            "load_dotenv()\n"
            'api_key = os.getenv("NVIDIA_API_KEY", "").strip()\n'
            "if not api_key:\n"
            '    raise RuntimeError("Missing NVIDIA_API_KEY in .env")\n'
            "\n"
            "messages = [{'role': 'user', 'content': 'Hi'}, {'role': 'assistant', 'content': ''}]\n"
            "non_empty = [m for m in messages if m['content'].strip()]"
        ),
        "video": {
            "id": "DZIymFrEXik",
            "title": "Do THIS instead of watching endless tutorials — how to learn Python for AI",
            "channel": "Tech With Tim",
            "chapters": [
                {"miniSkillId": "python.data_structures", "label": "Core Python skills that matter for AI", "time": "00:00", "seconds": 0},
                {"miniSkillId": "python.functions", "label": "Building small testable functions", "time": "04:10", "seconds": 250},
                {"miniSkillId": "python.env_secrets", "label": "Project setup & real workflow", "time": "08:30", "seconds": 510},
            ],
        },
    },
    {
        "id": "pydantic-types",
        "phaseId": "phase-0",
        "code": "02",
        "shortTitle": "Pydantic Types",
        "title": "Type Hints & Pydantic Validation",
        "layer": "L1",
        "layerLabel": "L1 · Foundation Learning",
        "duration": "11 min",
        "summary": (
            "Enforce data contracts between your code, databases, and LLMs using Python "
            "type hints and Pydantic models so silent shape bugs crash loudly at the boundary."
        ),
        "concepts": [
            {
                "miniSkillId": "pydantic.models",
                "lead": "BaseModel Contracts",
                "detail": "Define exact fields, types, and Literal enums instead of passing fragile untyped dicts everywhere.",
            },
            {
                "miniSkillId": "pydantic.validation",
                "lead": "Runtime Bounds & Field()",
                "detail": "Guard numbers like confidence (0.0–1.0) and list lengths before saving to MongoDB or UI.",
            },
            {
                "miniSkillId": "pydantic.serialization",
                "lead": "model_dump() & Safe Defaults",
                "detail": "Convert validated models cleanly to JSON dicts and avoid mutable default bugs with default_factory.",
            },
        ],
        "exampleLabel": "Watch It Break → Pydantic Guard",
        "exampleCode": (
            "from typing import Literal\n"
            "from pydantic import BaseModel, Field\n\n"
            "class SkillScore(BaseModel):\n"
            "    topicId: str\n"
            '    layer: Literal["L0", "L1", "L2", "L3", "L4"]\n'
            "    confidence: float = Field(ge=0.0, le=1.0)\n"
            "    traps: list[str] = Field(default_factory=list)\n\n"
            "# Catches bad LLM output immediately:\n"
            '# SkillScore(topicId="json", layer="L9", confidence=1.8)  # ValidationError!\n'
            'ok = SkillScore(topicId="json", layer="L2", confidence=0.72)\n'
            "payload = ok.model_dump()"
        ),
        "video": {
            "id": "XIdQ6gO3Anc",
            "title": "Pydantic Tutorial • Solving Python's Biggest Problem",
            "channel": "pixegami",
            "chapters": [
                {"miniSkillId": "pydantic.models", "label": "Why untyped dicts break in Python", "time": "00:00", "seconds": 0},
                {"miniSkillId": "pydantic.validation", "label": "Field validation & error handling", "time": "03:45", "seconds": 225},
                {"miniSkillId": "pydantic.serialization", "label": "Serializing models to JSON", "time": "07:50", "seconds": 470},
            ],
        },
    },
    {
        "id": "json",
        "phaseId": "phase-0",
        "code": "03",
        "shortTitle": "JSON Schema",
        "title": "Structured Data with JSON",
        "layer": "L1",
        "layerLabel": "L1 · Foundation Learning",
        "duration": "10 min",
        "summary": (
            "Represent nested objects, typed values, and arrays cleanly so AI responses "
            "can be parsed deterministically by application code."
        ),
        "concepts": [
            {
                "miniSkillId": "json.syntax",
                "lead": "Key-Value Contracts",
                "detail": "Keys must use double quotes and map cleanly to expected string, number, boolean, or array types.",
            },
            {
                "miniSkillId": "json.validation",
                "lead": "Schema Validation",
                "detail": "Validate required fields and types before downstream logic consumes a model response.",
            },
            {
                "miniSkillId": "json.nesting",
                "lead": "Composable Nesting",
                "detail": "Model entities like learner skill layers as predictable arrays of typed objects.",
            },
        ],
        "exampleLabel": "Learner Skill Snapshot (JSON)",
        "exampleCode": (
            "{\n"
            '  "skill": "json-basics",\n'
            '  "layer": "L1",\n'
            '  "confidence": 0.72,\n'
            '  "needsPractice": ["nested-arrays"]\n'
            "}"
        ),
        "video": {
            "id": "iiADhChRriM",
            "title": "Learn JSON in 10 Minutes",
            "channel": "Web Dev Simplified",
            "chapters": [
                {"miniSkillId": "json.validation", "label": "What JSON is and why APIs use it", "time": "00:00", "seconds": 0},
                {"miniSkillId": "json.syntax", "label": "Valid JSON syntax & data types", "time": "02:15", "seconds": 135},
                {"miniSkillId": "json.nesting", "label": "Nesting objects and parsing in code", "time": "06:10", "seconds": 370},
            ],
        },
    },
    {
        "id": "api-basics",
        "phaseId": "phase-0",
        "code": "04",
        "shortTitle": "API Basics",
        "title": "REST APIs, Retries & Streaming",
        "layer": "L2",
        "layerLabel": "L2 · Guided Practice",
        "duration": "10 min",
        "summary": (
            "Connect frontend interfaces to backend models using HTTP methods, headers, "
            "status codes, timeouts, and retry backoff so transient network errors never crash users."
        ),
        "concepts": [
            {
                "miniSkillId": "api.verbs",
                "lead": "HTTP Verbs & Resources",
                "detail": "Use GET to read state, POST to submit evidence, and PATCH to update a learner roadmap.",
            },
            {
                "miniSkillId": "api.headers",
                "lead": "Headers & Auth",
                "detail": "Pass Content-Type and bearer credentials cleanly without leaking secrets in client code.",
            },
            {
                "miniSkillId": "api.status_codes",
                "lead": "Status Codes, Timeouts & Backoff",
                "detail": "Distinguish 2xx success, 4xx bad input (don't retry), and 429/5xx transient errors (retry with backoff).",
            },
        ],
        "exampleLabel": "Submitting Evidence (Fetch)",
        "exampleCode": (
            "await fetch('/api/evidence', {\n"
            "  method: 'POST',\n"
            "  headers: { 'Content-Type': 'application/json' },\n"
            "  body: JSON.stringify({ skillId: 'api-basics', correct: true })\n"
            "});"
        ),
        "video": {
            "id": "-mN3VyJuCjM",
            "title": "What Is REST API? Examples And How To Use It",
            "channel": "ByteByteGo",
            "chapters": [
                {"miniSkillId": "api.headers", "label": "Client-server request & response flow", "time": "00:00", "seconds": 0},
                {"miniSkillId": "api.verbs", "label": "HTTP methods and endpoint design", "time": "01:50", "seconds": 110},
                {"miniSkillId": "api.status_codes", "label": "Status codes & statelessness", "time": "03:40", "seconds": 220},
            ],
        },
    },
]
