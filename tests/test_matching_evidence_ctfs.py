from backend.evidence.verifier import ASSESSMENT_LABEL, evaluate_skill_evidence
from backend.matching.matcher import (
    _compute_education_relevance,
    _compute_experience_relevance,
    evaluate_candidate_job_match,
)
from backend.nlp.jd_parser import parse_job_description
from backend.nlp.resume_parser import parse_resume_text
from backend.scoring.ctfs_engine import (
    CTFS_WEIGHTS,
    _compute_authenticity_signals,
    _compute_consistency_score,
    compute_ctfs_score,
)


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


def test_jf_weights_sum_to_one_and_er_not_double_counted() -> None:
    # Verify CTFS weights and renormalized JF weights each sum strictly to 1.0
    assert round(sum(CTFS_WEIGHTS.values()), 6) == 1.0
    match_res = evaluate_candidate_job_match(SAMPLE_CANDIDATE, SAMPLE_RESUME_TEXT, SAMPLE_JOB)
    jf_weights = match_res["score_explanation"]["weights"]
    assert round(sum(jf_weights.values()), 6) == 1.0
    assert "experience_relevance" not in jf_weights
    assert jf_weights == {
        "requirement_skill_match": 0.55,
        "semantic_similarity": 0.29,
        "tfidf_similarity": 0.10,
        "education_relevance": 0.06,
    }

    # Verify exact JF arithmetic
    comp = match_res["score_explanation"]["components"]
    expected_jf = round(
        0.55 * comp["requirement_skill_match"]
        + 0.29 * comp["semantic_similarity"]
        + 0.10 * comp["tfidf_similarity"]
        + 0.06 * comp["education_relevance"],
        2,
    )
    assert match_res["overall_job_fit"] == expected_jf

    # Changing experience duration/relevance ONLY affects ER (weight 0.20), never JF (weight 0.35)
    low_exp_cand = {**SAMPLE_CANDIDATE, "total_experience_years": 0.2}
    low_exp_match = evaluate_candidate_job_match(low_exp_cand, SAMPLE_RESUME_TEXT, SAMPLE_JOB)
    assert low_exp_match["overall_job_fit"] == match_res["overall_job_fit"]
    assert low_exp_match["experience_relevance"] < match_res["experience_relevance"]

    ev_res = evaluate_skill_evidence(SAMPLE_CANDIDATE, ["Python", "FastAPI", "PyTorch"])
    ctfs_high = compute_ctfs_score(SAMPLE_CANDIDATE, SAMPLE_RESUME_TEXT, match_res, ev_res)
    ctfs_low = compute_ctfs_score(low_exp_cand, SAMPLE_RESUME_TEXT, low_exp_match, ev_res)
    expected_ctfs_delta = round(0.20 * (ctfs_high["er_score"] - ctfs_low["er_score"]), 2)
    actual_ctfs_delta = round(ctfs_high["total_ctfs"] - ctfs_low["total_ctfs"], 2)
    assert abs(actual_ctfs_delta - expected_ctfs_delta) <= 0.02


def test_independent_ctfs_score_components_jf_se_er_co_au() -> None:
    # 1. Experience Relevance (ER) bounded [0, 100] and sensitive to years vs requirement
    tracker: list[str] = []
    er_full = _compute_experience_relevance(
        3.0, "Built FastAPI services and trained PyTorch models.", 2.0, "Build FastAPI and PyTorch systems.", tracker
    )
    er_short = _compute_experience_relevance(
        0.5, "Built FastAPI services and trained PyTorch models.", 2.0, "Build FastAPI and PyTorch systems.", tracker
    )
    assert 0.0 <= er_short < er_full <= 100.0

    # 2. Education Relevance (ED) bounded [0, 100]
    edu_match = _compute_education_relevance(
        [{"degree": "M.Tech", "raw": "M.Tech Computer Science, NIT, 2023"}],
        ["Bachelor's degree in Computer Science"],
    )
    edu_missing = _compute_education_relevance([], ["PhD in Computer Science"])
    assert 80.0 <= edu_match <= 100.0
    assert edu_missing == 0.0

    # 3. Consistency (CO) and Authenticity-related Signals (AU) bounds & non-fabrication
    ev_strong = evaluate_skill_evidence(SAMPLE_CANDIDATE, ["Python", "FastAPI", "PyTorch", "Docker", "PostgreSQL"])
    co_score, co_meta = _compute_consistency_score(SAMPLE_CANDIDATE, ev_strong)
    au_score, au_meta = _compute_authenticity_signals(SAMPLE_CANDIDATE, SAMPLE_RESUME_TEXT)
    assert 0.0 <= co_score <= 100.0
    assert 0.0 <= au_score <= 100.0
    assert co_meta["weight"] == 0.10
    assert au_meta["weight"] == 0.10

    # Sparse resume without artifacts scores lower AU cleanly inside [0, 100]
    sparse_cand = {"personal_info": {}, "education": [], "experience": [], "internships": [], "projects": [], "skills": []}
    au_sparse, _ = _compute_authenticity_signals(sparse_cand, "Python Developer")
    assert 0.0 <= au_sparse < au_score <= 100.0

    # 4. Full CTFS component breakdown reflects non-double-counted JF formula
    match_res = evaluate_candidate_job_match(SAMPLE_CANDIDATE, SAMPLE_RESUME_TEXT, SAMPLE_JOB)
    ctfs = compute_ctfs_score(SAMPLE_CANDIDATE, SAMPLE_RESUME_TEXT, match_res, ev_strong)
    assert "proposed research parameters" in ctfs["component_breakdown"]["research_parameter_notice"]
    assert "ER excluded" in ctfs["component_breakdown"]["components"]["JF"]["calculation_method"]


def test_four_class_evidence_separation_and_edge_cases() -> None:
    profile = {
        "experience": [
            {
                "job_title": "Backend Engineer",
                "company": "DataSystems",
                "duration": "2022 - 2025",
                "responsibilities": [
                    "Built and deployed production FastAPI microservices in Python for ML scoring.",
                    "Helped team go through quarterly code reviews with clear R&D tracking.",
                ],
                "raw": "Backend Engineer - DataSystems | 2022 - 2025",
            }
        ],
        # Duplicate text between experience and internships must NOT grant double-source bonus
        "internships": [
            {
                "title": "Software Intern",
                "description": "Designed Flask REST API endpoints.",
            }
        ],
        "projects": [
            {
                "title": "Task Tracker App",
                "description": "Developed TypeScript web interface with PostgreSQL persistence.",
            },
            {
                "title": "Go Service Demo",
                "description": "Implemented Golang HTTP APIs with Docker Compose.",
            },
        ],
        "certifications": [
            {"name": "AWS Solutions Architect Associate"},
            {"name": "Docker Foundations Certificate"},
        ],
        "education": [
            {"raw": "B.Tech Computer Science (Computer Vision coursework), Metro Tech, 2023"}
        ],
        "skills": [
            {"canonical_name": "Python"},
            {"canonical_name": "Kubernetes"},
            {"canonical_name": "Go"},
            {"canonical_name": "R"},
        ],
    }

    ev = evaluate_skill_evidence(
        profile,
        ["Python", "TypeScript", "AWS", "Docker", "Computer Vision", "Kubernetes", "Go", "R"],
    )
    by_skill = {item["skill_name"]: item for item in ev["skills_evidence"]}

    # 1. Applied work experience with concrete verbs -> Strong Evidence
    assert by_skill["Python"]["classification"] == "Strong Evidence"
    assert by_skill["Python"]["evidence_source"] == "work_experience"

    # 2. Standalone project (no work exp) & standalone certification -> Moderate Evidence (not Strong)
    assert by_skill["TypeScript"]["classification"] == "Moderate Evidence"
    assert by_skill["TypeScript"]["evidence_source"] == "project"
    assert by_skill["AWS"]["classification"] == "Moderate Evidence"
    assert by_skill["AWS"]["evidence_source"] == "certification"

    # 3. Corroborated across >= 2 practical sources (project + certification) -> Strong Evidence
    assert by_skill["Docker"]["classification"] == "Strong Evidence"

    # 4. Education coursework-only mention -> Limited Evidence (never promoted to Moderate)
    assert by_skill["Computer Vision"]["classification"] == "Limited Evidence"
    assert by_skill["Computer Vision"]["evidence_source"] == "education"

    # 5. Bare skills-list mention -> No Supporting Evidence Found
    assert by_skill["Kubernetes"]["classification"] == "No Supporting Evidence Found"

    # 6. Ambiguous short-alias guards: "Golang" matches Go, whereas "go through" / "R&D" do NOT match R
    assert by_skill["Go"]["classification"] == "Moderate Evidence"
    assert by_skill["R"]["classification"] == "No Supporting Evidence Found"


def test_jd_parser_preserves_raw_text_and_fallback_responsibilities() -> None:
    raw = (
        "Machine Learning Engineer\n"
        "Department: Applied AI\n"
        "Required:\n"
        "- 2+ years of experience in Python, PyTorch, Scikit-learn, and Natural Language Processing.\n"
        "- Bachelor's degree in Computer Science.\n"
        "Preferred:\n"
        "- FastAPI, Docker, PostgreSQL\n"
    )
    parsed = parse_job_description(raw)
    assert parsed["raw_text"] == raw
    assert len(parsed["responsibilities"]) >= 2
    assert any("PyTorch" in line for line in parsed["responsibilities"])


def test_se_excludes_unrelated_candidate_skills_from_job_score() -> None:
    web_dev_profile = parse_resume_text(
        "Web Dev\nweb@example.com\n"
        "Skills\nTypeScript, React, Node.js, PostgreSQL, Docker, Tailwind CSS\n"
        "Experience\nFull-Stack Engineer - CloudApps | 2022 - 2025\n"
        "- Built React and TypeScript web applications with Node.js and PostgreSQL.\n"
        "- Configured Docker containers and Tailwind CSS UI.\n"
        "Education\nB.Tech Software Engineering, Central University, 2022\n"
    )
    cand_skills = [s["canonical_name"] for s in web_dev_profile["skills"]]
    skills_eval = list(
        dict.fromkeys(["Python", "PyTorch", "Scikit-learn", "Natural Language Processing", "Docker"] + cand_skills)
    )
    unweighted = evaluate_skill_evidence(web_dev_profile, skills_eval)
    job_weighted = evaluate_skill_evidence(
        web_dev_profile,
        skills_eval,
        mandatory_skills=["Python", "PyTorch", "Scikit-learn", "Natural Language Processing"],
        preferred_skills=["Docker"],
    )
    assert 0.0 <= job_weighted["overall_se_score"] < unweighted["overall_se_score"] <= 100.0
    assert job_weighted["overall_se_score"] < 30.0


def test_entry_level_graduate_fairness_and_threshold_sweep() -> None:
    domain_expert_txt = (
        "Priya Menon\npriya@ml.com\nSkills\nPython, PyTorch, Scikit-learn, Natural Language Processing, FastAPI, Docker\n"
        "Experience\nML Engineer - DeepText | 2022 - 2025\n"
        "- Built PyTorch NLP models, Scikit-learn pipelines, and FastAPI Docker services in Python.\n"
        "Education\nB.Tech Computer Science, IIIT, 2022\n"
    )
    grad_txt = (
        "Maya Kapoor\nmaya@grad.edu\nSkills\nPython, PyTorch, Scikit-learn, FastAPI, Docker, Natural Language Processing\n"
        "Internships\nML Engineering Intern - VisionLab\n"
        "- Implemented Python FastAPI inference endpoints serving PyTorch NLP classifiers.\n"
        "Projects\nDocument RAG Engine\n"
        "- Built semantic search with Python, PyTorch, Scikit-learn, and Docker containers.\n"
        "Certifications\nDeep Learning Specialization\nAWS Cloud Practitioner\n"
        "Education\nB.Tech Computer Science, NIT, 2025\n"
    )
    unrelated_senior_txt = (
        "Arjun Mehta\narjun@ops.com\nSkills\nPython, SQL, Power BI, Tableau, Agile, Docker\n"
        "Experience\nOperations Manager - RetailGlobal | 2018 - 2025\n"
        "- Managed supply-chain inventory budgets and Power BI executive dashboards.\n"
        "- Coordinated vendor logistics and weekly Excel spreadsheet exports.\n"
        "Education\nMBA Operations, Business School, 2018\n"
    )

    expert_p = parse_resume_text(domain_expert_txt)
    grad_p = parse_resume_text(grad_txt)
    unrel_p = parse_resume_text(unrelated_senior_txt)

    # Grad without employment history has zero CO timeline penalty and includes internships/certs in AU
    grad_ev_dummy = {"skills_evidence": [{"skill_name": s["canonical_name"], "evidence_score": 70.0} for s in grad_p["skills"]]}
    grad_co, grad_co_meta = _compute_consistency_score(grad_p, grad_ev_dummy)
    grad_au, grad_au_meta = _compute_authenticity_signals(grad_p, grad_txt)
    assert grad_co_meta["timeline_integrity"] == 1.0
    assert grad_au_meta["structural_completeness"] == 1.0
    assert "does NOT verify" in grad_au_meta["limitations"]
    assert 0.0 <= grad_co <= 100.0 and 0.0 <= grad_au <= 100.0

    for min_exp in (0.0, 1.0, 2.0, 5.0):
        jd_raw = (
            "Applied ML Engineer\nDepartment: Applied AI\n"
            "Required:\n- Python, PyTorch, Scikit-learn, Natural Language Processing\n"
            "- Bachelor's degree in Computer Science\n"
            "Preferred:\n- FastAPI, Docker\n"
            + (f"- {int(min_exp)}+ years of relevant experience\n" if min_exp > 0 else "")
        )
        jd = parse_job_description(jd_raw)
        jd["min_experience_years"] = min_exp

        scores = {}
        for name, p, txt in [
            ("expert", expert_p, domain_expert_txt),
            ("grad", grad_p, grad_txt),
            ("unrelated", unrel_p, unrelated_senior_txt),
        ]:
            m = evaluate_candidate_job_match(p, txt, jd)
            sk_eval = list(dict.fromkeys(jd["mandatory_skills"] + jd["preferred_skills"] + [s["canonical_name"] for s in p["skills"]]))
            ev = evaluate_skill_evidence(
                p, sk_eval, mandatory_skills=jd["mandatory_skills"], preferred_skills=jd["preferred_skills"], optional_skills=jd["optional_skills"]
            )
            c = compute_ctfs_score(p, txt, m, ev)
            for k in ("jf_score", "se_score", "er_score", "co_score", "au_score", "total_ctfs"):
                assert 0.0 <= c[k] <= 100.0
            scores[name] = c

        assert scores["expert"]["total_ctfs"] > scores["grad"]["total_ctfs"] > scores["unrelated"]["total_ctfs"]
        assert scores["grad"]["er_score"] > scores["unrelated"]["er_score"]

    # Also verify a dated 6-month intern (0.5 yrs) does NOT beat a 3-yr domain expert at min_exp >= 2.0
    grad_dated_txt = grad_txt.replace("ML Engineering Intern - VisionLab", "ML Engineering Intern - VisionLab | Jan 2025 - Jun 2025")
    grad_dated_p = parse_resume_text(grad_dated_txt)
    jd2 = parse_job_description(
        "Applied ML Engineer\nDepartment: Applied AI\n"
        "Required:\n- 2+ years of relevant experience\n- Python, PyTorch, Scikit-learn, Natural Language Processing\n"
        "- Bachelor's degree in Computer Science\nPreferred:\n- FastAPI, Docker\n"
    )
    expert_ctfs = compute_ctfs_score(
        expert_p,
        domain_expert_txt,
        evaluate_candidate_job_match(expert_p, domain_expert_txt, jd2),
        evaluate_skill_evidence(expert_p, jd2["mandatory_skills"] + jd2["preferred_skills"], jd2["mandatory_skills"], jd2["preferred_skills"]),
    )["total_ctfs"]
    grad_dated_ctfs = compute_ctfs_score(
        grad_dated_p,
        grad_dated_txt,
        evaluate_candidate_job_match(grad_dated_p, grad_dated_txt, jd2),
        evaluate_skill_evidence(grad_dated_p, jd2["mandatory_skills"] + jd2["preferred_skills"], jd2["mandatory_skills"], jd2["preferred_skills"]),
    )["total_ctfs"]
    assert expert_ctfs > grad_dated_ctfs
