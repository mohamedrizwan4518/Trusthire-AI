from pathlib import Path
import fitz
import pytest
from fastapi.testclient import TestClient

from backend.config import get_settings
from backend.database.base import Base
from backend.database.session import get_engine, reset_engine
from backend.fairness.evaluator import evaluate_fairness
from backend.main import create_app


def _pdf(text: str) -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((50, 50), text, fontsize=11)
    data = doc.tobytes()
    doc.close()
    return data


@pytest.fixture()
def client_with_token(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    db_file = tmp_path / "test_full_pipeline.db"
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
                "email": "lead@trusthire.ai",
                "full_name": "Lead Recruiter",
                "password": "StrongPassword123!",
                "role": "admin",
            },
        )
        token = client.post(
            "/api/v1/auth/login",
            json={"email": "lead@trusthire.ai", "password": "StrongPassword123!"},
        ).json()["access_token"]
        yield client, {"Authorization": f"Bearer {token}"}

    reset_engine()
    get_settings.cache_clear()


def test_fairness_metrics_and_missing_demographics_safeguard() -> None:
    # 1. Missing protected group -> must NOT fabricate results
    unavailable = evaluate_fairness(
        records=[{"score": 82.0}, {"score": 55.0}],
        dataset_name="unlabeled_resumes",
    )
    assert unavailable["data_available"] is False
    assert unavailable["status_message"] == "Fairness evaluation not available for this dataset"
    assert unavailable["demographic_parity_diff"] is None

    # 2. Synthetic labeled evaluation with known disparity
    records = [
        {"protected_group": "GroupA", "score": 80, "qualified": 1},
        {"protected_group": "GroupA", "score": 75, "qualified": 1},
        {"protected_group": "GroupA", "score": 70, "qualified": 0},
        {"protected_group": "GroupA", "score": 65, "qualified": 0},
        {"protected_group": "GroupB", "score": 72, "qualified": 1},
        {"protected_group": "GroupB", "score": 50, "qualified": 1},
        {"protected_group": "GroupB", "score": 45, "qualified": 0},
        {"protected_group": "GroupB", "score": 40, "qualified": 0},
    ]
    fair = evaluate_fairness(records, dataset_name="synthetic_audit", score_threshold=60.0)
    assert fair["data_available"] is True
    # GroupA SR = 4/4 = 1.0; GroupB SR = 1/4 = 0.25 -> DPD = 0.75
    assert fair["demographic_parity_diff"] == 0.75
    # GroupA TPR = 2/2 = 1.0; GroupB TPR = 1/2 = 0.5 -> EOD = 0.5
    assert fair["equal_opportunity_diff"] == 0.5
    assert len(fair["bias_alerts"]) >= 2


def test_end_to_end_pipeline_xai_gaps_compare_and_fairness_api(client_with_token) -> None:
    client, headers = client_with_token

    c1_pdf = _pdf(
        "Priya Nair\npriya@example.com\n"
        "Skills\nPython, FastAPI, PyTorch, Docker, PostgreSQL\n"
        "Experience\nAI Engineer - NovaTech | 2022 - 2025\n"
        "- Built Python and FastAPI microservices using PyTorch and Docker.\n"
        "Projects\nNLP Classifier\n- Trained transformer models in Python.\n"
        "Education\nB.Tech Computer Science, NIT, 2022\n"
    )
    c2_pdf = _pdf(
        "Rahul Verma\nrahul@example.com\n"
        "Skills\nJava, Spring Boot, MySQL\n"
        "Experience\nBackend Developer - FinCorp | 2023 - 2025\n"
        "- Built Java Spring Boot services backed by MySQL.\n"
        "Education\nB.E. Information Technology, City College, 2023\n"
    )

    up = client.post(
        "/api/v1/resumes/upload",
        headers=headers,
        files=[
            ("files", ("priya.pdf", c1_pdf, "application/pdf")),
            ("files", ("rahul.pdf", c2_pdf, "application/pdf")),
        ],
    )
    assert up.status_code == 200
    c1_id = up.json()[0]["candidate_id"]
    c2_id = up.json()[1]["candidate_id"]

    jd = client.post(
        "/api/v1/jobs",
        headers=headers,
        json={
            "raw_text": (
                "AI Backend Engineer\n"
                "Required:\n- 2+ years experience with Python, FastAPI, PyTorch\n"
                "Preferred:\n- Docker, PostgreSQL\n"
                "Optional:\n- Mentoring\n"
            )
        },
    ).json()

    eval_resp = client.post(f"/api/v1/analysis/jobs/{jd['id']}/evaluate", headers=headers, json={})
    assert eval_resp.status_code == 200
    results = eval_resp.json()["results"]
    assert len(results) == 2
    assert results[0]["candidate_id"] == c1_id
    assert results[0]["ctfs"]["total_ctfs"] > results[1]["ctfs"]["total_ctfs"]
    assert results[0]["rank"] == 1

    # XAI matches exact score
    xai0 = results[0]["explainability"]
    assert f"{results[0]['ctfs']['total_ctfs']:.1f}" in xai0["narrative_explanation"]
    assert len(xai0["score_factors"]) == 5

    # Skill gaps on Rahul show missing mandatory Python/FastAPI/PyTorch and non-disqualifying note on optional
    gaps1 = results[1]["skill_gaps"]
    assert "Python" in gaps1["missing_mandatory"]
    assert "never automatically rejected" in gaps1["policy_note"]

    # Candidate comparison endpoint
    comp = client.post(
        "/api/v1/analysis/compare",
        headers=headers,
        json={"job_id": jd["id"], "candidate_ids": [c1_id, c2_id]},
    )
    assert comp.status_code == 200
    assert len(comp.json()["candidates"]) == 2

    # Human review status update
    rev = client.patch(
        f"/api/v1/analysis/ctfs/{results[0]['ctfs_id']}/review",
        headers=headers,
        json={"review_status": "shortlisted_for_interview"},
    )
    assert rev.status_code == 200
    assert rev.json()["review_status"] == "shortlisted_for_interview"

    # Fairness API persistence
    fair_api = client.post(
        "/api/v1/fairness/evaluate",
        headers=headers,
        json={"job_id": jd["id"], "dataset_name": "no_demo_test", "records": []},
    )
    assert fair_api.status_code == 200
    assert fair_api.json()["data_available"] is False

    # Overview reflects real counts
    overview = client.get("/api/v1/analysis/overview", headers=headers).json()
    assert overview["counts"]["candidates"] == 2
    assert overview["counts"]["evaluations"] == 2


def test_load_sample_workspace_pack_endpoint(client_with_token) -> None:
    client, headers = client_with_token
    resp = client.post("/api/v1/analysis/load-sample-pack", headers=headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "loaded"
    assert data["created_resumes"] == 4
    assert data["jobs_ready"] == 2
    assert data["evaluated_pairs"] == 8

    # Live quick-preview AI playground
    preview = client.post(
        "/api/v1/analysis/quick-preview",
        headers=headers,
        json={
            "resume_text": "Maya Lin\nSkills\nPython, FastAPI\nExperience\nEngineer - AI Co | 2023 - 2025\n- Built Python FastAPI APIs.",
            "job_text": "Backend Engineer\nRequired:\n- Python, FastAPI, Docker\n",
        },
    )
    assert preview.status_code == 200
    pdata = preview.json()
    assert pdata["candidate_name"] == "Maya Lin"
    assert 0.0 <= pdata["ctfs"]["total_ctfs"] <= 100.0


def test_cross_job_evidence_persistence_preserves_distinct_job_evaluations(client_with_token) -> None:
    client, headers = client_with_token

    cand_pdf = _pdf(
        "Elena Brooks\nelena.brooks@example.com\n"
        "Skills\nPython, PyTorch, FastAPI, Docker\n"
        "Experience\nApplied AI Engineer - SynthLab | 2022 - 2025\n"
        "- Built Python FastAPI APIs and PyTorch NLP pipelines in Docker.\n"
        "Education\nB.Tech Computer Science, Tech Institute, 2022\n"
    )
    up = client.post(
        "/api/v1/resumes/upload",
        headers=headers,
        files=[("files", ("elena.pdf", cand_pdf, "application/pdf"))],
    )
    assert up.status_code == 200
    cid = up.json()[0]["candidate_id"]

    job_ml = client.post(
        "/api/v1/jobs",
        headers=headers,
        json={
            "title": "Machine Learning Engineer",
            "raw_text": "Machine Learning Engineer\nRequired:\n- Python, PyTorch, FastAPI\nPreferred:\n- Docker\n",
        },
    ).json()
    job_fe = client.post(
        "/api/v1/jobs",
        headers=headers,
        json={
            "title": "Frontend TypeScript Engineer",
            "raw_text": "Frontend TypeScript Engineer\nRequired:\n- TypeScript, React, Next.js\nPreferred:\n- Tailwind CSS\n",
        },
    ).json()

    # Evaluate candidate on ML job first, then Frontend job second
    eval_ml = client.post(f"/api/v1/analysis/jobs/{job_ml['id']}/evaluate", headers=headers, json={}).json()
    eval_fe = client.post(f"/api/v1/analysis/jobs/{job_fe['id']}/evaluate", headers=headers, json={}).json()

    ml_se_initial = eval_ml["results"][0]["ctfs"]["se_score"]
    fe_se_initial = eval_fe["results"][0]["ctfs"]["se_score"]
    assert ml_se_initial > fe_se_initial

    # Re-fetch ML job rankings and dossier AFTER Frontend job evaluation:
    # Job A's evidence MUST remain intact and MUST still match Job A's se_score!
    rankings_ml = client.get(f"/api/v1/analysis/jobs/{job_ml['id']}/rankings", headers=headers).json()["results"]
    dossier_ml = client.get(f"/api/v1/analysis/candidates/{cid}/jobs/{job_ml['id']}", headers=headers).json()
    dossier_fe = client.get(f"/api/v1/analysis/candidates/{cid}/jobs/{job_fe['id']}", headers=headers).json()

    assert rankings_ml[0]["evidence"]["overall_se_score"] == ml_se_initial
    assert dossier_ml["evidence"]["overall_se_score"] == ml_se_initial
    assert dossier_fe["evidence"]["overall_se_score"] == fe_se_initial

    # Live-versus-persisted skills_evidence field & tier parity check
    live_ml_items = {item["skill_name"]: item for item in eval_ml["results"][0]["evidence"]["skills_evidence"]}
    persisted_ml_items = {item["skill_name"]: item for item in dossier_ml["evidence"]["skills_evidence"]}
    ranked_ml_items = {item["skill_name"]: item for item in rankings_ml[0]["evidence"]["skills_evidence"]}
    assert set(live_ml_items.keys()) == set(persisted_ml_items.keys()) == set(ranked_ml_items.keys())
    for sk, live_item in live_ml_items.items():
        assert set(live_item.keys()) == set(persisted_ml_items[sk].keys()) == set(ranked_ml_items[sk].keys())
        assert live_item["job_relevance_tier"] == persisted_ml_items[sk]["job_relevance_tier"] == ranked_ml_items[sk]["job_relevance_tier"]
    assert persisted_ml_items["PyTorch"]["job_relevance_tier"] == "mandatory"
    assert persisted_ml_items["Docker"]["job_relevance_tier"] == "preferred"

    ml_skills_ev = set(persisted_ml_items.keys())
    fe_skills_ev = {item["skill_name"] for item in dossier_fe["evidence"]["skills_evidence"]}
    assert "PyTorch" in ml_skills_ev
    assert "TypeScript" not in ml_skills_ev
    assert "TypeScript" in fe_skills_ev
    assert "React" in fe_skills_ev
