# NexEraAI — Multi-Agent Adaptive Learning Architecture

> **Core Design Principle:** Deterministic rules compute scores, `L0`–`L4` layers, User DNA, and roadmap guardrails first; AI specialists collaborate in parallel through a shared contract and a real LLM reflective validator with bounded selective retries.

---

## 1. End-to-End Multi-Agent Flow

```text
START
  |
  v
1. load_test_data          (Loads quizzes, attempts, feedback, disliked videos, prev DNA & roadmap from MongoDB)
  |
  v
2. evaluator_feedback_agent [Orchestrator]
  |-- Computes deterministic scores, trustLevel & L0-L4 baseLayer (layer_manager.py)
  |-- Runs NVIDIA LLM (with_structured_output(EvaluatorOutput)) or deterministic fallback
  |-- Backfills any omitted topics, locks L0-L4 guardrails & evolves User DNA (dna_manager.py)
  |-- Publishes Shared Contract (contentBrief, videoBrief, roadmapHint) + A2A 'brief' messages
  |
  +--------------------------+--------------------------+
  v                          v                          v
3a. content_agent          3b. video_agent            3c. roadmap_agent        [Parallel Fan-Out]
  |-- Freezes completed      |-- Live YouTube search    |-- Calm small-delta
  |   topics                 |   under DNA time cap     |   rules (roadmap_manager.py)
  |-- Rewrites weak          |-- Picks best clip +      |-- Never skips core topics
  |   mini-skills            |   2 backup alternatives  |-- Adds at most +1 Quick-Fix
  |-- Patches 1 upcoming     |-- Respects disliked &    |   or optional Bonus node
  |   topic gently           |   validator-rejected IDs |
  +--------------------------+--------------------------+
                             |
                             v
4. validator_agent          [LLM Reflective Validator + Hard Guardrails]
  |-- Runs deterministic hard checks (content freeze, video target/time/dislikes, roadmap delta)
  |-- Calls NVIDIA LLM (with_structured_output(ValidationVerdict)) to review all 3 proposals together
  |-- Hard guardrails always override LLM if violated
  |-- If mismatch & round < 3 -> Send(retry) ONLY to failed agent(s) with targeted A2A fixInstruction
  |-- If aligned (or max 3 rounds) -> merges recommendedVideo onto adapted_topics + logs A2A consensus
  |
  v
5. save_to_db               (Saves learner_analyses, adapted_topics, user_dna, roadmaps & a2aTrace)
  |
  v
END
```

---

## 2. Agent-to-Agent (A2A) Collaboration & Selective Retry

```mermaid
sequenceDiagram
    autonumber
    participant E as Evaluator (Orchestrator)
    participant C as Content Agent
    participant V as Video Agent
    participant R as Roadmap Agent
    participant X as LLM Reflective Validator

    E->>C: A2A brief (contentBrief + subTopicActions)
    E->>V: A2A brief (videoBrief + targetTopicIds)
    E->>R: A2A brief (roadmapHint + User DNA)

    par True Parallel Execution
        C->>X: A2A propose (content_proposals)
        V->>X: A2A propose (video_proposals + 2 alternatives)
        R->>X: A2A propose (roadmap_proposal)
    end

    alt Mismatch detected (hard guardrail or LLM review) & round < 3
        X-->>V: A2A retry_request (ONLY failed agent re-runs with fixInstruction)
        V->>X: A2A propose (updated video_proposals)
    end

    X->>E: A2A consensus (merged adapted_topics + roadmap + a2aTrace)
```

---

## 3. Content Storage Layer (MongoDB + SQLite)

Base course lessons follow a layered overlay inside [`db.py`](./db.py):

1. **Static curriculum definitions** — `courses/agentic_ai/phase_0_foundations.py` through `phase_5_production.py` (6 phases, 24 topics, 72 mini-skills, 24 verified YouTube video IDs).
2. **SQLite transcript & refined lesson store** — `content_store.py` (`data/nexera_content.db`) links `videos` (`video_id PK`, raw transcript + timestamps) to `topic_lessons` (`topic_id PK`, `video_id FK`, deep lesson sections, chapters, code example) via SQL `INNER JOIN`. Phase 0 (`4/4` topics) is populated with full raw transcripts and deep refined lessons; Phases 1–5 use the curated phase files until scraped.
3. **MongoDB per-user overrides** — `adapted_topics`, `user_dna`, `roadmaps`, `learner_analyses`, plus `quizzes` and `attempts` managed by the Express backend.

---

## 4. Component & File Map

| Stage | Role | File |
| :--- | :--- | :--- |
| **Graph Wiring** | Parallel fan-out, join barrier & `Send(...)` retry routing | `graph.py` |
| **LLM Setup** | Minimal NVIDIA ChatNVIDIA factory (`with_structured_output`) | `llm.py` |
| **Contracts** | `GraphState`, `EvaluatorOutput`, `A2AMessage`, `ValidationVerdict` | `schemas.py` |
| **Orchestrator** | Metrics, `L0`–`L4` guardrails, evolving DNA & 3 Agent Briefs | `agents/evaluator_agent.py` |
| **Content Specialist** | Freezes completed topics, rewrites weak mini-skills, patches 1 upcoming topic | `agents/content_agent.py` |
| **Video Specialist** | Live YouTube search bounded by User DNA time limit + alternatives | `agents/video_agent.py` |
| **Roadmap Specialist** | Calm small-delta updates (`+1` Quick-Fix or Bonus), core topics preserved | `agents/roadmap_agent.py` |
| **Reflective Validator** | Hard guardrails + real LLM review across all 3 agents, selective retry (`max 3`) | `agents/validator_agent.py` |
| **Fallbacks** | Deterministic evaluation and surgical rewrite fallbacks | `agents/fallbacks.py` |
| **Deterministic Core** | `L0`–`L4` math, Fairness Guardrail, EMA User DNA & Roadmap rules | `layer_manager.py`, `dna_manager.py`, `roadmap_manager.py` |
| **Content Store** | Normalized SQLite `videos` ↔ `topic_lessons` store + join queries | `content_store.py` |
| **Transcript Scraper** | YouTube transcript extraction & refinement CLI | `scripts/scrape_video_content.py` |

---

## 5. Guardrails Enforced on Every Run

1. **Fairness Guardrail:** Never demotes `L0`–`L4` on low evidence trust (`< 0.50`) unless the learner explicitly requests help.
2. **Content Freeze:** Completed topics stay untouched across retries and rewrites.
3. **Calm Roadmap:** Core topics are never auto-skipped; steady learners see zero unnecessary path changes.
4. **Bounded Reflection:** `validator_agent` retries **only** the agent(s) that failed, capped at **3 rounds max**.
