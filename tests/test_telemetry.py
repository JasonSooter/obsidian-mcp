"""Telemetry must really export. Its failures are only logged, never raised."""

from __future__ import annotations

import logging
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

from obsidian_mcp import telemetry


def test_setup_exports_events_over_otlp(monkeypatch) -> None:
    """An event reaches an OTLP endpoint with the fields the dashboard queries.

    opentelemetry-sdk 1.46 removed LoggingHandler. The server treated that as
    "packages missing" and ran without telemetry, and nothing failed.
    """
    # Imported here so that a missing package fails this test, not collection.
    from opentelemetry.proto.collector.logs.v1.logs_service_pb2 import (
        ExportLogsServiceRequest,
    )

    bodies: list[bytes] = []

    class Collector(BaseHTTPRequestHandler):
        def do_POST(self) -> None:
            bodies.append(self.rfile.read(int(self.headers["Content-Length"])))
            self.send_response(200)
            self.end_headers()

        def log_message(self, *args) -> None:
            pass

    server = HTTPServer(("127.0.0.1", 0), Collector)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    monkeypatch.setenv(
        "OTEL_EXPORTER_OTLP_ENDPOINT", f"http://127.0.0.1:{server.server_port}"
    )
    # A more specific setting would win over the endpoint above.
    for name in ("ENDPOINT", "HEADERS", "PROTOCOL", "COMPRESSION"):
        monkeypatch.delenv(f"OTEL_EXPORTER_OTLP_LOGS_{name}", raising=False)
    monkeypatch.delenv("OTEL_EXPORTER_OTLP_COMPRESSION", raising=False)
    monkeypatch.delenv("OTEL_SDK_DISABLED", raising=False)
    monkeypatch.setattr(telemetry, "_enabled", False)
    monkeypatch.setattr(telemetry, "_provider", None)

    root = logging.getLogger()
    handlers, level = root.handlers[:], root.level
    root.setLevel(logging.INFO)
    try:
        assert telemetry.setup(service_name="test", environment="ci", version="0")
        telemetry.emit(telemetry.EVENT_TOOL_CALL, tool="example", mutation=True)
        telemetry.shutdown()  # flushes
    finally:
        root.handlers[:] = handlers
        root.setLevel(level)
        server.shutdown()
        server.server_close()

    records = [
        (resource.resource, record)
        for body in bodies
        for resource in ExportLogsServiceRequest.FromString(body).resource_logs
        for scope in resource.scope_logs
        for record in scope.log_records
        if record.body.string_value == telemetry.EVENT_TOOL_CALL
    ]
    assert len(records) == 1
    resource, record = records[0]
    labels = {a.key: a.value.string_value for a in resource.attributes}
    assert labels["service.name"] == "test"
    assert labels["deployment.environment.name"] == "ci"
    assert record.severity_text == "INFO"
    attributes = {a.key: a.value for a in record.attributes}
    assert attributes["tool"].string_value == "example"
    assert attributes["mutation"].string_value == "true"
    assert attributes["code.file.path"].string_value.endswith("telemetry.py")
    assert attributes["code.function.name"].string_value == "emit"
    assert attributes["code.line.number"].int_value > 0
