from __future__ import annotations

import os
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    app_name: str = "istanbul-mcp"
    host: str = "0.0.0.0"
    port: int = 8000
    database_path: Path = Path(".data/istanbul_mcp.sqlite3")
    max_radius_m: int = 5000
    default_limit: int = 20
    max_limit: int = 100
    request_timeout_seconds: float = 15.0
    ckan_rate_capacity: int = 6
    ckan_rate_refill_per_second: float = 2.0
    ckan_rate_max_wait_seconds: float = 0.5
    iett_rate_capacity: int = 5
    iett_rate_refill_per_second: float = 1.0
    iett_rate_max_wait_seconds: float = 1.0
    air_quality_rate_capacity: int = 4
    air_quality_rate_refill_per_second: float = 1.0
    air_quality_rate_max_wait_seconds: float = 0.5
    ispark_rate_capacity: int = 4
    ispark_rate_refill_per_second: float = 1.0
    ispark_rate_max_wait_seconds: float = 0.5
    metro_rate_capacity: int = 4
    metro_rate_refill_per_second: float = 1.0
    metro_rate_max_wait_seconds: float = 0.5
    traffic_rate_capacity: int = 2
    traffic_rate_refill_per_second: float = 0.5
    traffic_rate_max_wait_seconds: float = 0.5
    iski_request_timeout_seconds: float = 5.0
    iski_request_attempts: int = 1
    iski_api_base_url: str = "https://iskiapi.iski.istanbul/api"
    iski_api_bearer_token: str | None = field(default=None, repr=False)
    iski_relay_base_url: str | None = None
    iski_relay_token: str | None = field(default=None, repr=False)
    iski_relay_timeout_seconds: float = 15.0
    iski_faults_snapshot_json: str | None = None
    iski_dams_snapshot_json: str | None = None
    iski_faults_snapshot_captured_at: str | None = None
    iski_dams_snapshot_captured_at: str | None = None
    iski_faults_snapshot_max_age_seconds: int = 21600
    iski_dams_snapshot_max_age_seconds: int = 86400
    iski_rate_capacity: int = 4
    iski_rate_refill_per_second: float = 1.0
    iski_rate_max_wait_seconds: float = 0.5
    ispark_cache_ttl_seconds: int = 300
    metro_cache_ttl_seconds: int = 86400
    air_quality_station_cache_ttl_seconds: int = 3600
    air_quality_reading_cache_ttl_seconds: int = 900
    traffic_cache_ttl_seconds: int = 60
    istanbulkart_dataset_id: str = "istanbulkart-dolum-merkezi-bilgileri"
    istanbulkart_resource_id: str | None = None
    istanbulkart_datastore_page_size: int = 100
    istanbulkart_cache_ttl_seconds: int = 86400
    istanbulkart_stale_if_error_seconds: int = 604800
    social_facilities_base_url: str = "https://tesislerimiz.ibb.istanbul"
    social_facilities_catalog_url: str = "https://tesislerimiz.ibb.istanbul/tesisler"
    social_facilities_reservation_url: str = "https://tesislerrezervasyon.ibb.istanbul/"
    social_facilities_ckan_download_url: str = "https://data.ibb.gov.tr/dataset/6e9b0cf3-d756-4301-8c5e-a6e3a223ed6d/resource/87517b4e-28b5-478f-a0ba-27291cf17b69/download/ibb-sosyal-tesis-konumlar.xlsx"
    social_facilities_request_timeout_seconds: float = 15.0
    social_facilities_request_attempts: int = 2
    social_facilities_cache_ttl_seconds: int = 86400
    social_facilities_stale_if_error_seconds: int = 604800
    social_facilities_rate_capacity: int = 4
    social_facilities_rate_refill_per_second: float = 0.5
    social_facilities_rate_max_wait_seconds: float = 0.5
    social_facilities_max_catalog_pages: int = 10
    social_facilities_max_detail_pages: int = 100
    ibb_pharmacy_base_url: str = "https://cbsproxy.ibb.gov.tr/?eczanews"
    ibb_pharmacy_request_timeout_seconds: float = 15.0
    ibb_pharmacy_request_attempts: int = 2
    ibb_pharmacy_cache_ttl_seconds: int = 300
    ibb_pharmacy_stale_if_error_seconds: int = 1800
    ibb_pharmacy_max_cache_age_seconds: int = 1800
    ibb_pharmacy_rate_capacity: int = 2
    ibb_pharmacy_rate_refill_per_second: float = 0.5
    ibb_pharmacy_rate_max_wait_seconds: float = 0.5
    iski_faults_cache_ttl_seconds: int = 30
    iski_dams_cache_ttl_seconds: int = 60
    iski_faults_stale_if_error_seconds: int = 900
    iski_dams_stale_if_error_seconds: int = 86400
    ckan_catalog_cache_ttl_seconds: int = 900
    ckan_resource_cache_ttl_seconds: int = 900
    ckan_sql_allowed_resource_ids: tuple[str, ...] = ()
    ckan_sql_max_rows: int = 50000
    ckan_sql_max_bytes: int = 20 * 1024 * 1024
    ckan_sql_page_size: int = 5000
    ckan_sql_snapshot_ttl_seconds: int = 900
    ckan_sql_load_timeout_seconds: float = 30.0
    ckan_sql_query_timeout_seconds: float = 0.5
    iett_line_cache_ttl_seconds: int = 900
    iett_stops_cache_ttl_seconds: int = 900
    gtfs_stops_max_bytes: int = 5 * 1024 * 1024
    gtfs_stops_max_rows: int = 50000
    gtfs_stops_load_timeout_seconds: float = 20.0
    gtfs_stops_cache_ttl_seconds: int = 86400
    gtfs_stops_stale_if_error_seconds: int = 604800
    open_data_layers_max_bytes: int = 8 * 1024 * 1024
    open_data_layers_max_rows: int = 5000
    open_data_layers_request_timeout_seconds: float = 5.0
    open_data_layers_cache_ttl_seconds: int = 86400
    gtfs_schedule_enabled: bool = False
    gtfs_schedule_max_bytes: int = 64 * 1024 * 1024
    gtfs_schedule_max_uncompressed_bytes: int = 512 * 1024 * 1024
    gtfs_schedule_max_rows: int = 8000000
    gtfs_schedule_load_timeout_seconds: float = 180.0
    gtfs_schedule_cache_ttl_seconds: int = 86400
    gtfs_schedule_stale_if_error_seconds: int = 604800
    transport_disruptions_cache_ttl_seconds: int = 120
    transport_disruptions_stale_if_error_seconds: int = 900
    metro_accessibility_cache_ttl_seconds: int = 120
    metro_accessibility_stale_if_error_seconds: int = 900
    mcp_legacy_tools_enabled: bool = False
    ferry_schedules_enabled: bool = False
    ferry_schedule_cache_ttl_seconds: int = 120
    ferry_schedule_default_limit: int = 50
    ferry_schedule_max_limit: int = 100
    transport_notice_rate_capacity: int = 2
    transport_notice_rate_refill_per_second: float = 0.5
    transport_notice_rate_max_wait_seconds: float = 0.2
    marmaray_api_basic_token: str | None = field(default=None, repr=False)
    sehir_hatlari_relay_url: str | None = None
    sehir_hatlari_relay_token: str | None = field(default=None, repr=False)
    ibb_relay_base_url: str | None = None
    ibb_relay_token: str | None = field(default=None, repr=False)
    source_cache_max_entries: int = 1024
    mcp_auth_required: bool = False
    mcp_api_keys: tuple[str, ...] = field(default=(), repr=False)
    mcp_api_key_daily_quota: int = 10000
    mcp_cors_allowed_origins: tuple[str, ...] = ()
    forwarded_allow_ips: str = "127.0.0.1"
    mcp_max_body_bytes: int = 256 * 1024
    mcp_rate_limit_capacity: int = 60
    mcp_rate_limit_refill_per_second: float = 1.0
    mcp_rate_limit_max_clients: int = 2048
    mcp_max_concurrent_requests: int = 25
    mcp_max_listen_streams: int = 200
    event_loop_watchdog_seconds: float = 60.0
    events_enabled: bool = False
    ticketmaster_api_key: str | None = field(default=None, repr=False)
    events_biletinial_enabled: bool = False
    events_cache_ttl_seconds: int = 3600
    events_stale_if_error_seconds: int = 86400
    events_max_feed_bytes: int = 8 * 1024 * 1024
    events_max_uncompressed_bytes: int = 32 * 1024 * 1024
    events_max_rows: int = 10000
    events_biletinial_max_pages: int = 40
    events_detail_ttl_seconds: int = 900
    mcp_public_base_url: str = "https://istanbulmcp-production.up.railway.app"
    otel_exporter_otlp_endpoint: str | None = None


def _int_env(name: str, default: int) -> int:
    value = os.getenv(name)
    if value is None or value == "":
        return default
    return int(value)


def _float_env(name: str, default: float) -> float:
    value = os.getenv(name)
    if value is None or value == "":
        return default
    return float(value)


def _str_env(name: str, default: str | None = None) -> str | None:
    value = os.getenv(name)
    if value is None or value == "":
        return default
    return value


def _bool_env(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None or value.strip() == "":
        return default
    normalized = value.strip().lower()
    if normalized in {"1", "true", "yes", "on"}:
        return True
    if normalized in {"0", "false", "no", "off"}:
        return False
    raise ValueError(f"{name} must be a boolean")


def _joined_env_parts(prefix: str) -> str | None:
    direct = _str_env(prefix)
    if direct is not None:
        return direct

    parts: list[str] = []
    index = 1
    while True:
        value = _str_env(f"{prefix}_PART_{index}")
        if value is None:
            break
        parts.append(value)
        index += 1

    if not parts:
        return None
    return "".join(parts)


@lru_cache
def get_settings() -> Settings:
    return Settings(
        app_name=os.getenv("APP_NAME", "istanbul-mcp"),
        host=os.getenv("HOST", "0.0.0.0"),
        port=_int_env("PORT", 8000),
        database_path=Path(os.getenv("DATABASE_PATH", ".data/istanbul_mcp.sqlite3")),
        max_radius_m=_int_env("MAX_RADIUS_M", 5000),
        default_limit=_int_env("DEFAULT_LIMIT", 20),
        max_limit=_int_env("MAX_LIMIT", 100),
        request_timeout_seconds=_float_env("REQUEST_TIMEOUT_SECONDS", 15.0),
        ckan_rate_capacity=_int_env("CKAN_RATE_CAPACITY", 6),
        ckan_rate_refill_per_second=_float_env("CKAN_RATE_REFILL_PER_SECOND", 2.0),
        ckan_rate_max_wait_seconds=_float_env("CKAN_RATE_MAX_WAIT_SECONDS", 0.5),
        iett_rate_capacity=_int_env("IETT_RATE_CAPACITY", 5),
        iett_rate_refill_per_second=_float_env("IETT_RATE_REFILL_PER_SECOND", 1.0),
        iett_rate_max_wait_seconds=_float_env("IETT_RATE_MAX_WAIT_SECONDS", 1.0),
        air_quality_rate_capacity=_int_env("AIR_QUALITY_RATE_CAPACITY", 4),
        air_quality_rate_refill_per_second=_float_env("AIR_QUALITY_RATE_REFILL_PER_SECOND", 1.0),
        air_quality_rate_max_wait_seconds=_float_env("AIR_QUALITY_RATE_MAX_WAIT_SECONDS", 0.5),
        ispark_rate_capacity=_int_env("ISPARK_RATE_CAPACITY", 4),
        ispark_rate_refill_per_second=_float_env("ISPARK_RATE_REFILL_PER_SECOND", 1.0),
        ispark_rate_max_wait_seconds=_float_env("ISPARK_RATE_MAX_WAIT_SECONDS", 0.5),
        metro_rate_capacity=_int_env("METRO_RATE_CAPACITY", 4),
        metro_rate_refill_per_second=_float_env("METRO_RATE_REFILL_PER_SECOND", 1.0),
        metro_rate_max_wait_seconds=_float_env("METRO_RATE_MAX_WAIT_SECONDS", 0.5),
        traffic_rate_capacity=_int_env("TRAFFIC_RATE_CAPACITY", 2),
        traffic_rate_refill_per_second=_float_env("TRAFFIC_RATE_REFILL_PER_SECOND", 0.5),
        traffic_rate_max_wait_seconds=_float_env("TRAFFIC_RATE_MAX_WAIT_SECONDS", 0.5),
        iski_request_timeout_seconds=_float_env("ISKI_REQUEST_TIMEOUT_SECONDS", 5.0),
        iski_request_attempts=_int_env("ISKI_REQUEST_ATTEMPTS", 1),
        iski_api_base_url=os.getenv("ISKI_API_BASE_URL", "https://iskiapi.iski.istanbul/api"),
        iski_api_bearer_token=_str_env("ISKI_API_BEARER_TOKEN"),
        iski_relay_base_url=_str_env("ISKI_RELAY_BASE_URL"),
        iski_relay_token=_str_env("ISKI_RELAY_TOKEN"),
        iski_relay_timeout_seconds=_float_env("ISKI_RELAY_TIMEOUT_SECONDS", 15.0),
        iski_faults_snapshot_json=_joined_env_parts("ISKI_FAULTS_SNAPSHOT_JSON"),
        iski_dams_snapshot_json=_joined_env_parts("ISKI_DAMS_SNAPSHOT_JSON"),
        iski_faults_snapshot_captured_at=_str_env("ISKI_FAULTS_SNAPSHOT_CAPTURED_AT"),
        iski_dams_snapshot_captured_at=_str_env("ISKI_DAMS_SNAPSHOT_CAPTURED_AT"),
        iski_faults_snapshot_max_age_seconds=_int_env("ISKI_FAULTS_SNAPSHOT_MAX_AGE_SECONDS", 21600),
        iski_dams_snapshot_max_age_seconds=_int_env("ISKI_DAMS_SNAPSHOT_MAX_AGE_SECONDS", 86400),
        iski_rate_capacity=_int_env("ISKI_RATE_CAPACITY", 4),
        iski_rate_refill_per_second=_float_env("ISKI_RATE_REFILL_PER_SECOND", 1.0),
        iski_rate_max_wait_seconds=_float_env("ISKI_RATE_MAX_WAIT_SECONDS", 0.5),
        ispark_cache_ttl_seconds=_int_env("ISPARK_CACHE_TTL_SECONDS", 300),
        metro_cache_ttl_seconds=_int_env("METRO_CACHE_TTL_SECONDS", 86400),
        air_quality_station_cache_ttl_seconds=_int_env("AIR_QUALITY_STATION_CACHE_TTL_SECONDS", 3600),
        air_quality_reading_cache_ttl_seconds=_int_env("AIR_QUALITY_READING_CACHE_TTL_SECONDS", 900),
        traffic_cache_ttl_seconds=_int_env("TRAFFIC_CACHE_TTL_SECONDS", 60),
        istanbulkart_dataset_id=os.getenv(
            "ISTANBULKART_DATASET_ID", "istanbulkart-dolum-merkezi-bilgileri"
        ),
        istanbulkart_resource_id=_str_env("ISTANBULKART_RESOURCE_ID"),
        istanbulkart_datastore_page_size=_int_env("ISTANBULKART_DATASTORE_PAGE_SIZE", 100),
        istanbulkart_cache_ttl_seconds=_int_env("ISTANBULKART_CACHE_TTL_SECONDS", 86400),
        istanbulkart_stale_if_error_seconds=_int_env(
            "ISTANBULKART_STALE_IF_ERROR_SECONDS", 604800
        ),
        social_facilities_base_url=os.getenv(
            "SOCIAL_FACILITIES_BASE_URL", "https://tesislerimiz.ibb.istanbul"
        ),
        social_facilities_catalog_url=os.getenv(
            "SOCIAL_FACILITIES_CATALOG_URL", "https://tesislerimiz.ibb.istanbul/tesisler"
        ),
        social_facilities_reservation_url=os.getenv(
            "SOCIAL_FACILITIES_RESERVATION_URL", "https://tesislerrezervasyon.ibb.istanbul/"
        ),
        social_facilities_ckan_download_url=os.getenv(
            "SOCIAL_FACILITIES_CKAN_DOWNLOAD_URL",
            "https://data.ibb.gov.tr/dataset/6e9b0cf3-d756-4301-8c5e-a6e3a223ed6d/resource/87517b4e-28b5-478f-a0ba-27291cf17b69/download/ibb-sosyal-tesis-konumlar.xlsx",
        ),
        social_facilities_request_timeout_seconds=_float_env(
            "SOCIAL_FACILITIES_REQUEST_TIMEOUT_SECONDS", 15.0
        ),
        social_facilities_request_attempts=_int_env("SOCIAL_FACILITIES_REQUEST_ATTEMPTS", 2),
        social_facilities_cache_ttl_seconds=_int_env("SOCIAL_FACILITIES_CACHE_TTL_SECONDS", 86400),
        social_facilities_stale_if_error_seconds=_int_env(
            "SOCIAL_FACILITIES_STALE_IF_ERROR_SECONDS", 604800
        ),
        social_facilities_rate_capacity=_int_env("SOCIAL_FACILITIES_RATE_CAPACITY", 4),
        social_facilities_rate_refill_per_second=_float_env(
            "SOCIAL_FACILITIES_RATE_REFILL_PER_SECOND", 0.5
        ),
        social_facilities_rate_max_wait_seconds=_float_env(
            "SOCIAL_FACILITIES_RATE_MAX_WAIT_SECONDS", 0.5
        ),
        social_facilities_max_catalog_pages=_int_env("SOCIAL_FACILITIES_MAX_CATALOG_PAGES", 10),
        social_facilities_max_detail_pages=_int_env("SOCIAL_FACILITIES_MAX_DETAIL_PAGES", 100),
        ibb_pharmacy_base_url=os.getenv(
            "IBB_PHARMACY_BASE_URL", "https://cbsproxy.ibb.gov.tr/?eczanews"
        ),
        ibb_pharmacy_request_timeout_seconds=_float_env(
            "IBB_PHARMACY_REQUEST_TIMEOUT_SECONDS", 15.0
        ),
        ibb_pharmacy_request_attempts=_int_env("IBB_PHARMACY_REQUEST_ATTEMPTS", 2),
        ibb_pharmacy_cache_ttl_seconds=_int_env("IBB_PHARMACY_CACHE_TTL_SECONDS", 300),
        ibb_pharmacy_stale_if_error_seconds=_int_env(
            "IBB_PHARMACY_STALE_IF_ERROR_SECONDS", 1800
        ),
        ibb_pharmacy_max_cache_age_seconds=_int_env(
            "IBB_PHARMACY_MAX_CACHE_AGE_SECONDS", 1800
        ),
        ibb_pharmacy_rate_capacity=_int_env("IBB_PHARMACY_RATE_CAPACITY", 2),
        ibb_pharmacy_rate_refill_per_second=_float_env(
            "IBB_PHARMACY_RATE_REFILL_PER_SECOND", 0.5
        ),
        ibb_pharmacy_rate_max_wait_seconds=_float_env(
            "IBB_PHARMACY_RATE_MAX_WAIT_SECONDS", 0.5
        ),
        iski_faults_cache_ttl_seconds=_int_env("ISKI_FAULTS_CACHE_TTL_SECONDS", 30),
        iski_dams_cache_ttl_seconds=_int_env("ISKI_DAMS_CACHE_TTL_SECONDS", 60),
        iski_faults_stale_if_error_seconds=_int_env("ISKI_FAULTS_STALE_IF_ERROR_SECONDS", 900),
        iski_dams_stale_if_error_seconds=_int_env("ISKI_DAMS_STALE_IF_ERROR_SECONDS", 86400),
        ckan_catalog_cache_ttl_seconds=_int_env("CKAN_CATALOG_CACHE_TTL_SECONDS", 900),
        ckan_resource_cache_ttl_seconds=_int_env("CKAN_RESOURCE_CACHE_TTL_SECONDS", 900),
        ckan_sql_allowed_resource_ids=tuple(part.strip() for part in (_str_env("CKAN_SQL_ALLOWED_RESOURCE_IDS") or "").split(",") if part.strip()),
        ckan_sql_max_rows=_int_env("CKAN_SQL_MAX_ROWS", 50000),
        ckan_sql_max_bytes=_int_env("CKAN_SQL_MAX_BYTES", 20 * 1024 * 1024),
        ckan_sql_page_size=_int_env("CKAN_SQL_PAGE_SIZE", 5000),
        ckan_sql_snapshot_ttl_seconds=_int_env("CKAN_SQL_SNAPSHOT_TTL_SECONDS", 900),
        ckan_sql_load_timeout_seconds=_float_env("CKAN_SQL_LOAD_TIMEOUT_SECONDS", 30.0),
        ckan_sql_query_timeout_seconds=_float_env("CKAN_SQL_QUERY_TIMEOUT_SECONDS", 0.5),
        iett_line_cache_ttl_seconds=_int_env("IETT_LINE_CACHE_TTL_SECONDS", 900),
        iett_stops_cache_ttl_seconds=_int_env("IETT_STOPS_CACHE_TTL_SECONDS", 900),
        gtfs_stops_max_bytes=_int_env("GTFS_STOPS_MAX_BYTES", 5 * 1024 * 1024),
        gtfs_stops_max_rows=_int_env("GTFS_STOPS_MAX_ROWS", 50000),
        gtfs_stops_load_timeout_seconds=_float_env("GTFS_STOPS_LOAD_TIMEOUT_SECONDS", 20.0),
        gtfs_stops_cache_ttl_seconds=_int_env("GTFS_STOPS_CACHE_TTL_SECONDS", 86400),
        gtfs_stops_stale_if_error_seconds=_int_env("GTFS_STOPS_STALE_IF_ERROR_SECONDS", 604800),
        open_data_layers_max_bytes=_int_env("OPEN_DATA_LAYERS_MAX_BYTES", 8 * 1024 * 1024),
        open_data_layers_max_rows=_int_env("OPEN_DATA_LAYERS_MAX_ROWS", 5000),
        open_data_layers_request_timeout_seconds=_float_env("OPEN_DATA_LAYERS_REQUEST_TIMEOUT_SECONDS", 5.0),
        open_data_layers_cache_ttl_seconds=_int_env("OPEN_DATA_LAYERS_CACHE_TTL_SECONDS", 86400),
        gtfs_schedule_enabled=_bool_env("GTFS_SCHEDULE_ENABLED", False),
        gtfs_schedule_max_bytes=_int_env("GTFS_SCHEDULE_MAX_BYTES", 64 * 1024 * 1024),
        gtfs_schedule_max_uncompressed_bytes=_int_env("GTFS_SCHEDULE_MAX_UNCOMPRESSED_BYTES", 512 * 1024 * 1024),
        gtfs_schedule_max_rows=_int_env("GTFS_SCHEDULE_MAX_ROWS", 8000000),
        gtfs_schedule_load_timeout_seconds=_float_env("GTFS_SCHEDULE_LOAD_TIMEOUT_SECONDS", 180.0),
        gtfs_schedule_cache_ttl_seconds=_int_env("GTFS_SCHEDULE_CACHE_TTL_SECONDS", 86400),
        gtfs_schedule_stale_if_error_seconds=_int_env("GTFS_SCHEDULE_STALE_IF_ERROR_SECONDS", 604800),
        transport_disruptions_cache_ttl_seconds=_int_env("TRANSPORT_DISRUPTIONS_CACHE_TTL_SECONDS", 120),
        transport_disruptions_stale_if_error_seconds=_int_env("TRANSPORT_DISRUPTIONS_STALE_IF_ERROR_SECONDS", 900),
        metro_accessibility_cache_ttl_seconds=_int_env("METRO_ACCESSIBILITY_CACHE_TTL_SECONDS", 120),
        metro_accessibility_stale_if_error_seconds=_int_env("METRO_ACCESSIBILITY_STALE_IF_ERROR_SECONDS", 900),
        mcp_legacy_tools_enabled=_bool_env("MCP_LEGACY_TOOLS_ENABLED", False),
        ferry_schedules_enabled=_bool_env("FERRY_SCHEDULES_ENABLED", False),
        ferry_schedule_cache_ttl_seconds=_int_env("FERRY_SCHEDULE_CACHE_TTL_SECONDS", 120),
        ferry_schedule_default_limit=_int_env("FERRY_SCHEDULE_DEFAULT_LIMIT", 50),
        ferry_schedule_max_limit=_int_env("FERRY_SCHEDULE_MAX_LIMIT", 100),
        transport_notice_rate_capacity=_int_env("TRANSPORT_NOTICE_RATE_CAPACITY", 2),
        transport_notice_rate_refill_per_second=_float_env("TRANSPORT_NOTICE_RATE_REFILL_PER_SECOND", 0.5),
        transport_notice_rate_max_wait_seconds=_float_env("TRANSPORT_NOTICE_RATE_MAX_WAIT_SECONDS", 0.2),
        marmaray_api_basic_token=_str_env("MARMARAY_API_BASIC_TOKEN"),
        sehir_hatlari_relay_url=_str_env("SEHIR_HATLARI_RELAY_URL"),
        sehir_hatlari_relay_token=_str_env("SEHIR_HATLARI_RELAY_TOKEN"),
        ibb_relay_base_url=_str_env("IBB_RELAY_BASE_URL"),
        ibb_relay_token=_str_env("IBB_RELAY_TOKEN"),
        source_cache_max_entries=_int_env("SOURCE_CACHE_MAX_ENTRIES", 1024),
        mcp_auth_required=_bool_env("MCP_AUTH_REQUIRED", False),
        forwarded_allow_ips=_str_env("FORWARDED_ALLOW_IPS", "127.0.0.1"),
        mcp_api_keys=tuple(key.strip() for key in (_str_env("MCP_API_KEYS") or "").split(",")) if _str_env("MCP_API_KEYS") else (),
        mcp_api_key_daily_quota=_int_env("MCP_API_KEY_DAILY_QUOTA", 10000),
        mcp_cors_allowed_origins=tuple(
            origin.strip() for origin in (_str_env("MCP_CORS_ALLOWED_ORIGINS") or "").split(",")
            if origin.strip()
        ),
        mcp_max_body_bytes=_int_env("MCP_MAX_BODY_BYTES", 256 * 1024),
        mcp_rate_limit_capacity=_int_env("MCP_RATE_LIMIT_CAPACITY", 60),
        mcp_rate_limit_refill_per_second=_float_env("MCP_RATE_LIMIT_REFILL_PER_SECOND", 1.0),
        mcp_rate_limit_max_clients=_int_env("MCP_RATE_LIMIT_MAX_CLIENTS", 2048),
        mcp_max_concurrent_requests=_int_env("MCP_MAX_CONCURRENT_REQUESTS", 25),
        mcp_max_listen_streams=_int_env("MCP_MAX_LISTEN_STREAMS", 200),
        event_loop_watchdog_seconds=_float_env("EVENT_LOOP_WATCHDOG_SECONDS", 60.0),
        events_enabled=_bool_env("EVENTS_ENABLED", False),
        ticketmaster_api_key=_str_env("TICKETMASTER_API_KEY"),
        events_biletinial_enabled=_bool_env("EVENTS_BILETINIAL_ENABLED", False),
        events_cache_ttl_seconds=_int_env("EVENTS_CACHE_TTL_SECONDS", 3600),
        events_stale_if_error_seconds=_int_env("EVENTS_STALE_IF_ERROR_SECONDS", 86400),
        events_max_feed_bytes=_int_env("EVENTS_MAX_FEED_BYTES", 8 * 1024 * 1024),
        events_max_uncompressed_bytes=_int_env("EVENTS_MAX_UNCOMPRESSED_BYTES", 32 * 1024 * 1024),
        events_max_rows=_int_env("EVENTS_MAX_ROWS", 10000),
        events_biletinial_max_pages=_int_env("EVENTS_BILETINIAL_MAX_PAGES", 40),
        events_detail_ttl_seconds=_int_env("EVENTS_DETAIL_TTL_SECONDS", 900),
        mcp_public_base_url=os.getenv("MCP_PUBLIC_BASE_URL", "https://istanbulmcp-production.up.railway.app").rstrip("/"),
        otel_exporter_otlp_endpoint=_str_env("OTEL_EXPORTER_OTLP_ENDPOINT"),
    )
