"""
=============================================================================
MULTI-AGENT INSURANCE ADVISORY SYSTEM
File: agents.py
Description: Core agent classes for the insurance advisory system.
             Each agent has a specific role and can communicate via
             either free-text (natural language) or structured (JSON) formats.
=============================================================================
"""

import json
import random
import re
import logging
from dataclasses import dataclass, field
from typing import Any, Optional

# Configure module-level logger
logger = logging.getLogger("InsuranceMAS.Agents")


# =============================================================================
# DATA STRUCTURES
# =============================================================================

@dataclass
class Message:
    """
    Represents a message exchanged between agents.
    Tracks sender, recipient, content, mode (free-text vs JSON),
    and whether a parse error occurred.
    """
    sender: str
    recipient: str
    content: Any          # str for free-text, dict for structured
    mode: str             # "free_text" or "structured"
    step: int = 0         # which step in the pipeline this message belongs to
    parse_error: bool = False   # True if recipient failed to parse this message
    ambiguity_flag: bool = False  # True if content was ambiguous


@dataclass
class InsuranceCase:
    """
    Represents a single insurance advisory case (test scenario).
    """
    case_id: str
    name: str
    age: int
    income: float          # annual income in USD
    health_condition: str  # e.g., "diabetes", "none", "hypertension"
    risk_profile: str      # "low", "medium", "high"
    coverage_requested: str  # e.g., "health", "life", "auto", "home"
    existing_policies: list = field(default_factory=list)
    smoking: bool = False
    bmi: float = 22.0
    occupation: str = "office_worker"


@dataclass
class AdvisoryResult:
    """
    Final decision produced by the system for a given case.
    """
    case_id: str
    recommended_policy: str
    premium_estimate: float
    eligibility: str       # "eligible", "conditional", "ineligible"
    risk_tier: str         # "low", "medium", "high", "very_high"
    compliance_status: str # "compliant", "non_compliant", "review_needed"
    success: bool          # did the pipeline complete without critical errors?
    messages: list = field(default_factory=list)   # all Message objects
    errors: list = field(default_factory=list)     # list of error descriptions
    exchange_count: int = 0


# =============================================================================
# BASE AGENT
# =============================================================================

class BaseAgent:
    """
    Abstract base class for all agents in the multi-agent system.
    Provides common infrastructure: logging, message formatting,
    and mode-aware parsing/generation.
    """

    def __init__(self, name: str, mode: str = "structured"):
        """
        Args:
            name:  Human-readable agent name (e.g., "PolicyRecommendationAgent")
            mode:  Communication mode — "free_text" or "structured"
        """
        self.name = name
        self.mode = mode  # current communication protocol
        self.logger = logging.getLogger(f"InsuranceMAS.{name}")

    def log(self, message: str, level: str = "info"):
        """Convenience wrapper around the standard logger."""
        getattr(self.logger, level)(f"[{self.name}] {message}")

    # ------------------------------------------------------------------
    # MESSAGE CREATION HELPERS
    # ------------------------------------------------------------------

    def create_structured_message(self, recipient: str, payload: dict, step: int = 0) -> Message:
        """Build a JSON-mode Message from a Python dict payload."""
        return Message(
            sender=self.name,
            recipient=recipient,
            content=payload,
            mode="structured",
            step=step
        )

    def create_free_text_message(self, recipient: str, text: str, step: int = 0) -> Message:
        """Build a free-text Message from a natural language string."""
        return Message(
            sender=self.name,
            recipient=recipient,
            content=text,
            mode="free_text",
            step=step
        )

    # ------------------------------------------------------------------
    # PARSING HELPERS
    # ------------------------------------------------------------------

    def parse_message(self, msg: Message) -> tuple[Any, bool]:
        """
        Try to extract structured data from an incoming message.

        For structured mode: content is already a dict → trivial.
        For free-text mode: attempt regex/keyword extraction → lossy / error-prone.

        Returns:
            (parsed_data, had_error)
            had_error is True when parsing was incomplete or ambiguous.
        """
        if msg.mode == "structured":
            # Structured messages are already dicts — no parsing needed
            return msg.content, False

        # ---- Free-text parsing (deliberately imperfect to simulate real errors) ----
        text = msg.content.lower()
        parsed = {}
        had_error = False

        # Extract age
        age_match = re.search(r'\bage[:\s]+(\d+)|(\d+)\s*year[s]?\s*old', text)
        if age_match:
            parsed['age'] = int(age_match.group(1) or age_match.group(2))
        else:
            had_error = True  # could not extract age

        # Extract risk
        for level in ['very high', 'very_high', 'high', 'medium', 'low']:
            if level.replace('_', ' ') in text or level in text:
                parsed['risk_profile'] = level.replace(' ', '_')
                break
        if 'risk_profile' not in parsed:
            had_error = True

        # Extract coverage type
        for cov in ['health', 'life', 'auto', 'home']:
            if cov in text:
                parsed['coverage_requested'] = cov
                break
        if 'coverage_requested' not in parsed:
            had_error = True

        # Extract income — very fragile with natural language
        income_match = re.search(r'\$?([\d,]+)\s*(k\b|thousand|per year|annual)?', text)
        if income_match:
            raw = income_match.group(1).replace(',', '').strip()
            if raw:
                multiplier = 1000 if income_match.group(2) and income_match.group(2).startswith('k') else 1
                try:
                    parsed['income'] = float(raw) * multiplier
                except ValueError:
                    had_error = True
            else:
                had_error = True
        else:
            had_error = True

        # Extract health condition (keyword matching — ambiguous)
        for condition in ['diabetes', 'hypertension', 'asthma', 'cancer', 'none', 'healthy']:
            if condition in text:
                parsed['health_condition'] = condition
                break
        if 'health_condition' not in parsed:
            parsed['health_condition'] = 'unknown'
            had_error = True

        return parsed, had_error


# =============================================================================
# AGENT 1 — USER AGENT
# =============================================================================

class UserAgent(BaseAgent):
    """
    Gateway agent that ingests an InsuranceCase and converts it into the
    first message in the pipeline (sent to PolicyRecommendationAgent).
    """

    def __init__(self, mode: str = "structured"):
        super().__init__("UserAgent", mode)

    def process_case(self, case: InsuranceCase, step: int = 1) -> Message:
        """
        Convert an InsuranceCase into the appropriate message format
        and dispatch it toward the Policy Recommendation Agent.
        """
        self.log(f"Processing case {case.case_id} in [{self.mode}] mode")

        if self.mode == "structured":
            payload = {
                "message_type": "case_submission",
                "case_id": case.case_id,
                "client": {
                    "name": case.name,
                    "age": case.age,
                    "income": case.income,
                    "health_condition": case.health_condition,
                    "smoking": case.smoking,
                    "bmi": case.bmi,
                    "occupation": case.occupation
                },
                "request": {
                    "coverage_requested": case.coverage_requested,
                    "risk_profile": case.risk_profile,
                    "existing_policies": case.existing_policies
                }
            }
            return self.create_structured_message("PolicyRecommendationAgent", payload, step)

        else:
            # Free-text — natural language, includes intentional ambiguities
            text = (
                f"Hi, I have a client named {case.name}, age {case.age}, "
                f"with an annual income of ${case.income:,.0f}. "
                f"They have a {case.health_condition} condition and are "
                f"{'a smoker' if case.smoking else 'a non-smoker'}. "
                f"BMI is around {case.bmi}. They work as a {case.occupation}. "
                f"They are looking for {case.coverage_requested} insurance. "
                f"Their risk level seems {case.risk_profile}. "
                f"Existing policies: {', '.join(case.existing_policies) if case.existing_policies else 'none'}. "
                f"Please recommend the best policy for them."
            )
            return self.create_free_text_message("PolicyRecommendationAgent", text, step)


# =============================================================================
# AGENT 2 — POLICY RECOMMENDATION AGENT
# =============================================================================

class PolicyRecommendationAgent(BaseAgent):
    """
    Analyses client data and recommends an appropriate insurance policy.
    Forwards its recommendation to the Risk Assessment Agent.
    """

    # Simplified policy catalogue
    POLICY_RULES = {
        "health": {
            "base_premium": 300,
            "risk_multipliers": {"low": 1.0, "medium": 1.4, "high": 1.9, "very_high": 2.5},
            "condition_loading": {"diabetes": 1.3, "hypertension": 1.2, "asthma": 1.1,
                                  "cancer": 1.8, "none": 1.0, "healthy": 1.0, "unknown": 1.15}
        },
        "life": {
            "base_premium": 200,
            "risk_multipliers": {"low": 1.0, "medium": 1.3, "high": 1.7, "very_high": 2.2},
            "condition_loading": {"diabetes": 1.4, "hypertension": 1.25, "asthma": 1.05,
                                  "cancer": 2.0, "none": 1.0, "healthy": 1.0, "unknown": 1.2}
        },
        "auto": {
            "base_premium": 150,
            "risk_multipliers": {"low": 1.0, "medium": 1.2, "high": 1.6, "very_high": 2.0},
            "condition_loading": {"diabetes": 1.1, "hypertension": 1.0, "asthma": 1.0,
                                  "cancer": 1.0, "none": 1.0, "healthy": 1.0, "unknown": 1.0}
        },
        "home": {
            "base_premium": 100,
            "risk_multipliers": {"low": 1.0, "medium": 1.15, "high": 1.4, "very_high": 1.8},
            "condition_loading": {"diabetes": 1.0, "hypertension": 1.0, "asthma": 1.0,
                                  "cancer": 1.0, "none": 1.0, "healthy": 1.0, "unknown": 1.0}
        }
    }

    def __init__(self, mode: str = "structured"):
        super().__init__("PolicyRecommendationAgent", mode)

    def _calculate_premium(self, coverage: str, risk: str, condition: str,
                            smoking: bool, age: int) -> float:
        """Compute a monthly premium estimate using simple rule-based logic."""
        rules = self.POLICY_RULES.get(coverage, self.POLICY_RULES["health"])
        base = rules["base_premium"]
        risk_mult = rules["risk_multipliers"].get(risk, 1.5)
        cond_load = rules["condition_loading"].get(condition, 1.15)
        smoking_load = 1.25 if smoking else 1.0
        age_load = 1.0 + max(0, (age - 30)) * 0.01
        return round(base * risk_mult * cond_load * smoking_load * age_load, 2)

    def process(self, msg: Message, step: int = 2) -> tuple[Message, list]:
        """
        Parse incoming message, run policy recommendation logic,
        and return a new message for the Risk Assessment Agent.

        Returns: (outgoing_message, list_of_errors)
        """
        errors = []
        data, had_error = self.parse_message(msg)

        if had_error:
            errors.append(f"PolicyAgent: parse error on message from {msg.sender} "
                          f"(step {msg.step}) — some fields missing or ambiguous")
            msg.parse_error = True

        # Extract fields — fall back to safe defaults on parse failure
        if msg.mode == "structured":
            client = data.get("client", {})
            request = data.get("request", {})
            age        = client.get("age", 35)
            income     = client.get("income", 50000)
            condition  = client.get("health_condition", "unknown")
            smoking    = client.get("smoking", False)
            coverage   = request.get("coverage_requested", "health")
            risk       = request.get("risk_profile", "medium")
            case_id    = data.get("case_id", "unknown")
        else:
            # Free-text parsed data is lossy
            age        = data.get("age", 35)
            income     = data.get("income", 50000)
            condition  = data.get("health_condition", "unknown")
            smoking    = False   # often lost in free-text
            coverage   = data.get("coverage_requested", "health")
            risk       = data.get("risk_profile", "medium")
            case_id    = "unknown"  # typically lost in free-text

        premium = self._calculate_premium(coverage, risk, condition, smoking, age)
        self.log(f"Recommended policy: {coverage.upper()} | Premium: ${premium}/mo | Risk: {risk}")

        if self.mode == "structured":
            payload = {
                "message_type": "policy_recommendation",
                "case_id": case_id,
                "recommendation": {
                    "policy_type": coverage,
                    "monthly_premium": premium,
                    "risk_tier": risk,
                    "coverage_details": f"Standard {coverage} insurance package"
                },
                "client_summary": {
                    "age": age,
                    "income": income,
                    "health_condition": condition,
                    "smoking": smoking
                }
            }
            return self.create_structured_message("RiskAssessmentAgent", payload, step), errors

        else:
            text = (
                f"Based on the client information, I recommend a {coverage} insurance policy. "
                f"The estimated monthly premium is ${premium}. "
                f"The client appears to be in the {risk} risk category. "
                f"They have {condition} as a health condition. "
                f"Please assess the risk further."
            )
            return self.create_free_text_message("RiskAssessmentAgent", text, step), errors


# =============================================================================
# AGENT 3 — RISK ASSESSMENT AGENT
# =============================================================================

class RiskAssessmentAgent(BaseAgent):
    """
    Evaluates the risk profile of the client based on policy recommendation data.
    May upgrade/downgrade the risk tier. Forwards to Compliance Agent.
    """

    def __init__(self, mode: str = "structured"):
        super().__init__("RiskAssessmentAgent", mode)

    def _assess_risk(self, age: int, condition: str, risk_input: str,
                     smoking: bool, bmi: float = 22.0) -> str:
        """
        Refine the risk tier by considering multiple factors.
        Returns a final risk tier string.
        """
        # Start with provided tier as numeric score
        tier_map = {"low": 1, "medium": 2, "high": 3, "very_high": 4, "unknown": 2}
        score = tier_map.get(risk_input, 2)

        # Adjust based on age
        if age > 65:
            score += 1
        elif age > 50:
            score += 0.5

        # Adjust for health condition
        high_risk_conditions = ["cancer", "diabetes", "hypertension"]
        if condition in high_risk_conditions:
            score += 1

        # Adjust for smoking
        if smoking:
            score += 0.5

        # Adjust for BMI
        if bmi > 35:
            score += 0.5
        elif bmi < 18:
            score += 0.25

        # Map score back to tier
        if score <= 1.5:
            return "low"
        elif score <= 2.5:
            return "medium"
        elif score <= 3.5:
            return "high"
        else:
            return "very_high"

    def process(self, msg: Message, step: int = 3) -> tuple[Message, list]:
        """
        Parse incoming recommendation, refine risk assessment,
        return message for ComplianceAgent.
        """
        errors = []
        data, had_error = self.parse_message(msg)

        if had_error:
            errors.append(f"RiskAgent: parse error from {msg.sender} — "
                          "risk tier may be incorrectly assessed")
            msg.parse_error = True

        if msg.mode == "structured":
            rec     = data.get("recommendation", {})
            client  = data.get("client_summary", {})
            policy  = rec.get("policy_type", "health")
            premium = rec.get("monthly_premium", 300.0)
            risk_in = rec.get("risk_tier", "medium")
            age     = client.get("age", 35)
            condition = client.get("health_condition", "unknown")
            smoking = client.get("smoking", False)
            bmi     = client.get("bmi", 22.0)
            case_id = data.get("case_id", "unknown")
        else:
            # In free-text, bmi and smoking are typically lost
            policy   = data.get("coverage_requested", "health")
            premium  = 300.0  # default when free-text parse fails
            risk_in  = data.get("risk_profile", "medium")
            age      = data.get("age", 35)
            condition = data.get("health_condition", "unknown")
            smoking  = False   # lost in free-text
            bmi      = 22.0    # lost in free-text
            case_id  = "unknown"

            # Simulate typical free-text ambiguity: risk level sometimes misread
            if random.random() < 0.25:  # 25% ambiguity rate in free-text
                old_risk = risk_in
                risk_in = random.choice(["low", "medium", "high"])
                if risk_in != old_risk:
                    errors.append(f"RiskAgent: ambiguous risk level in free-text "
                                  f"(read '{risk_in}', actual may be '{old_risk}')")
                    msg.ambiguity_flag = True

        final_risk = self._assess_risk(age, condition, risk_in, smoking, bmi)
        self.log(f"Risk assessment: input={risk_in} → final={final_risk} | "
                 f"Age={age}, Condition={condition}, Smoking={smoking}, BMI={bmi}")

        if self.mode == "structured":
            payload = {
                "message_type": "risk_assessment",
                "case_id": case_id,
                "risk_evaluation": {
                    "input_risk_tier": risk_in,
                    "assessed_risk_tier": final_risk,
                    "risk_factors": {
                        "age_factor": age > 50,
                        "condition_factor": condition in ["cancer", "diabetes", "hypertension"],
                        "smoking_factor": smoking,
                        "bmi_factor": bmi > 35 or bmi < 18
                    }
                },
                "policy": {
                    "type": policy,
                    "monthly_premium": premium
                }
            }
            return self.create_structured_message("ComplianceAgent", payload, step), errors

        else:
            risk_factors = []
            if age > 50:
                risk_factors.append("age over 50")
            if condition in ["cancer", "diabetes", "hypertension"]:
                risk_factors.append(f"{condition}")
            factors_str = ", ".join(risk_factors) if risk_factors else "no major risk factors"

            text = (
                f"After assessing the client, the final risk level is {final_risk}. "
                f"Key risk factors include: {factors_str}. "
                f"The recommended policy is {policy} insurance with a premium around ${premium}. "
                f"Please verify compliance and eligibility."
            )
            return self.create_free_text_message("ComplianceAgent", text, step), errors


# =============================================================================
# AGENT 4 — COMPLIANCE / ELIGIBILITY AGENT
# =============================================================================

class ComplianceAgent(BaseAgent):
    """
    Verifies regulatory compliance, eligibility rules, and produces
    the final advisory result for the User Agent.
    """

    # Hard eligibility rules
    ELIGIBILITY_RULES = {
        "max_age": {"health": 70, "life": 65, "auto": 80, "home": 80},
        "min_income": {"health": 15000, "life": 20000, "auto": 10000, "home": 25000},
        "excluded_conditions": {
            "life": ["cancer"],
            "health": [],
            "auto": [],
            "home": []
        }
    }

    def __init__(self, mode: str = "structured"):
        super().__init__("ComplianceAgent", mode)

    def _check_eligibility(self, policy: str, age: int, income: float,
                            condition: str, risk: str) -> tuple[str, str]:
        """
        Return (eligibility_status, compliance_status).
        eligibility: "eligible" | "conditional" | "ineligible"
        compliance:  "compliant" | "non_compliant" | "review_needed"
        """
        rules = self.ELIGIBILITY_RULES
        eligibility = "eligible"
        compliance = "compliant"

        # Age check
        max_age = rules["max_age"].get(policy, 70)
        if age > max_age:
            eligibility = "ineligible"
            compliance = "non_compliant"

        # Income check
        min_income = rules["min_income"].get(policy, 15000)
        if income < min_income:
            eligibility = "conditional"
            compliance = "review_needed"

        # Excluded conditions check
        excluded = rules["excluded_conditions"].get(policy, [])
        if condition in excluded:
            eligibility = "ineligible"
            compliance = "non_compliant"

        # High risk always triggers review
        if risk in ["very_high"] and eligibility == "eligible":
            eligibility = "conditional"
            compliance = "review_needed"

        return eligibility, compliance

    def process(self, msg: Message, step: int = 4) -> tuple[AdvisoryResult, list]:
        """
        Final agent in the pipeline. Produces an AdvisoryResult.
        """
        errors = []
        data, had_error = self.parse_message(msg)

        if had_error:
            errors.append(f"ComplianceAgent: parse error from {msg.sender} — "
                          "eligibility check may be based on incomplete data")
            msg.parse_error = True

        if msg.mode == "structured":
            risk_eval = data.get("risk_evaluation", {})
            policy_d  = data.get("policy", {})
            policy    = policy_d.get("type", "health")
            premium   = policy_d.get("monthly_premium", 300.0)
            risk      = risk_eval.get("assessed_risk_tier", "medium")
            factors   = risk_eval.get("risk_factors", {})
            # Re-derive age/income/condition from risk factors (compact schema)
            age       = 50 if factors.get("age_factor") else 35
            income    = 50000  # not passed forward in compact schema
            condition = "diabetes" if factors.get("condition_factor") else "none"
            case_id   = data.get("case_id", "unknown")
        else:
            # Free-text: many fields are missing or guessed
            policy    = data.get("coverage_requested", "health")
            premium   = 300.0   # default
            risk      = data.get("risk_profile", "medium")
            age       = data.get("age", 35)
            income    = data.get("income", 50000)
            condition = data.get("health_condition", "unknown")
            case_id   = "unknown"

            # Simulate income lookup failure (common in free-text)
            if income == 50000 and random.random() < 0.3:
                errors.append("ComplianceAgent: income not found in free-text — "
                              "used default $50,000 (eligibility may be wrong)")

        eligibility, compliance = self._check_eligibility(policy, age, income, condition, risk)
        self.log(f"Eligibility={eligibility} | Compliance={compliance} | "
                 f"Policy={policy} | Risk={risk}")

        # Overall success: no critical errors AND eligible
        success = (eligibility != "ineligible") and not any(
            "ineligible" in e or "non_compliant" in e for e in errors
        )

        return AdvisoryResult(
            case_id=case_id,
            recommended_policy=policy,
            premium_estimate=premium,
            eligibility=eligibility,
            risk_tier=risk,
            compliance_status=compliance,
            success=success,
            errors=errors
        ), errors
