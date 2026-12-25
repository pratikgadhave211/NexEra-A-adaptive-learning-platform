from langchain_nvidia_ai_endpoints import ChatNVIDIA

from config import NVIDIA_API_KEY, NVIDIA_MODEL


def get_nvidia_llm() -> ChatNVIDIA:
    if not NVIDIA_API_KEY:
        raise ValueError("NVIDIA_API_KEY is not set in .env")
    extra_kwargs = (
        {"model_kwargs": {"chat_template_kwargs": {"enable_thinking": False}}}
        if any(k in NVIDIA_MODEL.lower() for k in ("nemotron", "qwen", "deepseek"))
        else {}
    )
    return ChatNVIDIA(
        model=NVIDIA_MODEL,
        api_key=NVIDIA_API_KEY,
        temperature=0.1,
        max_completion_tokens=4096,
        **extra_kwargs,
    )


llm = get_nvidia_llm() if NVIDIA_API_KEY else None
