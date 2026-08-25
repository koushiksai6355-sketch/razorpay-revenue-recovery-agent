PayBack — AI Revenue Recovery Agent

An AI-assisted revenue recovery agent built for the Razorpay AI Buildathon — Track 03: AI Revenue Recovery.

The system processes failed or abandoned payment events, diagnoses the likely failure reason, recommends a bounded recovery strategy, applies deterministic safety controls, and records every decision in an auditable trail.

Core principle: AI recommends; deterministic rules control execution.

🚀 Problem

Payment failures and checkout abandonment can result in significant revenue leakage.

PayBack closes the loop between:

Detecting a failed or abandoned payment
Diagnosing the failure
Selecting an appropriate recovery strategy
Applying safety and policy controls
Executing only permitted recovery actions
Escalating uncertain or blocked cases to human review
Measuring recovery performance across a batch

The system is evaluated against a 100-record synthetic payment dataset rather than a single cherry-picked transaction.

🎯 Razorpay Buildathon Track

Track 03 — AI Revenue Recovery

The project focuses on identifying revenue at risk and determining an appropriate, bounded intervention for payment failures.

The system demonstrates:

Failure diagnosis
Recovery strategy selection
Confidence-aware decision making
Idempotency
Policy gating
Human-in-the-loop escalation
Explicit state transitions
Auditability
Batch-level recovery metrics
Ground-truth evaluation
🏗️ Architecture
Core workflow
Synthetic Failed / Abandoned Payments
                │
                ▼
     Deterministic Filter
   + Idempotency / Policy Gate
                │
                ▼
        AI Diagnostic Node
   Diagnose + Recommend Strategy
                │
                ▼
       Confidence & Safety Gate
          │              │
      Safe to act      Not safe
          │              │
          ▼              ▼
   Razorpay Test     Human Review
    Recovery             Queue
          │              │
          └──────┬───────┘
                 ▼
          State Transition
                 │
                 ▼
            Audit Trail
                 │
                 ▼
       Metrics / Ground Truth
Design principle

The system deliberately separates reasoning from execution.

AI-assisted logic can help diagnose an event and recommend a recovery strategy, but deterministic controls decide whether a financial recovery action is allowed.

This prevents an AI recommendation from directly triggering an unbounded action.

🔐 Safety & Control Layer

Confidence is treated as one input to the safety decision, not as the sole authorization mechanism.

Deterministic controls can block or redirect an action based on:

Idempotency
Policy restrictions
Risk conditions
Execution limits
Recovery bounds
Human-review requirements
1. Successful recovery

A valid payment failure is diagnosed and mapped to an appropriate recovery strategy.

Example:

BAD_REQUEST_PAYMENT_TIMED_OUT
            ↓
      instant_retry
            ↓
    Safety checks pass
            ↓
        RECOVERED
2. Duplicate event protection

Repeated webhook/event delivery is handled through idempotency.

Original Event
      ↓
   Processed
      ↓
Recovery Action

Duplicate Event
      ↓
DUPLICATE_EVENT_DROPPED
      ↓
No Second Recovery Action

This prevents duplicate recovery actions when the same event is received more than once.

3. Low-confidence escalation

When the system cannot make a sufficiently reliable decision, the event is not automatically executed.

Example:

Confidence = 0.55
       ↓
Safety Gate
       ↓
manual_escalation
       ↓
ESCALATED_HUMAN
4. High-confidence policy halt

A high confidence score does not automatically override a deterministic policy restriction.

Example:

Confidence = 1.00
       ↓
POLICY_GATE
       ↓
manual_escalation
       ↓
HALTED_POLICY

This demonstrates:

High confidence does not override deterministic safety policy.

📊 Batch Evaluation

The current synthetic evaluation contains 100 payment records.

Current observed results
Metric	Result
Batch Size	100 orders
Total Revenue at Risk	₹479,141.85
Total Recovered GMV	₹59,198.18
Order Recovery Rate	15 / 100 = 15.0%
GMV Recovery Rate	12.4%
Exceptions / Escalations	85
Order Recovery Rate
15 recovered orders
------------------- × 100
100 total orders

= 15.0%
GMV Recovery Rate
₹59,198.18
----------- × 100
₹479,141.85

≈ 12.4%

The distinction between order recovery rate and GMV recovery rate is intentional.

A system may recover fewer orders while still recovering a meaningful amount of monetary value depending on transaction amounts.

🔎 Failure Scenarios

The synthetic dataset includes payment failure scenarios such as:

BAD_REQUEST_PAYMENT_TIMED_OUT
INSUFFICIENT_FUNDS
PAYMENT_CANCELLED_BY_USER
FRAUD_SUSPECTED_LOCK

The diagnostic layer maps known failure types to appropriate recovery strategies.

Examples:

BAD_REQUEST_PAYMENT_TIMED_OUT
        → instant_retry

INSUFFICIENT_FUNDS
        → delayed_reminder

PAYMENT_CANCELLED_BY_USER
        → discount_nudge

FRAUD_SUSPECTED_LOCK
        → manual_escalation

Unknown or uncertain scenarios can use a fallback path and be routed toward human review rather than being blindly executed.

🧾 Auditability

Each processed event produces an audit record containing information such as:

Timestamp
Event ID
Order ID
Failure code
Diagnosis path
Confidence
Selected strategy
Current state
Recovery status
Transaction amount

Example state outcomes include:

RECOVERED
ESCALATED_HUMAN
HALTED_POLICY

Duplicate events are also recorded as audit events such as:

DUPLICATE_EVENT_DROPPED

This provides traceability for both successful and blocked decisions.

🔄 State Management

The recovery workflow uses explicit state transitions rather than allowing an action to occur without tracking its status.

Successful recovery
CREATED
   ↓
DIAGNOSED
   ↓
DISPATCHED
   ↓
RECOVERED
Human escalation
CREATED
   ↓
DIAGNOSED
   ↓
ESCALATED_HUMAN
Policy halt
CREATED
   ↓
DIAGNOSED
   ↓
HALTED_POLICY

The state is recorded in the audit trail.

🛠️ Tech Stack
Python
Streamlit
Pydantic
JSON
Deterministic rule-based safety controls
Synthetic payment/event data
Ground-truth evaluation logic
📁 Project Structure
razorpay-revenue-recovery-agent/
│
├── app.py
├── payback_engine.py
├── dataset_100.json
├── requirements.txt
└── README.md
app.py

Streamlit interface for inspecting the recovery workflow, metrics, event details, exceptions, and audit information.

payback_engine.py

Core processing and decision logic for payment failure diagnosis, recovery strategy selection, safety controls, state handling, and audit records.

dataset_100.json

Synthetic 100-record payment/event dataset used for batch evaluation.

requirements.txt

Python dependencies required to run the application.

▶️ Running Locally
1. Clone the repository
git clone https://github.com/koushiksai6355-sketch/razorpay-revenue-recovery-agent.git
cd razorpay-revenue-recovery-agent
2. Create a virtual environment

Windows:

python -m venv .venv
.venv\Scripts\activate

macOS/Linux:

python -m venv .venv
source .venv/bin/activate
3. Install dependencies
pip install -r requirements.txt
4. Run the Streamlit application
streamlit run app.py

The application will open at the local Streamlit address shown in the terminal.

🧪 Evaluation Philosophy

The project is designed around batch-level evidence, not a single successful example.

The evaluation considers:

Number of records processed
Amount of revenue at risk
Amount of revenue recovered
Order recovery rate
GMV recovery rate
Exceptions and escalations
Failure diagnosis
Safety-gated decisions
Duplicate event handling
Human review
Audit trail
Ground-truth strategy matching

The goal is to demonstrate not only that the agent can recommend an action, but also that it knows when not to act.

⚠️ Synthetic Data & Test Environment

This project uses synthetic payment records and test-mode recovery behavior for demonstration and evaluation.

It does not process real customer payments or real customer financial information.

The payment event structures and failure codes are used to model realistic payment-recovery scenarios for the buildathon prototype.

💡 What Makes the Approach Different

The project does not treat an AI model as an unrestricted decision-maker.

Instead:

AI Reasoning
     ↓
Recommendation
     ↓
Deterministic Validation
     ↓
Safety / Policy Gate
     ↓
Execute OR Escalate
     ↓
Audit

This separation makes the workflow:

Explainable
Bounded
Auditable
Safer to automate
Easier to evaluate
Core principle

AI recommends. Deterministic rules control execution.

🎥 Demo

The five-minute demonstration covers:

Batch-level recovery metrics
Successful payment recovery
Duplicate event blocking
Low-confidence human escalation
High-confidence policy halt
Audit trail
State transitions
The separation between AI recommendation and deterministic execution controls
👤 Author

Sai Koushik
Mohan Babu University
B.Tech — 2027

Built for the Razorpay AI Buildathon — AI Revenue Recovery Track.

📌 Key Takeaway

PayBack is designed around a simple principle:

AI recommends; deterministic rules control execution.

The objective is not simply to generate a recovery message.

The objective is to build a system that can:

detect
   ↓
diagnose
   ↓
decide
   ↓
safely act
   ↓
measure
   ↓
audit

while knowing when a human needs to take over.
