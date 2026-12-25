"""Phase 5 — Production Readiness: Evals, Safety & Shipping."""

from typing import Any

PHASE_5_TOPICS: list[dict[str, Any]] = [
    {
        "id": "agent-evals",
        "phaseId": "phase-5",
        "code": "21",
        "shortTitle": "Agent Evals",
        "title": "Offline & Live Agent Evaluations",
        "layer": "L3",
        "layerLabel": "L3 · Independent Application",
        "duration": "14 min",
        "summary": (
            "Stop shipping on vibes. Build golden test suites that verify final answers, "
            "tool trajectories, and guardrails every time you tweak a prompt or swap a model."
        ),
        "concepts": [
            {
                "miniSkillId": "evals.golden_set",
                "lead": "Golden Datasets & Edge Cases",
                "detail": "Collect 20–50 real inputs covering happy paths, missing data, overconfident traps, and bad tool calls.",
            },
            {
                "miniSkillId": "evals.trajectory",
                "lead": "Code Assertions vs. LLM-as-Judge",
                "detail": "Use deterministic Python asserts for schema/IDs/rules first, and LLM-as-judge only for open prose quality.",
            },
            {
                "miniSkillId": "evals.regression",
                "lead": "Before/After Model Regression",
                "detail": "Re-run the same suite whenever changing models or prompts so fixes never silently break earlier wins.",
            },
        ],
        "exampleLabel": "Minimal Deterministic Eval Runner",
        "exampleCode": (
            "def run_eval_suite(cases: list[dict], run_fn) -> dict:\n"
            "    passed = 0\n"
            "    for case in cases:\n"
            "        output = run_fn(case['input'])\n"
            "        ok = all(check(output) for check in case['assertions'])\n"
            "        passed += int(ok)\n"
            "    return {'passed': passed, 'total': len(cases), 'rate': round(passed / len(cases), 2)}"
        ),
        "video": {
            "id": "_Er8Hao_gmQ",
            "title": "AI Evals Explained | How to evaluate AI Agents?",
            "channel": "Aishwarya Srinivasan",
            "chapters": [
                {"miniSkillId": "evals.golden_set", "label": "Why vibes-based testing fails", "time": "00:00", "seconds": 0},
                {"miniSkillId": "evals.trajectory", "label": "Evaluating trajectories & outputs", "time": "08:00", "seconds": 480},
                {"miniSkillId": "evals.regression", "label": "Continuous evals in production", "time": "16:00", "seconds": 960},
            ],
        },
    },
    {
        "id": "observability",
        "phaseId": "phase-5",
        "code": "22",
        "shortTitle": "Observability",
        "title": "Tracing, Cost Tracking & Debugging",
        "layer": "L3",
        "layerLabel": "L3 · Independent Application",
        "duration": "12 min",
        "summary": (
            "Record every prompt, tool call, latency, token count, and validator decision "
            "as a structured trace so silent agent failures are debuggable in seconds."
        ),
        "concepts": [
            {
                "miniSkillId": "obs.traces",
                "lead": "Spans & Trace IDs",
                "detail": "Group every node inside one user request under a trace_id so you can replay the exact execution tree.",
            },
            {
                "miniSkillId": "obs.cost_latency",
                "lead": "Per-Node Latency & Cost",
                "detail": "Spot which single node causes 80% of wait time or token spend instead of guessing blindly.",
            },
            {
                "miniSkillId": "obs.audit_logs",
                "lead": "Audit Agent Decisions",
                "detail": "Log deterministic inputs alongside LLM outputs (like NexEra's a2aTrace) for transparent debugging.",
            },
        ],
        "exampleLabel": "Lightweight Timing Trace Decorator",
        "exampleCode": (
            "import time\n\n"
            "def trace_node(name: str, fn, state: dict):\n"
            "    start = time.time()\n"
            "    result = fn(state)\n"
            "    elapsed_ms = round((time.time() - start) * 1000)\n"
            "    print(f'[TRACE] node={name} elapsed_ms={elapsed_ms}', flush=True)\n"
            "    return result"
        ),
        "video": {
            "id": "NA2RAuZ3rZU",
            "title": "How to Build Persistent Agents with LangSmith",
            "channel": "LangChain",
            "chapters": [
                {"miniSkillId": "obs.traces", "label": "Inspecting step-by-step traces", "time": "00:00", "seconds": 0},
                {"miniSkillId": "obs.cost_latency", "label": "Debugging latency & token spikes", "time": "06:30", "seconds": 390},
                {"miniSkillId": "obs.audit_logs", "label": "Monitoring production runs", "time": "12:30", "seconds": 750},
            ],
        },
    },
    {
        "id": "guardrails-safety",
        "phaseId": "phase-5",
        "code": "23",
        "shortTitle": "Guardrails",
        "title": "Guardrails, Permissions & Sandboxing",
        "layer": "L3",
        "layerLabel": "L3 · Independent Application",
        "duration": "10 min",
        "summary": (
            "Never give an autonomous model unrestricted shell, DB, or email power. Enforce "
            "least-privilege tool allowlists, sandboxes, and human approvals for risky actions."
        ),
        "concepts": [
            {
                "miniSkillId": "safety.allowlist",
                "lead": "Least-Privilege Allowlists",
                "detail": "Expose only the exact read/write tools needed for the task — default deny everything else.",
            },
            {
                "miniSkillId": "safety.sandbox",
                "lead": "Isolated Execution Sandboxes",
                "detail": "Run generated code or untrusted files inside locked containers with no secrets or outbound network.",
            },
            {
                "miniSkillId": "safety.hitl",
                "lead": "Human Approval Gates",
                "detail": "Require explicit user confirmation before destructive writes, deletes, payments, or external sends.",
            },
        ],
        "exampleLabel": "Tool Allowlist + Approval Gate",
        "exampleCode": (
            "READ_ONLY_TOOLS = {'get_skill_layer', 'search_videos'}\n"
            "APPROVAL_REQUIRED = {'reset_progress', 'delete_account'}\n\n"
            "def authorize_tool(name: str, user_confirmed: bool) -> bool:\n"
            "    if name in READ_ONLY_TOOLS:\n"
            "        return True\n"
            "    if name in APPROVAL_REQUIRED:\n"
            "        return user_confirmed\n"
            "    return False  # Default deny!"
        ),
        "video": {
            "id": "iR4Cy-RURbo",
            "title": "Why AI Agents Need Sandboxes for Security & Access Control",
            "channel": "IBM Technology",
            "chapters": [
                {"miniSkillId": "safety.allowlist", "label": "Access control & least privilege", "time": "00:00", "seconds": 0},
                {"miniSkillId": "safety.sandbox", "label": "Why code needs sandboxing", "time": "02:15", "seconds": 135},
                {"miniSkillId": "safety.hitl", "label": "Designing safe production boundaries", "time": "04:20", "seconds": 260},
            ],
        },
    },
    {
        "id": "deployment",
        "phaseId": "phase-5",
        "code": "24",
        "shortTitle": "Shipping & Scale",
        "title": "Queues, Streaming, Caching & Shipping",
        "layer": "L4",
        "layerLabel": "L4 · Mastery & Transfer",
        "duration": "14 min",
        "summary": (
            "Turn a working local graph into a responsive production app using streaming "
            "node status, response caching, background queues, and graceful offline fallbacks."
        ),
        "concepts": [
            {
                "miniSkillId": "deploy.streaming",
                "lead": "Stream Progress to the UI",
                "detail": "Show live node updates ('Evaluating → Adapting in parallel → Validating') instead of a blank spinner.",
            },
            {
                "miniSkillId": "deploy.caching",
                "lead": "Cache Proven Adaptations",
                "detail": "Reuse verified explanations and video searches keyed by (topic, mistake, layer, style) to cut cost.",
            },
            {
                "miniSkillId": "deploy.resilience",
                "lead": "Graceful Fallbacks & Queues",
                "detail": "Queue heavy batch jobs, rate-limit API calls, and keep deterministic fallbacks ready for outages.",
            },
        ],
        "exampleLabel": "Cache-First Adaptation Lookup",
        "exampleCode": (
            "def get_or_generate(cache: dict, key: tuple, generate_fn):\n"
            "    if key in cache:\n"
            "        return cache[key]  # Instant, 0 LLM tokens!\n"
            "    result = generate_fn()\n"
            "    cache[key] = result\n"
            "    return result"
        ),
        "video": {
            "id": "ZIAzZtKWmbI",
            "title": "Design a Real Agentic AI System (Step by Step) - Demo to Production",
            "channel": "Applied with AI - Sanjay Kumar",
            "chapters": [
                {"miniSkillId": "deploy.streaming", "label": "Demo vs. production gaps", "time": "00:00", "seconds": 0},
                {"miniSkillId": "deploy.caching", "label": "Cost, latency & caching", "time": "08:00", "seconds": 480},
                {"miniSkillId": "deploy.resilience", "label": "Scaling reliably in production", "time": "16:00", "seconds": 960},
            ],
        },
    },
]
