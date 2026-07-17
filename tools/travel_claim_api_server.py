import argparse
import io
import json
import sys
from contextlib import redirect_stdout
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
NOTEBOOK = ROOT / "santhoshguptam.ipynb"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


CORE_NAMESPACE = None
AGENT = None


def load_core_namespace():
    from run_notebook_as_html import install_ipython_display_stub

    install_ipython_display_stub()
    namespace = {"__name__": "__api__"}
    notebook = json.loads(NOTEBOOK.read_text(encoding="utf-8"))
    with redirect_stdout(io.StringIO()):
        for index, cell in enumerate(notebook["cells"]):
            if cell.get("cell_type") != "code":
                continue
            source = "".join(cell.get("source", []))
            if "agent = SanthoshTravelReimbursementAgent(POLICY)" in source:
                source = source.split("agent = SanthoshTravelReimbursementAgent(POLICY)", 1)[0]
            exec(compile(source, f"{NOTEBOOK.name}:cell-{index}", "exec"), namespace)
            # Stop once the core agent cell is loaded; later notebook cells are demos.
            if "class SanthoshTravelReimbursementAgent:" in source:
                break
    return namespace


def get_core_namespace():
    global CORE_NAMESPACE
    if CORE_NAMESPACE is None:
        CORE_NAMESPACE = load_core_namespace()
    return CORE_NAMESPACE


def get_agent():
    global AGENT
    if AGENT is None:
        namespace = get_core_namespace()
        AGENT = namespace["SanthoshTravelReimbursementAgent"](namespace["POLICY"])
    return AGENT


class TravelClaimApiHandler(BaseHTTPRequestHandler):
    server_version = "TravelClaimApi/1.0"

    def do_GET(self):
        if self.path == "/health":
            self.write_json(200, {"status": "ok", "service": "travel-claim-api", "agent_loaded": AGENT is not None})
            return
        self.write_json(404, {"error": "Not found. Use POST /api/evaluate-claim."})

    def do_POST(self):
        if self.path != "/api/evaluate-claim":
            self.write_json(404, {"error": "Not found. Use POST /api/evaluate-claim."})
            return
        try:
            body = self.read_json_body()
            claim = body.get("claim", body) if isinstance(body, dict) else None
            if not isinstance(claim, dict):
                raise ValueError("Request body must be a claim object or {\"claim\": {...}}.")
            result = get_agent().evaluate_claim(claim)
            self.write_json(200, {"result": result})
        except Exception as exc:
            self.write_json(400, {"error": str(exc)})

    def read_json_body(self):
        length = int(self.headers.get("content-length", "0"))
        raw = self.rfile.read(length).decode("utf-8")
        if not raw.strip():
            raise ValueError("Request body is empty.")
        return json.loads(raw)

    def write_json(self, status, payload):
        data = json.dumps(payload, indent=2).encode("utf-8")
        self.send_response(status)
        self.send_header("content-type", "application/json; charset=utf-8")
        self.send_header("content-length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, format, *args):
        return


def main():
    parser = argparse.ArgumentParser(description="Run the Santhosh travel reimbursement API server.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8020)
    args = parser.parse_args()
    server = ThreadingHTTPServer((args.host, args.port), TravelClaimApiHandler)
    print(f"Travel claim API listening on http://{args.host}:{args.port}")
    print("POST /api/evaluate-claim with a claim object or {\"claim\": {...}}")
    server.serve_forever()


if __name__ == "__main__":
    main()
