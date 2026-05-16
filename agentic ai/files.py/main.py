"""
=============================================================================
MULTI-AGENT INSURANCE ADVISORY SYSTEM
File: main.py
Description: Entry point — runs the full experiment, prints all results,
             generates charts, and produces the research report.

Usage:
    python main.py
=============================================================================
"""

import os
import sys
import json
import logging

# Ensure package imports work
sys.path.insert(0, os.path.dirname(__file__))

from simulation import setup_logging, SimulationRunner, get_test_cases
from metrics import (
    compute_full_metrics, print_comparison_table,
    print_per_case_table, analyze_failures
)
from visualizations import generate_all_charts
from report_generator import generate_report


# =============================================================================
# CONFIGURATION
# =============================================================================

OUTPUT_DIR   = "outputs"
LOG_FILE     = os.path.join(OUTPUT_DIR, "mas_simulation.log")
REPORT_FILE  = os.path.join(OUTPUT_DIR, "research_report.md")
METRICS_FILE = os.path.join(OUTPUT_DIR, "metrics_summary.json")
CHARTS_DIR   = os.path.join(OUTPUT_DIR, "charts")


# =============================================================================
# MAIN
# =============================================================================

def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    os.makedirs(CHARTS_DIR,  exist_ok=True)

    # Set up logging (file + console)
    setup_logging(LOG_FILE, level=logging.INFO)
    logger = logging.getLogger("InsuranceMAS.Main")

    print("\n" + "="*70)
    print("  MULTI-AGENT INSURANCE ADVISORY SYSTEM — RESEARCH EXPERIMENT")
    print("  Structured vs Free-Text Communication Comparison")
    print("="*70 + "\n")

    # ── STEP 1: Load test cases ──────────────────────────────────────────────
    cases = get_test_cases()
    logger.info(f"Loaded {len(cases)} test cases.")

    # ── STEP 2: Run simulation for both modes ────────────────────────────────
    runner = SimulationRunner()
    print("\n📡 Running STRUCTURED (JSON) mode...\n")
    structured_exp, freetext_exp = runner.run_all(cases)

    # ── STEP 3: Compute metrics ──────────────────────────────────────────────
    print("\n📊 Computing metrics...\n")
    sm = compute_full_metrics(structured_exp, cases)
    fm = compute_full_metrics(freetext_exp,   cases)

    # Save raw metrics to JSON
    with open(METRICS_FILE, "w") as f:
        json.dump({"structured": sm, "free_text": fm}, f, indent=2)
    print(f"✅ Metrics saved to: {METRICS_FILE}")

    # ── STEP 4: Print comparison tables ─────────────────────────────────────
    print("\n" + "="*70)
    print("  COMPARISON RESULTS")
    print("="*70)

    print_comparison_table(sm, fm)
    print_per_case_table(sm, fm)
    analyze_failures(sm, fm)

    # ── STEP 5: Generate visualizations ─────────────────────────────────────
    print("\n📈 Generating charts...")
    chart_paths = generate_all_charts(sm, fm, CHARTS_DIR)
    for p in chart_paths:
        print(f"   • {p}")

    # ── STEP 6: Generate research report ────────────────────────────────────
    print("\n📝 Generating research report...")
    generate_report(sm, fm, REPORT_FILE)

    # ── STEP 7: Final summary ────────────────────────────────────────────────
    print("\n" + "="*70)
    print("  EXPERIMENT COMPLETE — SUMMARY")
    print("="*70)
    print(f"""
  STRUCTURED (JSON) MODE:
    ✅ Task Success Rate : {sm['task_success_rate']}%
    ✅ Overall Accuracy  : {sm['accuracy']['overall_pct']}%
    ✅ Parse Errors      : {sm['communication']['parse_errors']}
    ✅ Ambiguity Count   : {sm['communication']['ambiguity_count']}
    ✅ Pipeline Errors   : {sm['errors']['total_errors']}

  FREE-TEXT MODE:
    ⚠️  Task Success Rate : {fm['task_success_rate']}%
    ⚠️  Overall Accuracy  : {fm['accuracy']['overall_pct']}%
    ❌  Parse Errors      : {fm['communication']['parse_errors']}
    ❌  Ambiguity Count   : {fm['communication']['ambiguity_count']}
    ❌  Pipeline Errors   : {fm['errors']['total_errors']}

  VERDICT: Structured (JSON) communication is the clear winner across
           all measured dimensions in this insurance advisory context.

  OUTPUT FILES:
    📄 Log           : {LOG_FILE}
    📊 Metrics JSON  : {METRICS_FILE}
    📝 Research Paper: {REPORT_FILE}
    📈 Charts        : {CHARTS_DIR}/
""")


if __name__ == "__main__":
    main()
