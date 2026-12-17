from typing import Any, Dict, List


FAIRNESS_DEFINITIONS = {
    "selection_rate": "Fraction of candidates in group g receiving a positive shortlisting decision (P(Y_hat = 1 | G = g)).",
    "demographic_parity_difference": "Difference between maximum and minimum group selection rates: max_g SR_g - min_g SR_g.",
    "equal_opportunity_difference": "Difference between maximum and minimum group true positive rates among qualified candidates: max_g TPR_g - min_g TPR_g.",
}

FAIRNESS_LIMITATIONS = [
    "Fairness metrics require verified, consented, or synthetic benchmark demographic labels and cannot be computed from resumes alone.",
    "Group parity metrics depend on dataset sample size and label quality; small cohorts produce high variance.",
    "TrustHire AI does not claim to be completely unbiased; continuous monitoring and human review are mandatory.",
    "Protected attributes are never inferred from names, addresses, or photos and are excluded from candidate CTFS/matching scores.",
]


def evaluate_fairness(
    records: List[Dict[str, Any]],
    dataset_name: str = "custom_evaluation",
    protected_attribute: str = "protected_group",
    score_threshold: float = 60.0,
) -> Dict[str, Any]:
    """Evaluate Selection Rate, DPD, EOD, and group performance on labeled evaluation records.

    If demographic labels are missing or fewer than two distinct groups are present,
    returns `data_available=False` and `"Fairness evaluation not available for this dataset"`.
    """
    valid_records = [
        r for r in records
        if r.get(protected_attribute) is not None and str(r.get(protected_attribute)).strip() != ""
    ]

    groups: Dict[str, List[Dict[str, Any]]] = {}
    for rec in valid_records:
        grp = str(rec[protected_attribute]).strip()
        groups.setdefault(grp, []).append(rec)

    if len(groups) < 2:
        return {
            "dataset_name": dataset_name,
            "protected_attribute": protected_attribute,
            "data_available": False,
            "status_message": "Fairness evaluation not available for this dataset",
            "selection_rate_overall": None,
            "demographic_parity_diff": None,
            "equal_opportunity_diff": None,
            "group_metrics": {},
            "bias_alerts": [],
            "mitigation_recommendations": [
                "Provide consented or synthetic benchmark evaluation records with >= 2 protected group labels to enable fairness measurement."
            ],
            "definitions": FAIRNESS_DEFINITIONS,
            "limitations": FAIRNESS_LIMITATIONS,
        }

    group_metrics: Dict[str, Dict[str, Any]] = {}
    total_selected = 0
    total_count = 0

    for grp, items in sorted(groups.items()):
        n = len(items)
        selected_flags = [
            1 if (bool(it.get("selected")) if "selected" in it else float(it.get("score", 0.0)) >= score_threshold) else 0
            for it in items
        ]
        sel_count = sum(selected_flags)
        sel_rate = sel_count / n

        # Ground-truth qualification if provided
        has_truth = all("qualified" in it and it["qualified"] is not None for it in items)
        tpr = None
        fpr = None
        if has_truth:
            positives = [idx for idx, it in enumerate(items) if int(it["qualified"]) == 1]
            negatives = [idx for idx, it in enumerate(items) if int(it["qualified"]) == 0]
            if positives:
                tpr = round(sum(selected_flags[i] for i in positives) / len(positives), 4)
            if negatives:
                fpr = round(sum(selected_flags[i] for i in negatives) / len(negatives), 4)

        avg_score = round(sum(float(it.get("score", 0.0)) for it in items) / n, 2)
        group_metrics[grp] = {
            "count": n,
            "selected_count": sel_count,
            "selection_rate": round(sel_rate, 4),
            "true_positive_rate": tpr,
            "false_positive_rate": fpr,
            "average_score": avg_score,
        }
        total_selected += sel_count
        total_count += n

    selection_rates = [m["selection_rate"] for m in group_metrics.values()]
    dpd = round(max(selection_rates) - min(selection_rates), 4)

    tprs = [m["true_positive_rate"] for m in group_metrics.values() if m["true_positive_rate"] is not None]
    eod = round(max(tprs) - min(tprs), 4) if len(tprs) >= 2 else None

    overall_sr = round(total_selected / max(1, total_count), 4)

    # Bias Identification
    bias_alerts: List[Dict[str, Any]] = []
    if dpd > 0.10:
        bias_alerts.append(
            {
                "metric": "Demographic Parity Difference",
                "value": dpd,
                "threshold": 0.10,
                "severity": "high" if dpd > 0.20 else "moderate",
                "message": f"Selection rate disparity across groups ({dpd:.3f}) exceeds 0.10 threshold.",
            }
        )
    if eod is not None and eod > 0.10:
        bias_alerts.append(
            {
                "metric": "Equal Opportunity Difference",
                "value": eod,
                "threshold": 0.10,
                "severity": "high" if eod > 0.20 else "moderate",
                "message": f"True positive rate disparity among qualified candidates ({eod:.3f}) exceeds 0.10 threshold.",
            }
        )
    max_sr = max(selection_rates)
    min_sr = min(selection_rates)
    if max_sr > 0 and (min_sr / max_sr) < 0.80:
        bias_alerts.append(
            {
                "metric": "Disparate Impact Ratio (4/5ths Rule)",
                "value": round(min_sr / max_sr, 4),
                "threshold": 0.80,
                "severity": "moderate",
                "message": f"Lowest-to-highest group selection ratio ({min_sr / max_sr:.3f}) is below 0.80.",
            }
        )

    # Bias Mitigation Guidance
    mitigations = [
        "Audit job requirement phrasing to eliminate proxy terms correlated with protected groups.",
        "Review candidates with high Skill Evidence (SE) who fell just below the screening cutoff.",
        "Keep human-in-the-loop review mandatory and inspect per-group missing-evidence rates.",
    ]
    if bias_alerts:
        mitigations.insert(
            0,
            "Disparity detected: inspect whether specific resume formats or non-traditional career paths are driving lower Experience Relevance or Document Signal scores.",
        )

    return {
        "dataset_name": dataset_name,
        "protected_attribute": protected_attribute,
        "data_available": True,
        "status_message": "Fairness evaluation completed on provided dataset.",
        "selection_rate_overall": overall_sr,
        "demographic_parity_diff": dpd,
        "equal_opportunity_diff": eod,
        "group_metrics": group_metrics,
        "bias_alerts": bias_alerts,
        "mitigation_recommendations": mitigations,
        "definitions": FAIRNESS_DEFINITIONS,
        "limitations": FAIRNESS_LIMITATIONS,
    }
