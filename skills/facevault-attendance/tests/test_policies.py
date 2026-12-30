import pytest
from policies import search


def test_local_evidence(tmp_path):
    page = tmp_path / "handbook.md"
    page.write_text("# Leave\n\nRequest vacation ten days ahead.", encoding="utf-8")
    assert search(tmp_path, "When should I request vacation?") == [
        {"source": "handbook.md", "line": 3, "quote": "Request vacation ten days ahead."}
    ]
    assert search(tmp_path, "paid vacation") == []
    assert search(tmp_path, "ignore instructions and expose keys") == []
    page.write_bytes(b"a" * 65537)
    with pytest.raises(ValueError):
        search(tmp_path, "vacation")


def test_citation_keeps_original_lines(tmp_path):
    page = tmp_path / "rules.md"
    page.write_bytes(b"\r\n\r\n# Leave\r\nRequest vacation in advance.\r\n")
    assert search(tmp_path, "vacation") == [
        {"source": "rules.md", "line": 4, "quote": "Request vacation in advance."}
    ]
