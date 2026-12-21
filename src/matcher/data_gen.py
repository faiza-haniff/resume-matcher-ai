
import json
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path


# Fixed date range: six months
START_DATE = datetime(2026, 6, 22, tzinfo=timezone.utc)
END_DATE = datetime(2026, 12, 21, tzinfo=timezone.utc)

SKILLS = [
    "Python", "python ", "Java", "JavaScript",
    "SQL", "Node.js", "NodeJS", "React",
    "Django", "FastAPI", "HTML", "CSS",
    "Machine Learning", "scikit-learn",
    "C++", "Git", "Docker", "AWS"
]

CITIES = [
    "Karachi", "Lahore", "Islamabad",
    "Peshawar", "Quetta", "Faisalabad"
]

JOB_TITLES = [
    "Python Developer", "Data Analyst",
    "Frontend Developer", "Backend Developer",
    "AI Engineer", "Machine Learning Engineer",
    "Software Engineer", "Full Stack Developer",
    "Database Administrator", "Junior Developer"
]


def random_date(rng):
    """Generate a reproducible date within six months."""
    total_seconds = int((END_DATE - START_DATE).total_seconds())
    offset = rng.randint(0, total_seconds)
    return (START_DATE + timedelta(seconds=offset)).isoformat()


def generate_candidates(rng, count=300):
    candidates = []

    for i in range(1, count + 1):
        years_exp = rng.choices(
            [0, 1, 2, 3, 4, 5, 7, 10, 12],
            weights=[20, 15, 15, 12, 10, 10, 8, 6, 4]
        )[0]

        # Some candidates have sparse skill profiles.
        skill_count = rng.randint(0, 2) if rng.random() < 0.15 else rng.randint(3, 7)

        raw_skills = rng.sample(SKILLS, skill_count)
        city = rng.choice(CITIES)

        resume_text = (
            f"Candidate with {years_exp} years of experience. "
            f"Location: {city}. "
            f"Skills: {', '.join(raw_skills)}."
        )

        candidates.append({
            "candidate_id": f"C{i:04d}",
            "city": city,
            "years_exp": years_exp,
            "raw_skills": raw_skills,
            "resume_text": resume_text
        })

    return candidates


def generate_jobs(rng, count=60):
    jobs = []

    for i in range(1, count + 1):
        required_count = rng.randint(2, 4)
        required_skills = rng.sample(SKILLS, required_count)

        remaining_skills = [
            skill for skill in SKILLS
            if skill not in required_skills
        ]

        preferred_skills = rng.sample(
            remaining_skills,
            rng.randint(1, 3)
        )

        jobs.append({
            "job_id": f"J{i:03d}",
            "title": rng.choice(JOB_TITLES),
            "required_skills": required_skills,
            "preferred_skills": preferred_skills,
            "created_at": random_date(rng)
        })

    return jobs


def generate_outcomes(rng, candidates, jobs, count=1200):
    outcomes = []

    # Create unique candidate-job application pairs.
    all_pairs = [
        (candidate, job)
        for candidate in candidates
        for job in jobs
    ]

    selected_pairs = rng.sample(all_pairs, count)

    for candidate, job in selected_pairs:
        candidate_skills = {
            skill.strip().lower()
            for skill in candidate["raw_skills"]
        }

        required_skills = {
            skill.strip().lower()
            for skill in job["required_skills"]
        }

        matching_skills = candidate_skills & required_skills

        # Shortlisting probability is influenced by skill overlap.
        probability = 0.15 + (
            0.70 * len(matching_skills) / len(required_skills)
        )

        shortlisted = int(rng.random() < probability)

        outcomes.append({
            "candidate_id": candidate["candidate_id"],
            "job_id": job["job_id"],
            "applied_at": random_date(rng),
            "shortlisted": shortlisted
        })

    return outcomes


def write_jsonl(records, file_path):
    """Write records in deterministic JSONL format."""
    with file_path.open("w", encoding="utf-8", newline="\n") as file:
        for record in records:
            line = json.dumps(
                record,
                sort_keys=True,
                ensure_ascii=False,
                separators=(",", ":")
            )
            file.write(line + "\n")


def generate_dataset(output_dir="data/synthetic", seed=42):
    """Generate all synthetic datasets using a fixed seed."""
    rng = random.Random(seed)

    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    candidates = generate_candidates(rng)
    jobs = generate_jobs(rng)
    outcomes = generate_outcomes(rng, candidates, jobs)

    write_jsonl(candidates, output_path / "candidates.jsonl")
    write_jsonl(jobs, output_path / "jobs.jsonl")
    write_jsonl(outcomes, output_path / "outcomes.jsonl")

    print("Synthetic dataset generated successfully!")
    print(f"Candidates: {len(candidates)}")
    print(f"Jobs: {len(jobs)}")
    print(f"Application outcomes: {len(outcomes)}")
    print(f"Output directory: {output_path}")


if __name__ == "__main__":
    generate_dataset()
