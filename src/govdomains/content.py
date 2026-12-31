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
    install = "Install govdomains[content] to enable government page scoring"
    try:
        scorer = import_module("piedomains")
    except ModuleNotFoundError as exc:
        if exc.name != "piedomains":
            raise
        raise ImportError(install) from exc
    try:
        predict = (
            scorer.score_government_html
            if isinstance(page, bytes)
            else scorer.score_government
        )
    except AttributeError as exc:
        raise ImportError(install) from exc
    return predict(page, model=model)
