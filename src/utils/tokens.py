"""Token counting and budget management utilities."""

from pydantic import BaseModel, Field


class TokenBudget(BaseModel):
    """Represents a token budget split across logical sections.

    Attributes:
        total: Total token capacity of the context window.
        system_prompt: Tokens reserved for the system prompt.
        memory_context: Tokens reserved for injected memory.
        conversation: Tokens reserved for conversation history.
    """

    total: int = Field(gt=0)
    system_prompt: int = Field(ge=0)
    memory_context: int = Field(ge=0)
    conversation: int = Field(ge=0)


_CHARS_PER_TOKEN: int = 4


def count_tokens(text: str) -> int:
    """Estimate the number of tokens in *text*.

    Uses a simple approximation of 4 characters per token.

    Args:
        text: Input string to measure.

    Returns:
        Estimated token count (always >= 1 for non-empty strings).
    """
    if not text:
        return 0
    return max(1, len(text) // _CHARS_PER_TOKEN)


def truncate_to_tokens(text: str, max_tokens: int) -> str:
    """Truncate *text* so that its token estimate does not exceed *max_tokens*.

    Args:
        text: Input string to truncate.
        max_tokens: Maximum allowed token count.

    Returns:
        Possibly-truncated string whose estimated token count <= max_tokens.

    Raises:
        ValueError: If max_tokens is negative.
    """
    if max_tokens < 0:
        raise ValueError(f"max_tokens must be >= 0, got {max_tokens}")
    if max_tokens == 0:
        return ""
    max_chars = max_tokens * _CHARS_PER_TOKEN
    return text[:max_chars]


def calculate_remaining(
    budget: TokenBudget,
    used: dict[str, int],
) -> dict[str, int]:
    """Compute how many tokens remain in each budget section.

    Args:
        budget: The configured token budget.
        used: Mapping of section name to tokens already consumed.
            Known sections: ``system_prompt``, ``memory_context``,
            ``conversation``. Unknown keys are silently ignored.

    Returns:
        Dict mapping section name to remaining token count (clamped to 0).
    """
    sections = {
        "system_prompt": budget.system_prompt,
        "memory_context": budget.memory_context,
        "conversation": budget.conversation,
    }
    return {
        section: max(0, capacity - used.get(section, 0))
        for section, capacity in sections.items()
    }
