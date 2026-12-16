"""Check that an adapter's evidence fits the token budget it was given."""

from collections.abc import Sequence

from membench.count_tokens import count_tokens
from membench.evidence import Evidence


def check_token_budget(evidence: Sequence[Evidence], token_budget: int | None) -> None:
    """Raise `ValueError` if the evidence costs more than `token_budget`.

    The cost is the harness's `count_tokens` summed over the returned texts,
    which is how the adapter contract defines the budget. None means
    unbounded and always passes. This catches an adapter that ignored the
    budget; it cannot tell a prefix from a repacked ranking, because the full
    ranking is not visible to the harness.

    Args:
        evidence: What the adapter returned.
        token_budget: The budget the adapter was asked to honour.

    Raises:
        ValueError: The summed token count exceeds the budget.
    """
    if token_budget is None:
        return
    spent = sum(count_tokens(hit.text) for hit in evidence)
    if spent > token_budget:
        raise ValueError(f"adapter returned {spent} tokens against a budget of {token_budget}")
