# Product Requirements Document (PRD): LearnFlow (NexEra)

**Product Name:** LearnFlow (Workspace: `NexEra-A-adaptive-learning-platform`)  
**Product Category:** Smart Education / AI-Powered Adaptive Learning Companion  
**Document Version:** 1.0  
**Target MVP Track:** Agentic AI Foundations  

---

## 1. Executive Summary & Core Promise

Traditional learning platforms track *course completion*, not *learner capability*. When a student struggles, existing tools display a low score without diagnosing why or changing what happens next.

**LearnFlow** is an AI-powered, mobile-first adaptive learning companion that treats every learning activity as structured diagnostic evidence. It models mastery **skill by skill** (rather than assigning a single global learner label) and powers **two coordinated adaptation engines**:

1. **Content Adaptation (Engine A):** Changes *how* a skill is taught (explanations, examples, diagrams, videos, scaffolding, activity format, and difficulty).
2. **Learning-Path Adaptation (Engine B):** Changes *what the learner does next* (reorders topics, repairs prerequisites, schedules revision, unlocks/delays activities, and versions the roadmap while preserving completed work).

**Core Promise:** *Every learning activity becomes evidence. Every new piece of evidence can improve the learner's next experience.*

---

## 2. Problem Statement

One-size-fits-all learning sequences leave students behind due to three systemic gaps:

1. **Same Content for Everyone:** Beginners and advanced learners are pushed through identical linear sequences regardless of prior knowledge or learning preferences.
2. **Marks Without Diagnosis:** A low quiz score signals struggle, but fails to distinguish whether the root cause is a **conceptual**, **logical**, **prerequisite**, or **practical execution** gap.
3. **Feedback Changes Nothing:** Even when learners explicitly report confusion, frustration, or unhelpful explanations, subsequent lessons and recommendations remain static.

---

## 3. Target Users & Personas

| Persona | Characteristics | Primary Needs from LearnFlow |
| :--- | :--- | :--- |
| **Foundational / Returning Learner** | Uneven prerequisites; may feel overwhelmed by jargon or fast pacing. | Guided Foundation path, prerequisite recovery (`L0`), clear explanations, low-friction support without punitive downgrades. |
| **Builder / Applied Learner** | Learns best by creating; understands basics faster through hands-on work. | Project-First path, practical builds, worked code walkthroughs when theory is strong but implementation lags. |
| **Experienced / Fast-Moving Learner** | Already possesses core skills (e.g., strong Python) but lacks newer domain skills (e.g., Tool Calling). | Fast Track path, diagnostic credit for known skills, targeted focus only on missing skills. |
| **Mobile-First / Busy Learner** | Studies on a phone in fragmented time blocks; may solve problems on paper. | Short micro-sessions, voice-based help, camera-assisted handwritten answer capture, seamless progress continuity. |

---

## 4. Core Product Loop & Learner Journey

LearnFlow operates as a continuous **Living Roadmap** loop:

```text
CHOOSE (Select/revisit path) ──▶ LEARN (Personalized content) ──▶ PROVE (4-mode evidence) ──▶ ADAPT (Content + Roadmap vN+1)
   ▲                                                                                                      │
   └────────────────────────────────────────── Checkpoint Review ─────────────────────────────────────────┘
```

### 4.1 Onboarding & Path Selection Flow
1. **01 — Understand the Learner:** Capture interest, learning goal, self-reported level, prior experience, daily/weekly available time, preferred language, and content modality preferences (video, text, diagrams, interactive).
2. **02 — Run a Diagnostic:** Administer short baseline tasks across prerequisite and target skills to separate *demonstrated knowledge* from *self-reported level*.
3. **03 — Offer Learning Paths:** Present tailored path options with explicit objectives, estimated workload, topic sequence, and a transparent rationale for the recommendation.
   - **Guided Foundation:** Starts with prerequisites, simple explanations, and supported practice. *Recommended when diagnostic evidence shows foundational gaps.*
   - **Project-First:** Teaches concepts step by step while building a small, meaningful product. *Recommended when the learner prefers application and meets prerequisite baselines.*
   - **Fast Track:** Skips demonstrated skills and focuses on advanced concepts and challenges. *Recommended when diagnostic evidence confirms strong prerequisites.*
4. **04 — Build Roadmap v1:** Generate a phase-wise roadmap containing prerequisite links, learning activities, and checkpoints.

**Student Agency Rule:** Student choice stays central. LearnFlow recommends a path with clear reasons, the learner chooses their path, and they may revisit or switch paths at designated checkpoints without losing completed work.

---

## 5. Multi-Modal Evidence & Signal Collection

A topic is not considered mastered simply because a single quiz was passed. After each topic, learners demonstrate capability across **four complementary assessment modes**, combined with **explicit learner feedback** and **cross-activity behavioral signals**.

### 5.1 Four Assessment Modes
| Mode | Capability Measured | What It Evaluates |
| :--- | :--- | :--- |
| **01 Quizzes** | Conceptual Understanding | Definitions, conceptual distinctions, core principles, and first-attempt accuracy. |
| **02 Puzzles** | Logical Reasoning | Ordering steps, identifying relationships, diagnosing missing pieces, and problem decomposition. |
| **03 Games** | Decisions in Context | Scenario choices, strategy selection, consistency, and responses under changing conditions. |
| **04 Practicals** | Applied Capability | Building, implementing, debugging, explaining, and completing tasks independently against a rubric. |

### 5.2 Explicit Learner Feedback ("The Student Also Tells Us")
After activities or lessons, collect lightweight structured and open feedback:
- **Difficulty rating:** `Too easy` / `Right` / `Too hard`
- **Content quality:** Was the video or explanation useful? (`Yes` / `Somewhat` / `No`)
- **Confidence check:** How sure are you that you can do this independently?
- **Open feedback:** Free-text or voice input describing what felt confusing or frustrating.

### 5.3 Cross-Activity Signals & Interpretation Rule
The system tracks five composite signal dimensions:
1. **Accuracy + Difficulty:** Was the outcome meaningful relative to task difficulty?
2. **Error Patterns:** Classify errors into **conceptual**, **logical**, **prerequisite**, or **execution** gaps.
3. **Attempts + Hints:** Measure how much scaffolding and hint usage was required.
4. **Time + Independence:** Evaluate whether the learner can finish without step-by-step help.
5. **Retention + Transfer:** Verify delayed recall and ability to apply the skill in a new context.

> **Interpretation Guardrail:** *A behaviour is a clue, not proof.* Long completion time, replaying a video, or abandoning an activity can have multiple real-world causes. LearnFlow must corroborate behavioral clues with multi-activity performance and explicit learner feedback before mutating a roadmap.

---

## 6. Skill-by-Skill Ability Layer Model (`L0`–`L4`)

Ability is tracked **independently per skill** rather than as a single global proficiency score. For example, a single learner in the *Agentic AI Foundations* track may simultaneously hold:
- **Python Basics:** `L4` (Demonstrated mastery)
- **Prompting:** `L3` (Independent practice)
- **API Basics:** `L2` (Guided application)
- **JSON:** `L1` (Build fundamentals)
- **Tool Calling:** `L0` (Repair prerequisite)

### 6.1 Layer Definitions
| Layer | Name | Learner State | System Response |
| :--- | :--- | :--- | :--- |
| **`L0`** | **Prerequisite Recovery** | Missing a required foundational skill. | Pause target complexity; route to prerequisite repair tasks. |
| **`L1`** | **Foundation Learning** | Beginning to understand the concept. | Provide simple explanations, visual mental models, and worked examples. |
| **`L2`** | **Guided Practice** | Understands basics; still needs scaffolding. | Offer hints, partial solutions, code walkthroughs, and guided tasks. |
| **`L3`** | **Independent Application** | Applies the skill with limited support. | Assign independent exercises and practical builds against clear rubrics. |
| **`L4`** | **Mastery & Transfer** | Uses the skill reliably in unfamiliar contexts. | Unlock advanced challenges, integrated projects, and cross-topic synthesis. |

### 6.2 Layer Transition Criteria & Fairness Guardrail
The **Ability Layer Manager** evaluates transitions using five deterministic criteria:
1. **Conceptual accuracy:** Explains concepts without repeating misconceptions.
2. **Practical performance:** Completes practical tasks meeting rubric criteria.
3. **Independence:** Requires progressively fewer hints and less step-by-step guidance.
4. **Retention + transfer:** Demonstrates delayed recall and transfer to novel prompts/contexts.
5. **Evidence confidence:** Minimum threshold of consistent evidence before promoting or demoting a layer.

> **Fairness Guardrail:** Never demote a learner's layer based on a single difficult question. Always factor in task difficulty, repeated evidence across activities, and learner-reported context; always allow the learner to manually request additional support without penalty.

---

## 7. Dual Adaptation Engines

A unified **Learner Model** feeds a **Decision Layer**, which identifies the active gap and triggers one or both adaptation engines:

### 7.1 Engine A — Content Adaptation (*"How should we teach this skill?"*)
- Swap or supplement explanation modality (concise summary, step-by-step walkthrough, diagram, or video).
- Insert scaffolding, worked examples, or targeted micro-practice for the classified error type.
- Adjust upcoming activity format (e.g., Puzzle before Practical) and difficulty calibration.

### 7.2 Engine B — Learning-Path Adaptation (*"What should the learner do next?"*)
- Reorder upcoming topics within the current phase.
- Inject prerequisite repair modules (`L0` recovery) before unlocking dependent skills.
- Schedule spaced revision for decaying retention signals.
- Delay or unlock advanced challenges and produce **Roadmap `vN+1`** while **preserving all completed work**.

### 7.3 Concrete Adaptation Scenario
- **Signal:** Strong conceptual quiz score (`L3`-level theory) + weak practical execution + high hint usage during implementation.
- **Decision:** Keep theory brief, recommend a focused code/architecture walkthrough (Engine A), assign guided practice at `L2` before unlocking independent implementation (Engine B), and schedule reassessment.

---

## 8. System Architecture & Multi-Agent Design

### 8.1 Core Architecture Principle
**Deterministic Core, AI at the Edges:** Scoring, mastery calculations, evidence confidence, and `L0`–`L4` layer transitions **must be deterministic, auditable, and unit-testable services**. Use LLMs/AI specifically where natural language understanding, unstructured feedback interpretation, multimodal extraction, or tailored instructional content generation adds clear value.

### 8.2 Orchestration & Six Specialist Agents
```text
                        ┌────────────────────────────────────┐
                        │            Orchestrator            │
                        │ Routes tasks & evidence; logs all  │
                        │       traceable decisions          │
                        └─────────────────┬──────────────────┘
           ┌──────────────────────────────┼──────────────────────────────┐
           ▼                              ▼                              ▼
  UNDERSTAND THE LEARNER           TEACH + EVALUATE               PLAN + RECOMMEND
 ┌──────────────────────┐      ┌──────────────────────┐      ┌──────────────────────┐
 │    Profiler Agent    │      │    Teacher Agent     │      │    Planner Agent     │
 │ Provisional profile; │      │ Explanations, demos, │      │ Learning paths &     │
 │ separates self-report│      │ videos & practical   │      │ versioned roadmaps   │
 │ vs. demonstrated     │      │ activities           │      │ with prerequisites   │
 └──────────┬───────────┘      └──────────┬───────────┘      └──────────┬───────────┘
            ▼                             ▼                             ▼
 ┌──────────────────────┐      ┌──────────────────────┐      ┌──────────────────────┐
 │    Feedback Agent    │      │   Evaluator Agent    │      │  Recommender Agent   │
 │ Interprets difficulty│      │ Grades 4 modes &     │      │ Selects next best    │
 │ confidence, quality  │      │ classifies errors    │      │ intervention + "why" │
 │ & open text/voice    │      │ (concept/logic/exec) │      │ explanation          │
 └──────────┬───────────┘      └──────────┬───────────┘      └──────────┬───────────┘
            └─────────────────────────────┼─────────────────────────────┘
                                          ▼
                   ┌──────────────────────────────────────────────┐
                   │   SHARED LEARNER MODEL + DECISION SERVICES   │
                   │  • Learner Model (mastery, confidence, hist) │
                   │  • Ability Layer Manager (L0–L4 per skill)   │
                   │  • Content / Video Service                   │
                   │  • Recommendation Rules Engine               │
                   └──────────────────────────────────────────────┘
```

### 8.3 Deterministic Shared Services
1. **Learner Model Service:** Stores learner profile, per-skill mastery scores, evidence confidence, attempt logs, error history, and roadmap versions.
2. **Ability Layer Manager:** Executes deterministic promotion/demotion rules (`L0`–`L4`) enforcing the Fairness Guardrail.
3. **Content / Video Service:** Ranks and retrieves curated/generated resources filtered by diagnosed gap, learner modality preference, and observed usefulness ratings.
4. **Recommendation Rules Engine:** Prioritizes candidate next actions, outputs an explainable reason (`why`), and tracks post-intervention outcomes to measure recommendation effectiveness.

---

## 9. Mobile-First Experience Requirements

LearnFlow is designed to work seamlessly on mobile devices in real-world study conditions:
1. **Short Learning Sessions:** Break lessons and assessments into 5–15 minute focused units tailored to the learner's stated available time.
2. **Voice-Based Help:** Allow learners to speak questions or describe confusion naturally, feeding directly into the `Feedback Agent` and `Teacher Agent`.
3. **Camera-Assisted Capture:** Allow learners to photograph handwritten notes, diagrams, or code/math steps; **must include a confirmation step** where the learner reviews and confirms extracted text/answers before evaluation runs.
4. **Progress Continuity:** Persist roadmap state, per-skill layers, and linked feedback so learners can pause on one session and resume at the exact skill checkpoint later.

---

## 10. MVP Scope & Delivery Plan

To prove measurable impact before expanding across subjects, the MVP focuses on **one complete learning track**: **Agentic AI Foundations**.

### 10.1 MVP Scope Breakdown
- **Curriculum / Skill Graph:** 1 connected skill map with explicit prerequisite edges (e.g., `Python Basics` → `JSON` → `API Basics` → `Prompting` → `Tool Calling`).
- **Path Strategies:** 3 selectable paths (`Guided Foundation`, `Project-First`, `Fast Track`) with checkpoint switching.
- **Activity Modes:** Interactive support for all 4 evidence modes (`Quizzes`, `Puzzles`, `Games`, `Practicals`) plus explicit post-activity feedback capture.
- **Adaptive Core:** Deterministic `Learner Model`, `Ability Layer Manager` (`L0`–`L4`), and `Recommendation Rules Engine` with explainable decision logs.
- **Agent Orchestration:** `Orchestrator` + 6 specialist interfaces (`Profiler`, `Feedback`, `Teacher`, `Evaluator`, `Planner`, `Recommender`).
- **Mobile-Ready UI:** Responsive mobile-first web experience supporting short sessions, voice input hook, camera-capture upload + confirmation step, and persistent progress continuity.

### 10.2 Out of Scope for MVP (Post-Pilot)
- Multi-subject marketplace / authoring portal for arbitrary third-party courses.
- Fully autonomous multi-agent self-modification without deterministic rule bounds.
- Social/cohort leaderboards or multiplayer synchronous games.

---

## 11. Functional Requirements (FR)

- **FR-01 (Learner Onboarding):** System shall collect goals, time budget, language, modality preferences, and self-reported proficiency, then run a short diagnostic baseline.
- **FR-02 (Path Recommendation & Selection):** System shall present 3 learning paths with clear rationale and allow the learner to select or switch paths at checkpoints without losing completed milestones.
- **FR-03 (Skill Graph & Layer Tracking):** System shall maintain independent `L0`–`L4` layers and confidence scores for each skill in the track.
- **FR-04 (Multi-Modal Assessment):** System shall deliver Quizzes, Puzzles, Games, and Practicals, recording accuracy, attempts, hint usage, time, and error classification.
- **FR-05 (Feedback Loop):** System shall capture difficulty, content helpfulness, confidence, and open text/voice feedback after activities and link them to the target skill.
- **FR-06 (Dual Adaptation & Roadmap Versioning):** System shall trigger Engine A (content adjustments) and/or Engine B (roadmap `vN+1` updates) with a human-readable explanation of *why* the change occurred.
- **FR-07 (Fairness & Guardrails):** System shall enforce multi-signal corroboration before demoting any skill layer and provide an explicit "Request more support" action.
- **FR-08 (Camera Capture Verification):** System shall require user confirmation of OCR/extracted answers from photographed handwritten work prior to grading.

---

## 12. Non-Functional Requirements (NFR)

- **Traceability & Auditability:** Every layer transition, error classification, and recommendation must be logged with input signals, rule/agent attribution, and rationale.
- **Determinism & Testability:** Scoring, confidence aggregation, and `L0`–`L4` state transitions must be pure, deterministic functions covered by automated unit tests.
- **Responsiveness (Mobile-First):** Core UI interactions must render cleanly on mobile viewports (`>= 360px` width) with fast session resumption.
- **Graceful Degradation:** If AI generation or voice/OCR services are unavailable, core diagnostic, deterministic rules, and curated fallback content must remain functional.

---

## 13. Pilot Success Metrics ("What to Measure")

During the initial pilot on the *Agentic AI Foundations* track, success is evaluated across five learning-impact metrics:

| Metric | Definition | Target Question |
| :--- | :--- | :--- |
| **1. Skill Mastery** | Delta between baseline diagnostic and post-module demonstrated skill performance per skill. | Did capability measurably improve? |
| **2. Practical Independence** | Reduction in hints requested and step-by-step scaffolding needed on Practicals over time. | Can learners complete tasks with fewer hints? |
| **3. Retention** | Performance on delayed recall checks and transfer tasks in unfamiliar contexts. | Can they recall and apply the skill later? |
| **4. Time to Competency** | Total active study time required to reach `L3`/`L4` on target skills compared across path strategies. | How quickly do learners reach defined outcomes? |
| **5. Recommendation Quality** | Success rate on the immediate next activity following an Engine A or Engine B intervention. | Do suggested activities improve the next attempt? |
