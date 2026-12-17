from backend.evidence.verifier import ASSESSMENT_LABEL, evaluate_skill_evidence
from backend.matching.matcher import evaluate_candidate_job_match
from backend.scoring.ctfs_engine import compute_ctfs_score


SAMPLE_CANDIDATE = {
    "personal_info": {"full_name": "Alice Johnson", "email": "alice@example.com", "phone": "555-1234"},
    "education": [{"degree": "B.Tech", "institution": "State University", "graduation_year": 2022, "raw": "B.Tech Computer Science, State University, 2022"}],
    "experience": [
        {
            "job_title": "Python ML Engineer",
            "company": "Acme AI",
            "duration": "2022 - 2025",
            "responsibilities": [
                "Developed REST APIs in Python and FastAPI for NLP inference.",
                "Trained PyTorch models and deployed Docker containers.",
            ],
            "raw": "Python ML Engineer - Acme AI | 2022 - 2025",
        }
    ],
    "internships": [{"title": "Data Science Intern", "description": "Built Scikit-learn classifiers in Python."}],
    "projects": [{"title": "Weather Forecast App", "description": "Built ML pipeline using Python and PostgreSQL."}],
    "certifications": [{"name": "Python Fundamentals"}],
    "achievements": [],
    "skills": [
        {"canonical_name": "Python"},
        {"canonical_name": "FastAPI"},
        {"canonical_name": "PyTorch"},
        {"canonical_name": "Docker"},
        {"canonical_name": "PostgreSQL"},
        {"canonical_name": "Kubernetes"},  # Claimed without supporting evidence!
    ],
    "total_experience_years": 3.0,
    "missing_fields": [],
}

SAMPLE_RESUME_TEXT = (
    "Alice Johnson Python ML Engineer Acme AI 2022 - 2025 "
    "Developed REST APIs in Python and FastAPI for NLP inference. "
    "Trained PyTorch models and deployed Docker containers. "
    "Project Weather Forecast App using Python and PostgreSQL. "
    "Certification Python Fundamentals. Skills: Python, FastAPI, PyTorch, Docker, PostgreSQL, Kubernetes."
)

SAMPLE_JOB = {
    "title": "Applied ML Engineer",
    "mandatory_skills": ["Python", "FastAPI", "PyTorch"],
    "preferred_skills": ["Docker", "TensorFlow"],  # TensorFlow related to PyTorch!
    "optional_skills": ["Cloud Computing"],
    "min_experience_years": 2.0,
    "education_requirements": ["B.Tech Computer Science"],
    "responsibilities": ["Build Python FastAPI inference services and train PyTorch NLP models."],
    "raw_text": "Applied ML Engineer requiring Python, FastAPI, PyTorch, preferred Docker, TensorFlow, optional Cloud Computing.",
}


def test_matching_engine_methods_and_related_skills() -> None:
    res = evaluate_candidate_job_match(SAMPLE_CANDIDATE, SAMPLE_RESUME_TEXT, SAMPLE_JOB)
    assert 0.0 <= res["overall_job_fit"] <= 100.0
    assert res["mandatory_skill_match"] == 100.0
    assert "Python" in res["matched_skills"]
    assert "Cloud Computing" in res["missing_skills"]
    assert any(r["required_skill"] == "TensorFlow" and r["candidate_skill"] == "PyTorch" for r in res["related_skills"])
    assert res["semantic_similarity"] > 0.0
    assert res["tfidf_similarity"] > 0.0
    assert res["keyword_score"] > 0.0
    assert "NOT a probability" in res["score_explanation"]["note"]


def test_evidence_verification_provenance_and_unsupported_claim() -> None:
    ev = evaluate_skill_evidence(SAMPLE_CANDIDATE, ["Python", "FastAPI", "Kubernetes"])
    assert ev["assessment_label"] == ASSESSMENT_LABEL
    by_skill = {item["skill_name"]: item for item in ev["skills_evidence"]}

    assert by_skill["Python"]["classification"] == "Strong Evidence"
    assert by_skill["Python"]["evidence_source"] in ("work_experience", "project", "internship", "certification")
    assert by_skill["FastAPI"]["classification"] in ("Strong Evidence", "Moderate Evidence")
    # Kubernetes is only in bare skills list -> must NOT be verified
    assert by_skill["Kubernetes"]["classification"] == "No Supporting Evidence Found"


def test_ctfs_formula_bounds_and_breakdown() -> None:
    match_res = evaluate_candidate_job_match(SAMPLE_CANDIDATE, SAMPLE_RESUME_TEXT, SAMPLE_JOB)
    ev_res = evaluate_skill_evidence(
        SAMPLE_CANDIDATE,
        ["Python", "FastAPI", "PyTorch", "Docker", "Kubernetes"],
    )
    ctfs = compute_ctfs_score(SAMPLE_CANDIDATE, SAMPLE_RESUME_TEXT, match_res, ev_res)

    expected_total = round(
        0.35 * ctfs["jf_score"]
        + 0.25 * ctfs["se_score"]
        + 0.20 * ctfs["er_score"]
        + 0.10 * ctfs["co_score"]
        + 0.10 * ctfs["au_score"],
        2,
    )
    assert ctfs["total_ctfs"] == expected_total
    for key in ("jf_score", "se_score", "er_score", "co_score", "au_score", "total_ctfs"):
        assert 0.0 <= ctfs[key] <= 100.0
    assert "proposed research parameters" in ctfs["component_breakdown"]["research_parameter_notice"]
