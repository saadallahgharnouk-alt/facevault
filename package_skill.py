"""Build an allowlisted, reproducible, text-only Agent Skills archive."""

import ast
import re
from pathlib import Path
from zipfile import ZipFile, ZipInfo

import yaml

ROOT = Path(__file__).resolve().parent
SKILL = ROOT / "skills" / "facevault-attendance"
FILES = (
    "README.md",
    "SKILL.md",
    "requirements.txt",
    "references/schema.md",
    "examples/december.csv",
    "scripts/attendance.py",
    "scripts/policies.py",
    "tests/test_analysis.py",
    "tests/test_reports.py",
    "tests/test_policies.py",
)


def build(dest: Path) -> Path:
    dest.mkdir(exist_ok=True, parents=True)
    archive = dest / (SKILL.name + ".zip")
    contents = {}
    for name in FILES:
        path = SKILL / name
        if path.resolve() != path.absolute() or not path.is_file():
            raise ValueError("Unsafe package member")
        content = path.read_text(encoding="utf-8")
        if name.endswith(".py"):
            ast.parse(content)
        contents[name] = content
    header, frontmatter, body = contents["SKILL.md"].split("---", 2)
    meta = yaml.safe_load(frontmatter)
    if header or meta["name"] != SKILL.name or not 1 <= len(meta["description"]) <= 1024:
        raise ValueError("Invalid skill metadata")
    for link in re.findall(r"\]\(([^)]+)\)", body):
        if link not in FILES:
            raise ValueError("Missing reference")
    with ZipFile(archive, "w") as bundle:
        for name, content in sorted(contents.items()):
            entry = ZipInfo(SKILL.name + "/" + name)
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            bundle.writestr(entry, content.encode("utf-8"))
    if archive.stat().st_size > 5_000_000:
        raise ValueError("Package too large")
    return archive


if __name__ == "__main__":
    print(build(ROOT / "dist"))
