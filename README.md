# NexEra — Adaptive Learning Platform

**NexEra** is a full-stack **MERN + Multi-Agent AI** adaptive learning platform built around a calm, deterministic-first philosophy. It helps learners progress through a **6-phase, 24-topic *Agentic AI: Zero to Production*** curriculum with evolving skill profiles, confidence-aware quizzes, structured lessons backed by YouTube transcripts, and gentle, non-disruptive roadmap updates.

> **Live Demo Branch:** All latest changes live on the **`nexera-ai`** branch (default repo: `https://github.com/pratikgadhave211/NexEra-A-adaptive-learning-platform`).

---

## 1. Problem Statement & Solution

**Practical Problem:**
- Static online courses treat beginners and experienced developers identically—either boring fast learners or overwhelming struggling ones.
- Naive AI-generated tutors often over-react to a single bad quiz attempt, skipping core topics or rewriting entire lessons unpredictably.

**NexEra's Approach:**
1. **Deterministic Core First:** Computes quiz accuracy, evidence trust (`trustLevel`), `L0`–`L4` mastery layers, a **Fairness Guardrail** (blocks demotions when `trust < 0.50` unless the learner asks for help), and smooth **User DNA** updates using exponential moving averages (60% previous / 40% new).
2. **Calm, Small-Delta Adaptation:** Completed topics stay frozen, core topics are never auto-skipped, steady learners get zero unnecessary roadmap churn, and weak topics receive at most **+1 targeted Quick-Fix** node (or **+1 optional Bonus Challenge** for `L4` learners).
3. **Structured Multi-Agent Collaboration:** A LangGraph workflow orchestrates parallel **Content**, **Video**, and **Roadmap** specialist agents reviewed by a **real LLM Reflective Validator** with hard deterministic guardrails and up to **3 selective retries** targeting only failed agent(s).

---

## 2. Core Features & User Workflow

1. **Course Catalog (`CoursesView.jsx`):** Browse the flagship **Agentic AI: Zero to Production** track (6 phases, 24 topics, 72 mini-skills, 24 curated YouTube videos) with live adaptation counts.
2. **Interactive S-Curve Roadmap (`RoadmapView.jsx`):** Visualizes Phase 0–5 levels along a winding path with prerequisite tags (`Skippable for Devs`, `Phase Artifact`), an **Evolving User DNA** strip, Quick-Fix repair nodes, and optional Bonus Challenges.
3. **Lesson & Deep Breakdown (`content.jsx`):**
   - Phase switcher (`P0`–`P5`) with a clean 4-tab topic rail per phase.
   - Embedded YouTube player with **Smart Video Jump** timestamps (`MM:SS`) and AI video pick feedback (`Helpful` / `Try another` swap).
   - Collapsible **raw YouTube transcript** drawer alongside refined deep lesson sections served from SQLite (`videos` ↔ `topic_lessons` via SQL `INNER JOIN`).
   - Topic feedback selector (`Too easy` / `Right` / `Too hard`) + optional confusion note.
4. **Confidence-Aware Topic Quizzes (`TestView.jsx`):**
   - **48 misconception-tagged questions** seeded in MongoDB (`24/24` topics covered).
   - Optional **sureness rating** (`low` / `medium` / `high`) to detect overconfident misses and underconfident wins.
   - Displays `overallJudgment`, per-agent `validationVerdict` badges, and a collapsible `a2aTrace` log after adaptation.

---

## 3. Architecture & Tech Stack

```text
+-------------------------------------------------------------------------+
|                    React 19 + Vite Frontend (:5173)                     |
|   CoursesView  |  RoadmapView  |  content.jsx (Lessons)  |  TestView    |
+--------------------------+-----------------------+----------------------+
          /api/*           |                       |   /api/nexera/*
          (Vite proxy)     v                       v   (Vite proxy)
+-------------------------------+     +-----------------------------------+
|  Node.js + Express 5 (:3000)  |     |  FastAPI + LangGraph AI (:8000)   |
|  TypeScript + Mongoose        |     |  evaluator -> [content, video,    |
|  Quizzes, Attempts, Auth,     |     |  roadmap] -> LLM validator (x3)   |
|  Validation & Error Handling  |     |  NVIDIA Nemotron + Live YouTube   |
+---------------+---------------+     +---------+---------------+---------+
                |                               |               |
                v                               v               v
       +----------------------------------------+     +-------------------+
       |           MongoDB (:27017)             |     |  SQLite Content   |
       |  quizzes, attempts, user_dna, roadmaps |     |  videos <->       |
       |  adapted_topics, learner_analyses      |     |  topic_lessons    |
       +----------------------------------------+     +-------------------+
```

| Layer | Technologies |
| :--- | :--- |
| **Frontend** | React 19, Vite 8, CSS3, Oxlint |
| **Backend API (MERN)** | Node.js, Express 5, TypeScript, Mongoose 9, `tsx` |
| **Database (Primary)** | MongoDB (Docker or local instance) |
| **AI Adaptation Service** | Python 3.11+, FastAPI, Uvicorn, LangGraph, LangChain, NVIDIA AI Endpoints (`nvidia/nemotron-3.5-lightning-30b-a3b`) |
| **Transcript Content Store** | SQLite (`NexeraAI/data/nexera_content.db`), `youtube-transcript-api`, `yt-dlp` |

See [`NexeraAI/ARCHITECTURE.md`](./NexeraAI/ARCHITECTURE.md) for the full multi-agent sequence diagram and component map.

---

## 4. Project Structure

```text
NexEra-A-adaptive-learning-platform/
├── src/                               # React frontend
│   ├── App.jsx                        # Navigation shell & synced course progress
│   ├── CoursesView.jsx                # Course listing view
│   ├── RoadmapView.jsx                # Phase 0-5 S-curve adaptive roadmap & User DNA
│   ├── content.jsx                    # Lesson view, deep breakdown, transcript & video jump
│   ├── TestView.jsx                   # Quiz runner, sureness pills, verdicts & A2A trace
│   └── App.css                        # Application styling
├── backend/                           # Express + TypeScript + MongoDB API
│   ├── src/
│   │   ├── app.ts                     # Express app, routes & error middleware
│   │   ├── server.ts                  # DB connection & HTTP server bootstrap
│   │   ├── config/db.ts               # Mongoose connection helpers
│   │   ├── middleware/auth.ts         # Demo auth middleware (TODO: replace with JWT)
│   │   ├── utils/http.ts              # Shared error handling utilities
│   │   ├── modules/quiz/              # Quiz & Attempt models, controllers & routes
│   │   └── scripts/                   # 48-question seed scripts across 24 topics
│   └── tests/quiz.test.ts             # Schema & API integration tests (node:test)
├── NexeraAI/                          # FastAPI + LangGraph multi-agent service
│   ├── main.py                        # REST endpoints (/api/nexera/*)
│   ├── graph.py                       # Compiled LangGraph workflow & retry routing
│   ├── llm.py                         # Minimal ChatNVIDIA client factory
│   ├── schemas.py                     # Pydantic structured-output schemas & GraphState
│   ├── layer_manager.py               # L0-L4 scoring, trust & Fairness Guardrail
│   ├── dna_manager.py                 # Evolving EMA User DNA & verdicts
│   ├── roadmap_manager.py             # Calm small-delta roadmap logic
│   ├── content_store.py               # SQLite relational store (videos <-> topic_lessons)
│   ├── db.py                          # MongoDB reads/writes + SQLite lesson overlay
│   ├── agents/                        # evaluator, content, video, roadmap, validator, fallbacks
│   ├── courses/agentic_ai/            # 6-phase, 24-topic curriculum definitions
│   ├── data/nexera_content.db         # Pre-populated SQLite DB (Phase 0 transcripts + lessons)
│   ├── scripts/scrape_video_content.py# YouTube transcript extraction CLI
│   └── tests/                         # Unit tests & live multi-agent demo scripts
├── .env.example                       # Root environment template
├── vite.config.js                     # Dev server proxy config (/api & /api/nexera)
└── README.md
```

---

## 5. API Reference

### Express Backend (`http://localhost:3000`)

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/health` | Health check (`{ status: "ok" }`) |
| `POST` | `/api/add-quiz` | Create an `mcq` or `numeric` quiz question (validated via Mongoose) |
| `GET` | `/api/quiz/question/:id` | Fetch a single question by ID |
| `GET` | `/api/quiz/questions/course/:courseId` | Fetch all questions for a course |
| `GET` | `/api/quiz/questions/topic/:topicId` | Fetch questions for a specific topic |
| `POST` | `/api/quiz/attempt` | Record a quiz attempt with optional `sureness` (`low` / `medium` / `high`) |
| `GET` | `/api/quiz/fetch-attempt/:id` | Fetch a single attempt |
| `GET` | `/api/quiz/fetch-attempts/course/:courseId` | List user attempts for a course |
| `GET` | `/api/quiz/fetch-attempts/topic/:topicId` | List user attempts for a topic |
| `GET` | `/api/quiz/fetch-attempts/:questionId` | List user attempts for a question |

### NexeraAI FastAPI Service (`http://localhost:8000`)

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/health` | Service status, NVIDIA key configuration & active model |
| `GET` | `/api/nexera/courses` | List available courses with per-user `adaptedCount` |
| `GET` | `/api/nexera/roadmap/:courseId` | Fetch roadmap (auto-upgrades legacy roadmaps) & evolving `userDna` |
| `GET` | `/api/nexera/topics/:courseId` | Fetch merged curriculum + SQLite deep lessons + user overrides |
| `POST` | `/api/nexera/feedback` | Save topic difficulty feedback (`Too easy` / `Right` / `Too hard`) & note |
| `POST` | `/api/nexera/video-feedback` | Save helpful/disliked video feedback and swap recommendation |
| `POST` | `/api/nexera/analyze-and-adapt` | Run the full multi-agent LangGraph pipeline & persist results |
| `POST` | `/api/nexera/reset/:courseId` | Reset adapted topics for a course |

---

## 6. Validation & Error Handling

- **Backend (MERN):**
  - Mongoose discriminators (`McqQuiz`, `NumericQuiz`) enforce valid option arrays, bounds on `ans`, and required fields with schema indexes on `courseId`, `topicId`, `userId`, and `(userId, questionId/courseId/topicId)`.
  - Express centralized `errorHandler` catches validation/cast/duplicate errors and returns clean HTTP status codes.
  - `POST /api/quiz/attempt` validates answer payloads and optional `sureness` enum values.
- **AI Service (FastAPI / LangGraph):**
  - Pydantic request schemas (`FeedbackRequest`, `AnalyzeRequest`, `VideoFeedbackRequest`) reject malformed payloads with `422`.
  - All LLM agents use `.with_structured_output(Schema)` for type-safe outputs, plus deterministic fallback paths (`agents/fallbacks.py`) so the platform still evaluates and adapts even without an `NVIDIA_API_KEY`.
  - Hard deterministic guardrails always override LLM validator verdicts when safety invariants (content freeze, video time cap/dislikes, calm roadmap delta) are violated.

---

## 7. Local Setup & Running the Project

### Prerequisites
- **Node.js** 18+ and **npm**
- **MongoDB** running locally on `mongodb://localhost:27017` (or Docker)
- **Python** 3.11+ (optional if you only want the core MERN quiz flows, required for `/api/nexera/*`)

### Step 1: Clone & Switch Branch
```bash
git clone https://github.com/pratikgadhave211/NexEra-A-adaptive-learning-platform.git
cd NexEra-A-adaptive-learning-platform
git checkout nexera-ai
```

### Step 2: Start MongoDB
```bash
docker run -d --name nexera-mongo -p 27017:27017 mongo:7
```

### Step 3: Configure Environment Variables
1. **Backend:** Copy `backend/.env.example` to `backend/.env` and set:
   ```env
   MONGODB_URL=mongodb://localhost:27017/nexera
   ```
2. **Root / NexeraAI:** Copy `.env.example` to `.env`:
   ```env
   NVIDIA_API_KEY=your_nvidia_api_key_here   # Optional — deterministic fallback runs if omitted
   NVIDIA_MODEL=nvidia/nemotron-3.5-lightning-30b-a3b
   MONGODB_URL=mongodb://localhost:27017/nexera
   NEXERA_AI_PORT=8000
   ```

### Step 4: Install, Seed & Run Backend (`:3000`)
```bash
cd backend
npm install
npm run seed    # Seeds 48 quiz questions across all 24 topics
npm run dev
```

### Step 5: Install & Run NexeraAI Service (`:8000`)
```bash
cd NexeraAI
python -m venv .venv
# Windows: .venv\Scripts\activate  |  macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

### Step 6: Install & Run React Frontend (`:5173`)
```bash
# From repo root
npm install
npm run dev
```
Open **http://localhost:5173/** in your browser. Vite proxies `/api` to `:3000` and `/api/nexera` to `:8000`.

---

## 8. Testing & Verification

All checks below have been executed and pass on the current commit:

### Backend Typecheck, Build & Tests
```bash
cd backend
npm run typecheck   # Passes (tsc --noEmit)
npm run build       # Passes (tsc)
npm test            # 8/8 tests passing (2 suites: schemas/indexes + API routes)
```

### Frontend Production Build
```bash
# From repo root
npm run build       # Passes (vite build)
```

### NexeraAI Unit Tests
```bash
cd NexeraAI
# Run with virtualenv activated
python -m tests.test_layer_manager    # 6/6 L0-L4 & Fairness Guardrail tests passed
python -m tests.test_step2_miniskills # Mini-skill & Smart Video Jump tests passed
python -m tests.test_step3_dna        # Evolving User DNA & calm roadmap tests passed
python -m tests.test_step4_validator  # LLM Reflective Validator & max-3 retry tests passed
```

Optional live demos (requires `NVIDIA_API_KEY` + internet for YouTube search):
```bash
python -m tests.demo_full_pipeline
python -m tests.demo_validator_cases
```

---

## 9. Known Limitations & Roadmap

- **Demo Authentication:** `backend/src/middleware/auth.ts` uses `fakeAuthMiddleware` with a static `FAKE_USER_ID` so reviewers can explore the app immediately without signup. Production rollout will replace this with JWT/session auth.
- **Deep Transcript Coverage:** Phase 0 (`4 / 24` topics: `python-essentials`, `pydantic-types`, `json`, `api-basics`) has full raw YouTube transcripts and refined deep lessons pre-populated in `NexeraAI/data/nexera_content.db`. Phases 1–5 (`20` topics) currently render their curated structured lesson definitions from `NexeraAI/courses/agentic_ai/` until scraped via `NexeraAI/scripts/scrape_video_content.py`.
- **Live YouTube Search:** `video_agent.py` parses public YouTube search results (`ytInitialData`) to avoid requiring a `YOUTUBE_API_KEY`. This can break if YouTube changes page markup and should move to the official YouTube Data API v3 in production.
- **CORS & Dev Config:** FastAPI sets `allow_origins=["*"]` for local development; this should be restricted to the deployed frontend origin in production.
- **Assessment Variety:** Quizzes currently support MCQ and numeric formats; interactive code-fix exercises and targeted 2-question re-check loops are planned next.
- **Streaming Progress:** Multi-agent adaptation runs synchronously (`~20–55s` with live LLM + YouTube search); SSE streaming of per-agent progress updates is a planned UX enhancement.

---

## Author

**Pratik Gadhave**  
GitHub: [pratikgadhave211](https://github.com/pratikgadhave211)
