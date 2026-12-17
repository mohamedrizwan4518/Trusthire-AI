from pathlib import Path
import fitz
import pytest
from fastapi.testclient import TestClient

from backend.config import get_settings
from backend.database.base import Base
from backend.database.session import get_engine, reset_engine
from backend.main import create_app


def _pdf(text: str) -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((50, 50), text, fontsize=11)
    data = doc.tobytes()
    doc.close()
    return data


@pytest.fixture()
def sec_client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    db_file = tmp_path / "test_sec.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file}")
    monkeypatch.setenv("UPLOAD_DIR", str(tmp_path / "uploads"))
    monkeypatch.setenv("MAX_UPLOAD_SIZE_MB", "1")
    get_settings.cache_clear()
    reset_engine()

    app = create_app()
    Base.metadata.create_all(bind=get_engine())
    with TestClient(app) as client:
        client.post(
            "/api/v1/auth/register",
            json={
                "email": "sec@trusthire.ai",
                "full_name": "Sec Tester",
                "password": "StrongPassword123!",
                "role": "recruiter",
            },
        )
        token = client.post(
            "/api/v1/auth/login",
            json={"email": "sec@trusthire.ai", "password": "StrongPassword123!"},
        ).json()["access_token"]
        yield client, {"Authorization": f"Bearer {token}"}, tmp_path / "uploads"

    reset_engine()
    get_settings.cache_clear()


def test_private_endpoints_require_authentication(sec_client) -> None:
    client, _, _ = sec_client
    protected_gets = [
        "/api/v1/auth/me",
        "/api/v1/resumes",
        "/api/v1/jobs",
        "/api/v1/analysis/overview",
        "/api/v1/fairness/history",
        "/api/v1/evaluation/status",
    ]
    for path in protected_gets:
        assert client.get(path).status_code == 401


def test_oversized_file_and_sqli_and_deletion_cleanup(sec_client) -> None:
    client, headers, upload_dir = sec_client

    # 1. File size limit (> 1 MB configured in fixture)
    oversized = b"%PDF-1.4\n" + (b"A" * (1024 * 1024 + 256))
    up_big = client.post(
        "/api/v1/resumes/upload",
        headers=headers,
        files=[("files", ("huge.pdf", oversized, "application/pdf"))],
    )
    assert up_big.status_code == 200
    assert up_big.json()[0]["status"] == "error"
    assert "maximum allowed size" in up_big.json()[0]["error_detail"].lower()

    # 2. SQLi-like payload in JD title does not break parameterized queries
    sqli_jd = client.post(
        "/api/v1/jobs",
        headers=headers,
        json={
            "title": "Engineer'; DROP TABLE Users; --",
            "raw_text": "Engineer role requiring Python, FastAPI, SQL, and Docker for 2+ years.",
        },
    )
    assert sqli_jd.status_code == 201
    assert len(client.get("/api/v1/jobs", headers=headers).json()) == 1

    # 3. Upload valid resume, verify disk file exists, then delete and verify disk cleanup
    valid = _pdf("Samira Khan\nsamira@example.com\nSkills\nPython, SQL\nEducation\nB.Tech CS, 2022")
    up_ok = client.post(
        "/api/v1/resumes/upload",
        headers=headers,
        files=[("files", ("samira.pdf", valid, "application/pdf"))],
    )
    rid = up_ok.json()[0]["resume_id"]
    assert len(list(upload_dir.glob("*samira.pdf"))) == 1

    del_resp = client.delete(f"/api/v1/resumes/{rid}", headers=headers)
    assert del_resp.status_code == 200
    assert len(list(upload_dir.glob("*samira.pdf"))) == 0

    # 4. Clean 404 on missing resource
    assert client.get("/api/v1/resumes/99999", headers=headers).status_code == 404
