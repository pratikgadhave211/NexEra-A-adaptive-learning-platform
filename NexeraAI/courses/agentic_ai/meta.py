from typing import Any

PHASES: list[dict[str, Any]] = [
    {
        "id": "phase-0",
        "number": 0,
        "title": "Python & Engineering Foundations",
        "subtitle": "Typed Python, Pydantic validation, JSON contracts, REST APIs, retries & streaming.",
        "skippable": True,
        "artifact": "Retry-safe typed CLI script that calls an API and validates JSON.",
    },
    {
        "id": "phase-1",
        "number": 1,
        "title": "LLM Fundamentals & Context Engineering",
        "subtitle": "Tokens, context windows, prompting, schema-enforced outputs & prompt security.",
        "skippable": False,
        "artifact": "Validated Pydantic extractor CLI with token & cost tracking.",
    },
    {
        "id": "phase-2",
        "number": 2,
        "title": "Grounded Knowledge (RAG Done Properly)",
        "subtitle": "Embeddings, structure-aware chunking, hybrid retrieval, reranking & citations.",
        "skippable": False,
        "artifact": "Cited Q&A bot over docs that refuses out-of-scope questions.",
    },
    {
        "id": "phase-3",
        "number": 3,
        "title": "Tools, Function Calling & Agent Loops",
        "subtitle": "Execution boundaries, ReAct loops with budget caps, memory & custom MCP servers.",
        "skippable": False,
        "artifact": "Research assistant connected to your own custom MCP tool server.",
    },
    {
        "id": "phase-4",
        "number": 4,
        "title": "Stateful Workflows & Multi-Agent Systems",
        "subtitle": "Deterministic workflows vs agents, LangGraph, reflective validators & A2A contracts.",
        "skippable": False,
        "artifact": "Parallel multi-agent pipeline with reflective validator & bounded retries.",
    },
    {
        "id": "phase-5",
        "number": 5,
        "title": "Production Readiness: Evals, Safety & Shipping",
        "subtitle": "Golden eval suites, tracing, sandboxing, permissions, queues & deployment.",
        "skippable": False,
        "artifact": "Deployed, traced & evaluated MCP-powered multi-agent app.",
    },
]

COURSE_META: dict[str, Any] = {
    "id": "agentic-ai-foundations",
    "title": "Agentic AI: Zero to Production",
    "subtitle": (
        "A failure-first roadmap from Python & JSON foundations through RAG, "
        "Tool Calling, MCP, LangGraph, Multi-Agent A2A, and Production Evals."
    ),
    "level": "Beginner → Production",
    "estimatedTime": "~4.5 hrs",
    "topicCount": 24,
    "phaseCount": len(PHASES),
    "tags": ["Python", "RAG", "Tool Calling", "MCP", "LangGraph", "Multi-Agent", "Evals"],
}
