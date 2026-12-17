"""Reproducible CLI runner for TrustHire AI IEEE Experimental Evaluation."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from backend.services.evaluation_service import run_benchmark_evaluation


if __name__ == "__main__":
    output = run_benchmark_evaluation()
    print(json.dumps(output, indent=2))
