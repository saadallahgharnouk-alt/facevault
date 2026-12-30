from datetime import date, time
from pathlib import Path

import pytest
from attendance import InvalidData, analyze, load, read_rows
from openpyxl import Workbook

DATA = Path(__file__).parents[1] / "examples" / "december.csv"
HEADER = b"employee_id,date,check_in,check_out\n"


def test_december():
    result = load(DATA, "2026-12-01", "2026-12-31")
    assert (result.scanned, result.outside_range) == (11, 1)
    assert result.summary.days == 6 and result.summary.complete == 4
    assert result.summary.check_ins == result.summary.check_outs == 5
    assert result.summary.hours == 32.25
    assert result.departments["Design"].minutes == 945
    assert result.weekly["2026-W49"] == result.monthly["2026-12"] == result.summary
    assert [(i.row, i.code) for i in result.issues] == [
        (4, "missing_check_out"),
        (7, "duplicate"),
        (8, "missing_check_in"),
        (9, "invalid_order"),
        (10, "conflict"),
        (11, "conflict"),
    ]


@pytest.mark.parametrize(
    "raw",
    [
        b"",
        HEADER,
        b"employee_id\n1",
        HEADER + b"1,2",
        HEADER + b'"bad',
        b"\xff",
        HEADER + b"x" * 4000000,
        b"date,date,check_in,check_out\n",
    ],
)
def test_bad_file(raw):
    with pytest.raises(InvalidData):
        read_rows(raw, ".csv")


def test_errors_and_filter():
    rows = read_rows(HEADER + b"a,2025-02-29,,\n,2026-01-01,,\na,2026-01-01,24:00,\n", ".csv")
    assert [x.code for x in analyze(rows).issues] == ["invalid_date", "missing_employee_id", "invalid_time"]
    with pytest.raises(InvalidData):
        analyze(rows, "2026-01-02", "2026-01-01")
    with pytest.raises(InvalidData):
        load(DATA, "yesterday")
    assert load(DATA, "2027-01-04", "2027-01-04").summary.minutes == 480


def test_excel(tmp_path):
    path = tmp_path / "sheet.xlsx"
    book = Workbook()
    sheet = book.active
    sheet.append(HEADER.decode().strip().split(","))
    sheet.append(["001", date(2026, 1, 1), time(8, 5), time(9)])
    sheet.append(["002", date(2026, 1, 1), time(9)])
    book.save(path)
    assert load(path).summary.minutes == 55
    assert load(path).issues[0].code == "missing_check_out"
    sheet["A2"] = "=1+1"
    book.save(path)
    with pytest.raises(InvalidData):
        load(path)
    with pytest.raises(InvalidData):
        read_rows(b"broken", ".xlsx")
