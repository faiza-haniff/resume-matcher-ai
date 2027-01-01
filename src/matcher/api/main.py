
import time
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from pydantic import BaseModel, ConfigDict, Field

from src.matcher.ranking.hybrid_matcher import hybrid_match
from src.matcher.taxonomy.normalizer import extract_skills


MODEL_VERSION = "hybrid-v1.0"


# Request validation
class MatchRequest(BaseModel):

    model_config = ConfigDict(extra="forbid", strict=True)

    candidate_resume: str = Field(
        min_length=1,
        max_length=50000
    )

    candidate_years_exp: float = Field(
        ge=0,
        le=60,
        allow_inf_nan=False
    )

    job_title: str = Field(
        min_length=1,
        max_length=200
    )

    required_skills: list[str] = Field(
        max_length=100
    )

    preferred_skills: list[str] = Field(
        max_length=100
    )

    @classmethod
    def validate_skill_lists(cls, values):
        return values


# API response structure
class MatchResponse(BaseModel):

    score: float
    matched_required: list[str]
    missing_required: list[str]
    model_version: str
    latency_ms: float
    request_id: str


# Load application resources at startup
@asynccontextmanager
async def lifespan(app: FastAPI):

    app.state.model_version = MODEL_VERSION

    # Load taxonomy once at startup.
    from src.matcher.taxonomy.normalizer import load_taxonomy

    app.state.taxonomy = load_taxonomy()

    yield


app = FastAPI(
    title="Resume Matcher AI API",
    description="Explainable hybrid resume-to-job matching service.",
    version="1.0.0",
    lifespan=lifespan
)


@app.get("/healthz")
def health_check(request: Request):

    return {
        "status": "ok",
        "model_version": request.app.state.model_version
    }


@app.post(
    "/api/v1/match",
    response_model=MatchResponse
)
def match_resume(
    payload: MatchRequest,
    request: Request
):

    start_time = time.perf_counter()

    request_id = f"req_{uuid.uuid4().hex[:12]}"

    # Extract canonical skills from resume.
    candidate_result = extract_skills(
        payload.candidate_resume
    )

    candidate_skills = candidate_result[
        "canonical_skills"
    ]

    # Normalize job skill names.
    required_result = extract_skills(
        " ".join(payload.required_skills)
    )

    preferred_result = extract_skills(
        " ".join(payload.preferred_skills)
    )

    required_skills = required_result[
        "canonical_skills"
    ]

    preferred_skills = preferred_result[
        "canonical_skills"
    ]

    # Calculate experience alignment.
    # One year or more is treated as full alignment
    # for this junior-level example.
    experience_alignment = min(
        payload.candidate_years_exp / 1.0,
        1.0
    )

    job_text = (
        payload.job_title
        + " "
        + " ".join(required_skills)
        + " "
        + " ".join(preferred_skills)
    )

    # Run existing hybrid matching engine.
    result = hybrid_match(
        candidate_skills=candidate_skills,
        mandatory_skills=required_skills,
        preferred_skills=preferred_skills,
        candidate_text=payload.candidate_resume,
        job_text=job_text,
        experience_alignment=experience_alignment
    )

    latency_ms = (
        time.perf_counter() - start_time
    ) * 1000

    return MatchResponse(
        score=result["score"],
        matched_required=result["matched_required"],
        missing_required=result["missing_required"],
        model_version=MODEL_VERSION,
        latency_ms=round(latency_ms, 2),
        request_id=request_id
    )
