# MSG Travel Reimbursement Agent

AI-assisted travel reimbursement review prototype for the GenAI Developer Candidate Assignment.

The app evaluates the five provided travel reimbursement claims against embedded MSG travel policy rules and returns structured recommendations with policy references, approved amounts, deductions, missing documents, confidence scores, explanations, and tools used.

## What This App Does

- Accepts travel reimbursement claims as JSON.
- Evaluates each claim against stable `POL-*` policy rules.
- Checks eligible and ineligible expense categories.
- Applies per-diem and category limits for meals, lodging, and ground transport.
- Checks receipt requirements and missing-document handling.
- Detects business or first-class airfare policy exceptions.
- Checks submission timeliness.
- Applies approval thresholds.
- Routes uncertain, incomplete, high-value, or exception cases to `MANUAL_REVIEW`.
- Produces the required final JSON array for all five assignment claims.
- Provides a generated local HTML interface for claim evaluation and policy Q&A.
- Includes unit tests for policy behavior, output schema, edge cases, and HTML generation.

## Assignment Scope

This is intentionally a lightweight assignment prototype, not a production reimbursement platform.

The solution keeps financial and policy calculations deterministic so the same input always produces the same output. GenAI behavior is represented through an agentic workflow with explicit tools, grounded policy context, explanations, and a design that could later add an LLM for natural-language intake or narrative generation.

No real employee or company data is used.

## Primary Files

| File | Purpose |
| --- | --- |
| `MSG_Travel_Reimbursement_Agent.ipynb` | Main runnable notebook containing policy rules, sample claims, agent tools, workflow, dashboard, design notes, and final JSON output. |
| `MSG_Travel_Reimbursement_Agent.html` | Generated browser interface for claim intake, policy Q&A, dashboard, sample outputs, and final structured results. |
| `run_notebook_as_html.py` | Executes notebook cells and builds the standalone HTML app. |
| `MSG_Travel_Reimbursement_JSON_Outputs.md` | Final structured JSON results for the five provided claims. |
| `MSG_Travel_Reimbursement_Document_Suggestions.md` | Suggested documentation improvements and production-readiness gaps. |
| `tests/test_msg_travel_reimbursement_agent.py` | Unit tests covering output schema, claim decisions, policy references, manual-review cases, edge cases, and HTML generation. |
| `start_local_app_server.ps1` | Starts a local HTTP server on `127.0.0.1:8010` for viewing the generated HTML app. |
| `skills.md` | Short project/plugin capability summary. |

## Architecture

```text
Claim JSON
   |
   v
TravelReimbursementAgent
   |
   +-- policy_lookup_tool
   +-- category_eligibility_tool
   +-- receipt_completeness_tool
   +-- per_diem_limit_tool
   +-- airfare_class_tool
   +-- timeliness_tool
   +-- approval_threshold_tool
   +-- output_validator_tool
   |
   v
Structured Decision JSON
   |
   +-- Notebook dashboard
   +-- Generated HTML app
   +-- Final JSON output document
```

## Functional Flow

1. Load embedded policy rules from Appendix A.
2. Load the five provided sample claims from Appendix B.
3. For each claim, plan and run the policy tools.
4. Collect policy references and intermediate tool observations.
5. Calculate deterministic approved and deducted amounts.
6. Apply Manual Review overrides for missing receipts, airfare exceptions, late claims, high-value claims, ambiguous categories, or conflicting information.
7. Validate that the output contains exactly the required fields.
8. Render dashboard and sample outputs.
9. Print the final JSON array in the notebook's final code cell.

## Policy Rules Covered

| Policy ID | Area | Behavior |
| --- | --- | --- |
| `POL-CAT-01` | Eligible categories | Airfare, lodging, meals, ground transport, and conference fees are reimbursable when business-related and documented. |
| `POL-CAT-02` | Ineligible items | Alcohol, minibar, spa, gym, personal entertainment, personal shopping, gifts, fines, penalties, late fees, and personal expenses are rejected or deducted. |
| `POL-PD-01` | Meals | Maximum `$75` per day. Excess is deducted. |
| `POL-PD-02` | Lodging | Maximum `$200` per night. Excess is deducted. |
| `POL-PD-03` | Ground transport | Maximum `$50` per day. Excess is deducted. |
| `POL-AIR-01` | Airfare class | Economy airfare is automatically reimbursable; business or first class routes to Manual Review. |
| `POL-RCT-01` | Receipt required | Items over `$25` require receipts; airfare and lodging always require receipts. |
| `POL-RCT-02` | Missing receipt | Missing required receipts route to Manual Review. |
| `POL-APR-01` | Auto-approve tier | Total reimbursable amount `<= $500`. |
| `POL-APR-02` | Manager tier | Total reimbursable amount `> $500` and `<= $2,000`. |
| `POL-APR-03` | Director tier | Total reimbursable amount `> $2,000` routes to Manual Review. |
| `POL-TIME-01` | Timeliness | Claims submitted more than 30 days after expense date route to Manual Review. |

## Decision Types

| Decision | Meaning |
| --- | --- |
| `APPROVE` | All items are eligible, documented, within limits, timely, and within an approvable threshold. |
| `PARTIAL_APPROVE` | Claim is valid, but some amount exceeds per-diem or category caps and is deducted. |
| `REJECT` | Claimed items are ineligible and nothing is reimbursable. |
| `MANUAL_REVIEW` | Claim has missing required documents, ambiguity, policy exception, high value, late submission, or conflicting information. |

For `MANUAL_REVIEW` decisions, `approved_amount` is a provisional policy-eligible amount before reviewer action. It is not a final payment approval.

## Output Schema

Every final result object contains exactly these fields:

```json
{
  "claim_id": "CLM-001",
  "decision": "APPROVE",
  "approved_amount": 1110.0,
  "deducted_amount": 0.0,
  "missing_docs": [],
  "policy_refs": ["POL-CAT-01"],
  "confidence": 0.94,
  "explanation": "Short policy-grounded decision explanation.",
  "tools_used": ["policy_lookup_tool", "output_validator_tool"]
}
```

## Final Claim Results

| Claim | Decision | Approved | Deducted | Main Reason |
| --- | --- | ---: | ---: | --- |
| `CLM-001` | `APPROVE` | `$1,110.00` | `$0.00` | Fully documented business conference claim. |
| `CLM-002` | `REJECT` | `$0.00` | `$380.00` | Spa and minibar are ineligible items. |
| `CLM-003` | `PARTIAL_APPROVE` | `$840.00` | `$100.00` | Lodging exceeds `$200` per-night cap. |
| `CLM-004` | `MANUAL_REVIEW` | `$3,000.00` | `$0.00` | Business-class airfare, missing lodging receipt, and director threshold. |
| `CLM-005` | `MANUAL_REVIEW` | `$75.00` | `$145.00` | Missing required receipt and meal amount above per-diem cap. |

## Prerequisites

- Windows PowerShell or a compatible shell.
- Python 3.10 or newer.
- Jupyter or VS Code notebook support if you want to run the notebook interactively.

The current local environment includes a virtual environment at:

```text
.venv\Scripts\python.exe
```

No environment variables are required. No OpenAI API key is required for this local prototype.

## How To Run The Notebook

1. Open the project folder:

```powershell
cd "C:\AI Developers\MSG-TravelReimbursement"
```

2. Open `MSG_Travel_Reimbursement_Agent.ipynb` in Jupyter or VS Code.

3. Run all cells from top to bottom.

4. Confirm the final code cell prints a JSON array with one result object for each claim:

```text
CLM-001
CLM-002
CLM-003
CLM-004
CLM-005
```

## How To Regenerate The HTML App

Run this after changing the notebook or HTML generator:

```powershell
cd "C:\AI Developers\MSG-TravelReimbursement"
.venv\Scripts\python.exe run_notebook_as_html.py
```

This regenerates:

```text
MSG_Travel_Reimbursement_Agent.html
```

## How To Open The HTML App Directly

You can open the generated file directly in a browser:

```text
C:\AI Developers\MSG-TravelReimbursement\MSG_Travel_Reimbursement_Agent.html
```

The HTML app includes:

- Interactive claim JSON evaluator.
- Sample claim loader.
- Policy Q&A panel.
- Dashboard output.
- Sample outputs.
- Final structured results.

## How To Run A Local Web Server

From PowerShell:

```powershell
cd "C:\AI Developers\MSG-TravelReimbursement"
.\start_local_app_server.ps1
```

Then open:

```text
http://127.0.0.1:8010/MSG_Travel_Reimbursement_Agent.html
```

To stop the server, return to the PowerShell window and press `Ctrl+C`.

## How To Run Tests

Run the unit test suite:

```powershell
cd "C:\AI Developers\MSG-TravelReimbursement"
.venv\Scripts\python.exe -m unittest discover -s tests -v
```

The tests cover:

- Required output contract and field order.
- Expected decisions and amounts for all five assignment claims.
- Key policy references.
- Valid JSON array output from the final notebook cell.
- Receipt requirement edge cases.
- Per-diem count extraction.
- Output validator behavior.
- Ground transport over-cap partial approval.
- Missing receipt Manual Review routing.
- Late claim Manual Review routing.
- Unknown category Manual Review routing.
- Director threshold Manual Review routing.
- Business-class airfare Manual Review routing.
- HTML generation and interactive policy Q&A content.

## Tool And Agent Design

The agent uses explicit functions as tools:

- `policy_lookup_tool`: finds policy ids relevant to each expense item.
- `category_eligibility_tool`: classifies items as eligible, ineligible, or ambiguous.
- `receipt_completeness_tool`: checks whether required receipts are attached.
- `per_diem_limit_tool`: applies meal, lodging, and ground transport limits.
- `airfare_class_tool`: detects business or first-class airfare exceptions.
- `timeliness_tool`: checks whether the claim was submitted within 30 days.
- `approval_threshold_tool`: assigns auto, manager, or director/manual-review approval tier.
- `output_validator_tool`: validates the final structured output contract.

This design makes the reasoning auditable: the final result includes both `policy_refs` and `tools_used`.

## AI And GenAI Positioning

The app is AI-assisted and agentic in structure, but the reimbursement math is deterministic.

This is intentional:

- Policy and financial decisions must be reproducible.
- The same claim should always produce the same amount calculation.
- Manual Review should be preferred over forced decisions when information is missing or ambiguous.
- LLM behavior can be added later for natural-language intake, explanation polishing, receipt summarization, or reviewer assistance.

Recommended production AI boundary:

- Use AI for extraction, classification, summarization, and policy Q&A.
- Use deterministic tools for amounts, thresholds, policy caps, and final validation.
- Keep policy ids and audit trails attached to every decision.

## Assumptions

- Expense dates are represented by the trip end date for timeliness checks.
- Trip-day and trip-night counts are inferred from claim dates or explicit item descriptions.
- `receipt_attached` is treated as the receipt signal because mock receipt files are not provided.
- For Manual Review, `approved_amount` is provisional and not a final payment instruction.
- Business-class airfare is routed to Manual Review rather than automatically deducted because pre-approval may exist.
- Missing required receipts route to Manual Review rather than automatic rejection.

## Known Limitations

- No real OCR or receipt content extraction.
- No receipt authenticity or duplicate receipt checks.
- No database or persistent audit log.
- No authentication or role-based access control.
- No reviewer assignment or approval workflow.
- No currency conversion.
- No tax, tip, or country-specific travel policy handling.
- No policy versioning or effective-date management.
- No live LLM integration in the local prototype.

## Suggested Improvements

- Add a policy traceability matrix to the notebook.
- Add line-item calculation breakdowns for each claim.
- Define a formal confidence scoring rubric.
- Persist audit trails in SQLite or another lightweight store.
- Add OCR or receipt metadata ingestion.
- Add duplicate claim and duplicate receipt detection.
- Add reviewer workflow for Manual Review decisions.
- Add a bounded LLM layer for natural-language claim intake and policy Q&A.
- Add production security controls for PII and financial data.

## Viva / Interview Talking Points

- The project prioritizes reliability and auditability over using an LLM for financial calculations.
- The agent pattern is visible through explicit tool planning, tool execution, synthesis, and output validation.
- Manual Review is used as a safety mechanism for uncertainty and policy exceptions.
- `POL-*` references make decisions explainable and reviewable.
- The generated HTML app demonstrates a usable interface without requiring a backend server.
- The test suite proves that key assignment behavior is repeatable.

## Quick Commands

```powershell
cd "C:\AI Developers\MSG-TravelReimbursement"

# Regenerate the HTML app
.venv\Scripts\python.exe run_notebook_as_html.py

# Run tests
.venv\Scripts\python.exe -m unittest discover -s tests -v

# Start local server
.\start_local_app_server.ps1
```
