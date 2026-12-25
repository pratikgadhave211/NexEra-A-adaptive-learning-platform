from courses.agentic_ai.meta import COURSE_META, PHASES
from courses.agentic_ai.phase_0_foundations import PHASE_0_TOPICS
from courses.agentic_ai.phase_1_llm_core import PHASE_1_TOPICS
from courses.agentic_ai.phase_2_rag import PHASE_2_TOPICS
from courses.agentic_ai.phase_3_tools_mcp import PHASE_3_TOPICS
from courses.agentic_ai.phase_4_multi_agent import PHASE_4_TOPICS
from courses.agentic_ai.phase_5_production import PHASE_5_TOPICS
from courses.agentic_ai.prerequisites import PREREQUISITES

TOPICS = [
    *PHASE_0_TOPICS,
    *PHASE_1_TOPICS,
    *PHASE_2_TOPICS,
    *PHASE_3_TOPICS,
    *PHASE_4_TOPICS,
    *PHASE_5_TOPICS,
]

__all__ = ["COURSE_META", "PHASES", "PREREQUISITES", "TOPICS"]
