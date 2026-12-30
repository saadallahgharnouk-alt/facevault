"""Measure top-one retrieval, answer fragments and unsupported-question abstention."""

import json
from pathlib import Path

from facevault_rag import NO_EVIDENCE, build_index, policy_answer, retrieve


def evaluate():
    index = build_index()
    cases = json.loads(Path(__file__).with_name("evaluation.json").read_text(encoding="utf-8"))
    hits = answered = supported = abstained = 0
    for question, source, fragment in cases:
        matches = retrieve(index, question)
        result = policy_answer(index, question)
        if source:
            supported += 1
            hits += int(bool(matches) and matches[0][0].metadata["source"] == source)
            answered += int(
                fragment in result["answer"]
                and bool(result["sources"])
                and result["sources"][0]["source"] == source
            )
        else:
            abstained += int(result["answer"] == NO_EVIDENCE and not result["sources"])
    return {
        "hits": hits,
        "answered": answered,
        "supported": supported,
        "abstained": abstained,
        "unsupported": len(cases) - supported,
    }


if __name__ == "__main__":
    print(json.dumps(evaluate()))
