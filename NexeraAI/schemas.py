import operator
from typing import Annotated, Any, Literal, TypedDict
from pydantic import BaseModel, Field

LayerType = Literal["L0", "L1", "L2", "L3", "L4"]
GapType = Literal["none", "conceptual", "applied", "prerequisite", "rushed"]
PaceType = Literal["fast", "steady", "needs_support"]
ContentVerdictType = Literal[
    "effective",
    "too_dense",
    "too_basic",
    "theory_ok_needs_examples",
]
RewriteActionType = Literal[
    "keep",
    "simplify_scaffolding",
    "add_code_walkthrough",
    "raise_challenge",
]
SubTopicActionType = Literal["keep", "compress", "simplify", "add_walkthrough"]
WorkerAgentName = Literal["content_agent", "video_agent", "roadmap_agent"]


class TopicRewriteDirective(BaseModel):
    action: RewriteActionType
    reason: str
    instructions: str


class SubTopicAction(BaseModel):
    """Exact change to apply to one mini-skill (sub-topic) inside a topic."""
    miniSkillId: str
    action: SubTopicActionType
    note: str = ""


class TopicDiagnosis(BaseModel):
    topicId: str
    recommendedLayer: LayerType
    layerDelta: Literal[-1, 0, 1] = 0
    deltaReason: str = ""
    gapType: GapType
    learnerPace: PaceType
    contentVerdict: ContentVerdictType
    evidenceConfidence: float = Field(ge=0.0, le=1.0)
    weakMiniSkills: list[str] = Field(default_factory=list)
    mistakesHit: list[str] = Field(default_factory=list)
    subTopicActions: list[SubTopicAction] = Field(default_factory=list)
    rewriteDirective: TopicRewriteDirective


class OverallJudgment(BaseModel):
    """High-level evaluation of the learner's readiness, logic, and balance."""
    mentalPreparedness: Literal["high", "moderate", "needs_support"] = "moderate"
    logicalHandling: Literal["strong", "developing", "needs_scaffolding"] = "developing"
    conceptVsApplication: Literal[
        "balanced",
        "strong_theory_weak_practice",
        "strong_practice_weak_theory",
    ] = "balanced"
    readinessForNext: Literal[
        "ready_to_advance",
        "quick_fix_first",
        "review_prerequisites",
    ] = "ready_to_advance"
    keyTakeaway: str = ""


class ContentBrief(BaseModel):
    """Tailored instruction from Evaluator to Content Agent."""
    toneAndStyle: str = ""
    futureTopicHint: str = ""


class VideoBrief(BaseModel):
    """Tailored instruction from Evaluator to Video Agent."""
    targetTopicIds: list[str] = Field(default_factory=list)
    searchQueryHint: str = ""
    preferredStyle: str = ""
    avoidStyle: str = ""
    learnerContext: str = ""


class RoadmapHint(BaseModel):
    """Small-delta roadmap suggestion from Evaluator to Roadmap Agent."""
    action: Literal["no_change", "insert_repair", "unlock_bonus"] = "no_change"
    targetTopicId: str = ""
    reason: str = ""


class UserDnaVerdict(BaseModel):
    """Plain-English evolving summary of technical, mental, and behavioral DNA."""
    technicalSummary: str = ""
    mentalSummary: str = ""
    behavioralSummary: str = ""
    teachingAdvice: str = ""


class EvaluatorOutput(BaseModel):
    suggestedPath: Literal["guided_foundation", "project_first", "fast_track"]
    patternSummary: str
    strongTopics: list[str] = Field(default_factory=list)
    weakTopics: list[str] = Field(default_factory=list)
    priorityTopics: list[str] = Field(default_factory=list)
    overallJudgment: OverallJudgment = Field(default_factory=OverallJudgment)
    contentBrief: ContentBrief = Field(default_factory=ContentBrief)
    videoBrief: VideoBrief = Field(default_factory=VideoBrief)
    roadmapHint: RoadmapHint = Field(default_factory=RoadmapHint)
    futureTopicHint: str = ""
    userDnaVerdict: UserDnaVerdict = Field(default_factory=UserDnaVerdict)
    topics: list[TopicDiagnosis]


class TopicConcept(BaseModel):
    miniSkillId: str = ""
    lead: str
    detail: str


class RewrittenTopicFields(BaseModel):
    layer: LayerType
    layerLabel: str
    duration: str
    title: str
    summary: str
    concepts: list[TopicConcept] = Field(min_length=2, max_length=5)
    exampleLabel: str
    exampleCode: str
    adaptationNote: str
    changesApplied: list[str] = Field(default_factory=list)


class A2AMessage(BaseModel):
    """Structured message passed between agents during parallel collaboration."""
    sender: str
    recipient: str
    intent: Literal["brief", "propose", "realign", "retry_request", "consensus"]
    topicId: str = ""
    summary: str


class AgentCheckResult(BaseModel):
    """Validator's individual verdict for one specialist agent."""
    agent: WorkerAgentName
    status: Literal["passed", "retry"]
    issue: str = ""
    fixInstruction: str = ""


class ValidationVerdict(BaseModel):
    """Reflective Validator's cross-check verdict across content, video, and roadmap."""
    aligned: bool
    roundNumber: int = 0
    summary: str
    checks: list[AgentCheckResult] = Field(default_factory=list)


class GraphState(TypedDict, total=False):
    user_id: str
    course_id: str
    raw_test_data: dict[str, Any]
    deterministic_metrics: list[dict[str, Any]]
    current_topics: list[dict[str, Any]]
    prev_dna: dict[str, Any] | None
    prev_roadmap: dict[str, Any] | None
    evaluator_output: dict[str, Any]
    user_dna: dict[str, Any]
    # Parallel worker trays (each agent writes only to its own key)
    content_proposals: list[dict[str, Any]]
    video_proposals: dict[str, dict[str, Any]]
    roadmap_proposal: dict[str, Any]
    # Shared A2A log + Validator state
    a2a_messages: Annotated[list[dict[str, Any]], operator.add]
    validation_verdict: dict[str, Any]
    validation_round: int
    retry_instructions: dict[str, str]
    # Final agreed outputs saved to MongoDB
    adapted_topics: list[dict[str, Any]]
    roadmap: dict[str, Any]
    llm_mode: str
    llm_model: str
    errors: Annotated[list[str], operator.add]
    