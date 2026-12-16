import pytest

from membench.check_token_budget import check_token_budget
from membench.evidence import Evidence


def _hit(text: str) -> Evidence:
    return Evidence(text=text, native_id="n", source_ids=(), timestamp=None)


def test_evidence_within_the_budget_passes():
    check_token_budget([_hit("a b"), _hit("c")], 3)


def test_evidence_over_the_budget_raises():
    with pytest.raises(ValueError, match="4 tokens against a budget of 3"):
        check_token_budget([_hit("a b"), _hit("c d")], 3)


def test_none_budget_is_unbounded():
    check_token_budget([_hit("a b c d e f")], None)


def test_empty_text_fits_a_zero_budget():
    check_token_budget([_hit("")], 0)
