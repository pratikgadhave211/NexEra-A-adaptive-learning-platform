BASE_TOPICS = [
    {
        "id": "prompting",
        "code": "01",
        "shortTitle": "Prompting",
        "title": "Prompt Engineering Foundations",
        "layer": "L3",
        "layerLabel": "L3 · Independent Application",
        "duration": "12 min",
        "summary": (
            "Structure clear instructions, roles, and constraints so language models "
            "return reliable, repeatable outputs instead of vague guesses."
        ),
        "concepts": [
            {
                "lead": "Role & Context Framing",
                "detail": "Define who the model acts as and what boundaries apply before asking the question.",
            },
            {
                "lead": "Few-Shot Examples",
                "detail": "Provide 2–3 input/output pairs when formatting or tone consistency matters.",
            },
            {
                "lead": "Stepwise Reasoning",
                "detail": "Separate analysis from final output so complex tasks avoid premature errors.",
            },
        ],
        "exampleLabel": "Structured Prompt Pattern",
        "exampleCode": (
            "Role: Concise code reviewer\n"
            "Task: Identify one logic bug in the snippet below.\n"
            "Constraint: Respond with 1 cause + 1 fix in under 40 words."
        ),
        "video": {
            "id": "_ZvnD73m40o",
            "title": "Prompt Engineering Tutorial – Master ChatGPT and LLM Responses",
            "channel": "freeCodeCamp.org",
            "chapters": [
                {"label": "Core prompting structure & clarity", "time": "00:00", "seconds": 0},
                {"label": "Zero-shot vs. few-shot prompting", "time": "08:45", "seconds": 525},
                {"label": "Controlling output format & constraints", "time": "18:20", "seconds": 1100},
            ],
        },
    },
    {
        "id": "json",
        "code": "02",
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
                "lead": "Key-Value Contracts",
                "detail": "Keys must use double quotes and map cleanly to expected string, number, boolean, or array types.",
            },
            {
                "lead": "Schema Validation",
                "detail": "Validate required fields before downstream logic consumes a model response.",
            },
            {
                "lead": "Composable Nesting",
                "detail": "Model entities like learner skill layers as predictable arrays of typed objects.",
            },
        ],
        "exampleLabel": "Learner Skill Snapshot (JSON)",
        "exampleCode": (
            '{\n'
            '  "skill": "json-basics",\n'
            '  "layer": "L1",\n'
            '  "confidence": 0.72,\n'
            '  "needsPractice": ["nested-arrays"]\n'
            '}'
        ),
        "video": {
            "id": "iiADhChRriM",
            "title": "Learn JSON in 10 Minutes",
            "channel": "Web Dev Simplified",
            "chapters": [
                {"label": "What JSON is and why APIs use it", "time": "00:00", "seconds": 0},
                {"label": "Valid JSON syntax & data types", "time": "02:15", "seconds": 135},
                {"label": "Nesting objects and parsing in code", "time": "06:10", "seconds": 370},
            ],
        },
    },
    {
        "id": "api-basics",
        "code": "03",
        "shortTitle": "API Basics",
        "title": "REST APIs & Request Lifecycle",
        "layer": "L2",
        "layerLabel": "L2 · Guided Practice",
        "duration": "9 min",
        "summary": (
            "Connect frontend interfaces to backend models and data services using HTTP "
            "methods, headers, status codes, and JSON payloads."
        ),
        "concepts": [
            {
                "lead": "HTTP Verbs & Resources",
                "detail": "Use GET to read state, POST to submit evidence, and PATCH to update a learner roadmap.",
            },
            {
                "lead": "Headers & Auth",
                "detail": "Pass Content-Type and bearer credentials cleanly without leaking secrets in client code.",
            },
            {
                "lead": "Status Code Handling",
                "detail": "Distinguish 2xx success, 4xx client/validation issues, and 5xx transient server retries.",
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
                {"label": "Client-server request & response flow", "time": "00:00", "seconds": 0},
                {"label": "HTTP methods and endpoint design", "time": "01:50", "seconds": 110},
                {"label": "Status codes & statelessness", "time": "03:40", "seconds": 220},
            ],
        },
    },
    {
        "id": "tool-calling",
        "code": "04",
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
                "lead": "Tool Schema Declaration",
                "detail": "Describe each function name, purpose, and JSON parameter schema so the model knows when to call it.",
            },
            {
                "lead": "Execution Boundary",
                "detail": "The model proposes tool arguments; your application validates and executes the actual function.",
            },
            {
                "lead": "Tool Result Loop",
                "detail": "Return structured tool output back to the model so it grounds its final explanation in real data.",
            },
        ],
        "exampleLabel": "Tool Definition Contract",
        "exampleCode": (
            '{\n'
            '  "name": "get_skill_layer",\n'
            '  "description": "Fetch current L0-L4 layer for a skill",\n'
            '  "input_schema": {\n'
            '    "type": "object",\n'
            '    "properties": { "skillId": { "type": "string" } },\n'
            '    "required": ["skillId"]\n'
            '  }\n'
            '}'
        ),
        "video": {
            "id": "lyaoo1l_97E",
            "title": "Claude Tool Use in Python: Let AI Call Your Own Functions",
            "channel": "RashiCode",
            "chapters": [
                {"label": "Why LLMs need deterministic tools", "time": "00:00", "seconds": 0},
                {"label": "Defining input schemas & tool_use", "time": "03:20", "seconds": 200},
                {"label": "Returning tool_result to complete the loop", "time": "07:45", "seconds": 465},
            ],
        },
    },
]
