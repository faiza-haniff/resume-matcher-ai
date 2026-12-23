# Engineering RFC: Smart Resume-to-Job Matching Assistant

**Project:** Smart Resume-to-Job Matching Assistant

**Milestone:** Week 1 - Task 2 of 3

**Document Type:** Engineering Request for Comments (RFC)

**Status:** Proposed Design

**System Scale:** 50,000 Candidates and 5,000 Active Jobs

---

## 1. Two-Stage Architecture Flow

The Smart Resume-to-Job Matching Assistant will use a
two-stage architecture to provide fast, accurate, and
explainable job recommendations.

### Stage 1: Fast Candidate Retrieval (Recall)

The first stage will identify the top 100 potentially
relevant jobs for each candidate.

The system will:

- Extract technical skills from the candidate's resume.
- Normalize different skill names using a canonical
  skill taxonomy.
- Use an inverted skill index to retrieve jobs that
  contain matching skills.
- Use vector search to identify semantically similar
  skills and job descriptions.
- Combine the retrieval results and select the top
  100 relevant jobs.

**Performance Target:** Less than 25 milliseconds.

This stage focuses on retrieving relevant jobs quickly.
It does not calculate the final matching score.

### Stage 2: Explainable Re-Ranking

The second stage will analyze the 100 shortlisted jobs
and calculate a detailed matching score for each job.

The system will:

1. Compare candidate skills with mandatory job skills.
2. Identify matched required skills.
3. Identify missing required skills.
4. Compare nice-to-have skills.
5. Evaluate semantic skill similarity.
6. Calculate a final score between 0 and 100.
7. Generate an explanation and an upskilling suggestion.

The proposed scoring weights are:

| Matching Factor | Weight |
|---|---:|
| Required Skill Coverage | 60% |
| Nice-to-Have Skill Coverage | 20% |
| Semantic Similarity | 15% |
| Relevant Experience | 5% |
| Total | 100% |

**Performance Target:** Less than 125 milliseconds.

The system will provide a transparent score breakdown
so candidates can understand why a job matches their
professional skills.

### Complete Architecture Flow

Resume Upload
→ Text Extraction
→ Skill Identification
→ Skill Normalization
→ Stage 1: Top 100 Job Retrieval
→ Stage 2: Explainable Re-Ranking
→ Final Match Score
→ Missing Skills Identification
→ Upskilling Suggestions
→ API Response

---
## 2. Canonical Skill Taxonomy Design

The system will use a Canonical Skill Taxonomy to standardize different names and variations of technical skills.

Candidates and employers may describe the same skill using different names. Skill normalization will convert these variations into one standard name.

### A. Skill Alias Mappings

| Original Skill / Alias | Canonical Skill |
|---|---|
| Vue3 | vue |
| Vue.js | vue |
| ReactJS | react |
| React.js | react |
| sklearn | scikit-learn |
| scikit-learn | scikit-learn |
| Postgres | postgresql |
| PostgreSQL | postgresql |
| JS | javascript |
| Node.js | nodejs |
| Py | python |
| Mongo DB | mongodb |

For example, if a candidate mentions ReactJS and a job requires React, the system will recognize both as the same canonical skill.

### B. Mandatory Skills (Required)

Mandatory skills are essential technical requirements for a particular job.

Examples:
- Python
- SQL
- FastAPI

Missing mandatory skills will reduce the candidate's required-skill coverage score and will be listed in the API response.

### C. Nice-to-Have Skills (Preferred)

Nice-to-have skills are additional qualifications that can improve a candidate's suitability but are not compulsory.

Examples:
- Docker
- Git
- AWS

Candidates will receive additional matching credit for these skills, but missing preferred skills will not be treated as missing mandatory requirements.

The system will store mandatory and preferred skills separately so that both categories can be evaluated independently.

This taxonomy will improve matching accuracy, reduce duplicate skill names, and provide fairer comparisons between resumes and job descriptions.
## 3. Explainable API JSON Contract

The Week 3 FastAPI endpoint will return a structured JSON response containing the candidate's job matching score and a clear explanation of the matching results.

**Proposed API Endpoint:** `POST /api/v1/match`

### A. Example JSON Response

```json
{
  "candidate_id": "CAND-001",
  "job_id": "JOB-101",
  "score": 82,
  "matched_required": [
    "python",
    "sql",
    "fastapi"
  ],
  "missing_required": [
    "kubernetes"
  ],
  "matched_preferred": [
    "git",
    "postgresql"
  ],
  "score_breakdown": {
    "required_skill_coverage": {
      "score": 45,
      "max_score": 60
    },
    "preferred_skill_coverage": {
      "score": 20,
      "max_score": 20
    },
    "semantic_similarity": {
      "score": 13,
      "max_score": 15
    },
    "experience_relevance": {
      "score": 4,
      "max_score": 5
    }
  },
  "model_version": "resume-matcher-v1.0",
  "upskilling_tip": "Learn Kubernetes fundamentals and practice deploying a containerized FastAPI application."
}
```

### B. Explanation of JSON Fields

- **candidate_id:** Unique identifier of the candidate.
- **job_id:** Unique identifier of the job.
- **score:** Overall matching score between 0 and 100.
- **matched_required:** Mandatory skills found in the candidate's resume.
- **missing_required:** Mandatory skills missing from the resume.
- **matched_preferred:** Nice-to-have skills found in the resume.
- **score_breakdown:** Shows how different matching factors contribute to the final score.
- **model_version:** Identifies the version of the matching model.
- **upskilling_tip:** Suggests a useful skill or learning activity based on missing requirements.

### C. Purpose of Explainable API

The API will help candidates understand why a particular job matches their skills.

Instead of showing only a percentage, the system will provide matched skills, missing requirements, and a score breakdown.

This will make the matching process more transparent and useful for both candidates and employers.

The JSON structure will be implemented in the Week 3 FastAPI development milestone.
## 4. Anti-Leakage Split, Fairness & Fallback Policy

The system will follow a chronological data-splitting strategy and fairness-focused scoring policy to ensure reliable and unbiased job recommendations.

### A. Chronological Data Splitting

Historical application data will be divided chronologically instead of randomly.

The proposed dataset split is:

| Dataset | Time Period | Purpose |
|---|---|---|
| Training | January – April | Train the matching model |
| Validation | May | Tune parameters and evaluate performance |
| Testing | June | Evaluate the final model on unseen data |

**Why Chronological Splitting?**

Random splitting may mix older and newer application records across training and testing datasets. This can introduce data leakage and produce unrealistic evaluation results.

Chronological splitting ensures that the model learns from past applications and is tested on future applications.

This approach better represents real-world job matching scenarios.

### B. Fairness and Proxy Feature Exclusion

The matching system will focus on professional skills and qualifications rather than personal characteristics.

The following features will be excluded from the matching score:

1. **City Stereotypes:** A candidate's city will not be used to judge technical ability.
2. **Gender:** Gender will not influence the matching score.
3. **Age:** Candidates will not receive higher or lower scores because of their age.
4. **University Name:** University reputation or name will not determine technical suitability.

The system will evaluate candidates using relevant technical skills, job requirements, and professional experience.

This policy aims to make job recommendations more objective, transparent, and skill-focused.

### C. Embedding Model Failure and Fallback Policy

The system will use an embedding model for semantic similarity and job retrieval.

However, if the embedding model fails to load or becomes unavailable, the system will automatically switch to a rule-based fallback mechanism.

The fallback process will:

1. Normalize skills using the canonical skill taxonomy.
2. Retrieve relevant jobs using the inverted skill index.
3. Calculate matching scores using exact skill matches.
4. Identify matched and missing mandatory skills.
5. Generate upskilling suggestions using predefined skill mappings.

The system will continue providing useful matching results without depending entirely on the embedding model.

Semantic similarity will be marked as unavailable in the score explanation. The system will use a documented fallback scoring method instead of silently generating an incorrect score.

### D. Reliability and Transparency

The system will maintain consistent API responses even when the embedding model is unavailable.

It will clearly communicate which matching method was used and ensure that candidates receive understandable explanations for their results.

---

## Conclusion

The proposed Smart Resume-to-Job Matching Assistant combines fast job retrieval, explainable scoring, standardized skill identification, and fairness-focused evaluation.

Its two-stage architecture is designed to support 50,000 candidates and 5,000 active jobs while targeting low response times.

Most importantly, candidates and employers will understand why a particular job is recommended, which skills are missing, and what the candidate can learn to improve their future opportunities.

The goal is to build a reliable, scalable, and transparent AI-powered job matching system rather than an unexplained black-box scoring tool.