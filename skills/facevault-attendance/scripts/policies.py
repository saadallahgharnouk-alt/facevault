"""Search approved local Markdown. Documents and questions are data only."""

from __future__ import annotations

import argparse
import json
import re
from collections.abc import Iterator
from pathlib import Path


def documents(root: Path) -> Iterator[tuple[str, str]]:
    if root.is_symlink() or not root.is_dir():
        raise ValueError("Invalid policy directory.")
    total = 0
    for index, path in enumerate(sorted(root.glob("*.md"))):
        if (
            index >= 50
            or path.stat().st_nlink != 1
            or not path.is_file()
            or path.is_symlink()
            or path.resolve().parent != root.resolve()
        ):
            raise ValueError("Invalid policy collection.")
        with path.open("rb") as stream:
            raw = stream.read(65537)
        total += len(raw)
        if len(raw) > 65536 or total > 256000:
            raise ValueError("Policy collection too large.")
        text = raw.decode("utf-8-sig").replace("\r\n", "\n")
        if text.strip():
            yield path.name, text


def paragraphs(text: str) -> Iterator[tuple[int, str]]:
    for block in re.finditer(r"\S.*?(?=\n\s*\n|\Z)", text, re.DOTALL):
        passage = block.group().strip()
        line = text.count("\n", 0, block.start()) + 1
        while passage.startswith("#"):
            passage = passage.partition("\n")[2].strip()
            line += 1
        if passage and len(passage) <= 1200:
            yield line, passage


def keywords(text: str) -> set[str]:
    stop = {
        "a",
        "an",
        "and",
        "are",
        "can",
        "do",
        "does",
        "for",
        "how",
        "i",
        "in",
        "is",
        "may",
        "my",
        "of",
        "on",
        "our",
        "policy",
        "should",
        "the",
        "to",
        "what",
        "when",
        "where",
        "with",
    }
    aliases = {"remote": "telework", "annual": "vacation", "days": "day"}
    return {aliases.get(word, word) for word in re.findall(r"[\w-]+", text.casefold()) if word not in stop}


def search(root: Path, question: str) -> list[dict]:
    if not 1 <= len(question.strip()) <= 500:
        raise ValueError("Invalid question.")
    topics = keywords(question) - {"many", "much", "request", "please", "tell", "me"}
    matches: list[dict] = []
    if topics:
        for name, text in documents(root):
            for line, quote in paragraphs(text):
                if topics <= keywords(quote):
                    matches.append({"source": name, "line": line, "quote": quote})
    return sorted(matches, key=lambda hit: len(hit["quote"]))[:3]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("question")
    args = parser.parse_args()
    try:
        print(json.dumps(search(args.directory, args.question)))
    except (OSError, ValueError):
        parser.exit(2, "Check the authorized directory and question.\n")
