import re
import unicodedata
from typing import List

from pydantic import BaseModel, Field, ConfigDict, field_validator


# LAYER 1: PII REDACTOR

def redact_pii(text: str) -> str:
    text = re.sub(
        r"\b\d{5}-\d{7}-\d\b",
        "[REDACTED_CNIC]", text
    )

    text = re.sub(
        r"(?<!\d)(?:\+92|0)3\d{2}-?\d{7}(?!\d)",
        "[REDACTED_PHONE]", text
    )

    text = re.sub(
        r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
        "[REDACTED_EMAIL]", text
    )

    return text


# LAYER 2: PROMPT INJECTION DETECTOR

INJECTION_PATTERNS = [
    r"ignore\s+(all\s+)?previous\s+instructions",
    r"ignore\s+(all\s+)?prior\s+instructions",
    r"system\s+prompt",
    r"assign\s+100\s*%",
    r"override\s+(all\s+)?instructions",
    r"reveal\s+(the\s+)?system\s+prompt",
]


def detect_prompt_injection(text: str) -> bool:
    normalized = unicodedata.normalize("NFKC", text)

    if any(unicodedata.category(c) == "Cf" for c in normalized):
        return True

    return any(
        re.search(p, normalized, re.IGNORECASE)
        for p in INJECTION_PATTERNS
    )


def sanitize_prompt(text: str) -> tuple[str, bool]:
    flagged = detect_prompt_injection(text)

    text = "".join(
        c for c in text
        if unicodedata.category(c) != "Cf"
    )

    for pattern in INJECTION_PATTERNS:
        text = re.sub(
            pattern,
            "[REMOVED_INJECTION]",
            text,
            flags=re.IGNORECASE
        )

    return text, flagged


# LAYER 3: PYDANTIC GROUNDED OUTPUT

class CareerAdvice(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    summary: str = Field(min_length=1)
    actionable_steps: List[str]
    grounded_missing_skills: List[str]

    @field_validator("actionable_steps", "grounded_missing_skills")
    @classmethod
    def validate_lists(cls, value):
        if not all(isinstance(x, str) and x.strip() for x in value):
            raise ValueError("List items must be non-empty strings")
        return value


def validate_grounded_output(
    output: dict,
    missing_required: list,
    deterministic_score: float
) -> dict:

    advice = CareerAdvice.model_validate(output)

    allowed = {
        str(s).strip().casefold()
        for s in missing_required
    }

    grounded = {
        s.strip().casefold()
        for s in advice.grounded_missing_skills
    }

    if not grounded.issubset(allowed):
        raise ValueError("Fabricated missing skills detected")

    return {
        "score": deterministic_score,
        "summary": advice.summary,
        "actionable_steps": advice.actionable_steps,
        "grounded_missing_skills": advice.grounded_missing_skills
    }


# LAYER 4: OFFLINE DETERMINISTIC FALLBACK

def generate_offline_advice(missing_required: list) -> dict:

    skills = list(dict.fromkeys(
        str(s).strip()
        for s in missing_required
        if str(s).strip()
    ))

    if not skills:
        return {
            "summary": "You meet all listed required skills.",
            "actionable_steps": [
                "Continue practicing your existing skills.",
                "Build projects to demonstrate your knowledge."
            ],
            "grounded_missing_skills": []
        }

    steps = []

    for skill in skills:
        steps.extend([
            f"Study {skill} fundamentals.",
            f"Practice {skill} through a small project.",
            f"Add your demonstrated {skill} experience to your portfolio."
        ])

    return {
        "summary": (
            "Focus on developing the missing required skills "
            "to improve your job readiness."
        ),
        "actionable_steps": steps,
        "grounded_missing_skills": skills
    }
