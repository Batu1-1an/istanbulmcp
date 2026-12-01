"""Verify MCP tool contract compatibility against the golden baseline or a live endpoint."""
from __future__ import annotations

import argparse
import asyncio
import json
import os
from pathlib import Path
from typing import Any
import urllib.request

from app.core.settings import Settings
from app.mcp.manifest import build_tool_manifest, diff_manifests, manifest_summary
from app.mcp.registry import create_mcp_server

ROOT = Path(__file__).resolve().parents[1]
BASELINE_PATH = ROOT / "tests/fixtures/tool_contract_baseline.json"
DEFAULT_LIVE_URL = "https://istanbulmcp-production.up.railway.app/mcp/"


def production_profile_settings() -> Settings:
    return Settings(
        events_enabled=True,
        gtfs_schedule_enabled=True,
        ferry_schedules_enabled=False,
    )


async def build_local_manifest(settings: Settings | None = None) -> dict[str, Any]:
    server = create_mcp_server(settings or production_profile_settings())
    tools = await server.list_tools()
    return build_tool_manifest(tools, instructions=server.instructions)


def _rpc_post(url: str, payload: dict[str, Any], *, api_key: str | None = None) -> dict[str, Any]:
    headers = {
        "accept": "application/json, text/event-stream",
        "content-type": "application/json",
    }
    if api_key:
        headers["authorization"] = f"Bearer {api_key}"
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))


def fetch_live_manifest(url: str, *, api_key: str | None = None) -> tuple[dict[str, Any], dict[str, Any]]:
    init_body = _rpc_post(
        url,
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2025-06-18",
                "capabilities": {},
                "clientInfo": {"name": "istanbul-mcp-contract-gate", "version": "1.0"},
            },
        },
        api_key=api_key,
    )
    init_result = init_body.get("result") or {}
    list_body = _rpc_post(
        url,
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
        api_key=api_key,
    )
    list_result = list_body.get("result") or {}
    manifest = build_tool_manifest(
        list_result.get("tools") or [],
        instructions=init_result.get("instructions"),
    )
    meta = {
        "endpoint": url,
        "protocolVersion": init_result.get("protocolVersion"),
        "serverInfo": init_result.get("serverInfo"),
    }
    return manifest, meta


def format_diff_report(
    *,
    expected: dict[str, Any],
    actual: dict[str, Any],
    diff: dict[str, list[dict[str, Any]]],
    live_meta: dict[str, Any] | None = None,
) -> dict[str, Any]:
    in_sync = (
        expected["manifest_sha256"] == actual["manifest_sha256"]
        and not any(diff.values())
    )
    report: dict[str, Any] = {
        "ok": in_sync,
        "expected": manifest_summary(expected),
        "actual": manifest_summary(actual),
        "counts": {key: len(items) for key, items in diff.items()},
        "diff": diff,
    }
    if live_meta is not None:
        report["live"] = live_meta
        report["chatgpt_propagation"] = {
            "personal_custom_mcp": "Plugins -> Manage -> Refresh -> enable any new actions -> start a new chat",
            "workspace_custom_app": "Admin refreshes in workspace app settings (Tool control / Refresh) -> users start a new chat",
            "public_plugin_directory": "Check OpenAI Plugin Submission Portal for continuous review / held updates",
        }
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--check-baseline", action="store_true", help="Compare local production surface with committed baseline.")
    group.add_argument("--update-baseline", action="store_true", help="Write local production surface to the committed baseline.")
    group.add_argument("--diff-live", nargs="?", const=DEFAULT_LIVE_URL, metavar="URL", help="Compare local production surface with a live /mcp/ endpoint.")
    group.add_argument("--print-manifest", action="store_true", help="Print manifest SHA-256 summary for local production surface.")
    parser.add_argument("--baseline", type=Path, default=BASELINE_PATH)
    args = parser.parse_args()

    local_manifest = asyncio.run(build_local_manifest())

    if args.print_manifest:
        print(json.dumps({
            **manifest_summary(local_manifest),
            "tool_names": local_manifest["tool_names"],
        }, ensure_ascii=False, indent=2))
        return 0

    if args.update_baseline:
        args.baseline.parent.mkdir(parents=True, exist_ok=True)
        args.baseline.write_text(
            json.dumps(local_manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        print(json.dumps({"updated": str(args.baseline), **manifest_summary(local_manifest)}, indent=2))
        return 0

    if args.diff_live:
        live_manifest, live_meta = fetch_live_manifest(
            args.diff_live,
            api_key=os.getenv("MCP_LIVE_API_KEY"),
        )
        diff = diff_manifests(local_manifest, live_manifest)
        report = format_diff_report(
            expected=local_manifest,
            actual=live_manifest,
            diff=diff,
            live_meta=live_meta,
        )
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0 if report["ok"] else 1

    baseline = json.loads(args.baseline.read_text(encoding="utf-8"))
    diff = diff_manifests(baseline, local_manifest)
    report = format_diff_report(expected=baseline, actual=local_manifest, diff=diff)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
