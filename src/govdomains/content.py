"""Independent scoring of captured page content using piedomains."""

from importlib import import_module
from typing import Literal, TypedDict


class ContentScore(TypedDict):
    """A model score, the review cutoff and whether the capture meets it."""

    margin: float
    threshold: float
    flag: bool


def score_content(
    page: str | bytes, *, model: Literal["us", "international"] = "us"
) -> ContentScore | None:
    """Score one saved page offline without changing hostname evidence.

    Args:
        page: Extracted text as a string or original HTML as bytes.
        model: Select US or international training data.

    Returns:
        An uncalibrated margin, cutoff and review flag, or None for too
        little usable text.

    Raises:
        ImportError: If the government scorer is unavailable.
        TypeError: If the page is neither text nor bytes.
        ModuleNotFoundError: If a dependency inside piedomains is missing.
    """
    if not isinstance(page, (str, bytes)):
        raise TypeError("Pass extracted text or HTML bytes")
    try:
        scorer = import_module("piedomains.classify.government")
    except ModuleNotFoundError as exc:
        if exc.name not in {
            "piedomains",
            "piedomains.classify",
            "piedomains.classify.government",
        }:
            raise
        raise ImportError(
            "Install piedomains with government scoring as shown in the README"
        ) from exc
    if isinstance(page, bytes):
        return scorer.score_government_html(page, model=model)
    return scorer.score_government(page, model=model)
