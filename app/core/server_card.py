"""Read-only MCP Server Card (SEP-2127 draft / well-known discovery metadata)."""
from __future__ import annotations

from importlib import metadata
from typing import Any
from urllib.parse import urlsplit

from app.core.settings import Settings

SERVER_CARD_MEDIA_TYPE = "application/mcp-server-card+json"
AI_CATALOG_MEDIA_TYPE = "application/ai-catalog+json"
SERVER_NAME = "io.github.Batu1-1an/istanbul-mcp"
SERVER_TITLE = "Istanbul MCP"
SERVER_DESCRIPTION = (
    "Read-only Istanbul open city data: transport, nearby services, water, "
    "air quality, open-data catalog, and event discovery/planning."
)
REPOSITORY_URL = "https://github.com/Batu1-1an/istanbulmcp"
WEBSITE_URL = "https://github.com/Batu1-1an/istanbulmcp#readme"
SUPPORTED_PROTOCOL_VERSIONS = ["2026-07-28", "2025-11-25", "2025-06-18", "2025-03-26"]


def _package_version() -> str:
    try:
        return metadata.version("istanbul-mcp")
    except metadata.PackageNotFoundError:
        return "0.0.0-local"


def build_server_card(settings: Settings) -> dict[str, Any]:
    base = settings.mcp_public_base_url.rstrip("/")
    auth_required = settings.mcp_auth_required or bool(settings.mcp_api_keys)
    return {
        "name": SERVER_NAME,
        "title": SERVER_TITLE,
        "description": SERVER_DESCRIPTION,
        "version": _package_version(),
        "protocolVersions": list(SUPPORTED_PROTOCOL_VERSIONS),
        "websiteUrl": WEBSITE_URL,
        "repository": {"url": REPOSITORY_URL, "source": "github"},
        "icons": [
            {
                "src": f"{base}/icon.png",
                "mimeType": "image/png",
                "sizes": ["512x512"],
            }
        ],
        "remotes": [
            {
                "type": "streamable-http",
                "url": f"{base}/mcp/",
                "supportedProtocolVersions": list(SUPPORTED_PROTOCOL_VERSIONS),
            }
        ],
        "authentication": {
            "required": auth_required,
            "schemes": ["bearer"] if auth_required else [],
        },
        "capabilities": {
            "tools": True,
            "resources": True,
            "resourceTemplates": True,
            "prompts": True,
            "completions": True,
            "extensions": [
                "io.modelcontextprotocol/ui",
                "io.modelcontextprotocol/skills",
            ],
        },
    }


def build_ai_catalog(settings: Settings) -> dict[str, Any]:
    """Build domain-level /.well-known/ai-catalog.json pointing to /mcp/server-card."""
    base = settings.mcp_public_base_url.rstrip("/")
    host = (urlsplit(base).hostname or "istanbulmcp-production.up.railway.app").lower()
    return {
        "specVersion": "1.0",
        "entries": [
            {
                "identifier": f"urn:air:{host}:mcp:istanbul-mcp",
                "type": SERVER_CARD_MEDIA_TYPE,
                "url": f"{base}/mcp/server-card",
            }
        ],
    }
