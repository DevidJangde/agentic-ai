"""
=============================================================================
MULTI-AGENT INSURANCE ADVISORY SYSTEM
File: simulation.py
Description: Communication manager, pipeline orchestrator, and
             simulation environment for running experiments.
=============================================================================
"""

import logging
import json
import time
from dataclasses import dataclass, field
from typing import Optional

from agents import (
    InsuranceCase, AdvisoryResult, Message,
    UserAgent, PolicyRecommendationAgent,
    RiskAssessmentAgent, ComplianceAgent
)

# =============================================================================
# LOGGING SETUP
# =============================================================================

def setup_logging(log_file: str = "mas_simulation.log", level=logging.DEBUG):
    """Configure logging to both console and file."""
    fmt = "%(asctime)s | %(levelname)-8s | %(name)-35s | %(message)s"
    logging.basicConfig(
        level=level,
        format=fmt,
        handlers=[
            logging.FileHandler(log_file, mode='w'),
            logging.StreamHandler()
        ]
    )


# =============================================================================
# COMMUNICATION MANAGER
# =============================================================================

class CommunicationManager:
    """
    Acts as the message bus between agents.
    Records every message exchanged for analysis.
    Can operate in "structured" or "free_text" mode.
    """

    def __init__(self, mode: str = "structured"):
        self.mode = mode
        self.message_log: list[Message] = []
        self.logger = logging.getLogger("InsuranceMAS.CommManager")

    def send(self, msg: Message) -> None:
        """Log and record a message transmission."""
        self.message_log.append(msg)
        self._print_message(msg)

    def _print_message(self, msg: Message) -> None:
        """Pretty-print a message to the logger."""
        mode_tag = "📋 JSON" if msg.mode == "structured" else "💬 TEXT"
        error_tag = " ⚠️ PARSE_ERROR" if msg.parse_error else ""
        ambig_tag = " 🌀 AMBIGUOUS" if msg.ambiguity_flag else ""

        if msg.mode == "structured":
            content_preview = json.dumps(msg.content, indent=2)
        else:
            content_preview = msg.content

        self.logger.info(
            f"\n{'─'*70}\n"
            f"  {mode_tag}{error_tag}{ambig_tag}\n"
            f"  Step {msg.step}: {msg.sender} → {msg.recipient}\n"
            f"  Content:\n{content_preview}\n"
            f"{'─'*70}"
        )

    def get_stats(self) -> dict:
        """Return summary statistics for all recorded messages."""
        total     = len(self.message_log)
        errors    = sum(1 for m in self.message_log if m.parse_error)
        ambiguous = sum(1 for m in self.message_log if m.ambiguity_flag)
        return {
            "total_messages": total,
            "parse_errors": errors,
            "ambiguous_messages": ambiguous,
            "error_rate": round(errors / total, 3) if total > 0 else 0
        }

    def reset(self):
        """Clear the message log between cases."""
        self.message_log.clear()


# =============================================================================
# PIPELINE ORCHESTRATOR
# =============================================================================

class InsurancePipeline:
    """
    Orchestrates the 4-agent pipeline for a single insurance case.

    Flow:
        InsuranceCase → UserAgent
                      → PolicyRecommendationAgent
                      → RiskAssessmentAgent
                      → ComplianceAgent
                      → AdvisoryResult
    """

    def __init__(self, mode: str = "structured"):
        self.mode = mode
        self.comm_mgr = CommunicationManager(mode)
        # Instantiate all agents with the same communication mode
        self.user_agent   = UserAgent(mode)
        self.policy_agent = PolicyRecommendationAgent(mode)
        self.risk_agent   = RiskAssessmentAgent(mode)
        self.compliance   = ComplianceAgent(mode)
        self.logger = logging.getLogger("InsuranceMAS.Pipeline")

    def run(self, case: InsuranceCase) -> AdvisoryResult:
        """
        Execute the full pipeline for a given case.
        Returns a populated AdvisoryResult.
        """
        self.comm_mgr.reset()
        all_errors = []

        self.logger.info(f"\n{'═'*70}")
        self.logger.info(f"  PIPELINE START — Case: {case.case_id} | Mode: {self.mode.upper()}")
        self.logger.info(f"{'═'*70}")

        # ---- STEP 1: User Agent → Policy Agent ----
        msg1 = self.user_agent.process_case(case, step=1)
        self.comm_mgr.send(msg1)

        # ---- STEP 2: Policy Agent → Risk Agent ----
        msg2, errs2 = self.policy_agent.process(msg1, step=2)
        all_errors.extend(errs2)
        self.comm_mgr.send(msg2)

        # ---- STEP 3: Risk Agent → Compliance Agent ----
        msg3, errs3 = self.risk_agent.process(msg2, step=3)
        all_errors.extend(errs3)
        self.comm_mgr.send(msg3)

        # ---- STEP 4: Compliance Agent → Final Result ----
        result, errs4 = self.compliance.process(msg3, step=4)
        all_errors.extend(errs4)

        # Attach all messages and errors to result
        result.messages     = list(self.comm_mgr.message_log)
        result.errors       = all_errors
        result.exchange_count = len(self.comm_mgr.message_log)

        # Override case_id if it got lost (free-text mode)
        if result.case_id == "unknown":
            result.case_id = case.case_id

        self.logger.info(f"\n{'═'*70}")
        self.logger.info(f"  PIPELINE END — Case: {case.case_id}")
        self.logger.info(f"  Result: {result.eligibility.upper()} | "
                         f"Risk: {result.risk_tier} | "
                         f"Success: {result.success} | "
                         f"Errors: {len(all_errors)}")
        self.logger.info(f"{'═'*70}\n")

        return result


# =============================================================================
# TEST SCENARIOS
# =============================================================================

def get_test_cases() -> list[InsuranceCase]:
    """
    Return 5 diverse insurance cases covering different risk profiles,
    ages, health conditions, and coverage types.
    """
    return [
        InsuranceCase(
            case_id="CASE_001",
            name="Alice Johnson",
            age=32,
            income=75000,
            health_condition="none",
            risk_profile="low",
            coverage_requested="health",
            existing_policies=["auto"],
            smoking=False,
            bmi=23.0,
            occupation="software_engineer"
        ),
        InsuranceCase(
            case_id="CASE_002",
            name="Bob Martinez",
            age=58,
            income=120000,
            health_condition="hypertension",
            risk_profile="medium",
            coverage_requested="life",
            existing_policies=["home", "auto"],
            smoking=True,
            bmi=28.5,
            occupation="manager"
        ),
        InsuranceCase(
            case_id="CASE_003",
            name="Carol Chen",
            age=45,
            income=38000,
            health_condition="diabetes",
            risk_profile="high",
            coverage_requested="health",
            existing_policies=[],
            smoking=False,
            bmi=31.2,
            occupation="retail_worker"
        ),
        InsuranceCase(
            case_id="CASE_004",
            name="David Kumar",
            age=72,
            income=95000,
            health_condition="none",
            risk_profile="medium",
            coverage_requested="life",
            existing_policies=["home"],
            smoking=False,
            bmi=24.0,
            occupation="retired"
        ),
        InsuranceCase(
            case_id="CASE_005",
            name="Emma Thompson",
            age=29,
            income=52000,
            health_condition="asthma",
            risk_profile="low",
            coverage_requested="auto",
            existing_policies=["health"],
            smoking=False,
            bmi=21.5,
            occupation="teacher"
        ),
    ]


# =============================================================================
# SIMULATION RUNNER
# =============================================================================

@dataclass
class ExperimentResult:
    """Container for all results from one experiment run (one mode, all cases)."""
    mode: str
    case_results: list[AdvisoryResult] = field(default_factory=list)
    total_errors: int = 0
    total_exchanges: int = 0
    successful_cases: int = 0
    parse_errors: int = 0
    ambiguity_count: int = 0

    def compute_metrics(self):
        """Aggregate metrics across all cases."""
        self.total_errors    = sum(len(r.errors) for r in self.case_results)
        self.total_exchanges = sum(r.exchange_count for r in self.case_results)
        self.successful_cases = sum(1 for r in self.case_results if r.success)
        self.parse_errors    = sum(
            sum(1 for m in r.messages if m.parse_error) for r in self.case_results
        )
        self.ambiguity_count = sum(
            sum(1 for m in r.messages if m.ambiguity_flag) for r in self.case_results
        )

    @property
    def success_rate(self) -> float:
        n = len(self.case_results)
        return round(self.successful_cases / n * 100, 1) if n else 0

    @property
    def avg_exchanges(self) -> float:
        n = len(self.case_results)
        return round(self.total_exchanges / n, 2) if n else 0

    @property
    def error_rate(self) -> float:
        n = len(self.case_results)
        return round(self.total_errors / n, 2) if n else 0


class SimulationRunner:
    """
    Runs the full experiment: both modes on all test cases.
    Returns structured ExperimentResult objects for analysis.
    """

    def __init__(self):
        self.logger = logging.getLogger("InsuranceMAS.Runner")

    def run_mode(self, mode: str, cases: list[InsuranceCase]) -> ExperimentResult:
        """Run all test cases under one communication mode."""
        exp = ExperimentResult(mode=mode)
        pipeline = InsurancePipeline(mode=mode)

        self.logger.info(f"\n{'#'*70}")
        self.logger.info(f"  EXPERIMENT: Mode = {mode.upper()}")
        self.logger.info(f"{'#'*70}")

        for case in cases:
            result = pipeline.run(case)
            exp.case_results.append(result)
            # Re-init pipeline to reset comm manager between cases
            pipeline = InsurancePipeline(mode=mode)

        exp.compute_metrics()
        return exp

    def run_all(self, cases: list[InsuranceCase]) -> tuple[ExperimentResult, ExperimentResult]:
        """Run experiment for both modes. Returns (structured_result, freetext_result)."""
        structured = self.run_mode("structured", cases)
        free_text  = self.run_mode("free_text",  cases)
        return structured, free_text
