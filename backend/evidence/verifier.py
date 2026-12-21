import re
from typing import Any, Dict, List, Set, Tuple

from backend.ai.embeddings import compute_pairwise_semantic_similarity
from backend.nlp.skill_taxonomy import ALIAS_TO_CANONICAL

EVIDENCE_SOURCE_WEIGHTS = {
    "work_experience": 1.00,
    "internship": 0.84,
    "project": 0.74,
    "certification": 0.66,
    "education": 0.45,
}

PRACTICAL_SOURCES = {"work_experience", "internship", "project", "certification"}

ACTION_CONTEXT_RE = re.compile(
    r"\b(built|developed|designed|deployed|implemented|trained|architected|maintained|"
    r"managed|engineered|created|tested|evaluated|configured|automated|integrated|"
    r"analyzed|programmed|led|optimized)\b",
    re.IGNORECASE,
)

ASSESSMENT_LABEL = "Resume-Based Evidence Assessment"
EVIDENCE_LIMITATION_NOTE = (
    "Resume-Based Evidence Assessment checks internal supporting context within the "
    "uploaded resume only. It does NOT independently verify external employment, "
    "certificates, or true human competence, and missing evidence does not prove lack of ability."
)


def _aliases_for_skill(canonical_skill: str) -> List[str]:
    aliases = [canonical_skill.lower()]
    for alias, sdef in ALIAS_TO_CANONICAL.items():
        if sdef.canonical.lower() == canonical_skill.lower() and alias not in aliases:
            aliases.append(alias)
    return aliases


def _matches_skill_alias(skill_name: str, snippet: str, pattern: re.Pattern[str]) -> bool:
    """Match skill aliases with safeguards for ultra-short ambiguous tokens like Go and R."""
    canon_lower = skill_name.strip().lower()
    if canon_lower == "go":
        return bool(re.search(r"\b(Go|Golang)\b", snippet))
    if canon_lower == "r":
        return bool(re.search(r"\bR\s+(language|programming|studio)\b", snippet, re.IGNORECASE))
    return bool(pattern.search(snippet))


def _collect_evidence_candidates(candidate_profile: Dict[str, Any]) -> List[Tuple[str, str]]:
    """Collect deduplicated (evidence_source, snippet) pairs strictly from verifiable sections."""
    sources: List[Tuple[str, str]] = []
    seen_texts: Set[str] = set()

    def _add(src_type: str, text: str) -> None:
        cleaned = " ".join(text.split()).strip()
        if not cleaned:
            return
        norm = cleaned.lower()
        if norm in seen_texts:
            return
        seen_texts.add(norm)
        sources.append((src_type, cleaned))

    for exp in candidate_profile.get("experience", []):
        text = " ".join(
            [
                str(exp.get("job_title") or ""),
                str(exp.get("company") or ""),
                " ".join(exp.get("responsibilities") or []),
                str(exp.get("raw") or ""),
            ]
        )
        _add("work_experience", text)

    for proj in candidate_profile.get("projects", []):
        text = f"{proj.get('title', '')}: {proj.get('description', '')}".strip(": ")
        _add("project", text)

    for intern in candidate_profile.get("internships", []):
        text = f"{intern.get('title', '')} {intern.get('description', '')}"
        _add("internship", text)

    for cert in candidate_profile.get("certifications", []):
        text = cert.get("name", "") if isinstance(cert, dict) else str(cert)
        _add("certification", text)

    for edu in candidate_profile.get("education", []):
        text = edu.get("raw", "") or " ".join(
            str(v) for v in [edu.get("degree"), edu.get("institution")] if v
        )
        _add("education", text)

    return sources


def _compute_snippet_relevance(
    skill_name: str,
    src_type: str,
    snippet: str,
    direct_hit: bool,
    sem_sim: float,
) -> float:
    """Compute bounded [0.0, 1.0] quality/relevance using semantic richness, specificity, and action context."""
    if direct_hit:
        sem_richness = min(1.0, sem_sim * 1.35)
        word_cnt = len(snippet.split())
        if src_type == "certification":
            # Certificate titles are naturally concise (3-6 words)
            specificity = min(1.0, max(0.70, word_cnt / 6.0))
        else:
            specificity = min(1.0, word_cnt / 12.0)
        has_action = 1.0 if ACTION_CONTEXT_RE.search(snippet) else 0.0
        return min(1.0, 0.62 + 0.16 * sem_richness + 0.14 * specificity + 0.08 * has_action)

    # Indirect semantic context without explicit skill token stays below direct-hit strength
    return min(0.55, sem_sim * 0.80)


def _classify_evidence(
    score: float,
    best_source: str,
    practical_sources_count: int,
    has_direct_hit: bool,
) -> str:
    if score < 20.0:
        return "No Supporting Evidence Found"
    # Coursework-only mentions or indirect semantic-only hints outside applied work stay Limited Evidence
    if score < 50.0 or (best_source == "education" and practical_sources_count == 0):
        return "Limited Evidence"
    if not has_direct_hit and best_source not in ("work_experience", "internship"):
        return "Limited Evidence"
    # Strong Evidence requires applied work/internship with high score, OR corroborated multi-practical evidence
    if score >= 75.0 and has_direct_hit and (
        best_source in ("work_experience", "internship") or practical_sources_count >= 2
    ):
        return "Strong Evidence"
    return "Moderate Evidence"


def classify_job_relevance_tier(
    skill_name: str,
    mandatory_skills: List[str] | None = None,
    preferred_skills: List[str] | None = None,
    optional_skills: List[str] | None = None,
) -> str:
    """Classify a skill's requirement tier relative to a target job using the same hierarchy as SE weighting."""
    mand_set = {s.lower() for s in (mandatory_skills or [])}
    pref_set = {s.lower() for s in (preferred_skills or []) if s.lower() not in mand_set}
    opt_set = {
        s.lower()
        for s in (optional_skills or [])
        if s.lower() not in mand_set and s.lower() not in pref_set
    }
    if not (mand_set or pref_set or opt_set):
        return "evaluated"
    sk_lower = skill_name.lower()
    if sk_lower in mand_set:
        return "mandatory"
    if sk_lower in pref_set:
        return "preferred"
    if sk_lower in opt_set:
        return "optional"
    return "candidate_extra"


def compute_weighted_se_score(
    per_skill_results: List[Dict[str, Any]],
    mandatory_skills: List[str] | None = None,
    preferred_skills: List[str] | None = None,
    optional_skills: List[str] | None = None,
) -> float:
    """Compute bounded [0, 100] SE weighted against job requirements when provided."""
    if not per_skill_results:
        return 0.0

    mand_set = {s.lower() for s in (mandatory_skills or [])}
    pref_set = {s.lower() for s in (preferred_skills or []) if s.lower() not in mand_set}
    opt_set = {
        s.lower()
        for s in (optional_skills or [])
        if s.lower() not in mand_set and s.lower() not in pref_set
    }
    if not (mand_set or pref_set or opt_set):
        return round(sum(r["evidence_score"] for r in per_skill_results) / len(per_skill_results), 2)

    mand_scores = [r["evidence_score"] for r in per_skill_results if r["skill_name"].lower() in mand_set]
    pref_scores = [r["evidence_score"] for r in per_skill_results if r["skill_name"].lower() in pref_set]
    opt_scores = [r["evidence_score"] for r in per_skill_results if r["skill_name"].lower() in opt_set]
    w_m = 0.75 if mand_scores else 0.0
    w_p = 0.20 if pref_scores else 0.0
    w_o = 0.05 if opt_scores else 0.0
    w_sum = w_m + w_p + w_o
    if w_sum <= 0:
        return round(sum(r["evidence_score"] for r in per_skill_results) / len(per_skill_results), 2)

    mand_avg = (sum(mand_scores) / len(mand_scores)) if mand_scores else 0.0
    pref_avg = (sum(pref_scores) / len(pref_scores)) if pref_scores else 0.0
    opt_avg = (sum(opt_scores) / len(opt_scores)) if opt_scores else 0.0
    return round((w_m * mand_avg + w_p * pref_avg + w_o * opt_avg) / w_sum, 2)


def evaluate_skill_evidence(
    candidate_profile: Dict[str, Any],
    skills_to_evaluate: List[str],
    mandatory_skills: List[str] | None = None,
    preferred_skills: List[str] | None = None,
    optional_skills: List[str] | None = None,
) -> Dict[str, Any]:
    """Identify, score, and classify resume-based supporting evidence for each claimed/required skill."""
    evidence_pool = _collect_evidence_candidates(candidate_profile)
    per_skill_results: List[Dict[str, Any]] = []

    for skill_name in dict.fromkeys(skills_to_evaluate):
        aliases = _aliases_for_skill(skill_name)
        pattern = re.compile(
            r"(?<![a-zA-Z0-9_])(" + "|".join(re.escape(a) for a in aliases) + r")(?![a-zA-Z0-9_])",
            re.IGNORECASE,
        )

        best_source = "none"
        best_snippet = ""
        best_relevance = 0.0
        best_weighted = 0.0
        has_direct_hit = False
        distinct_matching_sources: Set[str] = set()
        distinct_practical_sources: Set[str] = set()

        for src_type, snippet in evidence_pool:
            direct_hit = _matches_skill_alias(skill_name, snippet, pattern)
            sem_sim, _ = compute_pairwise_semantic_similarity(skill_name, snippet)

            if not direct_hit and sem_sim < 0.48:
                continue

            relevance = _compute_snippet_relevance(skill_name, src_type, snippet, direct_hit, sem_sim)
            distinct_matching_sources.add(src_type)
            if src_type in PRACTICAL_SOURCES:
                distinct_practical_sources.add(src_type)
            if direct_hit:
                has_direct_hit = True

            src_weight = EVIDENCE_SOURCE_WEIGHTS.get(src_type, 0.5)
            weighted = src_weight * relevance

            if weighted > best_weighted:
                best_weighted = weighted
                best_source = src_type
                best_snippet = snippet[:300]
                best_relevance = relevance

        # Corroboration bonus: higher when corroborated across >= 2 practical/applied sections
        if len(distinct_practical_sources) >= 2:
            corroboration_bonus = 0.10
        elif len(distinct_matching_sources) >= 2:
            corroboration_bonus = 0.03
        else:
            corroboration_bonus = 0.0

        evidence_score = round(min(100.0, (best_weighted + corroboration_bonus) * 100.0), 2)
        classification = _classify_evidence(
            evidence_score,
            best_source=best_source,
            practical_sources_count=len(distinct_practical_sources),
            has_direct_hit=has_direct_hit,
        )

        if classification == "No Supporting Evidence Found":
            explanation = (
                f"No supporting context for '{skill_name}' was located in work experience, "
                "projects, internships, certifications, or education sections."
            )
            best_snippet = "No supporting snippet found in documented evidence sections."
        else:
            explanation = (
                f"{classification}: '{skill_name}' is supported in {best_source.replace('_', ' ')} "
                f"(relevance {best_relevance:.2f}, {len(distinct_matching_sources)} source type(s), "
                f"direct_match={has_direct_hit})."
            )

        req_tier = classify_job_relevance_tier(
            skill_name,
            mandatory_skills=mandatory_skills,
            preferred_skills=preferred_skills,
            optional_skills=optional_skills,
        )

        per_skill_results.append(
            {
                "skill_name": skill_name,
                "job_relevance_tier": req_tier,
                "evidence_source": best_source,
                "snippet": best_snippet,
                "relevance_score": round(best_relevance, 3),
                "evidence_score": evidence_score,
                "classification": classification,
                "explanation": explanation,
                "assessment_label": ASSESSMENT_LABEL,
            }
        )

    overall_se = compute_weighted_se_score(
        per_skill_results,
        mandatory_skills=mandatory_skills,
        preferred_skills=preferred_skills,
        optional_skills=optional_skills,
    )

    counts = {
        "Strong Evidence": sum(1 for r in per_skill_results if r["classification"] == "Strong Evidence"),
        "Moderate Evidence": sum(1 for r in per_skill_results if r["classification"] == "Moderate Evidence"),
        "Limited Evidence": sum(1 for r in per_skill_results if r["classification"] == "Limited Evidence"),
        "No Supporting Evidence Found": sum(
            1 for r in per_skill_results if r["classification"] == "No Supporting Evidence Found"
        ),
    }

    return {
        "overall_se_score": overall_se,
        "assessment_label": ASSESSMENT_LABEL,
        "limitations": EVIDENCE_LIMITATION_NOTE,
        "summary_counts": counts,
        "skills_evidence": per_skill_results,
    }
