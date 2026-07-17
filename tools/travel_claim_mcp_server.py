import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.travel_claim_api_server import get_agent, get_core_namespace


SERVER_NAME = "Santhosh Travel Reimbursement MCP"
SERVER_VERSION = "1.0.0"


def content_response(payload):
    return {
        "content": [{"type": "text", "text": json.dumps(payload, indent=2)}],
        "structuredContent": payload,
    }


def evaluate_claim(args):
    claim = args.get("claim")
    if not isinstance(claim, dict):
        raise ValueError("claim must be a claim JSON object.")
    return {"result": get_agent().evaluate_claim(claim)}


def evaluate_sample_claims(args):
    namespace = get_core_namespace()
    results = [get_agent().evaluate_claim(claim) for claim in namespace["CLAIMS"]]
    return {"results": results}


def list_sample_claims(args):
    namespace = get_core_namespace()
    return {"claims": namespace["CLAIMS"]}


def policy_lookup(args):
    namespace = get_core_namespace()
    policy = namespace["POLICY"]
    refs = []
    for policy_id in args.get("policy_ids", []) or []:
        if policy_id in policy and policy_id not in refs:
            refs.append(policy_id)
    category = args.get("category")
    if category:
        item = {"category": category, "description": "", "amount": 0.0, "receipt_attached": True}
        lookup = namespace["policy_lookup_tool"](item)
        for policy_id in lookup["policy_refs"]:
            if policy_id not in refs:
                refs.append(policy_id)
    if not refs:
        refs = list(policy)
    return {
        "policies": [
            {
                "policy_id": policy_id,
                "title": policy[policy_id]["title"],
                "summary": policy[policy_id].get("summary", "Policy limit or approval rule."),
            }
            for policy_id in refs
        ]
    }


def validate_claim_output(args):
    namespace = get_core_namespace()
    result = args.get("result")
    results = args.get("results")
    payloads = results if isinstance(results, list) else [result]
    if not payloads or any(not isinstance(item, dict) for item in payloads):
        raise ValueError("Provide result or results to validate.")
    for item in payloads:
        namespace["output_validator_tool"](item)
    return {"valid": True, "checked_count": len(payloads)}


TOOLS = [
    {
        "name": "evaluate_claim",
        "title": "Evaluate Claim",
        "description": "Evaluate one travel reimbursement claim and return the structured decision.",
        "inputSchema": {"type": "object", "properties": {"claim": {"type": "object"}}, "required": ["claim"]},
        "annotations": {"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False},
        "handler": evaluate_claim,
    },
    {
        "name": "evaluate_sample_claims",
        "title": "Evaluate Sample Claims",
        "description": "Evaluate all five sample claims from the notebook.",
        "inputSchema": {"type": "object", "properties": {}},
        "annotations": {"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False},
        "handler": evaluate_sample_claims,
    },
    {
        "name": "list_sample_claims",
        "title": "List Sample Claims",
        "description": "Return the five sample claim objects.",
        "inputSchema": {"type": "object", "properties": {}},
        "annotations": {"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False},
        "handler": list_sample_claims,
    },
    {
        "name": "policy_lookup",
        "title": "Policy Lookup",
        "description": "Return policy rules by policy ID or expense category.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "policy_ids": {"type": "array", "items": {"type": "string"}},
                "category": {"type": "string"},
            },
        },
        "annotations": {"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False},
        "handler": policy_lookup,
    },
    {
        "name": "validate_claim_output",
        "title": "Validate Claim Output",
        "description": "Validate final claim result JSON against the required output contract.",
        "inputSchema": {"type": "object", "properties": {"result": {"type": "object"}, "results": {"type": "array", "items": {"type": "object"}}}},
        "annotations": {"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False},
        "handler": validate_claim_output,
    },
]


TOOL_MAP = {tool["name"]: tool for tool in TOOLS}


def send(message):
    sys.stdout.write(json.dumps(message) + "\n")
    sys.stdout.flush()


def result(id_, payload):
    send({"jsonrpc": "2.0", "id": id_, "result": payload})


def error(id_, code, message):
    send({"jsonrpc": "2.0", "id": id_, "error": {"code": code, "message": message}})


def public_tool(tool):
    return {key: value for key, value in tool.items() if key != "handler"}


def handle(message):
    id_ = message.get("id")
    method = message.get("method")
    params = message.get("params") or {}

    if method == "initialize":
        result(
            id_,
            {
                "protocolVersion": params.get("protocolVersion", "2025-11-25"),
                "capabilities": {"tools": {}},
                "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
                "instructions": "Use these tools to evaluate travel reimbursement claims against the embedded policy.",
            },
        )
        return
    if method == "ping":
        result(id_, {})
        return
    if method == "tools/list":
        result(id_, {"tools": [public_tool(tool) for tool in TOOLS]})
        return
    if method == "tools/call":
        name = params.get("name")
        if name not in TOOL_MAP:
            error(id_, -32602, f"Unknown tool: {name}")
            return
        try:
            payload = TOOL_MAP[name]["handler"](params.get("arguments") or {})
            result(id_, content_response(payload))
        except Exception as exc:
            error(id_, -32602, str(exc))
        return
    if id_ is not None:
        error(id_, -32601, f"Method not found: {method}")


def main():
    for line in sys.stdin:
        if not line.strip():
            continue
        try:
            handle(json.loads(line))
        except json.JSONDecodeError:
            continue


if __name__ == "__main__":
    main()
