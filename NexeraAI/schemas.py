from typing import Any, Literal, TypedDict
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


class TopicRewriteDirective(BaseModel):
    action: RewriteActionType
    reason: str
    instructions: str


class TopicDiagnosis(BaseModel):
    topicId: str
    recommendedLayer: LayerType
    layerDelta: Literal[-1, 0, 1] = 0
    deltaReason: str = ""
    gapType: GapType
    learnerPace: PaceType
    contentVerdict: ContentVerdictType
    evidenceConfidence: float = Field(ge=0.0, le=1.0)
    rewriteDirective: TopicRewriteDirective


class EvaluatorOutput(BaseModel):
    suggestedPath: Literal["guided_foundation", "project_first", "fast_track"]
    patternSummary: str
    priorityTopics: list[str]
    topics: list[TopicDiagnosis]


class TopicConcept(BaseModel):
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


class GraphState(TypedDict, total=False):
    user_id: str
    course_id: str
    raw_test_data: dict[str, Any]
    deterministic_metrics: list[dict[str, Any]]
    current_topics: list[dict[str, Any]]
    evaluator_output: dict[str, Any]
    adapted_topics: list[dict[str, Any]]
    llm_mode: str
    llm_model: str
    errors: list[str]
