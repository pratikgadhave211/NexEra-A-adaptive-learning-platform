# Prerequisite DAG across all 6 phases (24 topics).
# Used by roadmap_manager to protect foundational dependencies without skipping core topics.
PREREQUISITES: dict[str, list[str]] = {
    # Phase 0 — Python & Engineering Foundations
    "python-essentials": [],
    "pydantic-types": ["python-essentials"],
    "json": ["python-essentials"],
    "api-basics": ["json", "pydantic-types"],
    # Phase 1 — LLM Fundamentals & Context Engineering
    "llm-internals": ["api-basics"],
    "prompting": ["llm-internals"],
    "structured-outputs": ["prompting", "pydantic-types", "json"],
    "prompt-security": ["prompting", "structured-outputs"],
    # Phase 2 — Grounded Knowledge (RAG Done Properly)
    "embeddings": ["llm-internals", "python-essentials"],
    "chunking": ["embeddings"],
    "retrieval-quality": ["chunking"],
    "grounded-citations": ["retrieval-quality", "prompting"],
    # Phase 3 — Tools, Function Calling & Agent Loops
    "tool-calling": ["prompting", "json", "api-basics"],
    "agent-loops": ["tool-calling", "structured-outputs"],
    "memory-systems": ["agent-loops", "embeddings"],
    "mcp": ["tool-calling", "api-basics"],
    # Phase 4 — Stateful Workflows & Multi-Agent Systems
    "workflows-vs-agents": ["agent-loops"],
    "langgraph": ["workflows-vs-agents", "pydantic-types"],
    "multi-agent-patterns": ["langgraph", "mcp"],
    "a2a-protocol": ["multi-agent-patterns", "structured-outputs"],
    # Phase 5 — Production Readiness: Evals, Safety & Shipping
    "agent-evals": ["multi-agent-patterns", "grounded-citations"],
    "observability": ["agent-evals", "agent-loops"],
    "guardrails-safety": ["prompt-security", "tool-calling"],
    "deployment": ["observability", "guardrails-safety", "a2a-protocol"],
}
