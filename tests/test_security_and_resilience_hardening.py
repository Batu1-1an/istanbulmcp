"""Regression tests for security hardening, ZIP-bomb guards, and parallel source bounds."""
from __future__ import annotations

import asyncio
import io
import time
import zipfile

import httpx
import pytest
from starlette.testclient import TestClient

from app.connectors import http_retry
from app.connectors.http_retry import request_with_retries
from app.connectors.social_facilities import SocialFacilitiesClient, SocialFacilitiesPayloadError
from app.connectors.xlsx import read_first_sheet_rows, read_zip_xml_bounded
from app.core.settings import Settings, get_settings
from app.main import create_app
from app.mcp.apps import EVENTS_PLAN_HTML, NEARBY_MAP_HTML, WATER_DASHBOARD_HTML
from app.services.city import CityService


def _make_xlsx(sheet_xml: bytes, shared_xml: bytes | None = None) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("xl/workbook.xml", "<workbook/>")
        if shared_xml is not None:
            zf.writestr("xl/sharedStrings.xml", shared_xml)
        zf.writestr("xl/worksheets/sheet1.xml", sheet_xml)
    return buf.getvalue()


def test_xlsx_reader_rejects_doctype_and_oversized_uncompressed_members():
    doctype_xlsx = _make_xlsx(
        b'<?xml version="1.0"?><!DOCTYPE foo [<!ENTITY x "a">]><worksheet><sheetData/></worksheet>'
    )
    with pytest.raises(ValueError, match="DOCTYPE"):
        read_first_sheet_rows(doctype_xlsx)
    with pytest.raises(SocialFacilitiesPayloadError):
        SocialFacilitiesClient.parse_xlsx(doctype_xlsx)

    # Highly compressible XML payload that fits in <10 KB zipped but exceeds a small limit uncompressed.
    padded_xml = b"<worksheet><sheetData>" + (b" " * 10000) + b"</sheetData></worksheet>"
    small_zip = _make_xlsx(padded_xml)
    with zipfile.ZipFile(io.BytesIO(small_zip)) as zf:
        with pytest.raises(ValueError, match="uncompressed size limit"):
            read_zip_xml_bounded(zf, "xl/worksheets/sheet1.xml", max_bytes=1024)


def test_settings_repr_hides_all_tokens_and_keys():
    secrets = {
        "iski_api_bearer_token": "SECRET_ISKI_BEARER_12345",
        "iski_relay_token": "SECRET_ISKI_RELAY_12345",
        "marmaray_api_basic_token": "SECRET_MARMARAY_BASIC_12345",
        "sehir_hatlari_relay_token": "SECRET_SEHIR_HATLARI_12345",
        "ibb_relay_token": "SECRET_IBB_RELAY_12345678901234567890",
        "mcp_api_keys": ("SECRET_MCP_API_KEY_12345678901234567890",),
        "ticketmaster_api_key": "SECRET_TICKETMASTER_12345",
    }
    rendered = repr(Settings(**secrets))
    for value in secrets.values():
        token = value[0] if isinstance(value, tuple) else value
        assert token not in rendered


def test_http_security_headers_and_status_rate_limit(monkeypatch, tmp_path):
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "sec.sqlite3"))
    monkeypatch.setenv("MCP_RATE_LIMIT_CAPACITY", "1")
    monkeypatch.setenv("MCP_RATE_LIMIT_REFILL_PER_SECOND", "0.001")
    get_settings.cache_clear()
    try:
        with TestClient(create_app(), base_url="http://localhost") as client:
            health = client.get("/healthz")
            assert health.status_code == 200
            assert health.headers["x-content-type-options"] == "nosniff"
            assert health.headers["referrer-policy"] == "no-referrer"
            assert health.headers["x-frame-options"] == "DENY"

            first_status = client.get("/status")
            assert first_status.status_code == 200
            assert first_status.headers["x-content-type-options"] == "nosniff"
            assert "tool_manifest" in first_status.json()

            second_status = client.get("/status")
            assert second_status.status_code == 429
    finally:
        get_settings.cache_clear()


def test_mcp_apps_bridge_checks_parent_source_and_sanitizes_css_vars():
    for html in (NEARBY_MAP_HTML, WATER_DASHBOARD_HTML, EVENTS_PLAN_HTML):
        assert "ev.source!==window.parent" in html
        assert "url\\s*\\(" in html


@pytest.mark.asyncio
async def test_request_with_retries_stops_when_read_timeout_budget_is_exhausted(monkeypatch):
    now = 100.0
    monkeypatch.setattr(http_retry, "_clock", lambda: now)
    calls = 0

    async def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls, now
        calls += 1
        now += 15.0  # Simulate a real 15s read timeout.
        raise httpx.ReadTimeout("read timed out", request=request)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler), timeout=15.0) as client:
        with pytest.raises(httpx.ReadTimeout):
            await request_with_retries(client, "GET", "https://slow.example/data", attempts=3)

    assert calls == 1


@pytest.mark.asyncio
async def test_mobility_nearby_and_city_services_run_components_in_parallel(tmp_path):
    service = CityService(settings=Settings(database_path=tmp_path / "par.sqlite3"))

    async def slow_parking(**_kw):
        await asyncio.sleep(0.15)
        return {"ok": True, "data": [], "warnings": [], "freshness": {"status": "fresh"}, "result_info": {"returned": 0}}

    async def slow_metro(**_kw):
        await asyncio.sleep(0.15)
        return {"ok": True, "data": [], "warnings": [], "freshness": {"status": "fresh"}, "result_info": {"returned": 0}}

    async def slow_traffic():
        await asyncio.sleep(0.15)
        return {"ok": True, "data": [{"traffic_index": 42}], "warnings": [], "freshness": {"status": "fresh"}}

    async def slow_gtfs(**_kw):
        await asyncio.sleep(0.15)
        raise RuntimeError("skip")

    async def slow_air(**_kw):
        await asyncio.sleep(0.15)
        return []

    service.parking_nearby = slow_parking  # type: ignore[method-assign]
    service.metro_stations_nearby = slow_metro  # type: ignore[method-assign]
    service.traffic_status = slow_traffic  # type: ignore[method-assign]
    service._public_transport_stops_nearby = slow_gtfs  # type: ignore[method-assign]
    service._air_quality_stations_nearby_summary = slow_air  # type: ignore[method-assign]

    started = time.perf_counter()
    res = await service.mobility_nearby(place="Taksim", radius_m=1000, limit=3)
    elapsed = time.perf_counter() - started
    assert res["ok"] is True
    # 5 x 0.15s sequentially would be >= 0.75s; in parallel it finishes in ~0.15s.
    assert elapsed < 0.45

    async def slow_wifi(**_kw):
        await asyncio.sleep(0.15)
        return []

    async def slow_lib(*_a, **_kw):
        await asyncio.sleep(0.15)
        return []

    async def slow_cult(*_a, **_kw):
        await asyncio.sleep(0.15)
        from app.core.envelope import Source
        return [], Source(name="Cultural", publisher="IBB", matched_total=0)

    service._wifi_nearby = slow_wifi  # type: ignore[method-assign]
    service._libraries_for_district = slow_lib  # type: ignore[method-assign]
    service._cultural_centres_for_district = slow_cult  # type: ignore[method-assign]

    started = time.perf_counter()
    res2 = await service.city_services_nearby(place="Taksim", radius_m=1000, limit=3)
    elapsed2 = time.perf_counter() - started
    assert res2["ok"] is True
    assert elapsed2 < 0.35
