import pytest

import facevault_rag
from evaluate_policies import evaluate


def test_evaluation():
    assert evaluate() == {"hits": 4, "answered": 4, "supported": 4, "abstained": 2, "unsupported": 2}


def test_unavailable(monkeypatch):
    def unavailable(*args, **kwargs):
        raise TimeoutError("sensitive detail")

    monkeypatch.setattr(facevault_rag.HTTPConnection, "request", unavailable)
    with pytest.raises(facevault_rag.PolicyUnavailable, match="unavailable") as exc:
        facevault_rag.ollama_chat([], "fixture")
    assert "sensitive" not in str(exc.value)
