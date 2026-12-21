from pathlib import Path
import fitz
import pytest
from fastapi.testclient import TestClient

from backend.config import Settings, get_settings
from backend.database.base import Base
from backend.database.session import get_engine, reset_engine
from backend.main import create_app
from backend.services import auth_service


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


def test_production_security_blocks_demo_and_weak_secret_and_untrusted_cors(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Weak or default SECRET_KEY in production must raise validation error
    with pytest.raises(ValueError, match="SECRET_KEY"):
        Settings(
            APP_ENV="production",
            SECRET_KEY="trusthire-dev-secret-key-change-in-production-min-32-chars",
        )
    with pytest.raises(ValueError, match="SECRET_KEY"):
        Settings(APP_ENV="production", SECRET_KEY="too-short")

    # Strong production key succeeds, but demo-session & untrusted CORS origins must be rejected
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("SECRET_KEY", "prod-9f8e7d6c5b4a32109876543210abcdef123456")
    monkeypatch.setenv("CORS_ORIGINS", "https://trusthire-ai.vercel.app")
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path / 'prod_sec.db'}")
    monkeypatch.setenv("UPLOAD_DIR", str(tmp_path / "uploads"))
    get_settings.cache_clear()
    reset_engine()

    try:
        app = create_app()
        Base.metadata.create_all(bind=get_engine())
        with TestClient(app) as client:
            demo_resp = client.post("/api/v1/auth/demo-session")
            assert demo_resp.status_code == 403

            # Untrusted third-party *.vercel.app origin must NOT be echoed
            evil_cors = client.options(
                "/api/v1/auth/login",
                headers={
                    "Origin": "https://attacker-clone.vercel.app",
                    "Access-Control-Request-Method": "POST",
                },
            )
            assert "access-control-allow-origin" not in {
                k.lower(): v for k, v in evil_cors.headers.items()
            }

            # Trusted configured origin IS allowed
            trusted_cors = client.options(
                "/api/v1/auth/login",
                headers={
                    "Origin": "https://trusthire-ai.vercel.app",
                    "Access-Control-Request-Method": "POST",
                },
            )
            assert trusted_cors.headers.get("access-control-allow-origin") == "https://trusthire-ai.vercel.app"
    finally:
        reset_engine()
        get_settings.cache_clear()


def test_persistent_jwt_revocation_survives_memory_cache_clear(sec_client) -> None:
    client, headers, _ = sec_client
    assert client.get("/api/v1/auth/me", headers=headers).status_code == 200

    logout_resp = client.post("/api/v1/auth/logout", headers=headers)
    assert logout_resp.status_code == 200

    # Clear process-local cache to simulate worker restart / separate worker process
    auth_service._REVOKED_JTIS.clear()

    # DB RevokedTokens table still rejects the logged-out JWT
    assert client.get("/api/v1/auth/me", headers=headers).status_code == 401


def test_multi_user_ownership_isolation_and_pii_masking(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path / 'tenant_iso.db'}")
    monkeypatch.setenv("UPLOAD_DIR", str(tmp_path / "uploads"))
    get_settings.cache_clear()
    reset_engine()

    try:
        app = create_app()
        Base.metadata.create_all(bind=get_engine())
        with TestClient(app) as client:
            for email, name in [("rec_a@trusthire.ai", "Recruiter A"), ("rec_b@trusthire.ai", "Recruiter B")]:
                r = client.post(
                    "/api/v1/auth/register",
                    json={"email": email, "full_name": name, "password": "StrongPassword123!", "role": "recruiter"},
                )
                assert r.status_code == 201

            tok_a = client.post(
                "/api/v1/auth/login",
                json={"email": "rec_a@trusthire.ai", "password": "StrongPassword123!"},
            ).json()["access_token"]
            tok_b = client.post(
                "/api/v1/auth/login",
                json={"email": "rec_b@trusthire.ai", "password": "StrongPassword123!"},
            ).json()["access_token"]
            h_a = {"Authorization": f"Bearer {tok_a}"}
            h_b = {"Authorization": f"Bearer {tok_b}"}

            # Recruiter A uploads resume + job + evaluates + fairness
            pdf_a = _pdf(
                "Candidate Private\nprivate.person@example.com\n+1 555-888-9999\n"
                "Skills\nPython, FastAPI, Docker\n"
                "Experience\nBackend Dev - CoA | 2022 - 2025\n- Built Python FastAPI Docker apps.\n"
                "Education\nB.Tech CS, 2022\n"
            )
            up_a = client.post(
                "/api/v1/resumes/upload",
                headers=h_a,
                files=[("files", ("private.pdf", pdf_a, "application/pdf"))],
            ).json()[0]
            res_a_id = up_a["resume_id"]
            cand_a_id = up_a["candidate_id"]

            # Recruiter A summary masks raw candidate email, detail keeps full for owner correction
            list_a = client.get("/api/v1/resumes", headers=h_a).json()
            assert len(list_a) == 1
            assert list_a[0]["candidate_email"] == "pr****@example.com"
            detail_a = client.get(f"/api/v1/resumes/{res_a_id}", headers=h_a).json()
            assert detail_a["candidate_email"] == "private.person@example.com"

            job_a = client.post(
                "/api/v1/jobs",
                headers=h_a,
                json={"raw_text": "Python FastAPI Engineer\nRequired:\n- Python, FastAPI\n"},
            ).json()
            eval_a = client.post(
                f"/api/v1/analysis/jobs/{job_a['id']}/evaluate",
                headers=h_a,
                json={},
            ).json()
            ctfs_a_id = eval_a["results"][0]["ctfs_id"]
            assert eval_a["results"][0]["candidate_email"] == "pr****@example.com"

            client.post(
                "/api/v1/fairness/evaluate",
                headers=h_a,
                json={
                    "job_id": job_a["id"],
                    "dataset_name": "rec_a_cohort",
                    "records": [
                        {"protected_group": "G1", "score": 80, "qualified": 1},
                        {"protected_group": "G2", "score": 78, "qualified": 1},
                    ],
                },
            )

            # Recruiter B must see empty lists and receive 403 on all Recruiter A IDs
            assert client.get("/api/v1/resumes", headers=h_b).json() == []
            assert client.get("/api/v1/jobs", headers=h_b).json() == []
            assert client.get("/api/v1/fairness/history", headers=h_b).json() == []
            overview_b = client.get("/api/v1/analysis/overview", headers=h_b).json()
            assert overview_b["counts"]["resumes"] == 0
            assert overview_b["counts"]["jobs"] == 0
            assert overview_b["counts"]["evaluations"] == 0

            assert client.get(f"/api/v1/resumes/{res_a_id}", headers=h_b).status_code == 403
            assert client.patch(
                f"/api/v1/resumes/{res_a_id}/correction",
                headers=h_b,
                json={"full_name": "Tampered"},
            ).status_code == 403
            assert client.delete(f"/api/v1/resumes/{res_a_id}", headers=h_b).status_code == 403
            assert client.get(f"/api/v1/jobs/{job_a['id']}", headers=h_b).status_code == 403
            assert client.delete(f"/api/v1/jobs/{job_a['id']}", headers=h_b).status_code == 403
            assert client.get(f"/api/v1/analysis/jobs/{job_a['id']}/rankings", headers=h_b).status_code == 403
            assert client.get(f"/api/v1/analysis/candidates/{cand_a_id}/jobs/{job_a['id']}", headers=h_b).status_code == 403
            assert client.patch(
                f"/api/v1/analysis/ctfs/{ctfs_a_id}/review",
                headers=h_b,
                json={"review_status": "shortlisted_for_interview"},
            ).status_code == 403
            assert client.get(
                f"/api/v1/reports/export?report_type=ctfs&export_format=csv&job_id={job_a['id']}",
                headers=h_b,
            ).status_code == 403
            assert client.get(
                "/api/v1/reports/export?report_type=resume_extraction&export_format=csv",
                headers=h_b,
            ).status_code == 404

            # Recruiter B uploading identical PDF file gets own isolated copy (not cross-tenant duplicate error)
            up_b = client.post(
                "/api/v1/resumes/upload",
                headers=h_b,
                files=[("files", ("private.pdf", pdf_a, "application/pdf"))],
            ).json()[0]
            assert up_b["status"] == "created"
            assert up_b["resume_id"] != res_a_id
    finally:
        reset_engine()
        get_settings.cache_clear()
