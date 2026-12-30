"""Normalize inputs without contacting DNS or a website.

One function parses an address, so its hostname and its page scope cannot come from
different readings of the same text.

The splitting is standard-library ``urlsplit`` and the host goes through ``idna``.
URL-normalizing libraries rewrite or silently repair addresses; a source list needs
bad entries rejected and counted instead.
"""

import ipaddress
import re
from typing import NamedTuple
from urllib.parse import unquote, urlsplit

import idna

# Only a leading scheme counts: `agency.gov?next=https://...` is a bare hostname.
_HAS_AUTHORITY = re.compile(r"(?:[a-z][a-z0-9+.-]*:)?//", re.IGNORECASE)


class Address(NamedTuple):
    """The host an address names, and whether it names a page on that host."""

    hostname: str
    is_page: bool


def parse_address(value: str) -> Address:
    """Parse a bare name or HTTP(S) URL into its IDNA hostname and page scope.

    A non-root path, query, or fragment makes the address a page. It is never
    treated as evidence about its hosting domain.

    Args:
        value: A hostname or HTTP(S) URL. Surrounding whitespace is ignored.

    Returns:
        The hostname and whether the address names a page on it.

    Raises:
        ValueError: When the address does not name a valid hostname.
    """
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Expected a nonempty hostname or HTTP(S) URL")
    value = value.strip()
    if any(c.isspace() or ord(c) < 32 for c in value) or "\\" in value:
        raise ValueError("Whitespace, controls, and backslashes are not allowed")
    is_url = _HAS_AUTHORITY.match(value) is not None
    parsed = urlsplit(value if is_url else "//" + value)
    if parsed.scheme and parsed.scheme not in {"http", "https"}:
        raise ValueError("Only HTTP(S) URLs are supported")
    if parsed.username is not None or parsed.password is not None:
        raise ValueError("URL credentials are not allowed")
    _ = parsed.port  # urlsplit validates the port only when it is read
    # RFC 3986 3.2.2 lets a URL percent-encode a non-ASCII host as UTF-8.
    host = unquote(parsed.hostname or "", errors="strict").removesuffix(".")
    try:
        ipaddress.ip_address(host)
    except ValueError:
        pass
    else:
        raise ValueError("IP addresses are not hostnames")
    try:
        host = idna.encode(host, uts46=True, std3_rules=True).decode("ascii").lower()
    except idna.IDNAError as exc:
        raise ValueError("Invalid IDNA hostname") from exc
    if len(host) > 253 or not re.search(r"[a-z]", host.rsplit(".", 1)[-1]):
        raise ValueError("Invalid hostname")
    # `host//` counts as the root: in the archived lists, every address written that
    # way is an agency's own front page.
    is_page = bool(parsed.path.strip("/") or parsed.query or parsed.fragment)
    # A rule suffix such as `gov` has one label. In a URL, one label is a typo:
    # `https://http//agency.gov` names the host `http`.
    if "." not in host and (is_url or is_page):
        raise ValueError("A URL must name a full hostname")
    return Address(host, is_page)


def normalize_hostname(value: str) -> str:
    """Return an IDNA hostname from a bare name or HTTP(S) URL.

    URL credentials are rejected, and IP addresses are not domain inputs.
    A path is ignored, never treated as evidence about its hosting domain.
    """
    return parse_address(value).hostname
