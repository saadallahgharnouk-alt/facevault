"""Drive the real server through newline-delimited JSON-RPC."""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from openpyxl import load_workbook

BASE = Path(__file__).resolve().parents[1]


@pytest.fixture
def rpc(tmp_path):
    for name in ("data", "out", "policy"):
        (tmp_path / name).mkdir()
    shutil.copy(BASE / "skills/facevault-attendance/examples/december.csv", tmp_path / "data/in.csv")
    (tmp_path / "policy/leave.md").write_text("Request vacation in advance.", encoding="utf-8")
    env = dict(
        os.environ,
        FACEVAULT_DATA=str(tmp_path / "data"),
        FACEVAULT_OUTPUT=str(tmp_path / "out"),
        FACEVAULT_POLICIES=str(tmp_path / "policy"),
    )
    with subprocess.Popen(
        [sys.executable, str(BASE / "facevault_mcp.py")],
        cwd=tmp_path,
        env=env,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
        encoding="utf-8",
    ) as process:

        def request(method, params, message_id=1):
            body = {"jsonrpc": "2.0", "method": method, "params": params}
            if message_id:
                body["id"] = message_id
            process.stdin.write(json.dumps(body) + "\n")
            process.stdin.flush()
            if message_id:
                return json.loads(process.stdout.readline())["result"]

        try:
            request(
                "initialize",
                {
                    "protocolVersion": "2025-11-25",
                    "capabilities": {},
                    "clientInfo": {"name": "pytest", "version": "1"},
                },
            )
            request("notifications/initialized", {}, None)
            yield request
        finally:
            process.stdin.close()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                raise


def test_protocol(rpc, tmp_path):
    tools = rpc("tools/list", {})["tools"]
    assert len(tools) == 8
    for tool in tools:
        assert tool["description"] and tool["inputSchema"] and tool["outputSchema"]

    def call(name, **args):
        result = rpc("tools/call", {"name": name, "arguments": args or {"filename": "in.csv"}})
        assert not result.get("isError"), result
        return result["structuredContent"]

    assert call("validate_attendance_data")["total_findings"] == 6
    assert call("get_attendance_summary", filename="in.csv", end="2026-12-31")["summary"]["hours"] == 32.25
    assert call("get_department_statistics")["groups"]["Design"]["complete"] == 2
    assert call("get_monthly_attendance")["groups"]["2027-01"]["days"] == 1
    assert call("find_missing_records")["total_findings"] == 2
    assert call("detect_data_inconsistencies")["total_findings"] == 4
    path = tmp_path / "out" / call("generate_excel_report")["report"]
    assert load_workbook(path)["Summary"]["G2"].value == 40.25
    assert call("search_hr_policies", question="vacation")["evidence"][0]["source"] == "leave.md"
    for unsafe in ("../in.csv", "/etc/passwd", "missing.xlsx", "C:\\bad.csv"):
        assert call("get_attendance_summary", filename=unsafe)["error"]
    assert call("get_attendance_summary", filename="in.csv", start="bad")["error"] == "Use YYYY-MM-DD."


def test_unconfigured_and_linked_roots(monkeypatch, tmp_path):
    from facevault_mcp import analyze, root

    for key in ("DATA", "OUTPUT", "POLICIES"):
        monkeypatch.delenv("FACEVAULT_" + key, raising=False)
        with pytest.raises(ValueError):
            root(key)
    assert analyze("in.csv", "summary").error
    monkeypatch.setenv("FACEVAULT_DATA", str(tmp_path))
    source = tmp_path / "source.csv"
    source.write_text("not authorized", encoding="utf-8")
    (tmp_path / "alias.csv").hardlink_to(source)
    assert analyze("alias.csv", "summary").error == "File unavailable or access denied."
