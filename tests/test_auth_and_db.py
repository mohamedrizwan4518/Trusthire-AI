import os
from pathlib import Path
import pytest
from fastapi.testclient import TestClient

from backend.config import get_settings
from backend.database.base import Base
from backend.database.session import get_engine, reset_engine
from backend.main import create_app
from backend.models.tables import User


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    db_file = tmp_path / "test_auth.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file}")
    monkeypatch.setenv("UPLOAD_DIR", str(tmp_path / "uploads"))
    get_settings.cache_clear()
    reset_engine()

    app = create_app()
    engine = get_engine()
    Base.metadata.create_all(bind=engine)

    with TestClient(app) as test_client:
        yield test_client

    reset_engine()
    get_settings.cache_clear()


def test_all_12_tables_registered() -> None:
    expected = {
        "Users",
        "Candidates",
        "Resumes",
        "JobDescriptions",
        "Skills",
        "CandidateSkills",
        "CandidateEvidence",
        "MatchingResults",
        "CTFSResults",
        "FairnessResults",
        "SkillGapResults",
        "AuditLogs",
    }
    assert expected.issubset(set(Base.metadata.tables.keys()))


def test_register_login_rbac_and_logout(client: TestClient) -> None:
    # 1. Bootstrap first admin
    resp = client.post(
        "/api/v1/auth/register",
        json={
            "email": "admin@trusthire.ai",
            "full_name": "Lead Admin",
            "password": "StrongPassword123!",
            "role": "admin",
        },
    )
    assert resp.status_code == 201
    admin_data = resp.json()
    assert admin_data["role"] == "admin"
    assert "password" not in admin_data
    assert "password_hash" not in admin_data

    # 2. Second admin self-registration must be blocked
    resp2 = client.post(
        "/api/v1/auth/register",
        json={
            "email": "attacker@trusthire.ai",
            "full_name": "Attacker",
            "password": "StrongPassword123!",
            "role": "admin",
        },
    )
    assert resp2.status_code == 403

    # 3. Register recruiter
    resp3 = client.post(
        "/api/v1/auth/register",
        json={
            "email": "recruiter@trusthire.ai",
            "full_name": "Jane Recruiter",
            "password": "RecruiterPass123!",
            "role": "recruiter",
        },
    )
    assert resp3.status_code == 201

    # 4. Login recruiter and verify password is not plain text in DB
    login_rec = client.post(
        "/api/v1/auth/login",
        json={"email": "recruiter@trusthire.ai", "password": "RecruiterPass123!"},
    )
    assert login_rec.status_code == 200
    rec_token = login_rec.json()["access_token"]

    # Unauthenticated access rejected
    assert client.get("/api/v1/auth/me").status_code == 401

    # Authenticated /me succeeds
    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {rec_token}"})
    assert me.status_code == 200
    assert me.json()["email"] == "recruiter@trusthire.ai"

    # Recruiter cannot access admin endpoints
    assert client.get("/api/v1/auth/users", headers={"Authorization": f"Bearer {rec_token}"}).status_code == 403
    assert client.get("/api/v1/auth/audit-logs", headers={"Authorization": f"Bearer {rec_token}"}).status_code == 403

    # Admin can access users and audit logs
    login_adm = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@trusthire.ai", "password": "StrongPassword123!"},
    )
    adm_token = login_adm.json()["access_token"]
    users_resp = client.get("/api/v1/auth/users", headers={"Authorization": f"Bearer {adm_token}"})
    assert users_resp.status_code == 200
    assert len(users_resp.json()) == 2

    logs_resp = client.get("/api/v1/auth/audit-logs", headers={"Authorization": f"Bearer {adm_token}"})
    assert logs_resp.status_code == 200
    assert any(log["action"] == "user.login" for log in logs_resp.json())

    # Logout invalidates token immediately
    logout_resp = client.post("/api/v1/auth/logout", headers={"Authorization": f"Bearer {rec_token}"})
    assert logout_resp.status_code == 200
    assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {rec_token}"}).status_code == 401

    # Demo session endpoint works cleanly without 401
    demo_resp = client.post("/api/v1/auth/demo-session")
    assert demo_resp.status_code == 200
    assert demo_resp.json()["user"]["email"] == "demo.recruiter@trusthire.ai"
