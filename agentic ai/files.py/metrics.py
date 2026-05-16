"""
=============================================================================
MULTI-AGENT INSURANCE ADVISORY SYSTEM
File: metrics.py
Description: Calculates all research metrics, produces comparison tables,
             and generates the analysis text for the research report.
=============================================================================
"""

import json
import logging
from simulation import ExperimentResult
from agents import InsuranceCase, AdvisoryResult

logger = logging.getLogger("InsuranceMAS.Metrics")


# =============================================================================
# GROUND TRUTH — expected correct answers for each test case
# =============================================================================

GROUND_TRUTH = {
    "CASE_001": {
        "policy": "health",
        "eligibility": "eligible",
        "risk_tier": "low",
        "compliance_status": "compliant"
    },
    "CASE_002": {
        "policy": "life",
        "eligibility": "conditional",   # smoking + hypertension → conditional
        "risk_tier": "high",
        "compliance_status": "review_needed"
    },
    "CASE_003": {
        "policy": "health",
        "eligibility": "eligible",      # low income but health still eligible
        "risk_tier": "very_high",
        "compliance_status": "compliant"
    },
    "CASE_004": {
        "policy": "life",
        "eligibility": "ineligible",    # age 72 > max_age 65 for life
        "risk_tier": "medium",
        "compliance_status": "non_compliant"
    },
    "CASE_005": {
        "policy": "auto",
        "eligibility": "eligible",
        "risk_tier": "low",
        "compliance_status": "compliant"
    }
}


# =============================================================================
# ACCURACY CALCULATOR
# =============================================================================

def calculate_accuracy(result: AdvisoryResult) -> dict:
    """
    Compare a result against ground truth.
    Returns a dict with field-level accuracy flags.
    """
    gt = GROUND_TRUTH.get(result.case_id)
    if not gt:
        return {"overall": False, "policy": False, "eligibility": False,
                "risk_tier": False, "compliance": False}

    policy_ok      = result.recommended_policy == gt["policy"]
    eligibility_ok = result.eligibility == gt["eligibility"]
    risk_ok        = result.risk_tier == gt["risk_tier"]
    compliance_ok  = result.compliance_status == gt["compliance_status"]
    overall        = policy_ok and eligibility_ok and risk_ok and compliance_ok

    return {
        "overall": overall,
        "policy": policy_ok,
        "eligibility": eligibility_ok,
        "risk_tier": risk_ok,
        "compliance": compliance_ok
    }


# =============================================================================
# FULL METRICS REPORT
# =============================================================================

def compute_full_metrics(exp: ExperimentResult, cases: list[InsuranceCase]) -> dict:
    """
    Compute all metrics for a single experiment run.
    Returns a nested dict of metric categories.
    """
    n = len(exp.case_results)

    # Accuracy per case
    accuracy_results = [calculate_accuracy(r) for r in exp.case_results]
    overall_accuracy = sum(1 for a in accuracy_results if a["overall"]) / n * 100
    policy_accuracy  = sum(1 for a in accuracy_results if a["policy"]) / n * 100
    elig_accuracy    = sum(1 for a in accuracy_results if a["eligibility"]) / n * 100
    risk_accuracy    = sum(1 for a in accuracy_results if a["risk_tier"]) / n * 100
    comp_accuracy    = sum(1 for a in accuracy_results if a["compliance"]) / n * 100

    # Message-level error stats
    all_messages = [m for r in exp.case_results for m in r.messages]
    parse_error_count    = sum(1 for m in all_messages if m.parse_error)
    ambiguity_count      = sum(1 for m in all_messages if m.ambiguity_flag)
    total_msg_count      = len(all_messages)
    parse_error_rate     = round(parse_error_count / total_msg_count * 100, 1) if total_msg_count else 0

    # Pipeline-level error stats
    all_errors       = [e for r in exp.case_results for e in r.errors]
    avg_errors_case  = round(len(all_errors) / n, 2)
    avg_exchanges    = round(sum(r.exchange_count for r in exp.case_results) / n, 2)

    return {
        "mode": exp.mode,
        "n_cases": n,
        "task_success_rate": exp.success_rate,
        "accuracy": {
            "overall_pct": round(overall_accuracy, 1),
            "policy_pct":  round(policy_accuracy, 1),
            "eligibility_pct": round(elig_accuracy, 1),
            "risk_tier_pct":   round(risk_accuracy, 1),
            "compliance_pct":  round(comp_accuracy, 1)
        },
        "communication": {
            "total_messages": total_msg_count,
            "avg_exchanges_per_case": avg_exchanges,
            "parse_errors": parse_error_count,
            "parse_error_rate_pct": parse_error_rate,
            "ambiguity_count": ambiguity_count
        },
        "errors": {
            "total_errors": len(all_errors),
            "avg_errors_per_case": avg_errors_case
        },
        "per_case": [
            {
                "case_id": r.case_id,
                "success": r.success,
                "accuracy": accuracy_results[i],
                "errors": len(r.errors),
                "exchanges": r.exchange_count,
                "eligibility": r.eligibility,
                "risk_tier": r.risk_tier,
                "premium": r.premium_estimate
            }
            for i, r in enumerate(exp.case_results)
        ]
    }


# =============================================================================
# COMPARISON TABLE PRINTER
# =============================================================================

def print_comparison_table(structured_metrics: dict, freetext_metrics: dict) -> str:
    """
    Print a formatted ASCII comparison table to stdout and return it as a string.
    """
    lines = []

    def row(label, s_val, f_val, better="higher"):
        s_str = str(s_val)
        f_str = str(f_val)
        try:
            s_num = float(str(s_val).replace('%', ''))
            f_num = float(str(f_val).replace('%', ''))
            if better == "higher":
                winner = "✅ JSON" if s_num >= f_num else "✅ Text"
            else:
                winner = "✅ JSON" if s_num <= f_num else "✅ Text"
        except:
            winner = "—"
        lines.append(f"  {label:<38} {s_str:>12}  {f_str:>12}  {winner}")

    header = (
        f"\n{'═'*75}\n"
        f"  {'METRIC':<38} {'STRUCTURED':>12}  {'FREE-TEXT':>12}  {'WINNER'}\n"
        f"{'═'*75}"
    )
    lines.append(header)

    lines.append("\n  ── TASK PERFORMANCE ──")
    row("Task Success Rate (%)",
        f"{structured_metrics['task_success_rate']}%",
        f"{freetext_metrics['task_success_rate']}%",
        "higher")
    row("Overall Decision Accuracy (%)",
        f"{structured_metrics['accuracy']['overall_pct']}%",
        f"{freetext_metrics['accuracy']['overall_pct']}%",
        "higher")
    row("Policy Recommendation Accuracy (%)",
        f"{structured_metrics['accuracy']['policy_pct']}%",
        f"{freetext_metrics['accuracy']['policy_pct']}%",
        "higher")
    row("Eligibility Accuracy (%)",
        f"{structured_metrics['accuracy']['eligibility_pct']}%",
        f"{freetext_metrics['accuracy']['eligibility_pct']}%",
        "higher")
    row("Risk Tier Accuracy (%)",
        f"{structured_metrics['accuracy']['risk_tier_pct']}%",
        f"{freetext_metrics['accuracy']['risk_tier_pct']}%",
        "higher")
    row("Compliance Accuracy (%)",
        f"{structured_metrics['accuracy']['compliance_pct']}%",
        f"{freetext_metrics['accuracy']['compliance_pct']}%",
        "higher")

    lines.append("\n  ── COMMUNICATION EFFICIENCY ──")
    row("Total Messages Exchanged",
        structured_metrics['communication']['total_messages'],
        freetext_metrics['communication']['total_messages'],
        "lower")
    row("Avg Exchanges per Case",
        structured_metrics['communication']['avg_exchanges_per_case'],
        freetext_metrics['communication']['avg_exchanges_per_case'],
        "lower")

    lines.append("\n  ── ERROR ANALYSIS ──")
    row("Parse Error Count",
        structured_metrics['communication']['parse_errors'],
        freetext_metrics['communication']['parse_errors'],
        "lower")
    row("Parse Error Rate (%)",
        f"{structured_metrics['communication']['parse_error_rate_pct']}%",
        f"{freetext_metrics['communication']['parse_error_rate_pct']}%",
        "lower")
    row("Ambiguity Count",
        structured_metrics['communication']['ambiguity_count'],
        freetext_metrics['communication']['ambiguity_count'],
        "lower")
    row("Total Pipeline Errors",
        structured_metrics['errors']['total_errors'],
        freetext_metrics['errors']['total_errors'],
        "lower")
    row("Avg Errors per Case",
        structured_metrics['errors']['avg_errors_per_case'],
        freetext_metrics['errors']['avg_errors_per_case'],
        "lower")

    lines.append(f"\n{'═'*75}\n")

    table = "\n".join(lines)
    print(table)
    logger.info("Comparison table generated")
    return table


# =============================================================================
# PER-CASE DETAIL TABLE
# =============================================================================

def print_per_case_table(structured_metrics: dict, freetext_metrics: dict) -> str:
    """Print per-case accuracy comparison."""
    lines = []
    lines.append(f"\n{'─'*100}")
    lines.append(f"  PER-CASE RESULTS COMPARISON")
    lines.append(f"{'─'*100}")
    lines.append(
        f"  {'Case':10} {'Mode':12} {'Success':8} "
        f"{'Eligibility':14} {'Risk':10} {'Errors':7} {'Acc':6}"
    )
    lines.append(f"{'─'*100}")

    for s, f in zip(structured_metrics["per_case"], freetext_metrics["per_case"]):
        gt = GROUND_TRUTH.get(s["case_id"], {})
        for item, mode_label in [(s, "STRUCT"), (f, "FREETEXT")]:
            acc_mark = "✅" if item["accuracy"]["overall"] else "❌"
            lines.append(
                f"  {item['case_id']:10} {mode_label:12} "
                f"{'✅' if item['success'] else '❌':8} "
                f"{item['eligibility']:14} {item['risk_tier']:10} "
                f"{item['errors']:7} {acc_mark:6}"
            )
        lines.append(
            f"  {'GT':10} {'─':12} {'─':8} "
            f"{gt.get('eligibility','─'):14} {gt.get('risk_tier','─'):10}"
        )
        lines.append(f"  {'─'*90}")

    result = "\n".join(lines)
    print(result)
    return result


# =============================================================================
# FAILURE ANALYSIS
# =============================================================================

def analyze_failures(structured_metrics: dict, freetext_metrics: dict) -> str:
    """
    Textual analysis of where free-text fails and where structured excels.
    """
    lines = [
        "\n" + "═"*70,
        "  FAILURE ANALYSIS",
        "═"*70,
        "",
        "FREE-TEXT FAILURE PATTERNS:",
        "─"*50,
    ]

    for case_data in freetext_metrics["per_case"]:
        if not case_data["accuracy"]["overall"]:
            failures = [k for k, v in case_data["accuracy"].items()
                        if k != "overall" and not v]
            lines.append(
                f"  • {case_data['case_id']}: Failed fields → {', '.join(failures)} "
                f"| Errors: {case_data['errors']}"
            )

    lines += [
        "",
        "ROOT CAUSES (Free-Text):",
        "  1. Income extraction: regex fails on varied number formats",
        "  2. Risk level: ambiguous adjectives ('pretty high', 'somewhat medium')",
        "  3. BMI / smoking lost: not always included in natural language",
        "  4. Case ID lost: no structured field → compliance agent can't cross-reference",
        "  5. Condition parsing: 'no known conditions' may not match keyword 'none'",
        "",
        "STRUCTURED FORMAT ADVANTAGES:",
        "  1. All fields explicitly typed and named (no guessing)",
        "  2. Schema enforcement ensures completeness",
        "  3. Numeric fields (income, premium) preserved exactly",
        "  4. Boolean fields (smoking) never ambiguous",
        "  5. Case ID tracked end-to-end for audit trail",
        "",
        "STRUCTURED FORMAT LIMITATIONS:",
        "  1. Less human-readable without tooling",
        "  2. Schema changes require all agents to update",
        "  3. Cannot express nuanced context ('client is anxious about premiums')",
        "  4. Verbose — higher byte overhead per message",
        "",
        "═"*70
    ]

    result = "\n".join(lines)
    print(result)
    return result
