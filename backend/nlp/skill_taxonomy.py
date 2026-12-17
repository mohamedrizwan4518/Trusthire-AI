from dataclasses import dataclass
import re
from typing import Dict, List, Set, Tuple


@dataclass(frozen=True)
class SkillDefinition:
    canonical: str
    category: str  # programming_languages | frameworks | databases | tools | soft_skills | domain
    aliases: Tuple[str, ...]


SKILL_DEFINITIONS: List[SkillDefinition] = [
    # Programming Languages
    SkillDefinition("Python", "programming_languages", ("python", "python3", "py")),
    SkillDefinition("Java", "programming_languages", ("java",)),
    SkillDefinition("JavaScript", "programming_languages", ("javascript", "js", "es6")),
    SkillDefinition("TypeScript", "programming_languages", ("typescript", "ts")),
    SkillDefinition("C++", "programming_languages", ("c++", "cpp")),
    SkillDefinition("C#", "programming_languages", ("c#", "csharp")),
    SkillDefinition("Go", "programming_languages", ("golang", "go")),
    SkillDefinition("Rust", "programming_languages", ("rust",)),
    SkillDefinition("SQL", "programming_languages", ("sql", "tsql", "pl/sql")),
    SkillDefinition("R", "programming_languages", ("r language", "r programming")),
    SkillDefinition("Scala", "programming_languages", ("scala",)),
    SkillDefinition("Bash", "programming_languages", ("bash", "shell scripting")),
    # Frameworks & Libraries
    SkillDefinition("React", "frameworks", ("react", "reactjs", "react.js")),
    SkillDefinition("Next.js", "frameworks", ("next.js", "nextjs")),
    SkillDefinition("Angular", "frameworks", ("angular", "angularjs")),
    SkillDefinition("Vue.js", "frameworks", ("vue", "vue.js", "vuejs")),
    SkillDefinition("FastAPI", "frameworks", ("fastapi",)),
    SkillDefinition("Django", "frameworks", ("django",)),
    SkillDefinition("Flask", "frameworks", ("flask",)),
    SkillDefinition("Spring Boot", "frameworks", ("spring boot", "springboot", "spring")),
    SkillDefinition("Node.js", "frameworks", ("node.js", "nodejs")),
    SkillDefinition("Express", "frameworks", ("express", "expressjs", "express.js")),
    SkillDefinition("PyTorch", "frameworks", ("pytorch", "torch")),
    SkillDefinition("TensorFlow", "frameworks", ("tensorflow", "tf")),
    SkillDefinition("Keras", "frameworks", ("keras",)),
    SkillDefinition("Scikit-learn", "frameworks", ("scikit-learn", "sklearn", "scikit learn")),
    SkillDefinition("Pandas", "frameworks", ("pandas",)),
    SkillDefinition("NumPy", "frameworks", ("numpy",)),
    SkillDefinition("Hugging Face", "frameworks", ("huggingface", "hugging face", "transformers")),
    SkillDefinition("LangChain", "frameworks", ("langchain",)),
    SkillDefinition("spaCy", "frameworks", ("spacy",)),
    SkillDefinition("Sentence Transformers", "frameworks", ("sentence-transformers", "sentence transformers")),
    SkillDefinition("Tailwind CSS", "frameworks", ("tailwind", "tailwind css", "tailwindcss")),
    # Databases
    SkillDefinition("MySQL", "databases", ("mysql",)),
    SkillDefinition("PostgreSQL", "databases", ("postgresql", "postgres")),
    SkillDefinition("MongoDB", "databases", ("mongodb", "mongo")),
    SkillDefinition("Redis", "databases", ("redis",)),
    SkillDefinition("SQLite", "databases", ("sqlite",)),
    SkillDefinition("Elasticsearch", "databases", ("elasticsearch",)),
    SkillDefinition("DynamoDB", "databases", ("dynamodb",)),
    # Tools & Cloud
    SkillDefinition("Docker", "tools", ("docker",)),
    SkillDefinition("Kubernetes", "tools", ("kubernetes", "k8s")),
    SkillDefinition("Git", "tools", ("git", "github", "gitlab")),
    SkillDefinition("AWS", "tools", ("aws", "amazon web services")),
    SkillDefinition("Azure", "tools", ("azure", "microsoft azure")),
    SkillDefinition("GCP", "tools", ("gcp", "google cloud", "google cloud platform")),
    SkillDefinition("Linux", "tools", ("linux", "ubuntu")),
    SkillDefinition("Jenkins", "tools", ("jenkins",)),
    SkillDefinition("Terraform", "tools", ("terraform",)),
    SkillDefinition("CI/CD", "tools", ("ci/cd", "ci cd", "github actions")),
    SkillDefinition("Power BI", "tools", ("power bi", "powerbi")),
    SkillDefinition("Tableau", "tools", ("tableau",)),
    SkillDefinition("Apache Spark", "tools", ("spark", "apache spark", "pyspark")),
    SkillDefinition("Apache Kafka", "tools", ("kafka", "apache kafka")),
    SkillDefinition("MLflow", "tools", ("mlflow",)),
    SkillDefinition("OpenCV", "tools", ("opencv", "cv2")),
    # Domain / AI Concepts
    SkillDefinition("Machine Learning", "domain", ("machine learning", "ml")),
    SkillDefinition("Deep Learning", "domain", ("deep learning", "dl")),
    SkillDefinition("Natural Language Processing", "domain", ("natural language processing", "nlp")),
    SkillDefinition("Computer Vision", "domain", ("computer vision",)),
    SkillDefinition("Data Science", "domain", ("data science",)),
    SkillDefinition("Explainable AI", "domain", ("explainable ai", "xai")),
    SkillDefinition("Fairness in AI", "domain", ("fairness in ai", "algorithmic fairness", "fair ai")),
    SkillDefinition("REST API", "domain", ("rest api", "restful api", "rest apis", "restful")),
    SkillDefinition("Microservices", "domain", ("microservices", "microservice")),
    SkillDefinition("Cloud Computing", "domain", ("cloud computing", "cloud architecture")),
    SkillDefinition("DevOps", "domain", ("devops",)),
    SkillDefinition("Data Engineering", "domain", ("data engineering", "etl")),
    SkillDefinition("Cybersecurity", "domain", ("cybersecurity", "information security")),
    # Soft Skills
    SkillDefinition("Leadership", "soft_skills", ("leadership", "team lead")),
    SkillDefinition("Communication", "soft_skills", ("communication", "stakeholder communication")),
    SkillDefinition("Teamwork", "soft_skills", ("teamwork", "collaboration", "cross-functional")),
    SkillDefinition("Problem Solving", "soft_skills", ("problem solving", "problem-solving")),
    SkillDefinition("Agile", "soft_skills", ("agile", "scrum")),
    SkillDefinition("Mentoring", "soft_skills", ("mentoring", "mentorship")),
    SkillDefinition("Project Management", "soft_skills", ("project management",)),
]

CANONICAL_MAP: Dict[str, SkillDefinition] = {s.canonical.lower(): s for s in SKILL_DEFINITIONS}
ALIAS_TO_CANONICAL: Dict[str, SkillDefinition] = {}
for _s in SKILL_DEFINITIONS:
    ALIAS_TO_CANONICAL[_s.canonical.lower()] = _s
    for _alias in _s.aliases:
        ALIAS_TO_CANONICAL[_alias.lower()] = _s

# Pre-compiled patterns sorted longest-first to avoid partial overshadowing (e.g. C++ vs C, Spring Boot vs Spring)
_SORTED_ALIASES = sorted(ALIAS_TO_CANONICAL.keys(), key=len, reverse=True)
_ALIAS_PATTERNS: List[Tuple[re.Pattern, SkillDefinition]] = []
for _alias in _SORTED_ALIASES:
    # Careful boundary matching around symbols like c++ / c# / .js
    escaped = re.escape(_alias)
    pattern = re.compile(rf"(?<![a-zA-Z0-9_]){escaped}(?![a-zA-Z0-9_])", re.IGNORECASE)
    _ALIAS_PATTERNS.append((pattern, ALIAS_TO_CANONICAL[_alias]))


def extract_skills_from_text(text: str) -> List[Dict[str, str]]:
    """Extract canonicalized skills from arbitrary text without inventing missing items."""
    if not text or not text.strip():
        return []

    found: Dict[str, Dict[str, str]] = {}
    for pattern, skill_def in _ALIAS_PATTERNS:
        # Guard ultra-short ambiguous aliases like 'go' or 'py' unless exact case or clear context
        if skill_def.canonical == "Go" and not re.search(r"\b(Go|Golang)\b", text):
            continue
        if skill_def.canonical == "R" and not re.search(r"\bR\s+(language|programming|studio)\b", text, re.I):
            continue
        match = pattern.search(text)
        if match:
            key = skill_def.canonical
            if key not in found:
                found[key] = {
                    "canonical_name": skill_def.canonical,
                    "category": skill_def.category,
                    "raw_mention": match.group(0),
                }
    return list(found.values())


def normalize_skill_name(name: str) -> Tuple[str, str]:
    """Return (canonical_name, category) for a user/JD provided skill string."""
    cleaned = name.strip()
    lower = cleaned.lower()
    if lower in ALIAS_TO_CANONICAL:
        s = ALIAS_TO_CANONICAL[lower]
        return s.canonical, s.category
    return cleaned, "technical"


def get_all_canonical_skills() -> List[SkillDefinition]:
    return list(SKILL_DEFINITIONS)
