
import json
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


CONFIG_PATH = Path(__file__).with_name("config.json")


def load_config():
    """Load and validate scoring configuration."""

    with CONFIG_PATH.open("r", encoding="utf-8") as file:
        config = json.load(file)

    weights = config["weights"]

    expected_keys = {
        "mandatory_skill_coverage",
        "preferred_skill_coverage",
        "text_similarity_cosine",
        "experience_alignment",
    }

    if set(weights) != expected_keys:
        raise ValueError("Invalid scoring weight configuration.")

    if any(
        not isinstance(value, (int, float))
        or isinstance(value, bool)
        or not 0 <= value <= 1
        for value in weights.values()
    ):
        raise ValueError("Weights must be between 0 and 1.")

    if abs(sum(weights.values()) - 1.0) > 1e-9:
        raise ValueError("Scoring weights must add up to 1.0.")

    cap = config["mandatory_skill_cap"]

    if not 0 <= cap["threshold"] <= 1:
        raise ValueError("Invalid mandatory skill threshold.")

    if not 0 <= cap["maximum_score"] <= 100:
        raise ValueError("Invalid mandatory skill maximum score.")

    return config


def calculate_coverage(required_skills, candidate_skills):
    """Calculate skill coverage and identify matched/missing skills."""

    required = set(required_skills)
    candidate = set(candidate_skills)

    if not required:
        return 1.0, [], []

    matched = sorted(required & candidate)
    missing = sorted(required - candidate)

    coverage = len(matched) / len(required)

    return coverage, matched, missing


def calculate_text_similarity(candidate_text, job_text):
    """Calculate TF-IDF cosine similarity."""

    if not candidate_text.strip() or not job_text.strip():
        return 0.0

    vectorizer = TfidfVectorizer(
        sublinear_tf=True,
        ngram_range=(1, 2),
        stop_words="english"
    )

    try:
        vectors = vectorizer.fit_transform(
            [candidate_text, job_text]
        )

        similarity = cosine_similarity(
            vectors[0],
            vectors[1]
        )[0][0]

        return float(max(0.0, min(1.0, similarity)))

    except ValueError:
        return 0.0


def hybrid_match(
    candidate_skills,
    mandatory_skills,
    preferred_skills,
    candidate_text,
    job_text,
    experience_alignment,
):
    """Generate an explainable hybrid matching score."""

    config = load_config()

    weights = config["weights"]
    cap = config["mandatory_skill_cap"]

    if not 0.0 <= experience_alignment <= 1.0:
        raise ValueError(
            "Experience alignment must be between 0 and 1."
        )

    (
        mandatory_coverage,
        matched_required,
        missing_required
    ) = calculate_coverage(
        mandatory_skills,
        candidate_skills
    )

    (
        preferred_coverage,
        matched_preferred,
        missing_preferred
    ) = calculate_coverage(
        preferred_skills,
        candidate_skills
    )

    text_similarity = calculate_text_similarity(
        candidate_text,
        job_text
    )

    # Convert component scores into 0-100 scale.
    components = {
        "mandatory_skill_coverage": mandatory_coverage * 100,
        "preferred_skill_coverage": preferred_coverage * 100,
        "text_similarity_cosine": text_similarity * 100,
        "experience_alignment": experience_alignment * 100,
    }

    # Calculate weighted contributions.
    contributions = {
        name: components[name] * weights[name]
        for name in weights
    }

    raw_score = sum(contributions.values())

    # Apply mandatory skill guardrail.
    mandatory_cap_applied = (
        mandatory_coverage < cap["threshold"]
    )

    final_score = raw_score

    if mandatory_cap_applied:
        final_score = min(
            final_score,
            cap["maximum_score"]
        )

    return {
        "score": round(final_score, 2),

        "raw_score": round(raw_score, 2),

        "matched_required": matched_required,

        "missing_required": missing_required,

        "matched_preferred": matched_preferred,

        "missing_preferred": missing_preferred,

        "score_breakdown": {
            "component_scores": {
                key: round(value, 2)
                for key, value in components.items()
            },

            "weighted_contributions": {
                key: round(value, 2)
                for key, value in contributions.items()
            },

            "mandatory_cap_applied": mandatory_cap_applied,
        },
    }
