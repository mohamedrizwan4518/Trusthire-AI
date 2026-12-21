import logging
import re
from typing import Any, Dict, List, Optional, Tuple

try:
    import spacy
except ImportError:
    spacy = None  # type: ignore

from backend.config import get_settings
from backend.nlp.skill_taxonomy import extract_skills_from_text

logger = logging.getLogger(__name__)

_nlp_model = None


def get_spacy_nlp():
    global _nlp_model
    if spacy is None:
        return None
    if _nlp_model is None:
        settings = get_settings()
        try:
            _nlp_model = spacy.load(settings.SPACY_MODEL_NAME)
        except Exception:
            logger.info("spaCy model '%s' not found; using blank English pipeline.", settings.SPACY_MODEL_NAME)
            _nlp_model = spacy.blank("en")
    return _nlp_model


EMAIL_RE = re.compile(r"\b[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}\b")
PHONE_RE = re.compile(r"(?:\+?\d{1,3}[\s.-]?)?(?:\(?\d{3}\)?[\s.-]?)?\d{3}[\s.-]?\d{4,6}\b")
YEAR_RE = re.compile(r"\b(19\d{2}|20[0-3]\d)\b")
DURATION_RANGE_RE = re.compile(
    r"(?:(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\.?\s+)?(19\d{2}|20[0-3]\d)\s*[-–to]+\s*(?:(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\.?\s+)?(19\d{2}|20[0-3]\d|Present|Current|Now)",
    re.IGNORECASE,
)
EXPLICIT_YEARS_RE = re.compile(r"(\d+(?:\.\d+)?)\+?\s*(?:years?|yrs?)\s+(?:of\s+)?experience", re.IGNORECASE)

SECTION_ALIASES: Dict[str, Tuple[str, ...]] = {
    "summary": ("summary", "profile", "objective", "about me", "professional summary"),
    "education": ("education", "academic background", "academic qualifications", "qualifications"),
    "experience": ("experience", "work experience", "professional experience", "employment", "career history"),
    "internships": ("internship", "internships", "industrial training"),
    "projects": ("projects", "academic projects", "personal projects", "key projects"),
    "skills": ("skills", "technical skills", "core competencies", "technologies", "tech stack"),
    "certifications": ("certifications", "certificates", "licenses", "courses"),
    "achievements": ("achievements", "awards", "honors", "accomplishments", "publications"),
}


def _detect_section_header(line: str) -> Optional[str]:
    stripped = line.strip().strip(":").strip("-").strip("•").strip()
    if not stripped or len(stripped) > 48:
        return None
    lower = stripped.lower()
    for canonical, aliases in SECTION_ALIASES.items():
        if lower in aliases:
            return canonical
    return None


def segment_resume_sections(text: str) -> Dict[str, str]:
    """Split resume text into canonical sections while preserving full-text fallback."""
    sections: Dict[str, List[str]] = {"header": []}
    current_section = "header"

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        detected = _detect_section_header(line)
        if detected:
            current_section = detected
            sections.setdefault(current_section, [])
            continue
        sections.setdefault(current_section, []).append(line)

    return {k: "\n".join(v) for k, v in sections.items() if v}


def _extract_name(text: str, header_text: str) -> Optional[str]:
    lines = [ln.strip() for ln in (header_text or text).splitlines() if ln.strip()]
    for line in lines[:5]:
        # Skip lines that are clearly email, phone, URLs, or section titles
        if EMAIL_RE.search(line) or "http" in line.lower() or "linkedin" in line.lower() or "github" in line.lower():
            continue
        if _detect_section_header(line):
            continue
        cleaned = re.sub(r"[^a-zA-Z\s.'-]", "", line).strip()
        words = [w for w in cleaned.split() if len(w) > 1]
        if 2 <= len(words) <= 4 and all(w[0].isupper() for w in words[:2]):
            return " ".join(words)

    # Fallback via spaCy NER if statistical model is loaded
    nlp = get_spacy_nlp()
    if nlp is not None and nlp.has_pipe("ner"):
        doc = nlp("\n".join(lines[:6]))
        for ent in doc.ents:
            if ent.label_ == "PERSON" and 2 <= len(ent.text.split()) <= 4:
                return ent.text.strip()
    return None


def _parse_education(edu_text: str) -> List[Dict[str, Any]]:
    if not edu_text:
        return []
    entries: List[Dict[str, Any]] = []
    degree_kw = re.compile(
        r"\b(B\.?Tech|B\.?E\.?|B\.?Sc|B\.?S\.?|M\.?Tech|M\.?E\.?|M\.?Sc|M\.?S\.?|MBA|Ph\.?D|Bachelor|Master|Diploma)\b",
        re.IGNORECASE,
    )
    inst_kw = re.compile(r"\b(University|Institute|College|School|Academy|IIT|NIT|MIT)\b", re.IGNORECASE)

    for line in edu_text.splitlines():
        line = line.strip("•- ").strip()
        if not line:
            continue
        if degree_kw.search(line) or inst_kw.search(line):
            years = YEAR_RE.findall(line)
            deg_match = degree_kw.search(line)
            entries.append(
                {
                    "degree": deg_match.group(0) if deg_match else None,
                    "institution": line if inst_kw.search(line) else None,
                    "graduation_year": int(years[-1]) if years else None,
                    "raw": line,
                }
            )
        elif entries and YEAR_RE.search(line) and entries[-1]["graduation_year"] is None:
            entries[-1]["graduation_year"] = int(YEAR_RE.findall(line)[-1])
    return entries


def _estimate_duration_years(text_block: str) -> float:
    matches = DURATION_RANGE_RE.findall(text_block)
    if matches:
        total = 0.0
        for start_str, end_str in matches:
            try:
                start_y = int(start_str)
                end_y = 2026 if end_str.lower() in ("present", "current", "now") else int(end_str)
                if 1970 <= start_y <= end_y <= 2035:
                    total += max(0.5, float(end_y - start_y))
            except ValueError:
                continue
        if total > 0:
            return round(min(total, 45.0), 1)

    exp_match = EXPLICIT_YEARS_RE.search(text_block)
    if exp_match:
        return round(min(float(exp_match.group(1)), 45.0), 1)
    return 0.0


def _parse_experience_entries(exp_text: str) -> Tuple[List[Dict[str, Any]], float]:
    if not exp_text:
        return [], 0.0

    lines = [ln.strip() for ln in exp_text.splitlines() if ln.strip()]
    entries: List[Dict[str, Any]] = []
    current: Optional[Dict[str, Any]] = None

    for line in lines:
        is_bullet = line.startswith(("•", "-", "*"))
        has_date = bool(DURATION_RANGE_RE.search(line))
        has_pipe_or_dash = ("|" in line or " - " in line or " at " in line.lower()) and not is_bullet

        if not is_bullet and (has_date or has_pipe_or_dash or current is None):
            if current is not None:
                entries.append(current)
            parts = re.split(r"\s*[|–-]\s*", line, maxsplit=2)
            dur_match = DURATION_RANGE_RE.search(line)
            current = {
                "job_title": parts[0].strip() if parts else line,
                "company": parts[1].strip() if len(parts) > 1 and not DURATION_RANGE_RE.search(parts[1]) else None,
                "duration": dur_match.group(0) if dur_match else None,
                "responsibilities": [],
                "raw": line,
            }
        else:
            if current is None:
                current = {"job_title": None, "company": None, "duration": None, "responsibilities": [], "raw": line}
            current["responsibilities"].append(line.lstrip("•-* ").strip())

    if current is not None:
        entries.append(current)

    # Estimate work-experience duration strictly from non-internship roles inside the work section
    intern_token_re = re.compile(r"\bintern(?:ship)?s?\b", re.IGNORECASE)
    full_time_chunks = [
        " ".join([str(e.get("raw") or ""), " ".join(e.get("responsibilities") or [])])
        for e in entries
        if not (intern_token_re.search(e.get("job_title") or "") or intern_token_re.search(e.get("raw") or ""))
    ]
    years = _estimate_duration_years("\n".join(full_time_chunks))
    return entries, years


def _parse_internships(intern_text: str, exp_entries: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    internships: List[Dict[str, Any]] = []
    if intern_text:
        for line in intern_text.splitlines():
            clean = line.strip("•-* ").strip()
            if clean:
                internships.append({"title": clean, "description": clean})
    for entry in exp_entries:
        title = (entry.get("job_title") or "").lower()
        raw = (entry.get("raw") or "").lower()
        if "intern" in title or "intern" in raw:
            internships.append(
                {
                    "title": entry.get("job_title") or entry.get("raw"),
                    "company": entry.get("company"),
                    "duration": entry.get("duration"),
                    "description": " ".join(entry.get("responsibilities") or [entry.get("raw") or ""]),
                }
            )
    return internships


def _parse_projects(proj_text: str) -> List[Dict[str, Any]]:
    if not proj_text:
        return []
    projects: List[Dict[str, Any]] = []
    current: Optional[Dict[str, Any]] = None

    for line in proj_text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        is_bullet = stripped.startswith(("•", "-", "*"))
        if not is_bullet and len(stripped) <= 95:
            if current:
                current["technologies"] = [s["canonical_name"] for s in extract_skills_from_text(current["description"] + " " + current["title"])]
                projects.append(current)
            current = {"title": stripped.lstrip("•-* ").strip(), "description": "", "technologies": []}
        else:
            clean = stripped.lstrip("•-* ").strip()
            if current is None:
                current = {"title": clean[:60], "description": clean, "technologies": []}
            else:
                current["description"] = (current["description"] + " " + clean).strip()

    if current:
        current["technologies"] = [s["canonical_name"] for s in extract_skills_from_text(current["description"] + " " + current["title"])]
        projects.append(current)
    return projects


def _parse_list_items(section_text: str) -> List[str]:
    if not section_text:
        return []
    return [ln.strip("•-* ").strip() for ln in section_text.splitlines() if ln.strip("•-* ").strip()]


def parse_resume_text(text: str, used_ocr: bool = False) -> Dict[str, Any]:
    """Parse raw resume text into a transparent structured payload without inventing fields."""
    sections = segment_resume_sections(text)
    header_text = sections.get("header", "")

    email_match = EMAIL_RE.search(text)
    phone_match = PHONE_RE.search(text)
    full_name = _extract_name(text, header_text)

    education = _parse_education(sections.get("education", ""))
    # Estimate employment duration strictly from clearly identified work-experience sections;
    # never fall back to full resume text (which can misread education, project, or internship dates).
    experience, exp_years = _parse_experience_entries(sections.get("experience", ""))

    internships = _parse_internships(sections.get("internships", ""), experience)
    projects = _parse_projects(sections.get("projects", ""))
    certifications = [{"name": c} for c in _parse_list_items(sections.get("certifications", ""))]
    achievements = _parse_list_items(sections.get("achievements", ""))

    # Extract skills per section to track provenance cleanly
    skills_by_name: Dict[str, Dict[str, Any]] = {}
    for sec_name, sec_text in sections.items():
        for sk in extract_skills_from_text(sec_text):
            cname = sk["canonical_name"]
            if cname not in skills_by_name:
                skills_by_name[cname] = {
                    "canonical_name": cname,
                    "category": sk["category"],
                    "raw_mention": sk["raw_mention"],
                    "source_section": sec_name,
                    "confidence": 0.92 if sec_name == "skills" else 0.85,
                }

    categorized_skills: Dict[str, List[str]] = {
        "programming_languages": [],
        "frameworks": [],
        "databases": [],
        "tools": [],
        "soft_skills": [],
        "domain": [],
    }
    for sk in skills_by_name.values():
        cat = sk["category"] if sk["category"] in categorized_skills else "domain"
        categorized_skills[cat].append(sk["canonical_name"])

    # Transparent extraction confidence based on observed anchors (not guessed)
    anchors = [
        bool(full_name),
        bool(email_match),
        bool(education),
        bool(experience or projects or internships),
        bool(skills_by_name),
    ]
    base_conf = sum(1 for a in anchors if a) / len(anchors)
    if used_ocr:
        base_conf *= 0.90
    extraction_confidence = round(base_conf, 2)

    missing_fields: List[str] = []
    if not full_name:
        missing_fields.append("full_name")
    if not email_match:
        missing_fields.append("email")
    if not phone_match:
        missing_fields.append("phone")
    if not education:
        missing_fields.append("education")
    if not experience:
        missing_fields.append("experience")

    return {
        "personal_info": {
            "full_name": full_name,
            "email": email_match.group(0) if email_match else None,
            "phone": phone_match.group(0).strip() if phone_match else None,
        },
        "education": education,
        "experience": experience,
        "internships": internships,
        "projects": projects,
        "certifications": certifications,
        "achievements": achievements,
        "skills": list(skills_by_name.values()),
        "categorized_skills": categorized_skills,
        "total_experience_years": exp_years,
        "sections": sections,
        "extraction_confidence": extraction_confidence,
        "missing_fields": missing_fields,
    }
