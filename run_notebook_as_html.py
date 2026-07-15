import html
import io
import json
import sys
import types
from contextlib import redirect_stdout
from pathlib import Path


ROOT = Path(__file__).resolve().parent
NOTEBOOK = ROOT / "MSG_Travel_Reimbursement_Agent.ipynb"
OUTPUT = ROOT / "MSG_Travel_Reimbursement_Agent.html"


class HTML:
    def __init__(self, data):
        self.data = data

    def _repr_html_(self):
        return self.data


displayed = []


def display(*objects):
    displayed.extend(objects)


def install_ipython_display_stub():
    ipython = types.ModuleType("IPython")
    display_module = types.ModuleType("IPython.display")
    display_module.HTML = HTML
    display_module.display = display
    ipython.display = display_module
    sys.modules["IPython"] = ipython
    sys.modules["IPython.display"] = display_module


def render_object(obj):
    if hasattr(obj, "_repr_html_"):
        return obj._repr_html_()
    return f"<pre>{html.escape(str(obj))}</pre>"


def json_safe(value):
    if isinstance(value, dict):
        return {key: json_safe(item) for key, item in value.items()}
    if isinstance(value, set):
        return sorted(value)
    if isinstance(value, list):
        return [json_safe(item) for item in value]
    return value


def build_interactive_panel(policy, sample_claim):
    template = r"""
    <section class="agent-panel" aria-labelledby="interactive-title">
      <div class="panel-header">
        <div>
          <h2 id="interactive-title">Evaluate Claims And Ask Policy Questions</h2>
          <p>Paste one claim JSON object, upload a .json file, or ask a travel reimbursement policy question.</p>
        </div>
        <button type="button" id="loadSampleClaim">Load Sample</button>
      </div>

      <div class="workspace-grid">
        <div class="work-surface">
          <div class="surface-title">
            <h3>Claim Intake</h3>
            <input id="claimFile" type="file" accept="application/json,.json">
          </div>
          <textarea id="claimInput" spellcheck="false" aria-label="Claim JSON input"></textarea>
          <div class="actions">
            <button type="button" id="evaluateClaim">Evaluate Claim</button>
            <button type="button" id="clearClaim">Clear</button>
          </div>
          <pre id="claimResult" class="result-box">Paste or upload claim JSON, then select Evaluate Claim.</pre>
        </div>

        <div class="work-surface">
          <div class="surface-title">
            <h3>Policy Q&A</h3>
          </div>
          <div class="prompt-grid" aria-label="Suggested policy questions">
            <button type="button" class="prompt-chip" data-question="Can I claim meals above $75 per day?">Meals over cap</button>
            <button type="button" class="prompt-chip" data-question="What happens if a receipt is missing?">Missing receipt</button>
            <button type="button" class="prompt-chip" data-question="Is business class airfare reimbursable?">Business airfare</button>
            <button type="button" class="prompt-chip" data-question="Which expenses are never reimbursable?">Ineligible items</button>
            <button type="button" class="prompt-chip" data-question="When is director approval required?">Approval threshold</button>
            <button type="button" class="prompt-chip" data-question="Can I claim a $220 client dinner with no receipt?">Dinner scenario</button>
          </div>
          <div id="policyChat" class="chat-box" aria-live="polite">
            <div class="chat-message assistant">
              <div class="message-role">Agent</div>
              <div>Ask a policy question or choose a prompt. I will answer with policy references and the recommended handling route.</div>
            </div>
          </div>
          <input id="policyQuestion" type="text" placeholder="Example: Is business class airfare reimbursable?" aria-label="Policy question">
          <div class="actions">
            <button type="button" id="askPolicy">Ask</button>
            <button type="button" id="clearPolicyChat">Clear Chat</button>
          </div>
        </div>
      </div>
    </section>

    <script>
      const POLICY = __POLICY_JSON__;
      const SAMPLE_CLAIM = __SAMPLE_CLAIM_JSON__;
      const REQUIRED_OUTPUT_FIELDS = [
        "claim_id",
        "decision",
        "approved_amount",
        "deducted_amount",
        "missing_docs",
        "policy_refs",
        "confidence",
        "explanation",
        "tools_used",
      ];

      const money = (value) => Math.round(Number(value || 0) * 100) / 100;
      const parseDate = (value) => new Date(`${value}T00:00:00`);
      const dateDiffDays = (start, end) => Math.round((parseDate(end) - parseDate(start)) / 86400000);
      const tripDays = (claim) => dateDiffDays(claim.trip_start, claim.trip_end) + 1;
      const tripNights = (claim) => Math.max(dateDiffDays(claim.trip_start, claim.trip_end), 1);

      function addRef(refs, policyId) {
        if (!refs.includes(policyId)) refs.push(policyId);
      }

      function extractCount(text, unit, fallback) {
        const match = String(text || "").toLowerCase().match(new RegExp(`(\\d+)\\s+${unit}s?`));
        return match ? Number(match[1]) : fallback;
      }

      function evaluateClaim(claim) {
        if (!claim || !Array.isArray(claim.items)) {
          throw new Error("Claim must be a JSON object with an items array.");
        }

        const policyRefs = [];
        const toolsUsed = [];
        const manualReasons = [];
        const missingDocs = [];
        let ineligibleDeduction = 0;
        let capDeduction = 0;
        let unknownCategory = false;
        let allIneligible = true;
        let hasEligibleItem = false;

        for (const item of claim.items) {
          const category = item.category;
          const description = String(item.description || "");
          const amount = money(item.amount);
          toolsUsed.push("policy_lookup_tool", "category_eligibility_tool");

          if (POLICY["POL-CAT-01"].eligible_categories.includes(category)) {
            addRef(policyRefs, "POL-CAT-01");
            allIneligible = false;
            hasEligibleItem = true;
          } else if (POLICY["POL-CAT-02"].ineligible_categories.includes(category)) {
            addRef(policyRefs, "POL-CAT-02");
            ineligibleDeduction = money(ineligibleDeduction + amount);
          } else {
            unknownCategory = true;
            allIneligible = false;
            addRef(policyRefs, "POL-CAT-01");
            addRef(policyRefs, "POL-CAT-02");
            manualReasons.push(`${category || "Unknown category"} is not explicitly mapped in policy.`);
          }

          if (category === "meals") {
            addRef(policyRefs, "POL-PD-01");
            const cap = POLICY["POL-PD-01"].cap * extractCount(description, "day", tripDays(claim));
            capDeduction = money(capDeduction + Math.max(amount - cap, 0));
          }
          if (category === "lodging") {
            addRef(policyRefs, "POL-PD-02");
            const cap = POLICY["POL-PD-02"].cap * extractCount(description, "night", tripNights(claim));
            capDeduction = money(capDeduction + Math.max(amount - cap, 0));
          }
          if (category === "ground_transport") {
            addRef(policyRefs, "POL-PD-03");
            const cap = POLICY["POL-PD-03"].cap * tripDays(claim);
            capDeduction = money(capDeduction + Math.max(amount - cap, 0));
          }
          if (category === "airfare") {
            addRef(policyRefs, "POL-AIR-01");
            if (/(business|first)/i.test(description)) {
              manualReasons.push("Airfare class is a policy exception requiring reviewer approval.");
            }
          }

          const requiresReceipt = amount > 25 || category === "airfare" || category === "lodging";
          if (requiresReceipt) addRef(policyRefs, "POL-RCT-01");
          if (requiresReceipt && !item.receipt_attached) {
            addRef(policyRefs, "POL-RCT-02");
            missingDocs.push(`${category}: ${description}`);
          }
        }

        toolsUsed.push(
          "receipt_completeness_tool",
          "per_diem_limit_tool",
          "airfare_class_tool",
          "timeliness_tool",
          "approval_threshold_tool"
        );

        if (missingDocs.length) {
          manualReasons.push("Missing required receipt or itemized documentation.");
        }

        addRef(policyRefs, "POL-TIME-01");
        const elapsedDays = dateDiffDays(claim.trip_end, claim.submitted);
        if (elapsedDays > POLICY["POL-TIME-01"].days) {
          manualReasons.push("Claim was submitted outside the 30-day window.");
        }

        const totalClaimed = money(claim.items.reduce((sum, item) => sum + Number(item.amount || 0), 0));
        const deterministicDeduction = money(ineligibleDeduction + capDeduction);
        const candidateApproved = money(Math.max(totalClaimed - deterministicDeduction, 0));

        if (candidateApproved > POLICY["POL-APR-03"].min) {
          addRef(policyRefs, "POL-APR-03");
          manualReasons.push("Claim exceeds the agent approval authority and needs director review.");
        } else if (candidateApproved > POLICY["POL-APR-02"].min) {
          addRef(policyRefs, "POL-APR-02");
        } else {
          addRef(policyRefs, "POL-APR-01");
        }

        let decision;
        let approvedAmount;
        let deductedAmount;
        let confidence;
        let explanation;

        if (allIneligible && !manualReasons.length && !hasEligibleItem && !unknownCategory) {
          decision = "REJECT";
          approvedAmount = 0;
          deductedAmount = totalClaimed;
          confidence = 0.93;
          explanation = "All submitted items are explicitly ineligible under the policy.";
        } else if (manualReasons.length) {
          decision = "MANUAL_REVIEW";
          approvedAmount = candidateApproved;
          deductedAmount = deterministicDeduction;
          confidence = missingDocs.length ? 0.61 : 0.68;
          explanation = `Manual review required: ${[...new Set(manualReasons)].join(" ")} Provisional policy math identifies $${approvedAmount.toFixed(2)} as potentially reimbursable and $${deductedAmount.toFixed(2)} as deterministic deductions before reviewer action.`;
        } else if (capDeduction > 0) {
          decision = "PARTIAL_APPROVE";
          approvedAmount = candidateApproved;
          deductedAmount = deterministicDeduction;
          confidence = 0.88;
          explanation = `Claim is business-related and documented, but $${deductedAmount.toFixed(2)} exceeds per-diem or category limits.`;
        } else {
          decision = "APPROVE";
          approvedAmount = candidateApproved;
          deductedAmount = 0;
          confidence = 0.94;
          explanation = "Claim is documented, within policy limits, timely, and falls in an approvable tier.";
        }

        const result = {
          claim_id: claim.claim_id || "UNSPECIFIED",
          decision,
          approved_amount: money(approvedAmount),
          deducted_amount: money(deductedAmount),
          missing_docs: missingDocs,
          policy_refs: policyRefs,
          confidence,
          explanation,
          tools_used: [...new Set([...toolsUsed, "output_validator_tool"])],
        };

        const keys = Object.keys(result);
        if (JSON.stringify(keys) !== JSON.stringify(REQUIRED_OUTPUT_FIELDS)) {
          throw new Error("Internal output validation failed.");
        }
        return result;
      }

      function escapeHtml(value) {
        return String(value)
          .replaceAll("&", "&amp;")
          .replaceAll("<", "&lt;")
          .replaceAll(">", "&gt;")
          .replaceAll('"', "&quot;")
          .replaceAll("'", "&#039;");
      }

      function policyLine(id) {
        const rule = POLICY[id];
        let summary = rule.summary || `Limit is $${rule.cap} per ${rule.unit || "policy unit"}.`;
        if (id === "POL-CAT-01") {
          summary += ` Eligible categories: ${rule.eligible_categories.join(", ")}.`;
        }
        if (id === "POL-CAT-02") {
          summary += ` Ineligible categories include: ${rule.ineligible_categories.join(", ")}.`;
        }
        return `<li><strong>${id}</strong> - ${escapeHtml(rule.title)}: ${escapeHtml(summary)}</li>`;
      }

      function unique(values) {
        return [...new Set(values)];
      }

      function amountFromQuestion(q) {
        const match = q.match(/\$?\s*(\d+(?:\.\d{1,2})?)/);
        return match ? Number(match[1]) : null;
      }

      function detectCategory(q) {
        if (/meal|dinner|lunch|breakfast|food/.test(q)) return "meals";
        if (/lodg|hotel|night/.test(q)) return "lodging";
        if (/taxi|rideshare|uber|lyft|train|parking|ground|transport/.test(q)) return "ground_transport";
        if (/air|flight|airfare|business class|first class|economy/.test(q)) return "airfare";
        if (/conference|registration/.test(q)) return "conference_fees";
        if (/never reimbursable|not reimbursable|non.?reimbursable|ineligible|alcohol|minibar|spa|gym|movie|shopping|gift|fine|penalt|late fee|personal|entertainment/.test(q)) return "ineligible";
        return null;
      }

      function scenarioAnswer(question) {
        const q = question.toLowerCase();
        const amount = amountFromQuestion(q);
        const category = detectCategory(q);
        const missingReceipt = /no receipt|without receipt|missing receipt|receipt missing|not attached/.test(q);
        const refs = [];
        const reasons = [];
        let route = null;
        let math = "";

        if (category === "ineligible") {
          refs.push("POL-CAT-02");
          route = "Reject or deduct in full";
          reasons.push("The item is listed as never reimbursable.");
        }

        if (category === "airfare") {
          refs.push("POL-CAT-01", "POL-AIR-01", "POL-RCT-01");
          if (/business class|first class/.test(q)) {
            route = "Manual Review";
            reasons.push("Business or first-class airfare is a policy exception because pre-approval may exist.");
          } else {
            route = route || "Approvable if economy class, business purpose is documented, receipt is attached, and thresholds pass.";
          }
        }

        if (category === "meals") {
          refs.push("POL-CAT-01", "POL-PD-01");
          if (amount !== null) {
            const cap = POLICY["POL-PD-01"].cap;
            const deduction = Math.max(amount - cap, 0);
            math = deduction > 0 ? ` For one day, reimburse up to $${cap.toFixed(2)} and deduct $${deduction.toFixed(2)}.` : ` $${amount.toFixed(2)} is within the $${cap.toFixed(2)} daily meal cap.`;
            route = deduction > 0 ? "Partial Approve if documentation is complete" : "Approvable if documentation is complete";
          } else {
            route = "Approvable up to the daily cap if documentation is complete";
          }
        }

        if (category === "lodging") {
          refs.push("POL-CAT-01", "POL-PD-02", "POL-RCT-01");
          route = "Approvable up to $200 per night if receipt is attached and thresholds pass.";
        }

        if (category === "ground_transport") {
          refs.push("POL-CAT-01", "POL-PD-03");
          route = "Approvable up to $50 per day if documentation is complete.";
        }

        if (category === "conference_fees") {
          refs.push("POL-CAT-01");
          route = "Approvable when incurred for documented business purpose and receipt rules pass.";
        }

        if (missingReceipt) {
          refs.push("POL-RCT-01", "POL-RCT-02");
          route = "Manual Review";
          reasons.push("A required receipt is missing; the agent must not silently reject it.");
        }

        if (/late|after 30|more than 30|submission/.test(q)) {
          refs.push("POL-TIME-01");
          route = "Manual Review";
          reasons.push("Late claims are routed to reviewer handling.");
        }

        if (/manager|director|threshold|approval|approve|auto.?approve|2000|500|high value/.test(q)) {
          refs.push("POL-APR-01", "POL-APR-02", "POL-APR-03");
          if (/2000|director|high value/.test(q)) route = "Manual Review when reimbursable amount is above $2,000";
        }

        if (!refs.length) return null;

        const reasonText = reasons.length ? `<p>${escapeHtml(unique(reasons).join(" "))}</p>` : "";
        return `
          <p><strong>Recommended handling:</strong> ${escapeHtml(route || "Use the cited rules to evaluate the claim.")}</p>
          ${reasonText}
          ${math ? `<p>${escapeHtml(math.trim())}</p>` : ""}
          <p><strong>Policy references</strong></p>
          <ul>${unique(refs).map(policyLine).join("")}</ul>
        `;
      }

      function generalPolicyAnswer(question) {
        const q = question.toLowerCase();
        const refs = [];
        if (/receipt|document|attach|missing/.test(q)) refs.push("POL-RCT-01", "POL-RCT-02");
        if (/meal|dinner|food|per.?diem/.test(q)) refs.push("POL-PD-01");
        if (/lodg|hotel|night/.test(q)) refs.push("POL-PD-02");
        if (/ground|taxi|rideshare|train|parking|transport/.test(q)) refs.push("POL-PD-03");
        if (/air|flight|business class|first class|economy/.test(q)) refs.push("POL-AIR-01");
        if (/approve|threshold|manager|director|500|2000|high/.test(q)) refs.push("POL-APR-01", "POL-APR-02", "POL-APR-03");
        if (/late|timely|submission|30/.test(q)) refs.push("POL-TIME-01");
        if (/never reimbursable|not reimbursable|non.?reimbursable|ineligible|alcohol|minibar|spa|gym|fine|personal|entertainment/.test(q)) refs.push("POL-CAT-02");
        if (/eligible|category|conference/.test(q)) refs.push("POL-CAT-01");

        if (!refs.length) {
          return `
            <p>I could not map that to a specific policy rule. Ask about receipts, meals, lodging, airfare, approval thresholds, late submission, or ineligible expenses.</p>
            <p><strong>Available policy areas:</strong> eligible categories, ineligible items, per-diem limits, receipts, thresholds, and timeliness.</p>
          `;
        }
        return `<p><strong>Relevant policy rules</strong></p><ul>${unique(refs).map(policyLine).join("")}</ul>`;
      }

      function answerPolicyQuestion(question) {
        if (!question) return "<p>Enter a policy question first.</p>";
        return scenarioAnswer(question) || generalPolicyAnswer(question);
      }

      function appendChatMessage(role, htmlContent) {
        const chat = document.getElementById("policyChat");
        const message = document.createElement("div");
        message.className = `chat-message ${role}`;
        const roleLabel = role === "user" ? "You" : "Agent";
        message.innerHTML = `<div class="message-role">${roleLabel}</div><div>${htmlContent}</div>`;
        chat.appendChild(message);
        chat.scrollTop = chat.scrollHeight;
      }

      const claimInput = document.getElementById("claimInput");
      const claimResult = document.getElementById("claimResult");
      const policyQuestion = document.getElementById("policyQuestion");

      claimInput.value = JSON.stringify(SAMPLE_CLAIM, null, 2);
      document.getElementById("loadSampleClaim").addEventListener("click", () => {
        claimInput.value = JSON.stringify(SAMPLE_CLAIM, null, 2);
        claimResult.textContent = "Sample claim loaded. Select Evaluate Claim.";
      });
      document.getElementById("clearClaim").addEventListener("click", () => {
        claimInput.value = "";
        claimResult.textContent = "Paste or upload claim JSON, then select Evaluate Claim.";
      });
      document.getElementById("claimFile").addEventListener("change", async (event) => {
        const file = event.target.files[0];
        if (!file) return;
        claimInput.value = await file.text();
        claimResult.textContent = `${file.name} loaded. Select Evaluate Claim.`;
      });
      document.getElementById("evaluateClaim").addEventListener("click", () => {
        try {
          const claim = JSON.parse(claimInput.value);
          claimResult.textContent = JSON.stringify(evaluateClaim(claim), null, 2);
        } catch (error) {
          claimResult.textContent = `Could not evaluate claim: ${error.message}`;
        }
      });
      document.getElementById("askPolicy").addEventListener("click", () => {
        const question = policyQuestion.value.trim();
        if (!question) return;
        appendChatMessage("user", escapeHtml(question));
        appendChatMessage("assistant", answerPolicyQuestion(question));
        policyQuestion.value = "";
      });
      document.getElementById("clearPolicyChat").addEventListener("click", () => {
        document.getElementById("policyChat").innerHTML = `
          <div class="chat-message assistant">
            <div class="message-role">Agent</div>
            <div>Ask a policy question or choose a prompt. I will answer with policy references and the recommended handling route.</div>
          </div>
        `;
      });
      document.querySelectorAll(".prompt-chip").forEach((button) => {
        button.addEventListener("click", () => {
          policyQuestion.value = button.dataset.question;
          document.getElementById("askPolicy").click();
        });
      });
      policyQuestion.addEventListener("keydown", (event) => {
        if (event.key === "Enter") document.getElementById("askPolicy").click();
      });
    </script>
    """
    return (
        template.replace("__POLICY_JSON__", json.dumps(json_safe(policy)))
        .replace("__SAMPLE_CLAIM_JSON__", json.dumps(json_safe(sample_claim)))
    )


def main():
    install_ipython_display_stub()
    notebook = json.loads(NOTEBOOK.read_text(encoding="utf-8"))
    namespace = {"__name__": "__main__"}
    captured_stdout = []
    section_title = "Notebook Output"

    for index, cell in enumerate(notebook["cells"]):
        if cell.get("cell_type") == "markdown":
            for line in cell.get("source", []):
                stripped = line.strip()
                if stripped.startswith("## "):
                    section_title = stripped.removeprefix("## ").strip()
                    break
            continue
        if cell.get("cell_type") != "code":
            continue
        source = "".join(cell.get("source", []))
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            exec(compile(source, f"{NOTEBOOK.name}:cell-{index}", "exec"), namespace)
        output = buffer.getvalue()
        if output:
            captured_stdout.append((section_title, output))

    dashboard_html = "\n".join(render_object(obj) for obj in displayed)
    stdout_html = "\n".join(
        f"<section class='output'><h2>{html.escape(title)}</h2><pre>{html.escape(output)}</pre></section>"
        for title, output in captured_stdout
    )
    interactive_html = build_interactive_panel(namespace["POLICY"], namespace["CLAIMS"][0])

    OUTPUT.write_text(
        f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>MSG Travel Reimbursement Agent</title>
  <style>
    body {{
      margin: 0;
      padding: 32px;
      background: #f6f8fa;
      color: #24292f;
      font-family: Segoe UI, Arial, sans-serif;
    }}
    main {{
      max-width: 1080px;
      margin: 0 auto;
    }}
    .output {{
      margin-top: 24px;
      border: 1px solid #d0d7de;
      border-radius: 8px;
      background: #ffffff;
      padding: 16px;
    }}
    h1 {{
      margin: 0 0 20px;
      font-size: 28px;
    }}
    h2 {{
      margin: 0 0 12px;
      font-size: 18px;
    }}
    pre {{
      overflow: auto;
      white-space: pre-wrap;
      margin: 0;
    }}
    .agent-panel {{
      margin: 0 0 24px;
      border: 1px solid #d0d7de;
      border-radius: 8px;
      background: #ffffff;
      padding: 16px;
    }}
    .panel-header {{
      display: flex;
      align-items: start;
      justify-content: space-between;
      gap: 16px;
      margin-bottom: 16px;
    }}
    .panel-header p {{
      margin: 4px 0 0;
      color: #57606a;
    }}
    .workspace-grid {{
      display: grid;
      grid-template-columns: minmax(0, 1.2fr) minmax(280px, 0.8fr);
      gap: 16px;
    }}
    .work-surface {{
      min-width: 0;
    }}
    .surface-title {{
      min-height: 34px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      margin-bottom: 8px;
    }}
    h3 {{
      margin: 0;
      font-size: 16px;
    }}
    textarea, input[type="text"] {{
      width: 100%;
      box-sizing: border-box;
      border: 1px solid #d0d7de;
      border-radius: 6px;
      padding: 10px;
      font: inherit;
      background: #ffffff;
      color: #24292f;
    }}
    textarea {{
      min-height: 240px;
      font-family: Consolas, "Courier New", monospace;
      resize: vertical;
    }}
    input[type="file"] {{
      max-width: 220px;
    }}
    button {{
      border: 1px solid #1f6feb;
      border-radius: 6px;
      background: #1f6feb;
      color: #ffffff;
      padding: 8px 12px;
      font-weight: 600;
      cursor: pointer;
    }}
    button + button {{
      border-color: #d0d7de;
      background: #ffffff;
      color: #24292f;
    }}
    .prompt-grid {{
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin: 0 0 10px;
    }}
    .prompt-chip, .prompt-chip + .prompt-chip {{
      border-color: #d0d7de;
      background: #f6f8fa;
      color: #24292f;
      padding: 7px 9px;
      font-size: 13px;
      text-align: left;
    }}
    .prompt-chip:hover {{
      border-color: #1f6feb;
      background: #eef5ff;
    }}
    .actions {{
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin: 10px 0;
    }}
    .result-box, .chat-box {{
      min-height: 120px;
      border: 1px solid #d0d7de;
      border-radius: 6px;
      background: #f6f8fa;
      padding: 12px;
      overflow: auto;
    }}
    .chat-box {{
      height: 330px;
      box-sizing: border-box;
      display: flex;
      flex-direction: column;
      gap: 10px;
      margin-bottom: 10px;
      line-height: 1.45;
    }}
    .chat-message {{
      border: 1px solid #d0d7de;
      border-radius: 8px;
      padding: 10px;
      background: #ffffff;
    }}
    .chat-message.user {{
      align-self: flex-end;
      max-width: 88%;
      background: #eef5ff;
      border-color: #bfdbfe;
    }}
    .chat-message.assistant {{
      align-self: flex-start;
      max-width: 96%;
    }}
    .message-role {{
      margin-bottom: 4px;
      color: #57606a;
      font-size: 12px;
      font-weight: 700;
      text-transform: uppercase;
    }}
    .chat-message p {{
      margin: 0 0 8px;
    }}
    .chat-message p:last-child {{
      margin-bottom: 0;
    }}
    .chat-message ul {{
      margin: 6px 0 0 18px;
      padding: 0;
    }}
    .chat-message li + li {{
      margin-top: 6px;
    }}
    @media (max-width: 820px) {{
      body {{
        padding: 16px;
      }}
      .panel-header, .surface-title {{
        display: block;
      }}
      .workspace-grid {{
        grid-template-columns: 1fr;
      }}
      input[type="file"] {{
        max-width: 100%;
        margin-top: 8px;
      }}
    }}
  </style>
</head>
<body>
  <main>
    <h1>MSG Travel Reimbursement Agent</h1>
    {interactive_html}
    {dashboard_html}
    {stdout_html}
  </main>
</body>
</html>
""",
        encoding="utf-8",
    )
    print(OUTPUT)


if __name__ == "__main__":
    main()
