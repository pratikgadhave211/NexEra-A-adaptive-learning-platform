import json
import re
import time
from typing import TypeVar
from pydantic import BaseModel
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_nvidia_ai_endpoints import ChatNVIDIA

from config import NVIDIA_API_KEY, NVIDIA_MODEL

T = TypeVar("T", bound=BaseModel)


def get_nvidia_llm() -> ChatNVIDIA:
    if not NVIDIA_API_KEY:
        raise ValueError("NVIDIA_API_KEY is not set in .env")
    return ChatNVIDIA(
        model=NVIDIA_MODEL,
        api_key=NVIDIA_API_KEY,
        temperature=0.1,
        max_completion_tokens=4096,
        model_kwargs={
            "chat_template_kwargs": {"enable_thinking": False},
        },
    )


def _extract_json_block(raw_text: str) -> str:
    text = raw_text.strip()
    fenced = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", text, re.IGNORECASE)
    if fenced:
        return fenced.group(1).strip()

    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        return text[start : end + 1]
    return text


def invoke_structured_nvidia(
    system_prompt: str,
    user_prompt: str,
    schema_model: type[T],
    retries: int = 1,
) -> T:
    llm = get_nvidia_llm()
    schema_json = json.dumps(schema_model.model_json_schema())

    messages = [
        SystemMessage(
            content=(
                f"{system_prompt}\n\n"
                "Return ONLY valid JSON matching this JSON Schema (no markdown fences, no commentary):\n"
                f"{schema_json}"
            )
        ),
        HumanMessage(content=user_prompt),
    ]

    last_error: Exception | None = None
    for attempt in range(retries + 1):
        try:
            response = llm.invoke(messages)
            content = (
                response.content
                if isinstance(response.content, str)
                else str(response.content)
            )
            if not content.strip():
                reasoning = response.additional_kwargs.get("reasoning_content", "")
                content = str(reasoning)
            parsed = json.loads(_extract_json_block(content))
            return schema_model.model_validate(parsed)
        except Exception as exc:
            last_error = exc
            if attempt < retries:
                time.sleep(1.0)

    assert last_error is not None
    raise last_error
