"""
Keep LLM prompts inside the provider's per-request token limit.

Every chunk is kept, so evidence ranks and IDs do not change. Only the
longest chunks are shortened, and only when the total does not fit.
"""

import os

from dotenv import load_dotenv

load_dotenv()

# Total characters per prompt, roughly 5,000-6,000 tokens.
# Gemini's per-minute token allowance is large, so nothing needs shortening.
_DEFAULT = "200000" if os.getenv("LLM_PROVIDER", "").lower() == "gemini" else "20000"
MAX_PROMPT_CHARS = int(os.getenv("MAX_PROMPT_CHARS", _DEFAULT))

MARKER = "\n... [shortened to fit the request limit] ...\n"


def _shorten(text: str, limit: int) -> str:
    """Keep the start (signature, docstring) and the end (returns)."""
    keep = max(limit - len(MARKER), 100)

    if len(text) <= keep + len(MARKER):
        return text

    head = keep * 7 // 10
    return text[:head] + MARKER + text[-(keep - head):]


def fit_texts(texts: list[str], budget: int) -> list[str]:
    """Share the budget: short texts stay whole, long ones split the rest."""
    if sum(map(len, texts)) <= budget:
        return texts

    remaining, left, limit = budget, len(texts), 0

    for length in sorted(map(len, texts)):
        limit = remaining // left
        if length > limit:
            break
        remaining -= length
        left -= 1

    print(f"Evidence shortened to about {limit} characters per long chunk.")
    return [_shorten(text, limit) for text in texts]