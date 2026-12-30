
import json
import math
import sys
from pathlib import Path
from collections import defaultdict

# Add project root to Python path.
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.matcher.taxonomy.normalizer import extract_skills
from src.matcher.ranking.hybrid_matcher import hybrid_match


DATA_DIR = ROOT / "data" / "synthetic"


def load_jsonl(file_path):
    """Load records from a JSONL file."""
    records = []

    with file_path.open("r", encoding="utf-8") as file:
        for line in file:
            if line.strip():
                records.append(json.loads(line))

    return records


def normalize_skills(skill_list):
    """Convert skill aliases into canonical skill names."""
    text = " ".join(skill_list)

    return set(
        extract_skills(text)["canonical_skills"]
    )


def calculate_precision(ranked_candidates, labels, k=5):
    """Calculate Precision@K."""
    top_candidates = ranked_candidates[:k]

    if not top_candidates:
        return 0.0

    relevant = sum(
        labels[candidate_id]
        for candidate_id, score in top_candidates
    )

    return relevant / len(top_candidates)


def calculate_ndcg(ranked_candidates, labels, k=10):
    """Calculate binary NDCG@K."""

    top_candidates = ranked_candidates[:k]

    dcg = sum(
        labels[candidate_id] / math.log2(position + 2)
        for position, (candidate_id, score)
        in enumerate(top_candidates)
    )

    ideal_labels = sorted(
        labels.values(),
        reverse=True
    )[:k]

    idcg = sum(
        relevance / math.log2(position + 2)
        for position, relevance in enumerate(ideal_labels)
    )

    if idcg == 0:
        return 0.0

    return dcg / idcg


def main():

    print("Loading synthetic benchmark data...")

    candidates = load_jsonl(
        DATA_DIR / "candidates.jsonl"
    )

    jobs = load_jsonl(
        DATA_DIR / "jobs.jsonl"
    )

    outcomes = load_jsonl(
        DATA_DIR / "outcomes.jsonl"
    )

    candidate_lookup = {
        item["candidate_id"]: item
        for item in candidates
    }

    job_lookup = {
        item["job_id"]: item
        for item in jobs
    }

    # Group applications by job.
    applications_by_job = defaultdict(list)

    for outcome in outcomes:
        applications_by_job[
            outcome["job_id"]
        ].append(outcome)

    baseline_precision = []
    hybrid_precision = []

    baseline_ndcg = []
    hybrid_ndcg = []

    evaluated_jobs = 0

    print("Running Baseline and Hybrid comparison...")

    for job_id, applications in sorted(
        applications_by_job.items()
    ):

        job = job_lookup[job_id]

        mandatory_skills = normalize_skills(
            job["required_skills"]
        )

        preferred_skills = normalize_skills(
            job["preferred_skills"]
        )

        job_text = " ".join([
            job["title"],
            *job["required_skills"],
            *job["preferred_skills"]
        ])

        labels = {}

        baseline_rankings = []
        hybrid_rankings = []

        for application in applications:

            candidate_id = application["candidate_id"]

            candidate = candidate_lookup[candidate_id]

            candidate_skills = normalize_skills(
                candidate["raw_skills"]
            )

            labels[candidate_id] = int(
                application["shortlisted"]
            )

            # Baseline: mandatory skill overlap only.
            if mandatory_skills:
                baseline_score = (
                    len(candidate_skills & mandatory_skills)
                    / len(mandatory_skills)
                ) * 100
            else:
                baseline_score = 0.0

            baseline_rankings.append(
                (candidate_id, baseline_score)
            )

            # Hybrid: four weighted components.
            result = hybrid_match(
                candidate_skills=sorted(candidate_skills),
                mandatory_skills=sorted(mandatory_skills),
                preferred_skills=sorted(preferred_skills),
                candidate_text=candidate["resume_text"],
                job_text=job_text,
                experience_alignment=0.5
            )

            hybrid_rankings.append(
                (candidate_id, result["score"])
            )

        # Deterministic sorting:
        # Higher score first, then candidate ID.
        baseline_rankings.sort(
            key=lambda item: (-item[1], item[0])
        )

        hybrid_rankings.sort(
            key=lambda item: (-item[1], item[0])
        )

        baseline_precision.append(
            calculate_precision(
                baseline_rankings, labels, k=5
            )
        )

        hybrid_precision.append(
            calculate_precision(
                hybrid_rankings, labels, k=5
            )
        )

        baseline_ndcg.append(
            calculate_ndcg(
                baseline_rankings, labels, k=10
            )
        )

        hybrid_ndcg.append(
            calculate_ndcg(
                hybrid_rankings, labels, k=10
            )
        )

        evaluated_jobs += 1

    def average(values):
        if not values:
            return 0.0

        return sum(values) / len(values)

    print("\n========== BENCHMARK RESULTS ==========")

    print(f"Evaluated jobs: {evaluated_jobs}")

    print("\nMetric             Baseline       Hybrid")

    print("------------------------------------------")

    print(
        f"Precision@5        "
        f"{average(baseline_precision):.4f}         "
        f"{average(hybrid_precision):.4f}"
    )

    print(
        f"NDCG@10            "
        f"{average(baseline_ndcg):.4f}         "
        f"{average(hybrid_ndcg):.4f}"
    )

    print("==========================================")


if __name__ == "__main__":
    main()
