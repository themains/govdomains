"""Transparent classification from name rules and dated host evidence."""

import json
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import asdict, dataclass, field, replace
from datetime import UTC, date, datetime
from importlib.resources import files

import tldextract

from .normalize import normalize_hostname, parse_address

LABELS = {"government", "not_government", "unknown"}


def validate_date(value: str | None) -> str | None:
    """Validate a nullable ISO calendar date and return it unchanged."""
    if value is not None and (
        not isinstance(value, str) or date.fromisoformat(value).isoformat() != value
    ):
        raise ValueError("Dates must use YYYY-MM-DD")
    return value


@dataclass(frozen=True)
class Rule:
    """A hostname rule with explicit scope, provenance, and optional validity dates."""

    suffix: str
    country: str | None = None
    scope: str = "subtree"
    label: str = "government"
    source: str = "user"
    basis: str = "user_rule"
    valid_from: str | None = None
    valid_to: str | None = None

    def __post_init__(self):
        """Normalize the suffix and validate labels, scope, and date bounds."""
        object.__setattr__(self, "suffix", normalize_hostname(self.suffix))
        if self.scope not in {"exact", "subtree"} or self.label not in LABELS:
            raise ValueError("Invalid rule scope or label")
        validate_date(self.valid_from)
        validate_date(self.valid_to)
        if self.valid_from and self.valid_to and self.valid_from >= self.valid_to:
            raise ValueError("Rule interval must have a start before its exclusive end")

    def matches(self, hostname: str) -> bool:
        """Match a normalized hostname within the declared rule scope."""
        return hostname == self.suffix or (
            self.scope == "subtree" and hostname.endswith("." + self.suffix)
        )


@dataclass(frozen=True)
class Evidence:
    """One source observation about a hostname or a page on that hostname."""

    hostname: str
    source: str
    method: str = "list"
    label: str = "government"
    observed_on: str | None = None
    scope: str = "exact"
    attributes: dict = field(default_factory=dict)

    def __post_init__(self):
        """Validate the observation and normalize its hostname."""
        object.__setattr__(self, "hostname", normalize_hostname(self.hostname))
        if self.label not in LABELS or self.scope not in {"exact", "page"}:
            raise ValueError("Invalid evidence label or scope")
        if not self.source or self.method not in {"list", "crawl", "review", "content"}:
            raise ValueError("Evidence requires a source and a supported method")
        validate_date(self.observed_on)
        json.dumps(self.attributes, allow_nan=False)


@dataclass(frozen=True)
class Result:
    """A classification with supporting evidence, rules, and its evaluation date."""

    hostname: str | None
    label: str
    status: str
    reason: str
    rules: tuple[Rule, ...] = ()
    evidence: tuple[Evidence, ...] = ()
    path_ignored: bool = False
    historical_extrapolation: bool = False
    evaluated_on: str | None = None

    @property
    def methods(self) -> tuple[str, ...]:
        """Return the distinct methods contributing classification signals."""
        return tuple(
            sorted(
                ({"pattern"} if self.rules else set())
                | {
                    e.method
                    for e in self.evidence
                    if e.scope == "exact" and e.label != "unknown"
                }
            )
        )

    def to_dict(self) -> dict:
        """Return a JSON-compatible representation including contributing methods."""
        return {**asdict(self), "methods": list(self.methods)}


def load_rules() -> tuple[Rule, ...]:
    """Load the notebook-derived heuristic rules bundled with the package."""
    data = json.loads(
        files("govdomains").joinpath("data/rules.json").read_text(encoding="utf-8")
    )
    return tuple(Rule(**record) for record in data["rules"])


# Use the packaged suffix list so classification never needs network or disk cache.
_extract = tldextract.TLDExtract(
    suffix_list_urls=(), cache_dir=None, include_psl_private_domains=True
)


def _www_variant(host: str) -> str | None:
    base = host.removeprefix("www.")
    if not base or _extract(base).top_domain_under_public_suffix != base:
        return None
    return base if host != base else "www." + base


class Classifier:
    """Classify offline. List evidence applies to exact hosts by default.

    ``as_of`` filters evidence observations, not ownership intervals. Undated
    rules are excluded from historical queries unless explicitly opted in.
    """

    def __init__(
        self, evidence: Iterable[Evidence] = (), *, rules: Iterable[Rule] | None = None
    ):
        """Index observations and use default rules unless others are supplied."""
        self.rules = tuple(load_rules() if rules is None else rules)
        self._evidence: dict[str, list[Evidence]] = defaultdict(list)
        for item in evidence:
            self._evidence[item.hostname].append(item)

    def classify_one(
        self,
        value: str,
        *,
        as_of: str | None = None,
        allow_undated_rules: bool = False,
        match_www: bool = False,
    ) -> Result:
        """Infer affiliation for one hostname or URL from eligible signals.

        With match_www, an unresolved host can use a positive list entry for
        the registered domain or its www host. Direct decisions take priority.
        """
        validate_date(as_of)
        cutoff = as_of or datetime.now(UTC).date().isoformat()
        try:
            host, path_ignored = parse_address(value)
        except (ValueError, TypeError):
            return Result(None, "unknown", "error", "invalid_input")
        matches = [
            r
            for r in self.rules
            if r.matches(host)
            and (
                (not as_of or r.valid_from is not None or allow_undated_rules)
                and (r.valid_from is None or r.valid_from <= cutoff)
                and (r.valid_to is None or cutoff < r.valid_to)
            )
        ]
        if matches:
            longest = max(len(r.suffix.split(".")) for r in matches)
            matches = [r for r in matches if len(r.suffix.split(".")) == longest]
        evidence = self._eligible(host, as_of, cutoff)
        labels = {r.label for r in matches} | {
            e.label for e in evidence if e.scope == "exact"
        }
        labels.discard("unknown")
        via_www = False
        if match_www and not labels and (other := _www_variant(host)):
            alternate = tuple(
                e for e in self._eligible(other, as_of, cutoff) if e.scope == "exact"
            )
            if any(
                e.method == "list" and e.label == "government" for e in alternate
            ) and not any(e.label == "not_government" for e in alternate):
                evidence += tuple(
                    e
                    for e in alternate
                    if e.method == "list" and e.label == "government"
                )
                labels.add("government")
                via_www = True
        conflict = len(labels) > 1
        label = next(iter(labels)) if len(labels) == 1 else "unknown"
        return Result(
            host,
            label,
            "ok",
            (
                "conflicting_evidence"
                if conflict
                else "www_variant"
                if via_www
                else "matched"
                if labels
                else "no_signal"
            ),
            tuple(matches),
            evidence,
            path_ignored,
            bool(as_of and any(r.valid_from is None for r in matches)),
            cutoff,
        )

    def _eligible(
        self, host: str, as_of: str | None, cutoff: str
    ) -> tuple[Evidence, ...]:
        evidence = tuple(
            e
            for e in self._evidence.get(host, ())
            if (
                (not as_of and e.observed_on is None)
                or (e.observed_on is not None and e.observed_on <= cutoff)
            )
        )
        if as_of:
            evidence = tuple(
                (
                    replace(
                        e,
                        attributes={
                            k: v for k, v in e.attributes.items() if k != "last_capture"
                        },
                    )
                    if e.method == "crawl"
                    and e.attributes.get("last_capture", "")[:8]
                    > as_of.replace("-", "")
                    else e
                )
                for e in evidence
            )
        return evidence

    def classify(self, values: Iterable[str], **kwargs) -> list[Result]:
        """Classify an iterable of hostnames using the same date and rule options."""
        if isinstance(values, str):
            raise TypeError("Pass an iterable of hostnames, or use classify_one")
        return [self.classify_one(value, **kwargs) for value in values]
