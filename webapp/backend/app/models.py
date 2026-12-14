"""Response and request shapes served to the browser."""

from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator

RepStatus = Literal["matched", "flagged", "not_scored"]
FeedbackSource = Literal[
    "qwen_vision_model",
    "rule_based_fallback",
    "validator_fallback",
    "quality_gate",
    "pending",
    "skipped",
    "error",
]
ValidatorStatus = Literal["passed", "flagged", "pending", "not_run"]
PrivacyMode = Literal["masked", "overlay", "skeleton", "raw"]
RunMode = Literal["real", "replay"]
JobStatus = Literal["queued", "running", "succeeded", "failed"]


class MetricOut(BaseModel):
    key: str
    label: str
    value: Optional[float] = None
    unit: str = ""


class FeedbackOut(BaseModel):
    source: FeedbackSource
    label: str
    message: str
    validator: ValidatorStatus
    latencyMs: Optional[int] = None


class RepOut(BaseModel):
    index: int
    startMs: int
    endMs: int
    status: RepStatus
    gateReason: Optional[str] = None
    feedback: Optional[FeedbackOut] = None
    metrics: list[MetricOut] = Field(default_factory=list)
    flagged: Optional[bool] = None
    flaggedFeatures: list[str] = Field(default_factory=list)
    side: Optional[str] = None
    # Normalised peak pose (17 x [x, y, confidence]) and the validated
    # reference pose drawn beside it. Both use hip-centred, torso-length units.
    keypoints: Optional[list[list[float]]] = None
    reference: Optional[list[Optional[list[float]]]] = None
    referenceReps: Optional[int] = None


class CountsOut(BaseModel):
    total: int = 0
    matched: int = 0
    flagged: int = 0
    notScored: int = 0


class SessionOut(BaseModel):
    id: str
    exercise: str
    title: str
    capturedAt: str
    durationMs: int
    countsOnly: bool
    counts: CountsOut
    summary: str
    reps: list[RepOut]
    provenance: str
    privacy: PrivacyMode
    privacyNote: str
    mode: RunMode
    source: str
    limitations: list[str]
    gateFailures: list[str]
    detector: dict = Field(default_factory=dict)
    timings: dict = Field(default_factory=dict)
    engine: str = ""
    replayNote: Optional[str] = None


class JobOut(BaseModel):
    id: str
    status: JobStatus
    stage: str
    progress: float
    message: str
    error: Optional[str] = None
    createdAt: str
    updatedAt: str
    mode: RunMode
    exercise: str
    requestedExercise: str
    title: str
    faceMask: bool
    session: Optional[SessionOut] = None
    clipUrl: Optional[str] = None
    processedUrl: Optional[str] = None
    log: list[str] = Field(default_factory=list)


class ReviewItemOut(BaseModel):
    id: str
    exercise: str
    title: str
    feedbackText: str
    clipUrl: str
    pictureUrl: str
    durationMs: Optional[int] = None


class ExcludedItemOut(BaseModel):
    id: str
    reasons: list[str]


class ReviewOverviewOut(BaseModel):
    total: int
    available: int
    completed: int
    raters: list[str]
    excluded: list[ExcludedItemOut]
    integrityCheckedAt: str
    note: str


class ReviewAnswerIn(BaseModel):
    itemId: str = Field(min_length=1, max_length=16)
    rater: str = Field(min_length=1, max_length=80)
    verdict: Literal["correct", "incorrect"]
    comment: str = Field(default="", max_length=4000)

    @field_validator("rater")
    @classmethod
    def clean_rater(cls, value: str) -> str:
        cleaned = " ".join(value.split())
        if not cleaned:
            raise ValueError("rater name is required")
        return cleaned

    @field_validator("comment")
    @classmethod
    def clean_comment(cls, value: str) -> str:
        return value.replace("\x00", "").strip()


class ReviewAnswerOut(BaseModel):
    itemId: str
    rater: str
    verdict: str
    comment: str
    savedAt: str


class SampleOut(BaseModel):
    id: str
    title: str
    exercise: str
    capturedAt: str
    counts: CountsOut
    summary: str


class HealthOut(BaseModel):
    status: str
    mode: RunMode
    pipelineFound: bool
    ratingPackageFound: bool
    detectors: list[str]
    note: str
