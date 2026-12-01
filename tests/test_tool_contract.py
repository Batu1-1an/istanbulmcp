"""Contract regression tests: manifest fingerprint, 3-class diff and golden baseline."""
from __future__ import annotations

import asyncio
import copy
import json
from pathlib import Path

from starlette.testclient import TestClient

from app.core.settings import Settings
from app.main import create_app
from app.mcp.manifest import build_tool_manifest, diff_manifests
from app.mcp.registry import create_mcp_server
from scripts.tool_contract import BASELINE_PATH, build_local_manifest


def _sample_manifest() -> dict:
    return build_tool_manifest(
        [
            {
                "name": "sample_tool",
                "title": "Sample tool",
                "description": "Find sample items.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string", "description": "Search text"},
                        "mode": {"type": "string", "enum": ["a", "b"], "description": "Mode"},
                        "limit": {"type": "integer", "minimum": 1, "maximum": 50, "description": "Max items"},
                    },
                    "required": ["query"],
                },
                "outputSchema": {
                    "type": "object",
                    "properties": {
                        "ok": {"type": "boolean"},
                        "summary": {"type": "string"},
                        "status": {"type": "string", "enum": ["fresh", "stale"]},
                    },
                    "required": ["ok", "summary"],
                },
                "annotations": {
                    "readOnlyHint": True,
                    "destructiveHint": False,
                    "idempotentHint": True,
                    "openWorldHint": True,
                },
            }
        ],
        instructions="Follow the contract.",
    )


def test_diff_manifests_classifies_breaking_behavioral_and_additive_changes():
    baseline = _sample_manifest()

    # Additive: optional input param, relaxed required, widened enum, optional output field.
    additive = copy.deepcopy(baseline)
    tool = additive["tools"][0]
    tool["inputSchema"]["properties"]["extra"] = {"type": "string", "description": "Optional filter"}
    tool["inputSchema"]["properties"]["mode"]["enum"] = ["a", "b", "c"]
    tool["inputSchema"]["required"] = []
    tool["outputSchema"]["properties"]["note"] = {"type": "string"}
    res_add = diff_manifests(baseline, additive)
    assert res_add["breaking"] == []
    assert res_add["behavioral"] == []
    assert {c["kind"] for c in res_add["additive"]} == {
        "input_property_added",
        "input_enum_widened",
        "input_required_relaxed",
        "output_property_added",
    }

    # Behavioral: description edit, instructions edit, new tool added.
    behavioral = copy.deepcopy(baseline)
    behavioral["instructions"] = "Follow the updated contract."
    behavioral["tools"][0]["description"] = "Prefer this tool for sample items."
    behavioral["tools"][0]["inputSchema"]["properties"]["query"]["description"] = "Updated text"
    behavioral["tools"].append({
        "name": "sample_tool_two",
        "description": "Second tool",
        "inputSchema": {"type": "object", "properties": {}},
    })
    res_beh = diff_manifests(baseline, behavioral)
    assert res_beh["breaking"] == []
    assert {c["kind"] for c in res_beh["behavioral"]} == {
        "instructions_changed",
        "description_changed",
        "input_description_changed",
        "tool_added",
    }

    # Breaking: required input added, enum narrowed, output required removed,
    # output type widened to null (breaks stale validators), readOnlyHint dropped.
    breaking = copy.deepcopy(baseline)
    b_tool = breaking["tools"][0]
    b_tool["inputSchema"]["required"] = ["query", "limit"]
    b_tool["inputSchema"]["properties"]["mode"]["enum"] = ["a"]
    b_tool["outputSchema"]["required"] = ["ok"]
    b_tool["outputSchema"]["properties"]["summary"]["type"] = ["string", "null"]
    b_tool["annotations"]["readOnlyHint"] = False
    res_brk = diff_manifests(baseline, breaking)
    assert {c["kind"] for c in res_brk["breaking"]} == {
        "input_required_added",
        "input_enum_narrowed",
        "output_required_removed",
        "output_type_incompatible",
        "annotations_changed",
    }


def test_diff_manifests_flags_tool_removal_and_order_drift():
    baseline = _sample_manifest()
    baseline["tools"].append({
        "name": "second_tool",
        "description": "Second",
        "inputSchema": {"type": "object", "properties": {}},
    })

    reordered = copy.deepcopy(baseline)
    reordered["tools"].reverse()
    res_order = diff_manifests(baseline, reordered)
    assert res_order["breaking"] == []
    assert [c["kind"] for c in res_order["behavioral"]] == ["tool_order_changed"]

    removed = copy.deepcopy(baseline)
    removed["tools"] = removed["tools"][:1]
    res_rem = diff_manifests(baseline, removed)
    assert [c["kind"] for c in res_rem["breaking"]] == ["tool_removed"]


def test_production_tool_contract_matches_committed_baseline():
    assert BASELINE_PATH.exists(), (
        f"Missing {BASELINE_PATH}. Generate it with: python -m scripts.tool_contract --update-baseline"
    )
    baseline = json.loads(BASELINE_PATH.read_text(encoding="utf-8"))
    current = asyncio.run(build_local_manifest())
    diff = diff_manifests(baseline, current)

    assert diff["breaking"] == [], (
        "Breaking MCP tool contract changes detected (breaks cached ChatGPT clients): "
        + json.dumps(diff["breaking"], ensure_ascii=False)
    )
    assert diff["behavioral"] == [] and diff["additive"] == [], (
        "Tool contract drifted from tests/fixtures/tool_contract_baseline.json. "
        "Review changes and run `python -m scripts.tool_contract --update-baseline` if intentional: "
        + json.dumps(diff, ensure_ascii=False)
    )
    assert current["manifest_sha256"] == baseline["manifest_sha256"]


def test_status_and_coverage_expose_consistent_tool_manifest_sha256(monkeypatch, tmp_path):
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "manifest.sqlite3"))
    with TestClient(create_app(), base_url="http://localhost") as client:
        status_body = client.get("/status").json()
        manifest_info = status_body["tool_manifest"]
        assert len(manifest_info["sha256"]) == 64
        assert len(manifest_info["tools_sha256"]) == 64
        assert len(manifest_info["instructions_sha256"]) == 64
        assert manifest_info["tool_count"] == status_body["tool_count"]

        coverage_resp = client.post(
            "/mcp/",
            headers={"accept": "application/json, text/event-stream"},
            json={
                "jsonrpc": "2.0",
                "id": 1,
                "method": "resources/read",
                "params": {"uri": "istanbul://coverage"},
            },
        )
        assert coverage_resp.status_code == 200
        coverage_doc = json.loads(coverage_resp.json()["result"]["contents"][0]["text"])
        assert f"manifest_sha256={manifest_info['sha256']}" in coverage_doc["limits"]

    # SDK model normalization and wire dict normalization produce identical hashes.
    server = create_mcp_server(Settings())
    sdk_manifest = build_tool_manifest(asyncio.run(server.list_tools()), instructions=server.instructions)
    assert sdk_manifest["manifest_sha256"] == manifest_info["sha256"]
