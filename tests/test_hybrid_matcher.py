
import pytest

from src.matcher.ranking.hybrid_matcher import hybrid_match


def test_mandatory_skill_cap():
    result = hybrid_match(
        candidate_skills=["python"],
        mandatory_skills=["python", "sql", "fastapi"],
        preferred_skills=["docker"],
        candidate_text="Python developer",
        job_text="Python SQL FastAPI developer",
        experience_alignment=1.0,
    )

    assert result["score"] <= 55.0
    assert result["score_breakdown"]["mandatory_cap_applied"] is True


def test_score_and_components_are_bounded():
    result = hybrid_match(
        candidate_skills=["python", "sql", "fastapi", "docker"],
        mandatory_skills=["python", "sql"],
        preferred_skills=["docker"],
        candidate_text="Python SQL FastAPI Docker backend development",
        job_text="Python SQL FastAPI Docker backend development",
        experience_alignment=0.8,
    )

    assert 0.0 <= result["score"] <= 100.0

    for score in result["score_breakdown"]["component_scores"].values():
        assert 0.0 <= score <= 100.0


def test_invalid_experience_alignment():
    with pytest.raises(ValueError):
        hybrid_match(
            candidate_skills=["python"],
            mandatory_skills=["python"],
            preferred_skills=[],
            candidate_text="Python",
            job_text="Python developer",
            experience_alignment=1.5,
        )
