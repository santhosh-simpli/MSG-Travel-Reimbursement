import html
import io
import json
import sys
import types
from contextlib import redirect_stdout
from pathlib import Path


ROOT = Path(__file__).resolve().parent
NOTEBOOK = ROOT / "santhoshguptam.ipynb"
OUTPUT = ROOT / "santhosh_Travel_Reimbursement_Agent.html"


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
          <p>Paste JSON, upload a JSON/CSV/Excel claim file, build a claim from form fields, or test an API-style request body.</p>
          <p class="reasoning-note">Deterministic policy tools calculate amounts and routing; AI-style reasoning is used only for explanations and policy Q&A.</p>
        </div>
        <button type="button" id="loadSampleClaim">Load Sample</button>
      </div>

      <div class="workspace-grid">
        <div class="work-surface claim-work-surface">
          <div class="surface-title">
            <h3>Claim Intake</h3>
          </div>

          <div class="claim-workflow">
            <div class="claim-editor">
              <div class="file-row">
                <label for="claimFile">Upload claim JSON, CSV, or Excel</label>
                <input id="claimFile" type="file" accept="application/json,.json,text/csv,.csv,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet,.xlsx">
              </div>
              <textarea id="claimInput" spellcheck="false" aria-label="Claim JSON input"></textarea>
              <details class="intake-card">
                <summary>Form Input</summary>
                <div class="form-grid">
                  <label>Claim ID<input id="formClaimId" type="text" value="CLM-FORM-001"></label>
                  <label>Employee<input id="formEmployee" type="text" value="Demo Employee"></label>
                  <label>Purpose<input id="formPurpose" type="text" value="Business travel"></label>
                  <label>Trip start<input id="formTripStart" type="date" value="2026-06-10"></label>
                  <label>Trip end<input id="formTripEnd" type="date" value="2026-06-10"></label>
                  <label>Submitted<input id="formSubmitted" type="date" value="2026-06-12"></label>
                </div>
                <div id="formItems" class="form-items" aria-label="Claim item rows"></div>
                <div class="actions">
                  <button type="button" id="addFormItem">Add Item</button>
                  <button type="button" id="useFormClaim">Use Form Claim</button>
                </div>
              </details>
              <details class="intake-card">
                <summary>API Request Body</summary>
                <p class="helper-text">Paste the JSON body you would send to <code>POST /api/evaluate-claim</code>. Both a raw claim object and <code>{"claim": {...}}</code> are accepted.</p>
                <textarea id="apiRequestInput" class="compact-textarea" spellcheck="false" aria-label="API request JSON body"></textarea>
                <pre class="curl-example">curl -X POST http://127.0.0.1:8011/api/evaluate-claim -H "Content-Type: application/json" -d '{"claim": {...}}'</pre>
                <div class="actions">
                  <button type="button" id="useApiRequest">Use API Body</button>
                </div>
              </details>
              <div class="actions">
                <button type="button" id="evaluateClaim">Evaluate Claim</button>
                <button type="button" id="clearClaim">Clear</button>
              </div>
            </div>

            <aside class="claim-response-panel" aria-label="Generated claim response">
              <div class="response-panel-header">
                <h3>Generated Response</h3>
                <span id="responseStatus" class="status-pill">Waiting</span>
              </div>
              <div id="claimSummary" class="claim-summary" aria-live="polite">
                <div class="summary-box">
                  <span>Claim ID</span>
                  <strong id="summaryClaimId">-</strong>
                </div>
                <div class="summary-box">
                  <span>Decision</span>
                  <strong id="summaryDecision">-</strong>
                </div>
                <div class="summary-box summary-explanation">
                  <span>Explanation</span>
                  <p id="summaryExplanation"><strong>Reason:</strong> Evaluate an uploaded or pasted claim to see the policy explanation.</p>
                </div>
                <div class="summary-box summary-suggestion">
                  <span>Auto-Approval Next Step</span>
                  <p id="summarySuggestion">Complete claim evaluation to see what would make the claim auto-approvable.</p>
                </div>
              </div>
              <div class="audit-trail-panel" aria-label="Audit trail">
                <div class="raw-json-title">Audit Trail</div>
                <div id="claimAuditTrail" class="audit-trail">
                  <p>Evaluate a claim to see retrieved context, tools called, and intermediate checks.</p>
                </div>
              </div>
              <div class="raw-json-title">Output JSON</div>
              <pre id="claimResult" class="result-box">Paste or upload claim JSON, then select Evaluate Claim.</pre>
            </aside>
          </div>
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

      function normalizeBoolean(value) {
        if (typeof value === "boolean") return value;
        return ["true", "yes", "y", "1", "attached"].includes(String(value || "").trim().toLowerCase());
      }

      function validateClaimShape(claim) {
        if (!claim || typeof claim !== "object" || Array.isArray(claim)) {
          throw new Error("Claim must be a JSON object.");
        }
        for (const field of ["claim_id", "trip_start", "trip_end", "submitted"]) {
          if (!claim[field]) throw new Error(`Missing required claim field: ${field}.`);
        }
        if (!Array.isArray(claim.items) || !claim.items.length) {
          throw new Error("Claim must include at least one item.");
        }
        claim.items.forEach((item, index) => {
          if (!item.category) throw new Error(`Item ${index + 1} is missing category.`);
          if (!Number.isFinite(Number(item.amount))) throw new Error(`Item ${index + 1} amount must be numeric.`);
          item.amount = money(item.amount);
          item.receipt_attached = normalizeBoolean(item.receipt_attached);
        });
        return claim;
      }

      function parseCsvRows(text) {
        const rows = [];
        let row = [];
        let cell = "";
        let quoted = false;
        for (let i = 0; i < text.length; i += 1) {
          const char = text[i];
          const next = text[i + 1];
          if (char === '"' && quoted && next === '"') {
            cell += '"';
            i += 1;
          } else if (char === '"') {
            quoted = !quoted;
          } else if (char === "," && !quoted) {
            row.push(cell.trim());
            cell = "";
          } else if ((char === "\n" || char === "\r") && !quoted) {
            if (char === "\r" && next === "\n") i += 1;
            row.push(cell.trim());
            if (row.some((value) => value !== "")) rows.push(row);
            row = [];
            cell = "";
          } else {
            cell += char;
          }
        }
        row.push(cell.trim());
        if (row.some((value) => value !== "")) rows.push(row);
        return rows;
      }

      function normalizeDateValue(value) {
        const raw = String(value || "").trim();
        if (/^\d{4}-\d{2}-\d{2}$/.test(raw)) return raw;
        if (/^\d+(\.\d+)?$/.test(raw)) {
          const date = new Date(Date.UTC(1899, 11, 30 + Number(raw)));
          return date.toISOString().slice(0, 10);
        }
        const match = raw.match(/^(\d{1,2})\/(\d{1,2})\/(\d{4})$/);
        if (match) {
          const [, month, day, year] = match;
          return `${year}-${String(month).padStart(2, "0")}-${String(day).padStart(2, "0")}`;
        }
        return raw;
      }

      function claimFromRows(rows, sourceLabel) {
        if (rows.length < 2) throw new Error(`${sourceLabel} must include a header row and at least one item row.`);
        const headers = rows[0].map((header) => header.trim().toLowerCase());
        const required = ["claim_id", "trip_start", "trip_end", "submitted", "category", "description", "amount", "receipt_attached"];
        const missing = required.filter((field) => !headers.includes(field));
        if (missing.length) throw new Error(`${sourceLabel} is missing required column(s): ${missing.join(", ")}.`);
        const records = rows.slice(1).map((row) => Object.fromEntries(headers.map((header, index) => [header, row[index] || ""])));
        const claimIds = [...new Set(records.map((record) => record.claim_id).filter(Boolean))];
        if (claimIds.length !== 1) throw new Error(`${sourceLabel} upload should contain rows for exactly one claim_id.`);
        return validateClaimShape({
          claim_id: records[0].claim_id,
          employee: records[0].employee || "",
          purpose: records[0].purpose || "",
          trip_start: normalizeDateValue(records[0].trip_start),
          trip_end: normalizeDateValue(records[0].trip_end),
          submitted: normalizeDateValue(records[0].submitted),
          items: records.map((record) => ({
            category: record.category,
            description: record.description,
            amount: Number(String(record.amount).replace(/[$,]/g, "")),
            receipt_attached: normalizeBoolean(record.receipt_attached),
          })),
        });
      }

      function claimFromCsv(text) {
        return claimFromRows(parseCsvRows(text), "CSV");
      }

      function readUInt16(bytes, offset) {
        return bytes[offset] | (bytes[offset + 1] << 8);
      }

      function readUInt32(bytes, offset) {
        return (bytes[offset] | (bytes[offset + 1] << 8) | (bytes[offset + 2] << 16) | (bytes[offset + 3] << 24)) >>> 0;
      }

      async function inflateRaw(bytes) {
        if (!("DecompressionStream" in window)) {
          throw new Error("This browser cannot decompress Excel files locally. Save the workbook as CSV UTF-8 and upload the CSV.");
        }
        const stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream("deflate-raw"));
        return new Uint8Array(await new Response(stream).arrayBuffer());
      }

      async function unzipXlsxEntries(arrayBuffer) {
        const bytes = new Uint8Array(arrayBuffer);
        const decoder = new TextDecoder("utf-8");
        let eocd = -1;
        for (let i = bytes.length - 22; i >= 0; i -= 1) {
          if (readUInt32(bytes, i) === 0x06054b50) {
            eocd = i;
            break;
          }
        }
        if (eocd < 0) throw new Error("Excel workbook is not a valid .xlsx zip file.");
        const entryCount = readUInt16(bytes, eocd + 10);
        let offset = readUInt32(bytes, eocd + 16);
        const entries = {};
        for (let index = 0; index < entryCount; index += 1) {
          if (readUInt32(bytes, offset) !== 0x02014b50) throw new Error("Excel workbook central directory is invalid.");
          const method = readUInt16(bytes, offset + 10);
          const compressedSize = readUInt32(bytes, offset + 20);
          const nameLength = readUInt16(bytes, offset + 28);
          const extraLength = readUInt16(bytes, offset + 30);
          const commentLength = readUInt16(bytes, offset + 32);
          const localOffset = readUInt32(bytes, offset + 42);
          const name = decoder.decode(bytes.slice(offset + 46, offset + 46 + nameLength));
          const localNameLength = readUInt16(bytes, localOffset + 26);
          const localExtraLength = readUInt16(bytes, localOffset + 28);
          const dataStart = localOffset + 30 + localNameLength + localExtraLength;
          const compressed = bytes.slice(dataStart, dataStart + compressedSize);
          let data;
          if (method === 0) data = compressed;
          else if (method === 8) data = await inflateRaw(compressed);
          else throw new Error(`Unsupported Excel compression method ${method}. Save as CSV UTF-8 and upload the CSV.`);
          entries[name] = decoder.decode(data);
          offset += 46 + nameLength + extraLength + commentLength;
        }
        return entries;
      }

      function parseXml(text, label) {
        const doc = new DOMParser().parseFromString(text, "application/xml");
        if (doc.querySelector("parsererror")) throw new Error(`Could not parse ${label}.`);
        return doc;
      }

      function worksheetPathFromWorkbook(entries) {
        const workbookXml = entries["xl/workbook.xml"];
        const relsXml = entries["xl/_rels/workbook.xml.rels"];
        if (!workbookXml || !relsXml) return "xl/worksheets/sheet1.xml";
        const workbook = parseXml(workbookXml, "workbook.xml");
        const rels = parseXml(relsXml, "workbook relationships");
        const firstSheet = workbook.querySelector("sheet");
        const relationId = firstSheet?.getAttribute("r:id");
        if (!relationId) return "xl/worksheets/sheet1.xml";
        const relation = [...rels.querySelectorAll("Relationship")].find((node) => node.getAttribute("Id") === relationId);
        const target = relation?.getAttribute("Target") || "worksheets/sheet1.xml";
        if (target.startsWith("/")) return target.slice(1);
        if (target.startsWith("xl/")) return target;
        return `xl/${target}`;
      }

      function columnIndexFromCellRef(ref) {
        const letters = String(ref || "A").replace(/[^A-Z]/gi, "").toUpperCase();
        return [...letters].reduce((sum, char) => sum * 26 + char.charCodeAt(0) - 64, 0) - 1;
      }

      function rowsFromWorksheetXml(sheetXml, sharedStrings) {
        const sheet = parseXml(sheetXml, "worksheet");
        return [...sheet.querySelectorAll("sheetData row")].map((rowNode) => {
          const row = [];
          [...rowNode.querySelectorAll("c")].forEach((cell) => {
            const columnIndex = columnIndexFromCellRef(cell.getAttribute("r"));
            const type = cell.getAttribute("t");
            let value = cell.querySelector("v")?.textContent || "";
            if (type === "s") value = sharedStrings[Number(value)] || "";
            else if (type === "inlineStr") value = cell.querySelector("is")?.textContent || "";
            else if (type === "b") value = value === "1" ? "true" : "false";
            row[columnIndex] = value;
          });
          return row.map((value) => value ?? "");
        }).filter((row) => row.some((value) => String(value).trim() !== ""));
      }

      async function claimFromXlsx(arrayBuffer) {
        const entries = await unzipXlsxEntries(arrayBuffer);
        const sharedStringsXml = entries["xl/sharedStrings.xml"];
        const sharedStrings = sharedStringsXml
          ? [...parseXml(sharedStringsXml, "sharedStrings.xml").querySelectorAll("si")].map((node) => node.textContent || "")
          : [];
        const worksheetPath = worksheetPathFromWorkbook(entries);
        const sheetXml = entries[worksheetPath] || entries["xl/worksheets/sheet1.xml"];
        if (!sheetXml) throw new Error("Excel workbook does not contain a readable first worksheet.");
        return claimFromRows(rowsFromWorksheetXml(sheetXml, sharedStrings), "Excel");
      }

      function claimFromApiRequestBody(text) {
        const body = JSON.parse(text);
        return validateClaimShape(body.claim || body);
      }

      function setClaimInputFromObject(claim, sourceLabel) {
        claimInput.value = JSON.stringify(validateClaimShape(claim), null, 2);
        clearClaimSummary();
        claimResult.textContent = `${sourceLabel} loaded. Select Evaluate Claim.`;
      }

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
        const ineligibleDetails = [];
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
            ineligibleDetails.push(`${category} is not eligible for reimbursement under POL-CAT-02, so $${amount.toFixed(2)} cannot be reimbursed.`);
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
        const ineligibleExplanation = ineligibleDetails.join(" ");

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
          explanation = `All submitted items are explicitly ineligible under the policy. ${ineligibleExplanation}`;
        } else if (manualReasons.length) {
          decision = "MANUAL_REVIEW";
          approvedAmount = candidateApproved;
          deductedAmount = deterministicDeduction;
          confidence = missingDocs.length ? 0.61 : 0.68;
          explanation = `Manual review required: ${[...new Set(manualReasons)].join(" ")} ${ineligibleExplanation} Provisional policy math identifies $${approvedAmount.toFixed(2)} as potentially reimbursable and $${deductedAmount.toFixed(2)} as deterministic deductions before reviewer action.`;
        } else if (deterministicDeduction > 0) {
          decision = "PARTIAL_APPROVE";
          approvedAmount = candidateApproved;
          deductedAmount = deterministicDeduction;
          confidence = 0.88;
          const deductionReasons = [];
          if (ineligibleExplanation) deductionReasons.push(ineligibleExplanation);
          if (capDeduction > 0) deductionReasons.push(`$${capDeduction.toFixed(2)} exceeds per-diem or category limits.`);
          explanation = `Claim is partially approvable, but ${deductionReasons.join(" ")}`;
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
        window.lastClaimAuditTrail = buildClaimAuditTrail(claim, result, {
          totalClaimed,
          candidateApproved,
          deterministicDeduction,
          ineligibleDeduction,
          capDeduction,
          elapsedDays,
          manualReasons: [...new Set(manualReasons)],
        });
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

      function briefPolicyRefs(refs) {
        return unique(refs).join(", ");
      }

      function briefPolicyTitles(refs) {
        return unique(refs).map((id) => `${id} ${POLICY[id]?.title || ""}`.trim()).join("; ");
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
        let nextStep = "Keep the claim within policy caps, attach required receipts, and submit within 30 days.";

        if (category === "ineligible") {
          refs.push("POL-CAT-02");
          route = "Reject or deduct in full.";
          reasons.push("The item is listed as never reimbursable.");
          nextStep = "Remove ineligible personal items and claim only eligible business expenses.";
        }

        if (category === "airfare") {
          refs.push("POL-CAT-01", "POL-AIR-01", "POL-RCT-01");
          if (/business class|first class/.test(q)) {
            route = "Manual Review.";
            reasons.push("Business or first-class airfare is a policy exception because pre-approval may exist.");
            nextStep = "Attach pre-approval for the premium fare or use economy airfare for automatic handling.";
          } else {
            route = route || "Approvable if economy class, business purpose is documented, receipt is attached, and thresholds pass.";
            nextStep = "Attach the airfare receipt and keep the total reimbursable amount at or below $2,000.";
          }
        }

        if (category === "meals") {
          refs.push("POL-CAT-01", "POL-PD-01");
          if (amount !== null) {
            const cap = POLICY["POL-PD-01"].cap;
            const deduction = Math.max(amount - cap, 0);
            math = deduction > 0 ? ` For one day, reimburse up to $${cap.toFixed(2)} and deduct $${deduction.toFixed(2)}.` : ` $${amount.toFixed(2)} is within the $${cap.toFixed(2)} daily meal cap.`;
            route = deduction > 0 ? "Partial Approve if documentation is complete." : "Approvable if documentation is complete.";
            nextStep = deduction > 0 ? "Reduce the meal claim to the $75 daily cap or accept deduction of the excess." : "Attach receipt when required and submit within 30 days.";
          } else {
            route = "Approvable up to the daily cap if documentation is complete.";
            nextStep = "Keep meals at or below $75 per day and attach receipts when a line item is above $25.";
          }
        }

        if (category === "lodging") {
          refs.push("POL-CAT-01", "POL-PD-02", "POL-RCT-01");
          route = "Approvable up to $200 per night if receipt is attached and thresholds pass.";
          nextStep = "Attach the hotel receipt and keep lodging at or below $200 per night.";
        }

        if (category === "ground_transport") {
          refs.push("POL-CAT-01", "POL-PD-03");
          route = "Approvable up to $50 per day if documentation is complete.";
          nextStep = "Keep ground transport at or below $50 per day and retain supporting documentation.";
        }

        if (category === "conference_fees") {
          refs.push("POL-CAT-01");
          route = "Approvable when incurred for documented business purpose and receipt rules pass.";
          nextStep = "Attach registration proof or receipt when the fee is above $25.";
        }

        if (missingReceipt) {
          refs.push("POL-RCT-01", "POL-RCT-02");
          route = "Manual Review.";
          reasons.push("A required receipt is missing; the agent must not silently reject it.");
          nextStep = "Attach the missing itemized receipt before submission to avoid manual review.";
        }

        if (/late|after 30|more than 30|submission/.test(q)) {
          refs.push("POL-TIME-01");
          route = "Manual Review.";
          reasons.push("Late claims are routed to reviewer handling.");
          nextStep = "Submit within 30 days of the trip or expense date for automatic handling.";
        }

        if (/manager|director|threshold|approval|approve|auto.?approve|2000|500|high value/.test(q)) {
          refs.push("POL-APR-01", "POL-APR-02", "POL-APR-03");
          if (/2000|director|high value/.test(q)) {
            route = "Manual Review when reimbursable amount is above $2,000.";
            nextStep = "Keep the reimbursable amount at or below $2,000, or obtain director review.";
          }
        }

        if (!refs.length) return null;

        const reasonText = reasons.length ? unique(reasons).join(" ") : (math.trim() || briefPolicyTitles(refs));
        return `
          <p><strong>Answer:</strong> ${escapeHtml(route || "Use the cited policy rules to evaluate the claim.")}</p>
          <p><strong>Reason:</strong> ${escapeHtml(reasonText)}</p>
          <p><strong>Next step:</strong> ${escapeHtml(nextStep)}</p>
          <p><strong>Policy:</strong> ${escapeHtml(briefPolicyRefs(refs))}</p>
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
            <p><strong>Answer:</strong> I could not map that to one policy rule.</p>
            <p><strong>Next step:</strong> Ask about receipts, meals, lodging, airfare, approval thresholds, late submission, or ineligible expenses.</p>
          `;
        }
        return `
          <p><strong>Answer:</strong> The policy area is covered by ${escapeHtml(briefPolicyRefs(refs))}.</p>
          <p><strong>Reason:</strong> ${escapeHtml(briefPolicyTitles(refs))}.</p>
          <p><strong>Next step:</strong> Apply these rules to the claim details, then route to Manual Review if receipts, exceptions, high value, or timeliness are unresolved.</p>
        `;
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

      function autoApprovalSuggestion(result) {
        const refs = result.policy_refs || [];
        if (result.decision === "APPROVE") {
          return "No action needed for approval. Keep receipts and business-purpose support with the submitted claim.";
        }
        if (result.decision === "PARTIAL_APPROVE") {
          return "To make this fully auto-approvable, reduce capped expenses to policy limits or accept the excess as a deduction before submission.";
        }
        if (result.decision === "REJECT") {
          return "Replace ineligible personal or non-business expenses with eligible business categories before resubmitting.";
        }
        if (result.missing_docs && result.missing_docs.length) {
          return `Attach the missing itemized receipt(s): ${result.missing_docs.join("; ")}. The claim can be rechecked after documentation is complete.`;
        }
        if (refs.includes("POL-AIR-01") && /business|first-class|policy exception/i.test(result.explanation || "")) {
          return "Provide documented pre-approval for premium airfare or revise the airfare to economy class before requesting automatic handling.";
        }
        if (refs.includes("POL-APR-03")) {
          return "The reimbursable amount is above $2,000, so director/manual review is required; automatic approval is only available at $2,000 or below.";
        }
        if (refs.includes("POL-TIME-01") && /outside the 30-day|late/i.test(result.explanation || "")) {
          return "Submit within 30 days of the trip or expense date to avoid manual review.";
        }
        return "Resolve the cited policy exception, confirm receipts, keep amounts within caps, and resubmit for automatic evaluation.";
      }

      function buildClaimAuditTrail(claim, result, facts) {
        const policyRefs = unique(result.policy_refs || []);
        const tools = unique(result.tools_used || []);
        const retrievedContext = policyRefs.map((id) => ({
          policy_id: id,
          title: POLICY[id]?.title || "Policy rule",
        }));
        return [
          {
            phase: "planning",
            tool: "llm_tool_planner",
            summary: `Selected ${tools.length} policy tools for ${result.claim_id}.`,
            retrieved_context: [],
            intermediate_check: { tools_called: tools },
          },
          {
            phase: "context_retrieval",
            tool: "policy_lookup_tool",
            summary: `Retrieved ${policyRefs.length} relevant policy rule(s).`,
            retrieved_context: retrievedContext,
            intermediate_check: { policy_refs: policyRefs },
          },
          {
            phase: "intermediate_check",
            tool: "receipt_completeness_tool",
            summary: result.missing_docs.length ? "Missing required documentation detected." : "Required receipt checks passed.",
            retrieved_context: retrievedContext.filter((context) => context.policy_id.startsWith("POL-RCT")),
            intermediate_check: { missing_docs: result.missing_docs },
          },
          {
            phase: "intermediate_check",
            tool: "per_diem_limit_tool",
            summary: `Calculated $${facts.capDeduction.toFixed(2)} in per-diem/category cap deductions.`,
            retrieved_context: retrievedContext.filter((context) => context.policy_id.startsWith("POL-PD")),
            intermediate_check: {
              total_claimed: money(facts.totalClaimed),
              candidate_approved: money(facts.candidateApproved),
              deterministic_deduction: money(facts.deterministicDeduction),
            },
          },
          {
            phase: "intermediate_check",
            tool: "timeliness_tool",
            summary: `Submission was ${facts.elapsedDays} day(s) after trip end.`,
            retrieved_context: retrievedContext.filter((context) => context.policy_id === "POL-TIME-01"),
            intermediate_check: { elapsed_days: facts.elapsedDays },
          },
          {
            phase: "synthesis",
            tool: "decision_synthesizer",
            summary: `Synthesized ${result.decision} with confidence ${Number(result.confidence).toFixed(2)}.`,
            retrieved_context: retrievedContext,
            intermediate_check: {
              approved_amount: result.approved_amount,
              deducted_amount: result.deducted_amount,
              manual_review_reasons: facts.manualReasons,
            },
          },
          {
            phase: "validation",
            tool: "output_validator_tool",
            summary: "Validated final structured output contract.",
            retrieved_context: [],
            intermediate_check: { required_fields: REQUIRED_OUTPUT_FIELDS },
          },
        ];
      }

      function renderAuditTrail(entries) {
        const auditNode = document.getElementById("claimAuditTrail");
        if (!entries || !entries.length) {
          auditNode.innerHTML = "<p>Evaluate a claim to see retrieved context, tools called, and intermediate checks.</p>";
          return;
        }
        auditNode.innerHTML = entries.map((entry) => {
          const refs = (entry.retrieved_context || []).map((context) => `${context.policy_id} ${context.title || ""}`.trim());
          const checkText = JSON.stringify(entry.intermediate_check || {}, null, 2);
          return `
            <div class="audit-entry">
              <div><strong>${escapeHtml(entry.phase)}</strong> · ${escapeHtml(entry.tool)}</div>
              <p>${escapeHtml(entry.summary)}</p>
              <p><span>Retrieved context:</span> ${escapeHtml(refs.join("; ") || "-")}</p>
              <pre>${escapeHtml(checkText)}</pre>
            </div>
          `;
        }).join("");
      }

      function renderClaimSummary(result) {
        const decision = String(result.decision || "-");
        document.getElementById("summaryClaimId").textContent = result.claim_id || "-";
        const decisionNode = document.getElementById("summaryDecision");
        decisionNode.textContent = decision;
        decisionNode.className = `decision-value decision-${decision.toLowerCase().replaceAll("_", "-")}`;
        document.getElementById("summaryExplanation").innerHTML = `<strong>Reason:</strong> ${escapeHtml(result.explanation || "No explanation returned.")}`;
        document.getElementById("summarySuggestion").textContent = autoApprovalSuggestion(result);
        renderAuditTrail(window.lastClaimAuditTrail || []);
        const status = document.getElementById("responseStatus");
        status.textContent = "Evaluated";
        status.className = "status-pill status-ready";
      }

      function clearClaimSummary() {
        document.getElementById("summaryClaimId").textContent = "-";
        const decisionNode = document.getElementById("summaryDecision");
        decisionNode.textContent = "-";
        decisionNode.className = "";
        document.getElementById("summaryExplanation").innerHTML = "<strong>Reason:</strong> Evaluate an uploaded or pasted claim to see the policy explanation.";
        document.getElementById("summarySuggestion").textContent = "Complete claim evaluation to see what would make the claim auto-approvable.";
        renderAuditTrail([]);
        const status = document.getElementById("responseStatus");
        status.textContent = "Waiting";
        status.className = "status-pill";
      }

      const claimInput = document.getElementById("claimInput");
      const claimResult = document.getElementById("claimResult");
      const policyQuestion = document.getElementById("policyQuestion");
      const formItems = document.getElementById("formItems");
      const apiRequestInput = document.getElementById("apiRequestInput");

      function formItemRow(index, defaults = {}) {
        const row = document.createElement("div");
        row.className = "form-item-row";
        row.innerHTML = `
          <label>Category
            <select class="formItemCategory">
              ${["airfare", "lodging", "meals", "ground_transport", "conference_fees", "alcohol", "spa", "movie"].map((category) => `<option value="${category}" ${category === (defaults.category || "meals") ? "selected" : ""}>${category}</option>`).join("")}
            </select>
          </label>
          <label>Description<input class="formItemDescription" type="text" value="${escapeHtml(defaults.description || "Business meal")}"></label>
          <label>Amount<input class="formItemAmount" type="number" min="0" step="0.01" value="${defaults.amount ?? 60}"></label>
          <label class="checkbox-label"><input class="formItemReceipt" type="checkbox" ${defaults.receipt_attached ?? true ? "checked" : ""}> Receipt</label>
          <button type="button" class="removeFormItem" aria-label="Remove item">Remove</button>
        `;
        row.querySelector(".removeFormItem").addEventListener("click", () => {
          if (formItems.querySelectorAll(".form-item-row").length > 1) row.remove();
        });
        formItems.appendChild(row);
      }

      function claimFromForm() {
        const items = [...formItems.querySelectorAll(".form-item-row")].map((row) => ({
          category: row.querySelector(".formItemCategory").value,
          description: row.querySelector(".formItemDescription").value,
          amount: Number(row.querySelector(".formItemAmount").value),
          receipt_attached: row.querySelector(".formItemReceipt").checked,
        }));
        return validateClaimShape({
          claim_id: document.getElementById("formClaimId").value.trim(),
          employee: document.getElementById("formEmployee").value.trim(),
          purpose: document.getElementById("formPurpose").value.trim(),
          trip_start: document.getElementById("formTripStart").value,
          trip_end: document.getElementById("formTripEnd").value,
          submitted: document.getElementById("formSubmitted").value,
          items,
        });
      }

      claimInput.value = JSON.stringify(SAMPLE_CLAIM, null, 2);
      apiRequestInput.value = JSON.stringify({ claim: SAMPLE_CLAIM }, null, 2);
      formItemRow(0, { category: "meals", description: "Business meal", amount: 60, receipt_attached: true });
      document.getElementById("loadSampleClaim").addEventListener("click", () => {
        setClaimInputFromObject(SAMPLE_CLAIM, "Sample claim");
      });
      document.getElementById("clearClaim").addEventListener("click", () => {
        claimInput.value = "";
        clearClaimSummary();
        claimResult.textContent = "Paste JSON, upload JSON/CSV/Excel, use form input, or paste an API request body, then select Evaluate Claim.";
      });
      document.getElementById("claimFile").addEventListener("change", async (event) => {
        const file = event.target.files[0];
        if (!file) return;
        try {
          const fileName = file.name.toLowerCase();
          if (fileName.endsWith(".xlsx") || file.type === "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet") {
            setClaimInputFromObject(await claimFromXlsx(await file.arrayBuffer()), `${file.name} Excel workbook`);
          } else if (fileName.endsWith(".csv") || file.type === "text/csv") {
            const text = await file.text();
            setClaimInputFromObject(claimFromCsv(text), `${file.name} CSV`);
          } else {
            const text = await file.text();
            setClaimInputFromObject(JSON.parse(text), file.name);
          }
        } catch (error) {
          clearClaimSummary();
          claimResult.textContent = `Could not load ${file.name}: ${error.message}`;
        }
      });
      document.getElementById("addFormItem").addEventListener("click", () => {
        formItemRow(formItems.querySelectorAll(".form-item-row").length);
      });
      document.getElementById("useFormClaim").addEventListener("click", () => {
        try {
          setClaimInputFromObject(claimFromForm(), "Form claim");
        } catch (error) {
          clearClaimSummary();
          claimResult.textContent = `Could not build form claim: ${error.message}`;
        }
      });
      document.getElementById("useApiRequest").addEventListener("click", () => {
        try {
          setClaimInputFromObject(claimFromApiRequestBody(apiRequestInput.value), "API request body");
        } catch (error) {
          clearClaimSummary();
          claimResult.textContent = `Could not parse API request body: ${error.message}`;
        }
      });
      document.getElementById("evaluateClaim").addEventListener("click", () => {
        try {
          const claim = validateClaimShape(JSON.parse(claimInput.value));
          const result = evaluateClaim(claim);
          renderClaimSummary(result);
          claimResult.textContent = JSON.stringify(result, null, 2);
        } catch (error) {
          clearClaimSummary();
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
    displayed.clear()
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
  <title>Santhosh Travel Reimbursement Agent</title>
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
    .reasoning-note {{
      max-width: 720px;
      font-size: 13px;
    }}
    .workspace-grid {{
      display: grid;
      grid-template-columns: 1fr;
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
    textarea, input[type="text"], input[type="date"], input[type="number"], select {{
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
      min-height: 315px;
      font-family: Consolas, "Courier New", monospace;
      resize: vertical;
    }}
    .compact-textarea {{
      min-height: 120px;
      margin-top: 8px;
    }}
    .intake-card {{
      border: 1px solid #d0d7de;
      border-radius: 8px;
      background: #fbfcfd;
      margin-top: 10px;
      padding: 10px;
    }}
    .intake-card summary {{
      cursor: pointer;
      color: #24292f;
      font-weight: 700;
    }}
    .helper-text {{
      margin: 8px 0 0;
      color: #57606a;
      font-size: 13px;
      line-height: 1.4;
    }}
    .form-grid {{
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 10px;
      margin-top: 10px;
    }}
    .form-grid label, .form-item-row label {{
      display: grid;
      gap: 5px;
      color: #57606a;
      font-size: 12px;
      font-weight: 700;
    }}
    .form-items {{
      display: grid;
      gap: 8px;
      margin-top: 10px;
    }}
    .form-item-row {{
      display: grid;
      grid-template-columns: 1fr 1.5fr 0.75fr 92px 82px;
      gap: 8px;
      align-items: end;
      border-top: 1px solid #d0d7de;
      padding-top: 10px;
    }}
    .checkbox-label {{
      align-content: end;
      min-height: 39px;
    }}
    .checkbox-label input {{
      width: auto;
      margin-right: 5px;
    }}
    .removeFormItem, .removeFormItem + button {{
      border-color: #d0d7de;
      background: #ffffff;
      color: #24292f;
      padding: 8px;
    }}
    .curl-example {{
      border: 1px solid #d0d7de;
      border-radius: 6px;
      background: #f6f8fa;
      color: #57606a;
      margin-top: 8px;
      padding: 10px;
      font-size: 12px;
    }}
    .claim-workflow {{
      display: grid;
      grid-template-columns: minmax(0, 1fr) minmax(320px, 380px);
      gap: 16px;
      align-items: stretch;
    }}
    .claim-editor {{
      min-width: 0;
    }}
    .file-row {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      min-height: 34px;
      margin-bottom: 8px;
    }}
    .file-row label {{
      color: #57606a;
      font-size: 13px;
      font-weight: 700;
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
    .claim-response-panel {{
      display: flex;
      flex-direction: column;
      min-width: 0;
      border: 1px solid #d0d7de;
      border-radius: 8px;
      background: #fbfcfd;
      padding: 12px;
    }}
    .response-panel-header {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      margin-bottom: 12px;
    }}
    .status-pill {{
      border: 1px solid #d0d7de;
      border-radius: 999px;
      background: #ffffff;
      color: #57606a;
      padding: 4px 9px;
      font-size: 12px;
      font-weight: 700;
    }}
    .status-ready {{
      border-color: #8fd19e;
      background: #dafbe1;
      color: #116329;
    }}
    .claim-summary {{
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 10px;
      margin-bottom: 12px;
    }}
    .summary-box {{
      min-width: 0;
      border: 1px solid #d0d7de;
      border-radius: 8px;
      background: #ffffff;
      padding: 11px;
      box-shadow: 0 1px 2px rgba(31, 35, 40, 0.04);
    }}
    .summary-box span {{
      display: block;
      margin-bottom: 3px;
      color: #57606a;
      font-size: 12px;
      font-weight: 700;
      text-transform: uppercase;
    }}
    .summary-box strong {{
      color: #0969da;
      overflow-wrap: anywhere;
    }}
    .summary-explanation, .summary-suggestion {{
      grid-column: 1 / -1;
    }}
    .summary-explanation p, .summary-suggestion p {{
      margin: 0;
      line-height: 1.45;
    }}
    .summary-explanation p strong {{
      color: #24292f;
    }}
    .audit-trail-panel {{
      margin-bottom: 12px;
    }}
    .audit-trail {{
      max-height: 260px;
      overflow: auto;
      border: 1px solid #d0d7de;
      border-radius: 6px;
      background: #ffffff;
      padding: 10px;
      font-size: 12px;
      line-height: 1.4;
    }}
    .audit-trail p {{
      margin: 0;
      color: #57606a;
    }}
    .audit-entry {{
      border-bottom: 1px solid #d8dee4;
      padding: 8px 0;
    }}
    .audit-entry:first-child {{
      padding-top: 0;
    }}
    .audit-entry:last-child {{
      border-bottom: 0;
      padding-bottom: 0;
    }}
    .audit-entry div {{
      color: #24292f;
    }}
    .audit-entry p {{
      margin: 4px 0;
    }}
    .audit-entry span {{
      color: #24292f;
      font-weight: 700;
    }}
    .audit-entry pre {{
      max-height: 90px;
      margin: 6px 0 0;
      border-radius: 6px;
      background: #f6f8fa;
      padding: 8px;
      font-size: 11px;
    }}
    .decision-value {{
      display: inline-block;
      border-radius: 999px;
      padding: 2px 8px;
      background: #eef5ff;
    }}
    .decision-approve {{
      background: #dafbe1;
      color: #116329;
    }}
    .decision-partial-approve {{
      background: #fff8c5;
      color: #7d4e00;
    }}
    .decision-manual-review {{
      background: #ffebe9;
      color: #cf222e;
    }}
    .decision-reject {{
      background: #f6f8fa;
      color: #57606a;
    }}
    .raw-json-title {{
      margin: 2px 0 8px;
      color: #57606a;
      font-size: 12px;
      font-weight: 700;
      text-transform: uppercase;
    }}
    .claim-response-panel .result-box {{
      flex: 1;
      min-height: 190px;
      max-height: 360px;
      font-size: 13px;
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
      .claim-workflow {{
        grid-template-columns: 1fr;
      }}
      .form-grid, .form-item-row {{
        grid-template-columns: 1fr;
      }}
      .file-row {{
        display: block;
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
    <h1>Santhosh Travel Reimbursement Agent</h1>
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
