"""Phase 4 — Stateful Workflows & Multi-Agent Systems."""

from typing import Any

PHASE_4_TOPICS: list[dict[str, Any]] = [
    {
        "id": "workflows-vs-agents",
        "phaseId": "phase-4",
        "code": "17",
        "shortTitle": "Workflow vs Agent",
        "title": "Workflows vs. Autonomous Agents",
        "layer": "L2",
        "layerLabel": "L2 · Guided Practice",
        "duration": "10 min",
        "summary": (
            "Know when a predictable deterministic pipeline beats an open-ended agent. "
            "Use code for fixed rules, and reserve LLM autonomy only where judgment actually helps."
        ),
        "concepts": [
            {
                "miniSkillId": "arch.deterministic_first",
                "lead": "Deterministic Core, AI at Edges",
                "detail": "Scoring, validation, and guardrails belong in plain testable code — not prompt wishes.",
            },
            {
                "miniSkillId": "arch.tradeoffs",
                "lead": "Cost, Latency & Predictability",
                "detail": "Workflows are cheap and predictable; agents handle ambiguous paths at higher latency and cost.",
            },
            {
                "miniSkillId": "arch.hybrid",
                "lead": "Hybrid Pipelines",
                "detail": "Best production systems combine fixed graph stages with bounded LLM specialist nodes.",
            },
        ],
        "exampleLabel": "When to Use Each",
        "exampleCode": (
            "# Fixed steps -> Deterministic Workflow\n"
            "score = calculate_base_layer(metric)\n\n"
            "# Ambiguous text -> Bounded LLM Node\n"
            "explanation = llm.with_structured_output(Verdict).invoke(prompt)\n\n"
            "# Final rule check -> Deterministic Guardrail\n"
            "final_layer = apply_llm_delta(score, explanation.layerDelta)"
        ),
        "video": {
            "id": "FwOTs4UxQS4",
            "title": "AI Agents, Clearly Explained",
            "channel": "Jeff Su",
            "chapters": [
                {"miniSkillId": "arch.deterministic_first", "label": "Workflows vs. true agents", "time": "00:00", "seconds": 0},
                {"miniSkillId": "arch.tradeoffs", "label": "When simpler workflows win", "time": "03:30", "seconds": 210},
                {"miniSkillId": "arch.hybrid", "label": "Combining rules + autonomy", "time": "07:00", "seconds": 420},
            ],
        },
    },
    {
        "id": "langgraph",
        "phaseId": "phase-4",
        "code": "18",
        "shortTitle": "LangGraph",
        "title": "Stateful Graphs with LangGraph",
        "layer": "L2",
        "layerLabel": "L2 · Guided Practice",
        "duration": "13 min",
        "summary": (
            "Model AI pipelines as explicit state graphs with typed state, reducers for "
            "parallel writes, conditional routing, and clean retry loops."
        ),
        "concepts": [
            {
                "miniSkillId": "lg.state_reducers",
                "lead": "Typed State & Reducers",
                "detail": "Use Annotated[list, operator.add] so parallel nodes append messages without overwriting each other.",
            },
            {
                "miniSkillId": "lg.nodes_edges",
                "lead": "Nodes, Fan-Out & Join Barriers",
                "detail": "Connect one node to multiple workers to run them concurrently, then converge at one check node.",
            },
            {
                "miniSkillId": "lg.conditional",
                "lead": "Conditional Routing & Send()",
                "detail": "Route dynamically to END or selectively re-run ONLY the specific node that failed via Send().",
            },
        ],
        "exampleLabel": "Parallel Fan-Out & Selective Retry",
        "exampleCode": (
            "from langgraph.graph import StateGraph, START, END\n"
            "from langgraph.types import Send\n\n"
            "def route(state):\n"
            "    retries = state.get('retry_instructions') or {}\n"
            "    return [Send(name, state) for name in retries] if retries else END\n\n"
            "builder.add_edge('evaluator', 'content_agent')\n"
            "builder.add_edge('evaluator', 'video_agent')\n"
            "builder.add_conditional_edges('validator', route)"
        ),
        "video": {
            "id": "cUfLrn3TM3M",
            "title": "LangGraph Explained for Beginners",
            "channel": "KodeKloud",
            "chapters": [
                {"miniSkillId": "lg.state_reducers", "label": "Graph state & schemas", "time": "00:00", "seconds": 0},
                {"miniSkillId": "lg.nodes_edges", "label": "Nodes, edges & execution flow", "time": "04:30", "seconds": 270},
                {"miniSkillId": "lg.conditional", "label": "Branching & retry loops", "time": "09:00", "seconds": 540},
            ],
        },
    },
    {
        "id": "multi-agent-patterns",
        "phaseId": "phase-4",
        "code": "19",
        "shortTitle": "Multi-Agent",
        "title": "Multi-Agent & Reflective Validator Patterns",
        "layer": "L3",
        "layerLabel": "L3 · Independent Application",
        "duration": "15 min",
        "summary": (
            "Split complex jobs across focused specialist agents coordinated by an "
            "orchestrator — and use a bounded reflective validator to catch cross-agent mismatches."
        ),
        "concepts": [
            {
                "miniSkillId": "ma.orchestrator",
                "lead": "Orchestrator → Parallel Workers",
                "detail": "Publish one shared contract upfront so content, video, and roadmap agents work simultaneously.",
            },
            {
                "miniSkillId": "ma.validator",
                "lead": "Reflective Validator Node",
                "detail": "Cross-check all outputs together for semantic alignment instead of trusting each agent blindly.",
            },
            {
                "miniSkillId": "ma.bounded_retry",
                "lead": "Selective Bounded Retry (Max 3)",
                "detail": "Re-run ONLY the agent that failed with exact fix instructions — never spin in an infinite loop.",
            },
        ],
        "exampleLabel": "NexEra's Production Pattern",
        "exampleCode": (
            "# START -> evaluator (publishes 3 briefs)\n"
            "#   ├── content_agent  (rewrites weak mini-skills)\n"
            "#   ├── video_agent    (searches YouTube under DNA time cap)\n"
            "#   └── roadmap_agent  (applies calm small-delta path rule)\n"
            "# All 3 -> validator_agent (semantic check + max 3 selective retries)"
        ),
        "video": {
            "id": "zk55pWqTrjg",
            "title": "Multi-Agent Architecture | Supervisor vs Swarm",
            "channel": "Keerti Purswani",
            "chapters": [
                {"miniSkillId": "ma.orchestrator", "label": "Why single agents hit limits", "time": "00:00", "seconds": 0},
                {"miniSkillId": "ma.validator", "label": "Supervisor & validator coordination", "time": "06:15", "seconds": 375},
                {"miniSkillId": "ma.bounded_retry", "label": "Supervisor vs. swarm trade-offs", "time": "12:30", "seconds": 750},
            ],
        },
    },
    {
        "id": "a2a-protocol",
        "phaseId": "phase-4",
        "code": "20",
        "shortTitle": "A2A Protocol",
        "title": "A2A Contracts & Agent Interoperability",
        "layer": "L3",
        "layerLabel": "L3 · Independent Application",
        "duration": "10 min",
        "summary": (
            "Design clean Agent-to-Agent (A2A) messages with sender, recipient, intent, "
            "and structured payloads so independent agents collaborate without messy prose."
        ),
        "concepts": [
            {
                "miniSkillId": "a2a.envelope",
                "lead": "Typed Message Envelopes",
                "detail": "Every handoff carries sender, recipient, intent (brief/propose/realign/retry/consensus), and summary.",
            },
            {
                "miniSkillId": "a2a.cards",
                "lead": "Agent Cards & Discovery",
                "detail": "Advertise what each specialist agent accepts, produces, and guarantees before delegating work.",
            },
            {
                "miniSkillId": "a2a.trace",
                "lead": "Auditable Handshake Traces",
                "detail": "Persist the full A2A log so you can inspect exactly why a decision was approved or retried.",
            },
        ],
        "exampleLabel": "Structured A2A Retry Message",
        "exampleCode": (
            "{\n"
            '  "sender": "validator_agent",\n'
            '  "recipient": "video_agent",\n'
            '  "intent": "retry_request",\n'
            '  "topicId": "json",\n'
            '  "summary": "Replace intro video with JSON schema validation walkthrough."\n'
            "}"
        ),
        "video": {
            "id": "Fbr_Solax1w",
            "title": "Introduction to Agent2Agent (A2A) Protocol",
            "channel": "Google Cloud Tech",
            "chapters": [
                {"miniSkillId": "a2a.envelope", "label": "What A2A solves vs. MCP", "time": "00:00", "seconds": 0},
                {"miniSkillId": "a2a.cards", "label": "Agent Cards & capability discovery", "time": "02:45", "seconds": 165},
                {"miniSkillId": "a2a.trace", "label": "Task handoffs & interoperability", "time": "05:30", "seconds": 330},
            ],
        },
    },
]
