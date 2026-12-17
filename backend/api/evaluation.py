from fastapi import APIRouter, Depends

from backend.api.deps import get_current_user
from backend.models.tables import User
from backend.services.evaluation_service import (
    get_latest_evaluation_status,
    run_benchmark_evaluation,
)

router = APIRouter(prefix="/evaluation", tags=["Experimental Evaluation"])


@router.get("/status")
def evaluation_status(_current_user: User = Depends(get_current_user)):
    return get_latest_evaluation_status()


@router.post("/run")
def trigger_evaluation(_current_user: User = Depends(get_current_user)):
    results = run_benchmark_evaluation()
    return {"status": "Evaluated", "results": results}
