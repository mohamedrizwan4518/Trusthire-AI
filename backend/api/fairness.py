from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.api.deps import get_accessible_job_or_404, get_current_user, is_admin
from backend.database.session import get_db
from backend.fairness.evaluator import evaluate_fairness
from backend.models.tables import FairnessResult, User
from backend.services.audit_service import record_audit_log

router = APIRouter(prefix="/fairness", tags=["Fairness Evaluation"])


class FairnessEvaluateRequest(BaseModel):
    job_id: Optional[int] = None
    dataset_name: str = Field(..., min_length=1, max_length=255)
    protected_attribute: str = Field(default="protected_group", min_length=1, max_length=128)
    score_threshold: float = Field(default=60.0, ge=0.0, le=100.0)
    records: List[Dict[str, Any]] = Field(default_factory=list)


@router.post("/evaluate")
def run_fairness_evaluation(
    payload: FairnessEvaluateRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.job_id is not None:
        get_accessible_job_or_404(db, payload.job_id, current_user)

    result = evaluate_fairness(
        records=payload.records,
        dataset_name=payload.dataset_name,
        protected_attribute=payload.protected_attribute,
        score_threshold=payload.score_threshold,
    )

    row = FairnessResult(
        created_by=current_user.id,
        job_id=payload.job_id,
        dataset_name=result["dataset_name"],
        protected_attribute=result["protected_attribute"],
        data_available=result["data_available"],
        status_message=result["status_message"],
        selection_rate_overall=result["selection_rate_overall"],
        demographic_parity_diff=result["demographic_parity_diff"],
        equal_opportunity_diff=result["equal_opportunity_diff"],
        group_metrics_json=result["group_metrics"],
        bias_alerts=result["bias_alerts"],
        mitigation_recommendations=result["mitigation_recommendations"],
    )
    db.add(row)
    db.commit()
    db.refresh(row)

    record_audit_log(
        db,
        user_id=current_user.id,
        action="fairness.evaluate",
        resource_type="FairnessResult",
        resource_id=row.id,
        ip_address=request.client.host if request.client else None,
        metadata={"dataset_name": row.dataset_name, "data_available": row.data_available},
    )

    return {"id": row.id, **result, "evaluated_at": row.evaluated_at.isoformat()}


@router.get("/history")
def list_fairness_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(FairnessResult)
    if not is_admin(current_user):
        q = q.filter(FairnessResult.created_by == current_user.id)
    rows = q.order_by(FairnessResult.evaluated_at.desc()).limit(30).all()
    return [
        {
            "id": r.id,
            "job_id": r.job_id,
            "dataset_name": r.dataset_name,
            "protected_attribute": r.protected_attribute,
            "data_available": r.data_available,
            "status_message": r.status_message,
            "selection_rate_overall": r.selection_rate_overall,
            "demographic_parity_diff": r.demographic_parity_diff,
            "equal_opportunity_diff": r.equal_opportunity_diff,
            "group_metrics": r.group_metrics_json,
            "bias_alerts": r.bias_alerts,
            "mitigation_recommendations": r.mitigation_recommendations,
            "evaluated_at": r.evaluated_at.isoformat(),
        }
        for r in rows
    ]
