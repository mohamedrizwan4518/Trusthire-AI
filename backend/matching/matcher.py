from typing import Any, Dict, List

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from backend.ai.embeddings import (
    compute_pairwise_semantic_similarity,
    compute_similarity_matrix,
)
from backend.nlp.skill_taxonomy import CANONICAL_MAP, extract_skills_from_text

# Related skill clusters for transparent partial-credit transferability
RELATED_SKILL_CLUSTERS = [
    {"PyTorch", "TensorFlow", "Keras", "Scikit-learn"},
    {"MySQL", "PostgreSQL", "SQLite", "SQL"},
    {"FastAPI", "Django", "Flask"},
    {"React", "Next.js", "Angular", "Vue.js", "TypeScript", "JavaScript"},
    {"AWS", "Azure", "GCP", "Cloud Computing"},
    {"Docker", "Kubernetes", "DevOps", "CI/CD"},
    {"Machine Learning", "Deep Learning", "Natural Language Processing", "Data Science"},
    {"Spark", "Apache Spark", "Apache Kafka", "Data Engineering"},
]


def _compute_tfidf_weighted_score(resume_text: str, job_data: Dict[str, Any]) -> float:
    """Compute TF-IDF cosine similarity giving higher weight to mandatory/preferred JD requirements."""
    if not resume_text.strip():
        return 0.0

    # Construct requirement-weighted JD representation (not every word treated equally)
    mand_str = " ".join(job_data.get("mandatory_skills", []))
    pref_str = " ".join(job_data.get("preferred_skills", []))
    resp_str = " ".join(job_data.get("responsibilities", []))
    weighted_jd = " ".join(
        [
            mand_str,
            mand_str,
            mand_str,  # 3x mandatory emphasis
            pref_str,
            pref_str,  # 2x preferred emphasis
            resp_str,
            job_data.get("raw_text", ""),
        ]
    ).strip()

    if not weighted_jd:
        return 0.0

    try:
        vec = TfidfVectorizer(ngram_range=(1, 2), stop_words="english")
        mat = vec.fit_transform([resume_text, weighted_jd])
        sim = float(cosine_similarity(mat[0:1], mat[1:2])[0][0])
        return round(max(0.0, min(100.0, sim * 100.0)), 2)
    except ValueError:
        return 0.0


def _find_related_skill(missing_skill: str, candidate_skills: List[str]) -> Dict[str, Any] | None:
    if not candidate_skills:
        return None
    for cluster in RELATED_SKILL_CLUSTERS:
        if missing_skill in cluster:
            for cs in candidate_skills:
                if cs in cluster and cs != missing_skill:
                    return {
                        "required_skill": missing_skill,
                        "candidate_skill": cs,
                        "similarity": 0.78,
                        "basis": "domain_cluster",
                    }
    # Fallback to embedding/char-ngram similarity between skill names
    mat = compute_similarity_matrix([missing_skill], candidate_skills)
    best_idx = int(mat[0].argmax())
    best_sim = float(mat[0][best_idx])
    if best_sim >= 0.60:
        return {
            "required_skill": missing_skill,
            "candidate_skill": candidate_skills[best_idx],
            "similarity": round(best_sim, 2),
            "basis": "semantic_similarity",
        }
    return None


def _compute_experience_relevance(
    candidate_years: float,
    candidate_exp_text: str,
    min_years: float,
    jd_responsibilities_text: str,
    embedding_backend_out: List[str],
    exp_domain_skill_ratio: float | None = None,
    practical_equiv_years: float = 0.0,
) -> float:
    if not candidate_exp_text.strip():
        return 0.0

    effective_years = candidate_years + (practical_equiv_years if candidate_years < max(1.0, min_years) else 0.0)
    if min_years <= 0:
        duration_score = 1.0 if effective_years > 0 or candidate_exp_text.strip() else 0.5
    else:
        duration_score = min(1.0, effective_years / min_years)

    if jd_responsibilities_text.strip():
        sem, backend = compute_pairwise_semantic_similarity(candidate_exp_text, jd_responsibilities_text)
        embedding_backend_out.append(backend)
    else:
        sem = 0.0

    sem_alignment = min(1.0, sem * 1.40)
    if exp_domain_skill_ratio is not None:
        domain_relevance = 0.60 * sem_alignment + 0.40 * max(0.0, min(1.0, exp_domain_skill_ratio))
    else:
        domain_relevance = sem_alignment

    # Gate duration credit by domain relevance so unrelated tenure never yields free ER points
    rel = domain_relevance * (0.45 + 0.55 * duration_score)
    return round(max(0.0, min(100.0, rel * 100.0)), 2)


def _compute_education_relevance(
    candidate_education: List[Dict[str, Any]],
    jd_education_reqs: List[str],
) -> float:
    if not jd_education_reqs:
        return 100.0 if candidate_education else 75.0
    if not candidate_education:
        return 0.0

    cand_edu_text = " ".join(
        " ".join(str(v) for v in [e.get("degree", ""), e.get("institution", ""), e.get("raw", "")] if v)
        for e in candidate_education
    ).lower()
    jd_edu_text = " ".join(jd_education_reqs).lower()

    degree_hierarchy = [
        (["phd", "ph.d", "doctorate"], 3),
        (["master", "m.tech", "m.sc", "m.s", "mba", "m.e"], 2),
        (["bachelor", "b.tech", "b.sc", "b.s", "b.e"], 1),
        (["diploma"], 0.6),
    ]

    cand_level = 0.0
    for tokens, lvl in degree_hierarchy:
        if any(t in cand_edu_text for t in tokens):
            cand_level = max(cand_level, float(lvl))

    req_level = 1.0
    for tokens, lvl in degree_hierarchy:
        if any(t in jd_edu_text for t in tokens):
            req_level = max(req_level, float(lvl))

    level_ratio = min(1.0, cand_level / req_level) if cand_level > 0 else 0.35
    sim, _ = compute_pairwise_semantic_similarity(cand_edu_text, jd_edu_text)
    score = 0.65 * level_ratio + 0.35 * min(1.0, sim * 1.4)
    return round(max(0.0, min(100.0, score * 100.0)), 2)


def evaluate_candidate_job_match(
    candidate_profile: Dict[str, Any],
    resume_text: str,
    job_data: Dict[str, Any],
) -> Dict[str, Any]:
    """Run multi-method matching (Keyword, TF-IDF, Semantic, Hybrid) with documented weights."""
    cand_skills_raw = candidate_profile.get("skills", [])
    cand_skills = [
        s["canonical_name"] if isinstance(s, dict) else str(s)
        for s in cand_skills_raw
    ]
    cand_skill_set = {s.lower(): s for s in cand_skills}

    mandatory = job_data.get("mandatory_skills", [])
    preferred = job_data.get("preferred_skills", [])
    optional = job_data.get("optional_skills", [])

    matched_skills: List[str] = []
    missing_skills: List[str] = []
    related_skills: List[Dict[str, Any]] = []

    def _eval_tier(req_skills: List[str], tier_name: str) -> float:
        if not req_skills:
            return 100.0
        total_pts = 0.0
        for req in req_skills:
            if req.lower() in cand_skill_set:
                matched_skills.append(req)
                total_pts += 1.0
            else:
                rel = _find_related_skill(req, cand_skills)
                if rel:
                    rel["tier"] = tier_name
                    related_skills.append(rel)
                    total_pts += 0.5  # Transparent partial credit for related skills
                else:
                    missing_skills.append(req)
        return round((total_pts / len(req_skills)) * 100.0, 2)

    mandatory_match = _eval_tier(mandatory, "mandatory")
    preferred_match = _eval_tier(preferred, "preferred")
    optional_match = _eval_tier(optional, "optional")

    # Requirement-level weighted skill coverage (strengthened mandatory influence inside JF)
    w_m = 0.78 if mandatory else 0.0
    w_p = 0.17 if preferred else 0.0
    w_o = 0.05 if optional else 0.0
    w_sum = w_m + w_p + w_o
    if w_sum > 0:
        req_skill_score = (w_m * mandatory_match + w_p * preferred_match + w_o * optional_match) / w_sum
    else:
        req_skill_score = 50.0

    # Pure keyword match (exact overlap without related-skill credit)
    all_req = mandatory + preferred + optional
    if all_req:
        exact_hits = sum(1 for r in all_req if r.lower() in cand_skill_set)
        keyword_score = round((exact_hits / len(all_req)) * 100.0, 2)
    else:
        keyword_score = 0.0

    tfidf_score = _compute_tfidf_weighted_score(resume_text, job_data)

    # Dense semantic similarity between resume and JD responsibilities + requirements
    jd_semantic_text = "\n".join(
        [
            job_data.get("title", ""),
            "Mandatory: " + ", ".join(mandatory),
            "Preferred: " + ", ".join(preferred),
            "Responsibilities: " + " ".join(job_data.get("responsibilities", [])),
            job_data.get("raw_text", ""),
        ]
    )
    sem_raw, emb_backend = compute_pairwise_semantic_similarity(resume_text, jd_semantic_text)
    semantic_score = round(sem_raw * 100.0, 2)

    # Experience relevance (includes work experience, internships, and practical projects)
    exp_sections = [
        " ".join(
            [
                str(e.get("job_title") or ""),
                str(e.get("company") or ""),
                " ".join(e.get("responsibilities") or []),
            ]
        )
        for e in candidate_profile.get("experience", [])
    ]
    intern_sections = [
        " ".join(
            [
                str(i.get("title") or ""),
                str(i.get("company") or ""),
                str(i.get("description") or ""),
                " ".join(i.get("responsibilities") or []) if isinstance(i.get("responsibilities"), list) else "",
            ]
        )
        for i in candidate_profile.get("internships", [])
    ]
    proj_sections = [
        f"{p.get('title', '')} {p.get('description', '')}"
        for p in candidate_profile.get("projects", [])
    ]
    cand_exp_text = " ".join(exp_sections + intern_sections + proj_sections).strip()

    # Measure domain-skill alignment strictly inside documented experience, internships, and projects
    exp_skills_lower = {sk["canonical_name"].lower() for sk in extract_skills_from_text(cand_exp_text)}
    mand_exp_ratio = (
        sum(1 for sk in mandatory if sk.lower() in exp_skills_lower) / len(mandatory)
        if mandatory
        else 1.0
    )
    pref_exp_ratio = (
        sum(1 for sk in preferred if sk.lower() in exp_skills_lower) / len(preferred)
        if preferred
        else mand_exp_ratio
    )
    if mandatory or preferred:
        exp_domain_skill_ratio = (0.78 * mand_exp_ratio + 0.22 * pref_exp_ratio) if mandatory else pref_exp_ratio
    else:
        exp_domain_skill_ratio = None

    practical_equiv_years = min(
        0.50,
        0.35 * len([i for i in intern_sections if i.strip()])
        + 0.20 * len([p for p in proj_sections if p.strip()]),
    )

    jd_resp_text = " ".join(job_data.get("responsibilities", [])) or job_data.get("raw_text", "")
    if not jd_resp_text.strip():
        jd_resp_text = f"{job_data.get('title', '')} {' '.join(mandatory)} {' '.join(preferred)}".strip()
    backend_tracker: List[str] = [emb_backend]
    exp_relevance = _compute_experience_relevance(
        float(candidate_profile.get("total_experience_years", 0.0) or 0.0),
        cand_exp_text,
        float(job_data.get("min_experience_years", 0.0) or 0.0),
        jd_resp_text,
        backend_tracker,
        exp_domain_skill_ratio=exp_domain_skill_ratio,
        practical_equiv_years=practical_equiv_years,
    )

    edu_relevance = _compute_education_relevance(
        candidate_profile.get("education", []),
        job_data.get("education_requirements", []),
    )

    # Renormalized Job Fit weights excluding Experience Relevance (ER),
    # because ER is scored independently as its own 20% pillar inside CTFS.
    overall_job_fit = round(
        0.55 * req_skill_score
        + 0.29 * semantic_score
        + 0.10 * tfidf_score
        + 0.06 * edu_relevance,
        2,
    )

    return {
        "overall_job_fit": overall_job_fit,
        "semantic_similarity": semantic_score,
        "tfidf_similarity": tfidf_score,
        "keyword_score": keyword_score,
        "mandatory_skill_match": mandatory_match,
        "preferred_skill_match": preferred_match,
        "experience_relevance": exp_relevance,
        "education_relevance": edu_relevance,
        "matched_skills": list(dict.fromkeys(matched_skills)),
        "missing_skills": list(dict.fromkeys(missing_skills)),
        "related_skills": related_skills,
        "score_explanation": {
            "embedding_backend": emb_backend,
            "weights": {
                "requirement_skill_match": 0.55,
                "semantic_similarity": 0.29,
                "tfidf_similarity": 0.10,
                "education_relevance": 0.06,
            },
            "components": {
                "requirement_skill_match": round(req_skill_score, 2),
                "semantic_similarity": semantic_score,
                "tfidf_similarity": tfidf_score,
                "education_relevance": edu_relevance,
            },
            "experience_relevance_separate": exp_relevance,
            "note": (
                "Cosine similarity measures textual/semantic proximity in vector space; "
                "it is NOT a probability of employment success. Experience Relevance (ER) is "
                "computed independently as a dedicated 20% CTFS pillar to avoid double-counting."
            ),
        },
    }
