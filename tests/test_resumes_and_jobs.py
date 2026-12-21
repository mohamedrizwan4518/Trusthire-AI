import io
from pathlib import Path

import docx
import fitz
from PIL import Image, ImageDraw
import pytest
from fastapi.testclient import TestClient

from backend.config import get_settings
from backend.database.base import Base
from backend.database.session import get_engine, reset_engine
from backend.main import create_app


def _make_text_pdf(text: str) -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((50, 60), text, fontsize=11)
    data = doc.tobytes()
    doc.close()
    return data


def _make_scanned_pdf(lines: list[str]) -> bytes:
    img = Image.new("RGB", (1000, 1200), color="white")
    draw = ImageDraw.Draw(img)
    y = 60
    for line in lines:
        draw.text((60, y), line, fill="black")
        y += 38
    img_buf = io.BytesIO()
    img.save(img_buf, format="PNG")

    doc = fitz.open()
    page = doc.new_page(width=595, height=842)
    page.insert_image(page.rect, stream=img_buf.getvalue())
    data = doc.tobytes()
    doc.close()
    return data


def _make_docx(paragraphs: list[str], table_rows: list[list[str]] | None = None) -> bytes:
    d = docx.Document()
    for p in paragraphs:
        d.add_paragraph(p)
    if table_rows:
        tbl = d.add_table(rows=len(table_rows), cols=len(table_rows[0]))
        for r_idx, row in enumerate(table_rows):
            for c_idx, val in enumerate(row):
                tbl.cell(r_idx, c_idx).text = val
    buf = io.BytesIO()
    d.save(buf)
    return buf.getvalue()


@pytest.fixture()
def auth_client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    db_file = tmp_path / "test_rj.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file}")
    monkeypatch.setenv("UPLOAD_DIR", str(tmp_path / "uploads"))
    get_settings.cache_clear()
    reset_engine()

    app = create_app()
    Base.metadata.create_all(bind=get_engine())

    with TestClient(app) as client:
        client.post(
            "/api/v1/auth/register",
            json={
                "email": "recruiter@trusthire.ai",
                "full_name": "Recruiter One",
                "password": "StrongPassword123!",
                "role": "recruiter",
            },
        )
        token = client.post(
            "/api/v1/auth/login",
            json={"email": "recruiter@trusthire.ai", "password": "StrongPassword123!"},
        ).json()["access_token"]
        yield client, {"Authorization": f"Bearer {token}"}

    reset_engine()
    get_settings.cache_clear()


def test_pdf_docx_duplicate_corrupt_empty_and_correction(auth_client) -> None:
    client, headers = auth_client

    resume_text = (
        "Alice Johnson\n"
        "alice.johnson@example.com\n"
        "+1 555-234-5678\n"
        "Skills\n"
        "Python, FastAPI, PostgreSQL, Docker, Machine Learning\n"
        "Experience\n"
        "ML Engineer - Acme AI | 2022 - 2025\n"
        "- Built FastAPI inference services in Python with Docker.\n"
        "Projects\n"
        "Resume Matcher\n"
        "- Implemented semantic NLP pipelines using Scikit-learn.\n"
        "Education\n"
        "B.Tech Computer Science, State University, 2022\n"
    )
    pdf_bytes = _make_text_pdf(resume_text)
    docx_bytes = _make_docx(
        ["Bob Smith", "bob.smith@example.com", "Skills", "React, TypeScript, Node.js"],
        table_rows=[["Education", "B.Sc Data Science, Tech Institute, 2023"]],
    )

    # 1. Multi-file upload (PDF + DOCX)
    resp = client.post(
        "/api/v1/resumes/upload",
        headers=headers,
        files=[
            ("files", ("alice.pdf", pdf_bytes, "application/pdf")),
            ("files", ("bob.docx", docx_bytes, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")),
        ],
    )
    assert resp.status_code == 200
    items = resp.json()
    assert len(items) == 2
    assert items[0]["status"] == "created"
    assert items[1]["status"] == "created"
    alice_id = items[0]["resume_id"]
    bob_id = items[1]["resume_id"]

    # 2. Verify extracted structured fields (and non-invention of missing phone on Bob)
    bob_detail = client.get(f"/api/v1/resumes/{bob_id}", headers=headers).json()
    assert bob_detail["candidate_name"] == "Bob Smith"
    assert bob_detail["candidate_phone"] is None
    assert "phone" in bob_detail["missing_fields"]

    # 3. Duplicate PDF detection
    dup_resp = client.post(
        "/api/v1/resumes/upload",
        headers=headers,
        files=[("files", ("alice_copy.pdf", pdf_bytes, "application/pdf"))],
    )
    assert dup_resp.json()[0]["status"] == "duplicate"

    # 4. Edge cases: empty, corrupted PDF, invalid format
    edge_resp = client.post(
        "/api/v1/resumes/upload",
        headers=headers,
        files=[
            ("files", ("empty.pdf", b"", "application/pdf")),
            ("files", ("corrupt.pdf", b"%PDF-1.4 broken binary garbage", "application/pdf")),
            ("files", ("malware.exe", b"MZ...", "application/octet-stream")),
        ],
    )
    edge_items = edge_resp.json()
    assert all(item["status"] == "error" for item in edge_items)

    # 5. Manual correction on Alice
    corr_resp = client.patch(
        f"/api/v1/resumes/{alice_id}/correction",
        headers=headers,
        json={"full_name": "Alice M. Johnson", "skills": ["Python", "FastAPI", "Kubernetes"]},
    )
    assert corr_resp.status_code == 200
    corr_data = corr_resp.json()
    assert corr_data["candidate_name"] == "Alice M. Johnson"
    assert any(s["canonical_name"] == "Kubernetes" and s["is_manually_edited"] for s in corr_data["skills"])

    # 6. Secure deletion
    del_resp = client.delete(f"/api/v1/resumes/{bob_id}", headers=headers)
    assert del_resp.status_code == 200
    assert client.get(f"/api/v1/resumes/{bob_id}", headers=headers).status_code == 404


def test_scanned_pdf_ocr_processing(auth_client) -> None:
    client, headers = auth_client
    scanned_bytes = _make_scanned_pdf(
        [
            "SCANNED CANDIDATE",
            "Elena Vance",
            "elena@example.com",
            "Skills: Python, SQL, PyTorch",
        ]
    )
    resp = client.post(
        "/api/v1/resumes/upload",
        headers=headers,
        files=[("files", ("scanned.pdf", scanned_bytes, "application/pdf"))],
    )
    assert resp.status_code == 200
    item = resp.json()[0]
    assert item["status"] == "created"
    assert item["used_ocr"] is True


def test_job_description_intelligence_and_editing(auth_client) -> None:
    client, headers = auth_client
    jd_text = (
        "Senior Machine Learning Engineer\n"
        "Department: Applied AI\n"
        "Required:\n"
        "- 3+ years of experience in Python, PyTorch, and Natural Language Processing.\n"
        "- Bachelor's degree in Computer Science or related field.\n"
        "Preferred:\n"
        "- Docker, FastAPI, PostgreSQL\n"
        "Optional:\n"
        "- Communication and Mentoring\n"
    )
    create_resp = client.post("/api/v1/jobs", headers=headers, json={"raw_text": jd_text})
    assert create_resp.status_code == 201
    job = create_resp.json()
    assert job["title"] == "Senior Machine Learning Engineer"
    assert job["department"] == "Applied AI"
    assert job["min_experience_years"] == 3.0
    assert "Python" in job["mandatory_skills"]
    assert "PyTorch" in job["mandatory_skills"]
    assert "Docker" in job["preferred_skills"]
    assert "Communication" in job["optional_skills"]

    # Manual override
    patch_resp = client.patch(
        f"/api/v1/jobs/{job['id']}",
        headers=headers,
        json={"mandatory_skills": ["Python", "PyTorch", "FastAPI"]},
    )
    assert patch_resp.status_code == 200
    assert "FastAPI" in patch_resp.json()["mandatory_skills"]


def test_employment_duration_excludes_education_internships_and_projects() -> None:
    from backend.nlp.resume_parser import parse_resume_text

    # 1. Fresh graduate with education dates (2021 - 2025) and no employment -> 0.0 yrs
    grad_edu_only = parse_resume_text(
        "Neha Singh\nneha@grad.edu\n"
        "Skills\nPython, PyTorch, Scikit-learn\n"
        "Education\nB.Tech Computer Science, State University, 2021 - 2025\n"
    )
    assert grad_edu_only["total_experience_years"] == 0.0
    assert len(grad_edu_only["education"]) == 1

    # 2. Candidate with genuine employment dates -> extracted accurately
    employed = parse_resume_text(
        "Arun Rao\narun@corp.com\n"
        "Skills\nPython, FastAPI, Docker\n"
        "Experience\nBackend Engineer - Acme AI | 2021 - 2025\n"
        "- Built FastAPI services in Python.\n"
    )
    assert employed["total_experience_years"] == 4.0

    # 3. Candidate with both education (2017 - 2021) and employment (2021 - 2025) -> counts employment only
    edu_and_emp = parse_resume_text(
        "Priya Nair\npriya@corp.com\n"
        "Skills\nPython, PyTorch, FastAPI\n"
        "Experience\nApplied ML Engineer - VisionCo | 2021 - 2025\n"
        "- Trained PyTorch models in Python.\n"
        "Education\nB.Tech Computer Science, National Institute, 2017 - 2021\n"
    )
    assert edu_and_emp["total_experience_years"] == 4.0

    # 4. Candidate with dated internships and dated projects (even an Intern under Experience) -> 0.0 employment yrs
    interns_and_projects = parse_resume_text(
        "Kiran Das\nkiran@grad.edu\n"
        "Skills\nPython, PyTorch, Docker\n"
        "Internships\nML Research Intern - LabOne | Jan 2024 - Jun 2024\n"
        "- Built PyTorch NLP pipelines.\n"
        "Experience\nSummer Software Intern - DevShop | 2023 - 2023\n"
        "- Assisted with Docker container scripts.\n"
        "Projects\nRAG Search Engine | 2023 - 2024\n"
        "- Built semantic search engine in Python.\n"
        "Education\nB.Tech Computer Science, State Tech, 2020 - 2024\n"
    )
    assert interns_and_projects["total_experience_years"] == 0.0
    assert len(interns_and_projects["internships"]) >= 2
