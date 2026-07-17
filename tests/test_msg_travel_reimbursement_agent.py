import io
import json
import subprocess
import sys
import types
import unittest
from contextlib import redirect_stdout
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
NOTEBOOK = ROOT / "santhoshguptam.ipynb"
HTML_OUTPUT = ROOT / "santhosh_Travel_Reimbursement_Agent.html"


class HTML:
    def __init__(self, data):
        self.data = data

    def _repr_html_(self):
        return self.data


def install_ipython_stub():
    ipython = types.ModuleType("IPython")
    display_module = types.ModuleType("IPython.display")
    display_module.HTML = HTML
    display_module.display = lambda *objects: None
    ipython.display = display_module
    sys.modules["IPython"] = ipython
    sys.modules["IPython.display"] = display_module


def execute_notebook():
    install_ipython_stub()
    namespace = {"__name__": "__main__"}
    notebook = json.loads(NOTEBOOK.read_text(encoding="utf-8"))
    stdout_by_cell = {}

    for index, cell in enumerate(notebook["cells"]):
        if cell.get("cell_type") != "code":
            continue
        source = "".join(cell.get("source", []))
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            exec(compile(source, f"{NOTEBOOK.name}:cell-{index}", "exec"), namespace)
        if buffer.getvalue():
            stdout_by_cell[index] = buffer.getvalue()

    return namespace, stdout_by_cell


class TravelReimbursementAgentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ns, cls.stdout_by_cell = execute_notebook()
        cls.agent = cls.ns["agent"]
        cls.results = cls.ns["results"]
        cls.required_fields = cls.ns["REQUIRED_OUTPUT_FIELDS"]

    def result_for(self, claim_id):
        return next(result for result in self.results if result["claim_id"] == claim_id)

    def assert_result_contract(self, result):
        self.assertEqual(list(result.keys()), self.required_fields)
        self.assertIn(result["decision"], self.ns["VALID_DECISIONS"])
        self.assertIsInstance(result["approved_amount"], float)
        self.assertIsInstance(result["deducted_amount"], float)
        self.assertIsInstance(result["missing_docs"], list)
        self.assertIsInstance(result["policy_refs"], list)
        self.assertIsInstance(result["tools_used"], list)
        self.assertGreaterEqual(result["confidence"], 0)
        self.assertLessEqual(result["confidence"], 1)
        self.assertIn("llm_tool_planner", result["tools_used"])
        self.assertIn("llm_explanation_tool", result["tools_used"])
        self.assertIn("output_validator_tool", result["tools_used"])

    def test_all_assignment_claims_have_required_output_contract(self):
        self.assertEqual(len(self.results), 5)
        self.assertEqual({result["claim_id"] for result in self.results}, {"CLM-001", "CLM-002", "CLM-003", "CLM-004", "CLM-005"})
        for result in self.results:
            self.assert_result_contract(result)

    def test_assignment_claim_decisions_and_amounts_are_policy_correct(self):
        expected = {
            "CLM-001": ("APPROVE", 1110.0, 0.0, []),
            "CLM-002": ("REJECT", 0.0, 380.0, []),
            "CLM-003": ("PARTIAL_APPROVE", 840.0, 100.0, []),
            "CLM-004": ("MANUAL_REVIEW", 3000.0, 0.0, ["lodging: Hotel, 3 nights"]),
            "CLM-005": ("MANUAL_REVIEW", 75.0, 145.0, ["meals: Client dinner for 4 (business development)"]),
        }

        for claim_id, (decision, approved, deducted, missing_docs) in expected.items():
            result = self.result_for(claim_id)
            self.assertEqual(result["decision"], decision)
            self.assertEqual(result["approved_amount"], approved)
            self.assertEqual(result["deducted_amount"], deducted)
            self.assertEqual(result["missing_docs"], missing_docs)

    def test_assignment_claim_policy_references_cover_key_rules(self):
        self.assertIn("POL-APR-02", self.result_for("CLM-001")["policy_refs"])
        self.assertIn("POL-CAT-02", self.result_for("CLM-002")["policy_refs"])
        self.assertIn("POL-PD-02", self.result_for("CLM-003")["policy_refs"])
        self.assertIn("POL-AIR-01", self.result_for("CLM-004")["policy_refs"])
        self.assertIn("POL-RCT-02", self.result_for("CLM-004")["policy_refs"])
        self.assertIn("POL-APR-03", self.result_for("CLM-004")["policy_refs"])
        self.assertIn("POL-RCT-02", self.result_for("CLM-005")["policy_refs"])
        self.assertIn("POL-PD-01", self.result_for("CLM-005")["policy_refs"])

    def test_audit_trails_record_context_tools_and_intermediate_checks(self):
        audit_trails = self.ns["audit_trails"]
        self.assertEqual(set(audit_trails), {"CLM-001", "CLM-002", "CLM-003", "CLM-004", "CLM-005"})

        clm_004_audit = audit_trails["CLM-004"]
        phases = {entry["phase"] for entry in clm_004_audit}
        tools = {entry["tool"] for entry in clm_004_audit}
        retrieved_refs = {
            context["policy_id"]
            for entry in clm_004_audit
            for context in entry["retrieved_context"]
        }

        self.assertIn("planning", phases)
        self.assertIn("context_retrieval", phases)
        self.assertIn("intermediate_check", phases)
        self.assertIn("synthesis", phases)
        self.assertIn("validation", phases)
        self.assertIn("policy_lookup_tool", tools)
        self.assertIn("receipt_completeness_tool", tools)
        self.assertIn("output_validator_tool", tools)
        self.assertIn("POL-AIR-01", retrieved_refs)
        self.assertIn("POL-RCT-02", retrieved_refs)
        self.assertTrue(any("missing" in json.dumps(entry["intermediate_check"]).lower() for entry in clm_004_audit))

    def test_local_mcp_tool_registry_calls_registered_policy_tools(self):
        registry = self.ns["MCP_TOOL_REGISTRY"]
        mcp_call_tool = self.ns["mcp_call_tool"]

        self.assertIn("policy_lookup_tool", registry)
        self.assertIn("description", registry["policy_lookup_tool"])

        item = {"category": "airfare", "description": "Economy airfare", "amount": 300.0, "receipt_attached": True}
        result = mcp_call_tool("policy_lookup_tool", item)
        self.assertEqual(result["tool"], "policy_lookup_tool")
        self.assertIn("POL-AIR-01", result["policy_refs"])

    def test_final_notebook_output_is_valid_json_array_for_all_claims(self):
        final_stdout = self.stdout_by_cell[17]
        parsed = json.loads(final_stdout)
        self.assertEqual(parsed, self.results)

    def test_extract_count_reads_explicit_units_and_uses_default_otherwise(self):
        extract_count = self.ns["extract_count"]
        self.assertEqual(extract_count("Hotel, 3 nights", "night", 2), 3)
        self.assertEqual(extract_count("Meals, 2 days @ $70/day", "day", 3), 2)
        self.assertEqual(extract_count("Hotel stay", "night", 2), 2)

    def test_receipt_tool_does_not_require_low_value_non_air_lodging_receipt(self):
        receipt_tool = self.ns["receipt_completeness_tool"]
        claim = {
            "claim_id": "TST-LOW-RCT",
            "trip_start": "2026-06-01",
            "trip_end": "2026-06-01",
            "submitted": "2026-06-02",
            "items": [
                {"category": "meals", "description": "Coffee", "amount": 20.0, "receipt_attached": False}
            ],
        }
        result = receipt_tool(claim)
        self.assertFalse(result["manual_review"])
        self.assertEqual(result["missing_docs"], [])

    def test_per_diem_tool_uses_explicit_lodging_nights(self):
        per_diem_tool = self.ns["per_diem_limit_tool"]
        claim = next(claim for claim in self.ns["CLAIMS"] if claim["claim_id"] == "CLM-004")
        result = per_diem_tool(claim)
        lodging_line = next(line for line in result["line_results"] if line["category"] == "lodging")
        self.assertEqual(lodging_line["units"], 3)
        self.assertEqual(lodging_line["cap"], 600.0)
        self.assertEqual(lodging_line["deduct_amount"], 0.0)

    def test_output_validator_rejects_invalid_decision(self):
        validator = self.ns["output_validator_tool"]
        result = dict(self.result_for("CLM-001"))
        result["decision"] = "ESCALATE"
        with self.assertRaises(ValueError):
            validator(result)

    def test_output_validator_rejects_missing_or_reordered_fields(self):
        validator = self.ns["output_validator_tool"]
        result = dict(self.result_for("CLM-001"))
        result.pop("tools_used")
        with self.assertRaises(ValueError):
            validator(result)

    def evaluate_custom_claim(self, claim):
        result = self.agent.evaluate_claim(claim)
        self.assert_result_contract(result)
        return result

    def test_ground_transport_over_cap_partially_approves(self):
        result = self.evaluate_custom_claim(
            {
                "claim_id": "TST-GROUND",
                "employee": "Test",
                "purpose": "Client visit",
                "trip_start": "2026-06-01",
                "trip_end": "2026-06-01",
                "submitted": "2026-06-10",
                "items": [
                    {"category": "ground_transport", "description": "Taxi for client visit", "amount": 90.0, "receipt_attached": True}
                ],
            }
        )
        self.assertEqual(result["decision"], "PARTIAL_APPROVE")
        self.assertEqual(result["approved_amount"], 50.0)
        self.assertEqual(result["deducted_amount"], 40.0)
        self.assertIn("POL-PD-03", result["policy_refs"])

    def test_missing_required_receipt_routes_to_manual_review(self):
        result = self.evaluate_custom_claim(
            {
                "claim_id": "TST-RCT",
                "employee": "Test",
                "purpose": "Conference travel",
                "trip_start": "2026-06-01",
                "trip_end": "2026-06-01",
                "submitted": "2026-06-02",
                "items": [
                    {"category": "conference_fees", "description": "Conference pass", "amount": 200.0, "receipt_attached": False}
                ],
            }
        )
        self.assertEqual(result["decision"], "MANUAL_REVIEW")
        self.assertIn("conference_fees: Conference pass", result["missing_docs"])
        self.assertIn("POL-RCT-02", result["policy_refs"])

    def test_late_claim_routes_to_manual_review(self):
        result = self.evaluate_custom_claim(
            {
                "claim_id": "TST-LATE",
                "employee": "Test",
                "purpose": "Late submission",
                "trip_start": "2026-06-01",
                "trip_end": "2026-06-01",
                "submitted": "2026-07-15",
                "items": [
                    {"category": "meals", "description": "Meals, 1 day", "amount": 60.0, "receipt_attached": True}
                ],
            }
        )
        self.assertEqual(result["decision"], "MANUAL_REVIEW")
        self.assertIn("POL-TIME-01", result["policy_refs"])

    def test_unknown_category_routes_to_manual_review(self):
        result = self.evaluate_custom_claim(
            {
                "claim_id": "TST-UNKNOWN",
                "employee": "Test",
                "purpose": "Ambiguous claim",
                "trip_start": "2026-06-01",
                "trip_end": "2026-06-01",
                "submitted": "2026-06-03",
                "items": [
                    {"category": "office_supplies", "description": "Notebook", "amount": 20.0, "receipt_attached": False}
                ],
            }
        )
        self.assertEqual(result["decision"], "MANUAL_REVIEW")
        self.assertIn("office_supplies is not explicitly mapped", result["explanation"])

    def test_ineligible_category_explanation_is_explicit(self):
        deterministic_agent = self.ns["SanthoshTravelReimbursementAgent"](self.ns["POLICY"], use_llm=False)
        result = deterministic_agent.evaluate_claim(
            {
                "claim_id": "TST-INELIGIBLE-MIXED",
                "employee": "Test",
                "purpose": "Client travel with ineligible item",
                "trip_start": "2026-06-01",
                "trip_end": "2026-06-01",
                "submitted": "2026-06-03",
                "items": [
                    {"category": "meals", "description": "Business lunch", "amount": 60.0, "receipt_attached": True},
                    {"category": "alcohol", "description": "Wine with dinner", "amount": 80.0, "receipt_attached": True},
                ],
            }
        )
        self.assertEqual(result["decision"], "PARTIAL_APPROVE")
        self.assertEqual(result["approved_amount"], 60.0)
        self.assertEqual(result["deducted_amount"], 80.0)
        self.assertIn("alcohol is not eligible for reimbursement", result["explanation"])
        self.assertIn("cannot be reimbursed", result["explanation"])
        self.assertIn("POL-CAT-02", result["policy_refs"])

    def test_director_threshold_routes_to_manual_review_even_when_compliant(self):
        result = self.evaluate_custom_claim(
            {
                "claim_id": "TST-HIGH",
                "employee": "Test",
                "purpose": "Large conference event",
                "trip_start": "2026-06-01",
                "trip_end": "2026-06-04",
                "submitted": "2026-06-05",
                "items": [
                    {"category": "conference_fees", "description": "Registration and workshop", "amount": 2100.0, "receipt_attached": True}
                ],
            }
        )
        self.assertEqual(result["decision"], "MANUAL_REVIEW")
        self.assertIn("POL-APR-03", result["policy_refs"])

    def test_business_class_airfare_routes_to_manual_review_without_auto_deduction(self):
        result = self.evaluate_custom_claim(
            {
                "claim_id": "TST-AIR",
                "employee": "Test",
                "purpose": "Executive travel",
                "trip_start": "2026-06-01",
                "trip_end": "2026-06-02",
                "submitted": "2026-06-03",
                "items": [
                    {"category": "airfare", "description": "Business class airfare", "amount": 900.0, "receipt_attached": True}
                ],
            }
        )
        self.assertEqual(result["decision"], "MANUAL_REVIEW")
        self.assertEqual(result["deducted_amount"], 0.0)
        self.assertIn("POL-AIR-01", result["policy_refs"])


class HtmlGenerationTests(unittest.TestCase):
    def test_html_generator_outputs_interactive_policy_qa_surface(self):
        import run_notebook_as_html

        run_notebook_as_html.main()
        html_text = HTML_OUTPUT.read_text(encoding="utf-8")

        self.assertIn("Evaluate Claims And Ask Policy Questions", html_text)
        self.assertIn("id=\"policyChat\"", html_text)
        self.assertIn("data-question=\"Can I claim a $220 client dinner with no receipt?\"", html_text)
        self.assertIn("function answerPolicyQuestion", html_text)
        self.assertIn("<strong>Answer:</strong>", html_text)
        self.assertIn("<strong>Reason:</strong>", html_text)
        self.assertIn("<strong>Next step:</strong>", html_text)
        self.assertIn("POL-CAT-02", html_text)
        self.assertNotIn("Code Cell 14", html_text)
        self.assertNotIn("Code Cell 17", html_text)
        self.assertIn("<h2>Sample Outputs</h2>", html_text)
        self.assertIn("<h2>Final Structured Results</h2>", html_text)

    def test_html_generator_outputs_claim_summary_and_reasoning_note(self):
        import run_notebook_as_html

        run_notebook_as_html.main()
        html_text = HTML_OUTPUT.read_text(encoding="utf-8")

        self.assertIn('id="claimSummary"', html_text)
        self.assertIn('class="claim-response-panel"', html_text)
        self.assertIn('id="responseStatus"', html_text)
        self.assertIn('class="summary-box"', html_text)
        self.assertIn('class="summary-box summary-explanation"', html_text)
        self.assertIn('class="summary-box summary-suggestion"', html_text)
        self.assertIn('id="summarySuggestion"', html_text)
        self.assertIn("Generated Response", html_text)
        self.assertIn("Claim ID", html_text)
        self.assertIn("Decision", html_text)
        self.assertIn("Explanation", html_text)
        self.assertIn("Auto-Approval Next Step", html_text)
        self.assertIn("Reason:", html_text)
        self.assertIn("Output JSON", html_text)
        self.assertIn("Deterministic policy tools calculate amounts and routing", html_text)
        self.assertIn("AI-style reasoning is used only for explanations and policy Q&A", html_text)
        self.assertLess(html_text.index('id="claimSummary"'), html_text.index('id="claimResult"'))

    def test_demo_claim_upload_flow_is_wired_end_to_end(self):
        import run_notebook_as_html

        run_notebook_as_html.main()
        html_text = HTML_OUTPUT.read_text(encoding="utf-8")

        self.assertIn('id="claimFile" type="file" accept="application/json,.json,text/csv,.csv,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet,.xlsx"', html_text)
        self.assertIn('document.getElementById("claimFile").addEventListener("change", async (event) =>', html_text)
        self.assertIn("function claimFromCsv(text)", html_text)
        self.assertIn("async function claimFromXlsx(arrayBuffer)", html_text)
        self.assertIn("async function unzipXlsxEntries(arrayBuffer)", html_text)
        self.assertIn("function rowsFromWorksheetXml(sheetXml, sharedStrings)", html_text)
        self.assertIn("function claimFromForm()", html_text)
        self.assertIn("function claimFromApiRequestBody(text)", html_text)
        self.assertIn("parseCsvRows(text)", html_text)
        self.assertIn('id="formClaimId"', html_text)
        self.assertIn('id="formItems"', html_text)
        self.assertIn('id="useFormClaim"', html_text)
        self.assertIn('id="apiRequestInput"', html_text)
        self.assertIn('id="useApiRequest"', html_text)
        self.assertIn("POST /api/evaluate-claim", html_text)
        self.assertIn("await claimFromXlsx(await file.arrayBuffer())", html_text)
        self.assertIn("setClaimInputFromObject(claimFromCsv(text)", html_text)
        self.assertIn("setClaimInputFromObject(claimFromForm(),", html_text)
        self.assertIn("setClaimInputFromObject(claimFromApiRequestBody(apiRequestInput.value)", html_text)
        self.assertIn("const claim = validateClaimShape(JSON.parse(claimInput.value));", html_text)
        self.assertIn("const result = evaluateClaim(claim);", html_text)
        self.assertIn("renderClaimSummary(result);", html_text)
        self.assertIn('document.getElementById("summaryClaimId").textContent = result.claim_id', html_text)
        self.assertIn('document.getElementById("summaryExplanation").innerHTML = `<strong>Reason:</strong>', html_text)
        self.assertIn("function autoApprovalSuggestion(result)", html_text)
        self.assertIn('document.getElementById("summarySuggestion").textContent = autoApprovalSuggestion(result);', html_text)
        self.assertIn("claimResult.textContent = JSON.stringify(result, null, 2);", html_text)
        self.assertIn("is not eligible for reimbursement under POL-CAT-02", html_text)
        self.assertIn("cannot be reimbursed", html_text)

    def test_html_generator_outputs_visible_audit_trail(self):
        import run_notebook_as_html

        run_notebook_as_html.main()
        html_text = HTML_OUTPUT.read_text(encoding="utf-8")

        self.assertIn('id="claimAuditTrail"', html_text)
        self.assertIn("Audit Trail", html_text)
        self.assertIn("function buildClaimAuditTrail", html_text)
        self.assertIn("function renderAuditTrail", html_text)
        self.assertIn("Retrieved context:", html_text)
        self.assertIn("intermediate_check", html_text)
        self.assertIn("tools_called", html_text)
        self.assertIn("window.lastClaimAuditTrail = buildClaimAuditTrail", html_text)

    def test_repo_mcp_server_exposes_claim_tools(self):
        request_lines = [
            json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-11-25"}}),
            json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}}),
            json.dumps(
                {
                    "jsonrpc": "2.0",
                    "id": 3,
                    "method": "tools/call",
                    "params": {
                        "name": "evaluate_claim",
                        "arguments": {
                            "claim": {
                                "claim_id": "TST-MCP",
                                "employee": "Test",
                                "purpose": "Client lunch",
                                "trip_start": "2026-06-01",
                                "trip_end": "2026-06-01",
                                "submitted": "2026-06-03",
                                "items": [
                                    {"category": "alcohol", "description": "Wine", "amount": 80.0, "receipt_attached": True}
                                ],
                            }
                        },
                    },
                }
            ),
        ]
        completed = subprocess.run(
            [sys.executable, str(ROOT / "tools" / "travel_claim_mcp_server.py")],
            input="\n".join(request_lines) + "\n",
            text=True,
            capture_output=True,
            timeout=25,
            cwd=ROOT,
            check=True,
        )
        responses = [json.loads(line) for line in completed.stdout.splitlines() if line.strip()]
        tool_names = {tool["name"] for tool in responses[1]["result"]["tools"]}
        result = responses[2]["result"]["structuredContent"]["result"]

        self.assertIn("evaluate_claim", tool_names)
        self.assertIn("policy_lookup", tool_names)
        self.assertEqual(result["decision"], "REJECT")
        self.assertIn("not eligible for reimbursement", result["explanation"])


if __name__ == "__main__":
    unittest.main()
