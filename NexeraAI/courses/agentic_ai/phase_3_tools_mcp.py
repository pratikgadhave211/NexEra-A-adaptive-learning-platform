"""Phase 3 — Tools, Function Calling & Agent Loops."""

from typing import Any

PHASE_3_TOPICS: list[dict[str, Any]] = [
    {
        "id": "tool-calling",
        "phaseId": "phase-3",
        "code": "13",
        "shortTitle": "Tool Calling",
        "title": "AI Function & Tool Calling",
        "layer": "L0",
        "layerLabel": "L0 · Prerequisite Recovery",
        "duration": "14 min",
        "summary": (
            "Enable an AI model to request deterministic external functions—checking "
            "schemas, running code, and looping results back safely."
        ),
        "concepts": [
            {
                "miniSkillId": "tool.schema",
                "lead": "Tool Schema Declaration",
                "detail": "Describe each function name, purpose, and JSON parameter schema so the model knows when to call it.",
            },
            {
                "miniSkillId": "tool.boundary",
                "lead": "Execution Boundary",
                "detail": "The model proposes tool arguments; your application validates and executes the actual function.",
            },
            {
                "miniSkillId": "tool.result_loop",
                "lead": "Tool Result Loop",
                "detail": "Return structured tool output back to the model so it grounds its final explanation in real data.",
            },
        ],
        "exampleLabel": "Tool Definition Contract",
        "exampleCode": (
            "{\n"
            '  "name": "get_skill_layer",\n'
            '  "description": "Fetch current L0-L4 layer for a skill",\n'
            '  "input_schema": {\n'
            '    "type": "object",\n'
            '    "properties": { "skillId": { "type": "string" } },\n'
            '    "required": ["skillId"]\n'
            "  }\n"
            "}"
        ),
        "video": {
            "id": "lyaoo1l_97E",
            "title": "Claude Tool Use in Python: Let AI Call Your Own Functions",
            "channel": "RashiCode",
            "chapters": [
                {"miniSkillId": "tool.boundary", "label": "Why LLMs need deterministic tools", "time": "00:00", "seconds": 0},
                {"miniSkillId": "tool.schema", "label": "Defining input schemas & tool_use", "time": "03:20", "seconds": 200},
                {"miniSkillId": "tool.result_loop", "label": "Returning tool_result to complete the loop", "time": "07:45", "seconds": 465},
            ],
        },
    },
    {
        "id": "agent-loops",
        "phaseId": "phase-3",
        "code": "14",
        "shortTitle": "Agent Loops",
        "title": "The ReAct Loop & Budget Caps",
        "layer": "L2",
        "layerLabel": "L2 · Guided Practice",
        "duration": "12 min",
        "summary": (
            "Build an agent loop from scratch in pure Python (Think → Act → Observe) "
            "with hard max-step caps and error feedback so it never spins forever or burns your bill."
        ),
        "concepts": [
            {
                "miniSkillId": "loop.react",
                "lead": "Thought → Action → Observation",
                "detail": "Call the model, execute its requested tool, append the real result, and repeat until finished.",
            },
            {
                "miniSkillId": "loop.stop_caps",
                "lead": "Hard Max-Step & Token Caps",
                "detail": "Always cap iterations (e.g., max_steps=6) and cost so stuck agents exit cleanly.",
            },
            {
                "miniSkillId": "loop.error_feedback",
                "lead": "Return Errors as Observations",
                "detail": "Instead of crashing on bad tool args, feed the validation error back so the model self-corrects.",
            },
        ],
        "exampleLabel": "Minimal Safe Agent Loop (Pure Python)",
        "exampleCode": (
            "def run_agent(messages: list[dict], tools: dict, max_steps: int = 6) -> str:\n"
            "    for step in range(max_steps):\n"
            "        reply = call_llm(messages, schemas=list(tools.keys()))\n"
            "        if not reply.get('tool_call'):\n"
            "            return reply['text']  # Done!\n"
            "        call = reply['tool_call']\n"
            "        try:\n"
            "            result = tools[call['name']](**call['args'])\n"
            "        except Exception as exc:\n"
            "            result = {'error': str(exc)}  # Let model self-correct\n"
            "        messages.append({'role': 'tool', 'content': str(result)})\n"
            "    return 'Stopped safely: max_steps reached.'"
        ),
        "video": {
            "id": "twwaTN1gllU",
            "title": "Build a Complete ReAct AI Agent in Pure Python (No Frameworks)",
            "channel": "Emmanuel Corels Academy",
            "chapters": [
                {"miniSkillId": "loop.react", "label": "ReAct loop architecture", "time": "00:00", "seconds": 0},
                {"miniSkillId": "loop.error_feedback", "label": "Handling tool results & errors", "time": "03:45", "seconds": 225},
                {"miniSkillId": "loop.stop_caps", "label": "Stopping conditions & safety", "time": "07:20", "seconds": 440},
            ],
        },
    },
    {
        "id": "memory-systems",
        "phaseId": "phase-3",
        "code": "15",
        "shortTitle": "Agent Memory",
        "title": "Short-Term, Rolling & Long-Term Memory",
        "layer": "L2",
        "layerLabel": "L2 · Guided Practice",
        "duration": "11 min",
        "summary": (
            "Stop dumping infinite chat history into prompts. Separate working session state, "
            "rolling summaries, and persistent structured memory like NexEra's evolving User DNA."
        ),
        "concepts": [
            {
                "miniSkillId": "memory.working",
                "lead": "Working & Session Memory",
                "detail": "Keep only the recent turns and active state needed for the current task inside the context window.",
            },
            {
                "miniSkillId": "memory.episodic",
                "lead": "Episodic & Semantic Memory",
                "detail": "Store past events (what happened) and durable facts (user preferences/skills) in a database.",
            },
            {
                "miniSkillId": "memory.decay",
                "lead": "Summarization & Memory Pruning",
                "detail": "Summarize older turns and expire stale memories so context stays sharp, cheap, and accurate.",
            },
        ],
        "exampleLabel": "Sliding Window + Persistent Profile Pattern",
        "exampleCode": (
            "def build_prompt_memory(profile: dict, history: list[dict], keep_last: int = 6):\n"
            "    return {\n"
            "        'durable_dna': profile,        # Always compact & structured in DB\n"
            "        'recent_turns': history[-keep_last:],  # Never blow context limit\n"
            "    }"
        ),
        "video": {
            "id": "BacJ6sEhqMo",
            "title": "The Four Types of Memory Every AI Agent Needs",
            "channel": "IBM Technology",
            "chapters": [
                {"miniSkillId": "memory.working", "label": "Short-term working memory", "time": "00:00", "seconds": 0},
                {"miniSkillId": "memory.episodic", "label": "Episodic & semantic memory", "time": "04:00", "seconds": 240},
                {"miniSkillId": "memory.decay", "label": "Consolidating & managing memory", "time": "07:30", "seconds": 450},
            ],
        },
    },
    {
        "id": "mcp",
        "phaseId": "phase-3",
        "code": "16",
        "shortTitle": "MCP Servers",
        "title": "Model Context Protocol (MCP)",
        "layer": "L2",
        "layerLabel": "L2 · Guided Practice",
        "duration": "15 min",
        "summary": (
            "Connect any AI app to external tools, databases, and docs through one open "
            "standard — MCP — instead of writing brittle one-off glue code for every model."
        ),
        "concepts": [
            {
                "miniSkillId": "mcp.architecture",
                "lead": "Host, Client & Server",
                "detail": "The Host runs your app, the Client manages the protocol connection, and the Server exposes capabilities.",
            },
            {
                "miniSkillId": "mcp.primitives",
                "lead": "Tools, Resources & Prompts",
                "detail": "Tools take actions, Resources provide read-only context, and Prompts share reusable templates.",
            },
            {
                "miniSkillId": "mcp.transport",
                "lead": "stdio vs. Streamable HTTP",
                "detail": "Use stdio for local developer tools and Streamable HTTP + auth for remote production servers.",
            },
        ],
        "exampleLabel": "Minimal MCP Tool Server (FastMCP)",
        "exampleCode": (
            "from mcp.server.fastmcp import FastMCP\n\n"
            'mcp = FastMCP("nexera-skills")\n\n'
            "@mcp.tool()\n"
            "def get_skill_layer(skill_id: str) -> dict:\n"
            '    """Return the learner layer (L0-L4) for a specific skill."""\n'
            '    return {"skillId": skill_id, "layer": "L2"}\n\n'
            'if __name__ == "__main__":\n'
            "    mcp.run()"
        ),
        "video": {
            "id": "E2DEHOEbzks",
            "title": "Model Context Protocol (MCP) Explained for Beginners",
            "channel": "KodeKloud",
            "chapters": [
                {"miniSkillId": "mcp.architecture", "label": "Why MCP replaces custom glue code", "time": "00:00", "seconds": 0},
                {"miniSkillId": "mcp.primitives", "label": "Tools, resources & prompts", "time": "08:00", "seconds": 480},
                {"miniSkillId": "mcp.transport", "label": "Live MCP server demo", "time": "16:00", "seconds": 960},
            ],
        },
    },
]
