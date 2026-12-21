"""Reproducible CLI runner for TrustHire AI IEEE Experimental Evaluation."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from backend.services.evaluation_service import run_benchmark_evaluation


if __name__ == "__main__":
    output = run_benchmark_evaluation()
    out_path = ROOT / "datasets" / "latest_evaluation_results.json"
    out_path.write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(output, indent=2))
