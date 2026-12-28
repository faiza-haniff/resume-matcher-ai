
import json
import re
from pathlib import Path
from typing import Any


TAXONOMY_PATH = (
    Path(__file__).resolve().parents[3]
    / "data"
    / "taxonomy.json"
)


def load_taxonomy() -> dict[str, list[str]]:
    """Load canonical skills and their aliases from JSON."""

    with TAXONOMY_PATH.open("r", encoding="utf-8") as file:
        taxonomy: dict[str, list[str]] = json.load(file)

    return taxonomy


def build_pattern(alias: str) -> re.Pattern[str]:
    """Build a case-insensitive pattern with safe token boundaries."""

    escaped_alias = re.escape(alias.strip())

    escaped_alias = escaped_alias.replace(r"\ ", r"\s+")

    pattern = (
        r"(?<![A-Za-z0-9_+#.])"
        + escaped_alias
        + r"(?![A-Za-z0-9_+#.])"
    )

    return re.compile(pattern, re.IGNORECASE)


def extract_skills(text: str) -> dict[str, Any]:
    """
    Extract unique canonical skills and raw matched aliases.

    Returns:
        {
            "canonical_skills": [...],
            "raw_matched_aliases": [...]
        }
    """

    if not isinstance(text, str) or not text.strip():
        return {
            "canonical_skills": [],
            "raw_matched_aliases": []
        }

    taxonomy = load_taxonomy()

    canonical_skills: set[str] = set()
    raw_matched_aliases: set[str] = set()

    for canonical, aliases in taxonomy.items():

        all_names = [canonical] + aliases

        for alias in all_names:

            pattern = build_pattern(alias)

            matches = pattern.finditer(text)

            for match in matches:
                canonical_skills.add(canonical)
                raw_matched_aliases.add(match.group(0))

    return {
        "canonical_skills": sorted(canonical_skills),
        "raw_matched_aliases": sorted(
            raw_matched_aliases,
            key=str.lower
        )
    }
