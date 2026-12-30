import json
from pathlib import Path

import pytest
from attendance import InvalidData, export, load
from openpyxl import load_workbook

DATA = Path(__file__).parents[1] / "examples" / "december.csv"


def test_formats(tmp_path):
    result = load(DATA, "2026-12-01", "2026-12-31")
    result.departments["=unsafe()"] = result.departments.pop("Design")
    for suffix in (".xlsx", ".csv", ".json"):
        path = tmp_path / ("result" + suffix)
        export(result, path)
        with pytest.raises(FileExistsError):
            export(result, path)
    assert json.loads(path.read_bytes())["summary"]["hours"] == 32.25
    assert "'=unsafe()" in (tmp_path / "result.csv").read_text("utf-8-sig")
    book = load_workbook(tmp_path / "result.xlsx")
    assert len(book["Summary"]._charts) == 1
    assert book["Summary"]["G2"].value == 32.25
    assert book["Quality"]["B2"].value == "missing_check_out"
    assert book["Departments"]["A2"].data_type == "s"
    with pytest.raises(InvalidData):
        export(result, tmp_path / "bad.pdf")


def test_json_hours_and_source_protection(tmp_path):
    copy = tmp_path / "data.csv"
    copy.write_bytes(DATA.read_bytes())
    result = load(copy, end="2026-12-31")
    with pytest.raises(FileExistsError):
        export(result, copy)
    assert copy.read_bytes() == DATA.read_bytes()
    assert result.public()["departments"]["Design"]["hours"] == 15.75
    assert result.public()["monthly"]["2026-12"]["hours"] == 32.25
