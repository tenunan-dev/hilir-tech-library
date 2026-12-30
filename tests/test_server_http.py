"""HTTP mode: the hilir bearer gate and an MCP initialize over streamable HTTP, all in-process.

The gate (server.RequireHilirToken) accepts only a hilir Access bearer token; tests
stub the verifier (agent/auth.py) the same way every app stubs jose/PyJWT."""
import json
import pathlib
import re
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "agent"))
starlette_testclient = pytest.importorskip("starlette.testclient")
server = pytest.importorskip("server")

TOKEN = "st." + "p" * 40 + "." + "s" * 40  # three segments, matched by the stub verifier
BAD = "w" * 60  # single segment junk — never reaches the verifier
INIT = {"jsonrpc": "2.0", "id": 1, "method": "initialize",
        "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "t", "version": "0"}}}
HEADERS = {"accept": "application/json, text/event-stream", "content-type": "application/json"}


class StubAuth:
    """verify/identity for exactly TOKEN — anything else is unauthenticated."""

    def verify(self, token):
        return {"sub": "user-1"} if token == TOKEN else None

    def identity(self, token):
        return {"email": "admin@example.com"} if token == TOKEN else None


@pytest.fixture(autouse=True)
def stub_verifier(monkeypatch):
    stub = StubAuth()
    monkeypatch.setattr(server, "hilir_auth", stub)
    import web
    monkeypatch.setattr(web, "hilir_auth", stub)
    return stub


def client():
    return starlette_testclient.TestClient(server.http_app())


def test_rejects_missing_or_malformed_token():
    with client() as c:
        assert c.post("/mcp", json=INIT, headers=HEADERS).status_code == 401
        assert c.post("/mcp", json=INIT, headers={**HEADERS, "authorization": f"Bearer {BAD}"}).status_code == 401


def test_initialize_with_bearer_token():
    with client() as c:
        resp = c.post("/mcp", json=INIT, headers={**HEADERS, "authorization": f"Bearer {TOKEN}"})
        assert resp.status_code == 200 and "hilir-tech-library" in resp.text


def test_copilot_profile_exposes_two_tools_and_reaches_all_32():
    """The /mcp/copilot profile is the minimal Copilot Studio surface: two tools only,
    sharing the same bearer gate, with every full tool reachable through techlib_call."""
    with client() as c:
        headers = {**HEADERS, "authorization": f"Bearer {TOKEN}"}
        assert c.post("/mcp/copilot", json=INIT, headers=HEADERS).status_code == 401
        assert c.post("/mcp/copilot", json=INIT, headers=headers).status_code == 200
        listing = c.post("/mcp/copilot", json={"jsonrpc": "2.0", "id": 2, "method": "tools/list"}, headers=headers)
        assert listing.status_code == 200
        tools = listing.json()["result"]["tools"]
        assert sorted(t["name"] for t in tools) == ["techlib_call", "techlib_tools"]
        for tool in tools:
            schema = json.dumps(tool.get("inputSchema") or {})
            assert '"anyOf"' not in schema and '"type":[' not in schema
            assert not re.search(r'"exclusiveMinimum":\s*\d', schema)

        def call(name, arguments):
            r = c.post("/mcp/copilot", json={"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                                             "params": {"name": name, "arguments": arguments}},
                       headers=headers)
            assert r.status_code == 200
            return r.json()["result"]

        catalogue = json.loads(call("techlib_tools", {"compact": True})["content"][0]["text"])
        assert catalogue["count"] == 32
        assert {"search", "get_technology", "get_document", "sql_query"} <= {t["name"] for t in catalogue["tools"]}
        detail = json.loads(call("techlib_tools", {"tool": "search"})["content"][0]["text"])
        assert detail["name"] == "search" and "query" in detail["input_schema"]["properties"]
        ok = call("techlib_call", {"tool": "get_glossary_term", "arguments_json": '{"term":"CCGT"}'})
        assert not ok.get("isError") and len(ok["content"]) == 1
        assert json.loads(ok["content"][0]["text"])["term"] == "CCGT"
        listing_rows = call("techlib_call", {"tool": "search", "arguments_json": '{"query":"hydrogen","limit":3}'})
        assert not listing_rows.get("isError") and len(listing_rows["content"]) == 1
        assert isinstance(json.loads(listing_rows["content"][0]["text"]), list)
        bad = call("techlib_call", {"tool": "get_glossary_term", "arguments_json": "{}"})
        assert bad.get("isError") and "term" in bad["content"][0]["text"]
        unknown = call("techlib_call", {"tool": "not_a_tool", "arguments_json": "{}"})
        assert unknown.get("isError") and "not_a_tool" in unknown["content"][0]["text"]


def test_openapi_is_public():
    """The schema is served without a credential so tools can import it (api.PUBLIC_PATHS)."""
    with client() as c:
        assert c.get("/api/openapi.json").status_code == 200


def test_backend_mode_serves_no_ui():
    """LIBRARY_WEB=off (the split backend container): no UI routes, the token gate covers everything."""
    with starlette_testclient.TestClient(server.http_app(with_web=False)) as c:
        assert c.get("/technologies", headers={"authorization": f"Bearer {TOKEN}"}).status_code == 404
        assert c.get("/", headers={"authorization": f"Bearer {TOKEN}"}).status_code == 404
        assert c.get("/", headers={"authorization": f"Bearer {BAD}"}).status_code == 401
