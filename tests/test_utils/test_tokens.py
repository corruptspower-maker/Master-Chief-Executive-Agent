"""Tests for src.utils.tokens — token counting and budget utilities."""

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from pydantic import ValidationError

from src.utils.tokens import TokenBudget, calculate_remaining, count_tokens, truncate_to_tokens

# ---------------------------------------------------------------------------
# count_tokens
# ---------------------------------------------------------------------------


def test_count_tokens_empty() -> None:
    """Empty string returns 0 tokens."""
    assert count_tokens("") == 0


def test_count_tokens_short() -> None:
    """A 4-character string returns at least 1 token."""
    assert count_tokens("abcd") >= 1


@given(text=st.text(min_size=1, max_size=1000))
@settings(max_examples=50)
def test_count_tokens_positive(text: str) -> None:
    """count_tokens is always >= 1 for non-empty strings."""
    assert count_tokens(text) >= 1


def test_count_tokens_proportional() -> None:
    """Longer text should produce more tokens."""
    short = count_tokens("hello")
    long = count_tokens("hello " * 100)
    assert long > short


# ---------------------------------------------------------------------------
# truncate_to_tokens
# ---------------------------------------------------------------------------


def test_truncate_zero() -> None:
    """Truncating to 0 tokens returns empty string."""
    assert truncate_to_tokens("hello world", 0) == ""


def test_truncate_large_limit() -> None:
    """Truncating with a large limit returns the full string."""
    text = "short"
    assert truncate_to_tokens(text, 10000) == text


def test_truncate_negative_raises() -> None:
    """Negative max_tokens raises ValueError."""
    with pytest.raises(ValueError, match="max_tokens"):
        truncate_to_tokens("hello", -1)


@given(text=st.text(max_size=500), max_tokens=st.integers(min_value=0, max_value=200))
@settings(max_examples=50)
def test_truncate_respects_limit(text: str, max_tokens: int) -> None:
    """Truncated result must not exceed the token limit."""
    result = truncate_to_tokens(text, max_tokens)
    assert count_tokens(result) <= max_tokens or len(result) == 0


def test_truncate_empty_text() -> None:
    """Truncating an empty string returns an empty string."""
    assert truncate_to_tokens("", 100) == ""


# ---------------------------------------------------------------------------
# TokenBudget
# ---------------------------------------------------------------------------


def test_token_budget_valid() -> None:
    """A valid TokenBudget can be constructed."""
    budget = TokenBudget(total=32768, system_prompt=8000, memory_context=8000, conversation=16000)
    assert budget.total == 32768


def test_token_budget_zero_total_invalid() -> None:
    """Total must be > 0."""
    with pytest.raises(ValidationError):
        TokenBudget(total=0, system_prompt=0, memory_context=0, conversation=0)


def test_token_budget_negative_section_invalid() -> None:
    """Sections must be >= 0."""
    with pytest.raises(ValidationError):
        TokenBudget(total=1000, system_prompt=-1, memory_context=0, conversation=0)


# ---------------------------------------------------------------------------
# calculate_remaining
# ---------------------------------------------------------------------------


def test_calculate_remaining_no_usage() -> None:
    """With zero usage, remaining equals budget sections."""
    budget = TokenBudget(total=32768, system_prompt=8000, memory_context=8000, conversation=16000)
    remaining = calculate_remaining(budget, {})
    assert remaining["system_prompt"] == 8000
    assert remaining["memory_context"] == 8000
    assert remaining["conversation"] == 16000


def test_calculate_remaining_partial_usage() -> None:
    """Used tokens reduce the remaining count."""
    budget = TokenBudget(total=32768, system_prompt=8000, memory_context=8000, conversation=16000)
    remaining = calculate_remaining(budget, {"system_prompt": 3000, "conversation": 5000})
    assert remaining["system_prompt"] == 5000
    assert remaining["conversation"] == 11000
    assert remaining["memory_context"] == 8000


def test_calculate_remaining_overflow_clamped() -> None:
    """Overuse clamps remaining to 0, not negative."""
    budget = TokenBudget(total=1000, system_prompt=100, memory_context=100, conversation=100)
    remaining = calculate_remaining(budget, {"system_prompt": 500})
    assert remaining["system_prompt"] == 0


def test_calculate_remaining_unknown_key_ignored() -> None:
    """Unknown section keys in used dict are silently ignored."""
    budget = TokenBudget(total=1000, system_prompt=100, memory_context=100, conversation=100)
    remaining = calculate_remaining(budget, {"unknown_section": 50})
    assert "unknown_section" not in remaining
