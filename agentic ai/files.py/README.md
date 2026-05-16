# Multi-Agent Insurance Advisory System
## Comparative Analysis: Structured vs Free-Text Communication

---

## 📋 Project Overview

This is a **research project** that investigates whether structured (JSON-based) communication improves coordination and decision accuracy in multi-agent systems compared to free-text (natural language) communication.

The project implements a **four-agent insurance advisory pipeline** that evaluates insurance eligibility and recommends policies for clients. The same pipeline is run in two different communication modes:
- **Structured Mode**: Agents communicate via JSON-formatted messages with strict schemas
- **Free-Text Mode**: Agents communicate using natural language, introducing potential ambiguity

The experiment demonstrates that structured communication significantly outperforms free-text in precision-critical domain applications.

---

## 🎯 Key Findings

| Metric | Structured | Free-Text |
|--------|-----------|-----------|
| **Overall Decision Accuracy** | 40.0% | 20.0% |
| **Task Success Rate** | 100.0% | 100.0% |
| **Parse Errors** | 0 | 15 |
| **Ambiguous Messages** | 0 | 1 |
| **Average Exchanges per Case** | 3.0 | 3.0 |

**Conclusion**: Structured JSON communication reduces parsing errors and ambiguity, resulting in **2x higher accuracy** compared to free-text communication.

---

## 📁 Project Structure

```
files.py/
├── README.md                    # Project documentation (this file)
├── main.py                      # Entry point - orchestrates the full experiment
├── agents.py                    # Core agent classes and data structures
├── simulation.py                # Communication manager and pipeline orchestrator
├── metrics.py                   # Metrics computation and analysis
├── visualizations.py            # Chart generation
├── report_generator.py          # Research report generation
│
├── metrics_summary.json         # Raw metrics data (structured & free-text results)
├── research_report.md           # Generated research report
│
├── chart_accuracy.png           # Accuracy comparison chart
├── chart_errors.png             # Error distribution chart
├── chart_heatmap.png            # Performance heatmap
├── chart_radar.png              # Multi-metric radar chart
│
└── outputs/                     # Generated output files
    ├── mas_simulation.log       # Detailed simulation log
    ├── metrics_summary.json     # Results in JSON format
    ├── research_report.md       # Full research report
    └── charts/                  # Chart files directory
```

---

## 🏗️ System Architecture

### Four-Agent Pipeline

1. **UserAgent**
   - Role: Encodes client case information into protocol-formatted messages
   - Input: InsuranceCase object
   - Output: Initial message to policy recommendation agent

2. **PolicyRecommendationAgent**
   - Role: Recommends appropriate insurance policies based on client profile
   - Considers: Income, age, health conditions, coverage requested
   - Output: Policy recommendation with reasoning

3. **RiskAssessmentAgent**
   - Role: Evaluates client risk tier (low/medium/high/very_high)
   - Factors: Health conditions, smoking status, BMI, occupation
   - Output: Risk assessment with premium estimates

4. **ComplianceAgent**
   - Role: Validates eligibility and compliance requirements
   - Checks: Age limits, policy type applicability, regulatory requirements
   - Output: Final eligibility status (eligible/conditional/ineligible)

### Communication Modes

#### Structured (JSON) Mode
Messages follow strict schema with defined fields:
```json
{
  "sender": "UserAgent",
  "recipient": "PolicyRecommendationAgent",
  "step": 1,
  "content": {
    "case_id": "CASE_001",
    "client_age": 35,
    "annual_income": 75000.0,
    "health_condition": "none",
    "requested_coverage": "health"
  }
}
```

#### Free-Text Mode
Messages are natural language with potential for ambiguity:
```
"Client John is 35 years old with annual income of $75k. No major health issues. Needs health coverage."
```

---

## 📊 Test Cases

The system evaluates **5 insurance scenarios**:

| Case ID | Age | Income | Health Condition | Risk Profile | Coverage Requested |
|---------|-----|--------|------------------|--------------|-------------------|
| CASE_001 | 35 | $75k | None | Low | Health |
| CASE_002 | 45 | $120k | Hypertension | Medium | Life |
| CASE_003 | 28 | $45k | Diabetes | High | Health |
| CASE_004 | 72 | $95k | None | Medium | Life |
| CASE_005 | 52 | $150k | None | Low | Auto |

---

## 🚀 How to Run

### Prerequisites
- Python 3.8+
- Required libraries: `json`, `logging`, `dataclasses`, `matplotlib`, `numpy`

### Running the Experiment

```bash
python main.py
```

This will:
1. Load 5 test insurance cases
2. Run the simulation in both structured and free-text modes
3. Compute comprehensive metrics
4. Print comparison tables to console
5. Generate 4 visualization charts
6. Produce a detailed research report
7. Save all results to the `outputs/` directory

### Output Files

After running `main.py`, you'll find:
- `outputs/mas_simulation.log` - Detailed execution log
- `outputs/metrics_summary.json` - Raw metrics data
- `outputs/research_report.md` - Complete research findings
- `outputs/charts/` - Four visualization PNG files

---

## 📈 Metrics & Analysis

### Accuracy Metrics
- **Overall Accuracy**: Percentage of cases with all decision points correct
- **Policy Accuracy**: Correctness of recommended insurance policy
- **Eligibility Accuracy**: Correct eligibility classification
- **Risk Tier Accuracy**: Correct risk level assessment
- **Compliance Accuracy**: Correct compliance determination

### Communication Metrics
- **Total Messages**: Sum of all messages exchanged
- **Average Exchanges**: Messages per test case
- **Parse Errors**: Messages that failed to parse
- **Ambiguity Count**: Messages with unclear interpretation
- **Error Rate**: Percentage of communications with problems

### Error Analysis
- Total errors logged during execution
- Average errors per test case
- Failure categorization and root causes

---

## 📝 File Descriptions

### Core Modules

**main.py**
- Entry point for the full experiment
- Orchestrates all phases: setup, simulation, metrics, visualization, reporting
- Configurable output directories
- Prints formatted tables and summary statistics

**agents.py**
- Defines `Message`, `InsuranceCase`, and `AdvisoryResult` dataclasses
- Base `Agent` class with common functionality
- Four specialized agent classes:
  - `UserAgent`
  - `PolicyRecommendationAgent`
  - `RiskAssessmentAgent`
  - `ComplianceAgent`
- Handles both structured and free-text message formatting

**simulation.py**
- `CommunicationManager`: Message bus handling all inter-agent communication
- `InsurancePipeline`: Orchestrates the four-agent pipeline execution
- `SimulationRunner`: Executes the full simulation in both modes
- `ExperimentResult`: Stores results from each communication mode

**metrics.py**
- `GROUND_TRUTH`: Expected correct answers for all test cases
- `compute_full_metrics()`: Calculates all performance metrics
- Comparison functions for structured vs free-text analysis
- Error analysis and failure categorization

**visualizations.py**
- Chart generation using matplotlib
- Four chart types:
  - Accuracy comparison bar chart
  - Error distribution chart
  - Performance heatmap
  - Multi-metric radar chart

**report_generator.py**
- Generates markdown research report
- Includes abstract, methodology, results, analysis, conclusions
- Formatted tables and statistical summaries
- Professional research paper structure

---

## 🔍 Key Insights

### Why Structured Communication Wins

1. **Reduced Ambiguity**
   - JSON schemas enforce specific fields and data types
   - No room for misinterpretation
   - Each agent knows exactly what to expect

2. **Better Error Handling**
   - Parse errors drop from 15 to 0
   - Validation happens at message level
   - Errors are caught early in pipeline

3. **Consistency**
   - All messages follow same structure
   - Agents can rely on consistent field names
   - Easier to maintain and debug

4. **Scalability**
   - Structure enables easier integration of more agents
   - Clear contracts between agents
   - Better for large-scale multi-agent systems

### Trade-offs of Structured Communication

- **Less Expressiveness**: Can't convey nuanced information easily
- **Schema Brittleness**: Any schema change requires agent updates
- **Setup Overhead**: Requires upfront design of message formats

---

## 💡 Use Cases

This research applies to:
- **Financial Services**: Loan approval, insurance underwriting
- **Medical Decisions**: Diagnosis assistance, treatment recommendations
- **Regulatory Compliance**: Automated compliance checking
- **Supply Chain**: Order processing, inventory coordination
- **Customer Service**: Multi-step query resolution

Any domain where precision and consistency are critical over natural expressiveness.

---

## 📚 Research Methodology

### Experimental Design
- **Independent Variable**: Communication protocol (structured vs free-text)
- **Dependent Variables**: Accuracy, task success, parse errors, message ambiguity
- **Controls**: Same test cases, agent logic, pipeline sequence
- **Replication**: Full simulation runs for both modes with identical inputs

### Ground Truth Definition
Each test case has predefined correct answers established through:
- Insurance domain knowledge
- Regulatory requirements
- Logical analysis of client profiles

### Statistical Analysis
- Per-case metrics tracking
- Aggregate statistics across all cases
- Error rate calculations
- Comparative performance tables

---

## 🛠️ Technical Details

### Data Structures

**InsuranceCase**
```python
@dataclass
class InsuranceCase:
    case_id: str
    name: str
    age: int
    income: float
    health_condition: str
    risk_profile: str
    coverage_requested: str
    existing_policies: list
    smoking: bool
    bmi: float
    occupation: str
```

**AdvisoryResult**
```python
@dataclass
class AdvisoryResult:
    case_id: str
    recommended_policy: str
    premium_estimate: float
    eligibility: str  # eligible/conditional/ineligible
    risk_tier: str    # low/medium/high/very_high
    compliance_status: str
    success: bool
    messages: list
    errors: list
    exchange_count: int
```

### Communication Flow

```
UserAgent
    ↓ (formatted message)
PolicyRecommendationAgent
    ↓ (policy + reasoning)
RiskAssessmentAgent
    ↓ (risk tier + premium)
ComplianceAgent
    ↓ (eligibility + compliance)
AdvisoryResult
```

---

## 📖 Generated Outputs

### Research Report (research_report.md)
- Abstract and introduction
- Methodology section
- Results and findings
- Per-case analysis
- Conclusion and recommendations
- Discussion of limitations

### Metrics Summary (metrics_summary.json)
JSON-structured results containing:
- Mode (structured/free-text)
- Overall accuracy statistics
- Communication metrics
- Per-case breakdown
- Error summaries

### Visualizations
- **Accuracy Chart**: Bar comparison of decision accuracy
- **Error Chart**: Distribution of parse errors and ambiguities
- **Heatmap**: Per-case performance across metrics
- **Radar Chart**: Multi-dimensional comparison of metrics

### Simulation Log (mas_simulation.log)
Detailed timestamped log of:
- Agent initialization
- Message exchanges
- Decision points
- Errors and exceptions
- Performance metrics

---

## 🔧 Extending the Project

### Adding New Test Cases
Edit the `get_test_cases()` function in `simulation.py` to add more `InsuranceCase` objects.

### Adding New Agents
1. Create new agent class inheriting from `Agent`
2. Implement `process_message()` method
3. Update `InsurancePipeline` to include new agent
4. Update `GROUND_TRUTH` for new decision points

### Custom Metrics
Add new computation functions to `metrics.py` and integrate into `compute_full_metrics()`.

### New Visualizations
Create new chart functions in `visualizations.py` and call from `generate_all_charts()`.

---

## 📋 Notes & Assumptions

- All monetary values are in USD
- Age limits: minimum 18, maximum 80 for most policies
- Life insurance: available only up to age 65
- Risk tiers determined by health and demographic factors
- Compliance checks verify regulatory requirements
- Premium estimates are simplified calculations

---

## 📞 Contact & Attribution

**Project Type**: Research Simulation System  
**Date Created**: April 2026  
**Keywords**: Multi-Agent Systems, Insurance Advisory, Communication Protocols, JSON, Natural Language Processing

This project demonstrates best practices in multi-agent system design and the importance of communication protocol selection in achieving reliable, accurate decision-making systems.

---

## License & Usage

This is an educational research project. Use freely for research, learning, and experimentation purposes.

---

**Last Updated**: May 16, 2026
