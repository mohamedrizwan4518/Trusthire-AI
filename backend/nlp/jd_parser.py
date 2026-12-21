import re
from typing import Any, Dict, List, Optional

from backend.nlp.skill_taxonomy import extract_skills_from_text, normalize_skill_name

MIN_EXP_RE = re.compile(r"(\d+(?:\.\d+)?)\+?\s*(?:to\s*\d+\s*)?(?:years?|yrs?)\s+(?:of\s+)?(?:relevant\s+)?experience", re.IGNORECASE)
DEGREE_REQ_RE = re.compile(
    r"\b(B\.?Tech|B\.?E\.?|B\.?Sc|B\.?S\.?|M\.?Tech|M\.?Sc|M\.?S\.?|Bachelor(?:'s)?|Master(?:'s)?|Ph\.?D|Computer Science|Engineering|Data Science|Mathematics)\b",
    re.IGNORECASE,
)

JD_SECTION_MARKERS = {
    "mandatory": ("required", "requirements", "must have", "mandatory", "minimum qualifications", "essential"),
    "preferred": ("preferred", "nice to have", "desired", "good to have", "bonus"),
    "optional": ("optional", "plus", "additional"),
    "responsibilities": ("responsibilities", "what you will do", "key responsibilities", "role overview", "duties"),
}


def _classify_jd_line(line: str, current_bucket: str) -> str:
    lower = line.strip().lower().rstrip(":")
    for bucket, markers in JD_SECTION_MARKERS.items():
        if any(m == lower or lower.startswith(m + ":") or (len(lower) < 40 and m in lower) for m in markers):
            return bucket
    return current_bucket


def parse_job_description(
    raw_text: str,
    title_override: Optional[str] = None,
    department_override: Optional[str] = None,
) -> Dict[str, Any]:
    """Extract weighted job requirements and categorize skills into Mandatory/Preferred/Optional."""
    lines = [ln.strip() for ln in raw_text.splitlines() if ln.strip()]

    title = title_override
    if not title and lines:
        first = lines[0].strip("•-* ").strip()
        if len(first) <= 90 and not first.lower().startswith(("about ", "we are")):
            title = re.sub(r"^(job\s*title|role|position)\s*:\s*", "", first, flags=re.IGNORECASE).strip()
    if not title:
        title = "Untitled Role"

    department = department_override
    if not department:
        for ln in lines[:6]:
            dept_match = re.match(r"^(?:department|team)\s*:\s*(.+)$", ln, re.IGNORECASE)
            if dept_match:
                department = dept_match.group(1).strip()
                break

    buckets: Dict[str, List[str]] = {
        "mandatory": [],
        "preferred": [],
        "optional": [],
        "responsibilities": [],
        "general": [],
    }
    current_bucket = "general"
    for ln in lines:
        new_bucket = _classify_jd_line(ln, current_bucket)
        if new_bucket != current_bucket:
            current_bucket = new_bucket
            continue
        buckets[current_bucket].append(ln.lstrip("•-* ").strip())

    mandatory_text = "\n".join(buckets["mandatory"] + buckets["responsibilities"] + buckets["general"])
    preferred_text = "\n".join(buckets["preferred"])
    optional_text = "\n".join(buckets["optional"])

    mand_skills_raw = extract_skills_from_text("\n".join(buckets["mandatory"]))
    if not mand_skills_raw:
        # If no explicit "Required" header existed, extract core skills from responsibilities/general
        mand_skills_raw = extract_skills_from_text(mandatory_text)

    mandatory_skills: List[str] = []
    preferred_skills: List[str] = []
    optional_skills: List[str] = []
    seen = set()

    for sk in mand_skills_raw:
        name = sk["canonical_name"]
        if sk["category"] == "soft_skills" and not buckets["mandatory"]:
            # Keep soft skills in optional unless explicitly placed under mandatory
            if name not in seen:
                optional_skills.append(name)
                seen.add(name)
            continue
        if name not in seen:
            mandatory_skills.append(name)
            seen.add(name)

    for sk in extract_skills_from_text(preferred_text):
        name = sk["canonical_name"]
        if name not in seen:
            preferred_skills.append(name)
            seen.add(name)

    for sk in extract_skills_from_text(optional_text + "\n" + "\n".join(buckets["general"])):
        name = sk["canonical_name"]
        if name not in seen:
            if sk["category"] == "soft_skills" or optional_text:
                optional_skills.append(name)
            else:
                preferred_skills.append(name)
            seen.add(name)

    exp_match = MIN_EXP_RE.search(raw_text)
    min_exp = float(exp_match.group(1)) if exp_match else 0.0

    edu_reqs = list(dict.fromkeys(m.group(0) for m in DEGREE_REQ_RE.finditer(raw_text)))
    tech_quals = [ln for ln in buckets["mandatory"] if len(ln) > 10][:10]

    extracted_responsibilities = list(buckets["responsibilities"])
    if not extracted_responsibilities:
        # Fallback when JD omits an explicit "Responsibilities:" header:
        # exclude title/department header lines and extract substantive duty/qualification statements
        fallback_candidates = buckets["general"] + buckets["mandatory"] + buckets["preferred"]
        for ln in fallback_candidates:
            cleaned = ln.strip()
            if (
                len(cleaned) >= 12
                and cleaned.lower() != title.lower()
                and not re.match(r"^(?:department|team|job\s*title|role|position)\s*:", cleaned, re.IGNORECASE)
                and cleaned not in extracted_responsibilities
            ):
                extracted_responsibilities.append(cleaned)

    return {
        "title": title,
        "department": department,
        "raw_text": raw_text,
        "mandatory_skills": mandatory_skills,
        "preferred_skills": preferred_skills,
        "optional_skills": optional_skills,
        "min_experience_years": min_exp,
        "education_requirements": edu_reqs,
        "responsibilities": extracted_responsibilities[:12],
        "technical_qualifications": tech_quals,
    }


def normalize_skill_list(skills: List[str]) -> List[str]:
    out: List[str] = []
    seen = set()
    for s in skills:
        if not s or not s.strip():
            continue
        canon, _ = normalize_skill_name(s)
        if canon not in seen:
            out.append(canon)
            seen.add(canon)
    return out
