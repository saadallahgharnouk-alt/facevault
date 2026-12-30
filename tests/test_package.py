import json
import subprocess
import sys
from zipfile import ZipFile

from package_skill import FILES, SKILL, build


def test_packaged_entrypoint(tmp_path):
    archive = build(tmp_path)
    assert archive.read_bytes() == build(tmp_path).read_bytes()
    with ZipFile(archive) as bundle:
        assert set(bundle.namelist()) == {SKILL.name + "/" + name for name in FILES}
        bundle.extractall(tmp_path)
    folder = tmp_path / SKILL.name
    result = subprocess.run(
        [
            sys.executable,
            "-I",
            "scripts/attendance.py",
            "examples/december.csv",
            "--end",
            "2026-12-31",
            "--output",
            "test.xlsx",
        ],
        check=True,
        capture_output=True,
        cwd=folder,
    )
    assert json.loads(result.stdout)["summary"]["minutes"] == 1935
    assert (folder / "test.xlsx").is_file()
