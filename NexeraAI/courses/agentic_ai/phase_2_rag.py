"""Phase 2 — Grounded Knowledge (RAG Done Properly)."""

from typing import Any

PHASE_2_TOPICS: list[dict[str, Any]] = [
    {
        "id": "embeddings",
        "phaseId": "phase-2",
        "code": "09",
        "shortTitle": "Embeddings",
        "title": "Embeddings & Semantic Search",
        "layer": "L1",
        "layerLabel": "L1 · Foundation Learning",
        "duration": "10 min",
        "summary": (
            "Convert text into meaning vectors so your app can find conceptually similar "
            "passages — and know when plain SQL/keyword search is simpler and better."
        ),
        "concepts": [
            {
                "miniSkillId": "rag.embeddings",
                "lead": "Meaning as Vectors",
                "detail": "Similar ideas sit close together in embedding space even when exact words differ.",
            },
            {
                "miniSkillId": "rag.cosine",
                "lead": "Cosine Similarity & Top-K",
                "detail": "Compare query vectors against stored doc vectors and return only high-scoring matches.",
            },
            {
                "miniSkillId": "rag.when_not",
                "lead": "When NOT to Use Vector Search",
                "detail": "Exact IDs, error codes, prices, and counts belong in SQL/filters — not embeddings.",
            },
        ],
        "exampleLabel": "Minimal Cosine Similarity in Python",
        "exampleCode": (
            "import math\n\n"
            "def cosine_similarity(a: list[float], b: list[float]) -> float:\n"
            "    dot = sum(x * y for x, y in zip(a, b))\n"
            "    mag_a = math.sqrt(sum(x * x for x in a))\n"
            "    mag_b = math.sqrt(sum(y * y for y in b))\n"
            "    return round(dot / (mag_a * mag_b), 4) if mag_a and mag_b else 0.0\n\n"
            "# Higher score = closer meaning (1.0 = identical direction)"
        ),
        "video": {
            "id": "gl1r1XV0SLw",
            "title": "What is a Vector Database? Powering Semantic Search & AI Applications",
            "channel": "IBM Technology",
            "chapters": [
                {"miniSkillId": "rag.embeddings", "label": "What embeddings represent", "time": "00:00", "seconds": 0},
                {"miniSkillId": "rag.cosine", "label": "How similarity search works", "time": "03:30", "seconds": 210},
                {"miniSkillId": "rag.when_not", "label": "Choosing vector vs. keyword DBs", "time": "06:45", "seconds": 405},
            ],
        },
    },
    {
        "id": "chunking",
        "phaseId": "phase-2",
        "code": "10",
        "shortTitle": "Chunking",
        "title": "Chunking & Ingestion Pipelines",
        "layer": "L2",
        "layerLabel": "L2 · Guided Practice",
        "duration": "12 min",
        "summary": (
            "Split documents cleanly at headings and paragraphs with rich metadata — "
            "because bad chunks ruin RAG accuracy before the LLM ever sees a single word."
        ),
        "concepts": [
            {
                "miniSkillId": "chunk.size_overlap",
                "lead": "Chunk Size & Overlap",
                "detail": "Too small loses context; too big adds noise. Overlap preserves sentences split across boundaries.",
            },
            {
                "miniSkillId": "chunk.structure",
                "lead": "Structure-Aware Splitting",
                "detail": "Split by Markdown headings, code blocks, or tables instead of slicing blindly mid-sentence.",
            },
            {
                "miniSkillId": "chunk.metadata",
                "lead": "Rich Metadata Tags",
                "detail": "Attach source, page, section, and updatedAt so you can filter by user, version, or date.",
            },
        ],
        "exampleLabel": "Bad Fixed Slice → Metadata-Rich Chunk",
        "exampleCode": (
            "def chunk_with_overlap(text: str, size: int = 500, overlap: int = 80, source: str = 'doc.md'):\n"
            "    step = max(1, size - overlap)\n"
            "    return [\n"
            "        {'text': text[i:i + size], 'metadata': {'source': source, 'offset': i}}\n"
            "        for i in range(0, len(text), step)\n"
            "    ]\n\n"
            "# Production upgrade: split on '## ' headings first, then apply overlap!"
        ),
        "video": {
            "id": "tLMViADvSNE",
            "title": "Every RAG Strategy Explained in 13 Minutes (No Fluff)",
            "channel": "Cole Medin",
            "chapters": [
                {"miniSkillId": "chunk.size_overlap", "label": "Chunking trade-offs", "time": "00:00", "seconds": 0},
                {"miniSkillId": "chunk.structure", "label": "Context-aware chunking", "time": "04:15", "seconds": 255},
                {"miniSkillId": "chunk.metadata", "label": "Ingestion metadata & scaling", "time": "08:30", "seconds": 510},
            ],
        },
    },
    {
        "id": "retrieval-quality",
        "phaseId": "phase-2",
        "code": "11",
        "shortTitle": "Hybrid Retrieval",
        "title": "Hybrid Search, Reranking & Query Rewrite",
        "layer": "L2",
        "layerLabel": "L2 · Guided Practice",
        "duration": "11 min",
        "summary": (
            "Combine keyword precision (BM25) with semantic recall (vectors), then rerank "
            "the top candidates so the right snippet always reaches the prompt."
        ),
        "concepts": [
            {
                "miniSkillId": "retrieval.hybrid",
                "lead": "Hybrid Search (BM25 + Vector)",
                "detail": "Vectors catch synonyms; BM25 catches exact API names, SKUs, and error codes like '403 Forbidden'.",
            },
            {
                "miniSkillId": "retrieval.rerank",
                "lead": "Reranking Top-20 → Top-4",
                "detail": "Fetch broadly fast, then use a cross-encoder reranker to keep only the sharpest 3–5 chunks.",
            },
            {
                "miniSkillId": "retrieval.rewrite",
                "lead": "Query Rewriting",
                "detail": "Turn vague follow-ups like 'why did it fail?' into standalone search queries before retrieval.",
            },
        ],
        "exampleLabel": "Reciprocal Rank Fusion (BM25 + Vector)",
        "exampleCode": (
            "def fuse_rankings(bm25_ids: list[str], vector_ids: list[str], k: int = 60) -> list[str]:\n"
            "    scores: dict[str, float] = {}\n"
            "    for ranking in (bm25_ids, vector_ids):\n"
            "        for rank, doc_id in enumerate(ranking, start=1):\n"
            "            scores[doc_id] = scores.get(doc_id, 0.0) + 1.0 / (k + rank)\n"
            "    return sorted(scores, key=scores.get, reverse=True)"
        ),
        "video": {
            "id": "lYxGYXjfrNI",
            "title": "Advanced RAG 03 - Hybrid Search BM25 & Ensembles",
            "channel": "Sam Witteveen",
            "chapters": [
                {"miniSkillId": "retrieval.hybrid", "label": "Why BM25 + vector beats either alone", "time": "00:00", "seconds": 0},
                {"miniSkillId": "retrieval.rerank", "label": "Fusing and ordering scores", "time": "02:45", "seconds": 165},
                {"miniSkillId": "retrieval.rewrite", "label": "Improving query quality", "time": "04:50", "seconds": 290},
            ],
        },
    },
    {
        "id": "grounded-citations",
        "phaseId": "phase-2",
        "code": "12",
        "shortTitle": "Citations & RAG",
        "title": "Grounded Generation & Citations",
        "layer": "L2",
        "layerLabel": "L2 · Guided Practice",
        "duration": "10 min",
        "summary": (
            "Force answers to cite exact chunk IDs and teach your app to say 'I don't have "
            "enough evidence' when retrieval confidence is low — ending silent hallucinations."
        ),
        "concepts": [
            {
                "miniSkillId": "citations.ids",
                "lead": "Inline Source IDs",
                "detail": "Return structured claims paired with the exact doc/page ID so users can verify every fact.",
            },
            {
                "miniSkillId": "citations.abstain",
                "lead": "Abstain When Missing",
                "detail": "If no retrieved chunk crosses your similarity threshold, refuse politely instead of inventing.",
            },
            {
                "miniSkillId": "citations.verify",
                "lead": "Verify Citations Exist",
                "detail": "Check in Python that every cited ID was actually in the retrieved context list.",
            },
        ],
        "exampleLabel": "Citation Verification Guard",
        "exampleCode": (
            "def verify_citations(cited_ids: list[str], retrieved_ids: set[str]) -> bool:\n"
            "    # Catch hallucinated source IDs deterministically!\n"
            "    return bool(cited_ids) and all(cid in retrieved_ids for cid in cited_ids)\n\n"
            "if not retrieved_chunks:\n"
            "    answer = \"I don't have enough context in your docs to answer that.\""
        ),
        "video": {
            "id": "XcAf8JCZg2o",
            "title": "Build a RAG Based AI with Citations | Stopping hallucination in AI",
            "channel": "SAMEER SHRINATH",
            "chapters": [
                {"miniSkillId": "citations.ids", "label": "Attaching source references", "time": "00:00", "seconds": 0},
                {"miniSkillId": "citations.abstain", "label": "Handling out-of-scope queries", "time": "01:40", "seconds": 100},
                {"miniSkillId": "citations.verify", "label": "Verifying grounded claims", "time": "03:00", "seconds": 180},
            ],
        },
    },
]
