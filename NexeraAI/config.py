import os
from pathlib import Path
from dotenv import load_dotenv

NEXERA_AI_DIR = Path(__file__).resolve().parent
REPO_ROOT = NEXERA_AI_DIR.parent
WORKSPACE_ROOT = REPO_ROOT.parent

# Load .env files in priority order without overriding already-set env vars
for env_path in (
    NEXERA_AI_DIR / ".env",
    REPO_ROOT / ".env",
    REPO_ROOT / "backend" / ".env",
    WORKSPACE_ROOT / ".env",
):
    if env_path.exists():
        load_dotenv(env_path, override=False)

NVIDIA_API_KEY = os.getenv("NVIDIA_API_KEY", "").strip()
NVIDIA_MODEL = os.getenv("NVIDIA_MODEL", "nvidia/nemotron-3.5-lightning-30b-a3b").strip()
MONGODB_URL = os.getenv("MONGODB_URL", "mongodb://localhost:27017/nexera").strip()
DEFAULT_COURSE_ID = os.getenv("DEFAULT_COURSE_ID", "agentic-ai-foundations").strip()
DEFAULT_USER_ID = os.getenv(
    "DEFAULT_USER_ID", "a3f1c9b2-7e4d-4b8a-9c1e-2d6f8a0b3e5c"
).strip()
FASTAPI_PORT = int(os.getenv("NEXERA_AI_PORT", "8000"))
