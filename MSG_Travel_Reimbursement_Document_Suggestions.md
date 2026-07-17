# MSG Travel Reimbursement Agent - Document Suggestions

This document summarizes recommended improvements and gaps for the MSG Travel Reimbursement Agent deliverables. The goal is to make the submission easier to review, more traceable to policy, and clearer about what is deterministic versus what requires reviewer judgment.

## Executive Summary

The current deliverables are assignment-aligned and include the required structured JSON outputs for all five provided claims. The strongest areas are stable `POL-*` policy references, deterministic reimbursement calculations, clear Manual Review routing, and the required output schema.

The main improvement opportunity is documentation traceability: readers should be able to move from a claim decision to the exact policy rule, line-item calculation, missing-document reason, approval threshold, and validation evidence without inferring the logic from code.

## Priority Improvements

### 1. Add a Policy Traceability Matrix

Add a table that lists every policy id used by the agent, the policy rule, threshold or cap, decision impact, and an example claim.

Suggested columns:

| Policy ID | Area | Rule Summary | Threshold / Cap | Decision Impact | Example |
| --- | --- | --- | --- | --- | --- |
| `POL-RCT-01` | Receipts | Items over $25 require an itemized receipt; airfare and lodging always require receipts. | `$25`, airfare, lodging | Adds receipt requirement check | `CLM-005` |
| `POL-RCT-02` | Receipts | Missing required receipt routes to Manual Review. | Required receipt missing | `MANUAL_REVIEW` | `CLM-004`, `CLM-005` |
| `POL-APR-03` | Approval | Claims above director threshold require Manual Review. | More than `$2,000` | `MANUAL_REVIEW` | `CLM-004` |

Why it helps: the reviewer can verify that every cited policy id is meaningful and not just decorative metadata.

### 2. Show Line-Item Calculation Breakdowns

For each claim, add a short table showing submitted amount, allowed amount, deduction, policy reference, and notes.

Example format:

| Claim | Item | Submitted | Allowed | Deducted | Policy Ref | Notes |
| --- | --- | ---: | ---: | ---: | --- | --- |
| `CLM-003` | Lodging, 2 nights @ $250 | `$500.00` | `$400.00` | `$100.00` | `POL-PD-02` | Lodging cap is `$200` per night. |
| `CLM-003` | Meals, 2 days @ $70 | `$140.00` | `$140.00` | `$0.00` | `POL-PD-01` | Within meal per-diem limit. |

Why it helps: the output currently gives final amounts, but a line-item table makes the reimbursement math auditable.

### 3. Clarify Manual Review Amount Semantics

Manual Review outputs should explicitly state that `approved_amount` is provisional and is not an automatic payment approval.

Suggested wording:

> For `MANUAL_REVIEW` decisions, `approved_amount` represents the provisional policy-eligible amount calculated before reviewer action. It should not be interpreted as final payment approval.

Why it helps: `CLM-004` has `decision: MANUAL_REVIEW` and `approved_amount: 3000.0`. Without this explanation, the output can look contradictory.

### 4. Define Confidence Scoring

Add a small section explaining how confidence values are assigned.

Suggested rubric:

| Confidence Range | Meaning | Typical Cases |
| --- | --- | --- |
| `0.90 - 1.00` | High confidence | Fully documented claims with clear eligible or ineligible categories. |
| `0.75 - 0.89` | Medium-high confidence | Deterministic partial approvals caused by caps or deductions. |
| `0.55 - 0.74` | Review confidence | Manual Review cases where policy flags are clear but human judgment is required. |

Why it helps: confidence values such as `0.94`, `0.88`, and `0.61` become explainable rather than arbitrary.

### 5. Add Validation Evidence

Include the command used to validate the project and a short summary of what the tests cover.

Suggested section:

```text
Validation command:
.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Suggested coverage summary:

- Required output schema is preserved.
- All five sample claims return expected decisions and amounts.
- Missing required receipts route to `MANUAL_REVIEW`.
- Late claims route to `MANUAL_REVIEW`.
- Unknown categories route to `MANUAL_REVIEW`.
- Business or first-class airfare routes to `MANUAL_REVIEW`.
- High-value claims above `$2,000` route to `MANUAL_REVIEW`.

Why it helps: it demonstrates that the document is backed by repeatable tests, not only narrative explanation.

## Functional Gaps To Document

### Receipt Processing

Current behavior uses a simple `receipt_attached` boolean. The document should state that the prototype does not yet verify:

- Itemized receipt contents.
- Receipt authenticity.
- Duplicate receipts.
- OCR extraction.
- Merchant names, dates, taxes, tips, or currency.

### Approval Workflow

The current prototype recommends `MANUAL_REVIEW`, but it does not implement:

- Reviewer assignment.
- Reviewer approval or rejection actions.
- Approval comments.
- Escalation queues.
- Audit retention policies.
- Role-based access control.

### Claim Completeness

The document should explicitly call out missing or simplified real-world data:

- Employee role, grade, cost center, and department.
- Trip pre-approval id.
- Project or client billing code.
- Currency and exchange-rate handling.
- Travel advances or previously reimbursed amounts.
- Duplicate claim detection.

### Policy Scope

The embedded policy is sufficient for the assignment, but production policy coverage would need:

- Country-specific per-diem rules.
- Weekend and personal-travel handling.
- Tax and gratuity rules.
- Mileage reimbursement.
- Cancellation and change fees.
- Exceptions with documented pre-approval.

## Suggested New Sections For The Main Document

Add these sections to the notebook or a companion README:

1. `Policy Traceability Matrix`
2. `Claim-by-Claim Calculation Breakdown`
3. `Manual Review Semantics`
4. `Confidence Scoring Rubric`
5. `Validation And Test Evidence`
6. `Known Limitations`
7. `Production Readiness Gaps`
8. `Future Enhancements`

## Suggested Enhancements To Existing Files

### `MSG_Travel_Reimbursement_JSON_Outputs.md`

- Add a short introduction explaining Manual Review and provisional amounts.
- Add calculation tables after each JSON object or after the JSON array.
- Add confidence-score explanation.
- Add validation command and test summary.

### `MSG_Travel_Reimbursement_Agent.ipynb`

- Expand `Design Notes & Reasoning` with policy traceability and confidence scoring.
- Add a markdown section for known limitations.
- Add a small claim-by-claim calculation table below the dashboard.

### `skills.md`

- Add run instructions.
- Add output schema.
- Add policy source and assumptions.
- Add validation command.
- Add known limitations and production gaps.

## Recommended Next Version

A strong next version would keep the implementation lightweight but improve reviewer clarity:

- Keep the deterministic policy engine unchanged.
- Add policy and calculation traceability tables.
- Make Manual Review provisional amounts explicit.
- Document the confidence rubric.
- Include test command and coverage summary.
- Clearly separate assignment-scope behavior from production gaps.
