# MSG Travel Claim Skill

## Skill

- **Name:** MSG-travel-claim
- **Purpose:** Evaluate employee travel reimbursement claims against the embedded MSG travel policy, receipts, per-diem limits, approval thresholds, and manual-review rules.

## Plugin

- **Name:** MSG-travelClaim
- **Purpose:** Provide the runnable MSG Travel Reimbursement Agent interface, claim evaluation workflow, policy Q&A, dashboard, and structured JSON outputs.

## Core Capabilities

- Accept travel claim JSON input.
- Validate eligible and ineligible expense categories.
- Check receipt requirements and missing-document handling.
- Apply meal, lodging, and ground transport limits.
- Route business/first-class airfare, missing receipts, late claims, high-value claims, and ambiguous items to Manual Review.
- Return structured recommendations using `APPROVE`, `PARTIAL_APPROVE`, `REJECT`, or `MANUAL_REVIEW`.
- Cite stable `POL-*` policy references in each decision.

## Primary Files

- `MSG_Travel_Reimbursement_Agent.ipynb`
- `MSG_Travel_Reimbursement_Agent.html`
- `run_notebook_as_html.py`
- `tests/test_msg_travel_reimbursement_agent.py`
