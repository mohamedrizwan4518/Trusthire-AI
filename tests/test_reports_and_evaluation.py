from pathlib import Path
import fitz
import pytest
from fastapi.testclient import TestClient

from backend.config import get_settings
from backend.database.base import Base
from backend.database.session import get_engine, reset_engine
from backend.main import create_app
from backend.services import evaluation_service


def _pdf(text: str) -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((50, 50), text, fontsize=11)
    data = doc.tobytes()
    doc.close()
    return data


@pytest.fixture()
def client_with_data(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    db_file = tmp_path / "test_reports.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file}")
    monkeypatch.setenv("UPLOAD_DIR", str(tmp_path / "uploads"))
    get_settings.cache_clear()
    reset_engine()
    evaluation_service._LAST_EVALUATION_RESULT = None

    app = create_app()
    Base.metadata.create_all(bind=get_engine())
    with TestClient(app) as client:
        client.post(
            "/api/v1/auth/register",
            json={
                "email": "analyst@trusthire.ai",
                "full_name": "Analyst",
                "password": "StrongPassword123!",
                "role": "admin",
            },
        )
        token = client.post(
            "/api/v1/auth/login",
            json={"email": "analyst@trusthire.ai", "password": "StrongPassword123!"},
        ).json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        up = client.post(
            "/api/v1/resumes/upload",
            headers=headers,
            files=[
                (
                    "files",
                    (
                        "c1.pdf",
                        _pdf(
                            "Maya Patel\nmaya@example.com\n"
                            "Skills\nPython, FastAPI, Docker\n"
                            "Experience\nBackend Engineer - SkyAI | 2022 - 2025\n"
                            "- Built Python FastAPI services and Docker pipelines.\n"
                            "Education\nB.Tech CS, State Univ, 2022\n"
                        ),
                        "application/pdf",
                    ),
                )
            ],
        )
        assert up.status_code == 200

        job = client.post(
            "/api/v1/jobs",
            headers=headers,
            json={"raw_text": "Backend Engineer\nRequired:\n- Python, FastAPI\nPreferred:\n- Docker, PostgreSQL\n"},
        ).json()

        client.post(f"/api/v1/analysis/jobs/{job['id']}/evaluate", headers=headers, json={})
        client.post(
            "/api/v1/fairness/evaluate",
            headers=headers,
            json={
                "job_id": job["id"],
                "dataset_name": "synthetic_fairness",
                "records": [
                    {"protected_group": "GroupA", "score": 82, "qualified": 1},
                    {"protected_group": "GroupB", "score": 78, "qualified": 1},
                ],
            },
        )
        yield client, headers, job["id"]

    reset_engine()
    get_settings.cache_clear()


def test_all_7_report_types_and_3_formats(client_with_data) -> None:
    client, headers, job_id = client_with_data
    report_types = [
        "candidate_analysis",
        "resume_extraction",
        "job_matching",
        "ctfs",
        "evidence_assessment",
        "fairness_evaluation",
        "skill_gap",
    ]
    for rt in report_types:
        pdf_r = client.get(f"/api/v1/reports/export?report_type={rt}&export_format=pdf&job_id={job_id}", headers=headers)
        assert pdf_r.status_code == 200
        assert pdf_r.content.startswith(b"%PDF")

        csv_r = client.get(f"/api/v1/reports/export?report_type={rt}&export_format=csv&job_id={job_id}", headers=headers)
        assert csv_r.status_code == 200
        assert len(csv_r.content) > 10

        xlsx_r = client.get(f"/api/v1/reports/export?report_type={rt}&export_format=xlsx&job_id={job_id}", headers=headers)
        assert xlsx_r.status_code == 200
        assert xlsx_r.content.startswith(b"PK")


def test_experimental_evaluation_lifecycle(client_with_data) -> None:
    client, headers, _ = client_with_data

    # Must report "Not Evaluated" before execution
    st0 = client.get("/api/v1/evaluation/status", headers=headers)
    assert st0.status_code == 200
    assert st0.json()["status"] == "Not Evaluated"

    # Trigger genuine evaluation on TrustHire-Bench-v1.1
    run_resp = client.post("/api/v1/evaluation/run", headers=headers)
    assert run_resp.status_code == 200
    payload = run_resp.json()
    assert payload["status"] == "Evaluated"
    res = payload["results"]
    assert len(res["method_comparison"]) == 4

    # Verify corrected CTFS/JF formula metadata without ER double-counting
    assert res["scoring_formula"]["experience_double_counting_removed"] is True
    assert res["scoring_formula"]["ctfs_weights"] == {"JF": 0.35, "SE": 0.25, "ER": 0.2, "CO": 0.1, "AU": 0.1}
    assert res["scoring_formula"]["jf_weights"] == {
        "requirement_skill_match": 0.55,
        "semantic_similarity": 0.29,
        "tfidf_similarity": 0.10,
        "education_relevance": 0.06,
    }

    # Baselines must be timed independently (never copied identically across keyword/tfidf/semantic)
    by_method = {m["method_key"]: m for m in res["method_comparison"]}
    assert by_method["keyword"]["avg_processing_ms"] != by_method["semantic"]["avg_processing_ms"]
    assert by_method["proposed_ctfs"]["avg_processing_ms"] > by_method["keyword"]["avg_processing_ms"]

    # 4-class evidence evaluation reports every class separately plus confusion matrix
    ev = res["evidence_evaluation"]
    assert ev["annotated_claims"] == 32
    assert set(ev["per_class_metrics"].keys()) == {
        "Strong Evidence",
        "Moderate Evidence",
        "Limited Evidence",
        "No Supporting Evidence Found",
    }
    assert all(ev["per_class_metrics"][c]["support"] > 0 for c in ev["per_class_metrics"])
    assert "macro_f1" in ev
    assert "confusion_matrix" in ev
    assert res["fairness_evaluation"]["data_available"] is True
