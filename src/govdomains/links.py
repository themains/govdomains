"""Find candidates in saved pages without assigning affiliation."""

from dataclasses import dataclass
from typing import Literal
from urllib.parse import urljoin, urlsplit

from .core import _extract, validate_date
from .directory import soup_from_html
from .normalize import Address, parse_address


@dataclass(frozen=True)
class OutboundLink:
    """One link occurrence. Scope describes the address, not the operator."""

    source_url: str
    observed_on: str | None
    target_url: str
    hostname: str
    scope: Literal["root", "page"]
    anchor: str
    context: str


def _domain(host: str) -> str:
    return _extract(host).top_domain_under_public_suffix


def _resolve(base: str, href: str) -> tuple[str, Address] | None:
    href = href.strip()
    if not href or "\\" in href or any(ord(c) < 32 for c in href):
        return None
    try:
        url = urljoin(base, href)
        if urlsplit(url).scheme in {"http", "https"}:
            return url, parse_address(url)
    except ValueError:
        return None
    return None


def extract_outbound_links(
    content: str | bytes, *, source_url: str, observed_on: str | None = None
) -> list[OutboundLink]:
    """Extract external HTTP(S) links in document order from saved HTML.

    Args:
        content: Decoded HTML or original response bytes.
        source_url: Absolute URL of the page after redirects.
        observed_on: Capture date in YYYY-MM-DD format, if known.

    Returns:
        One record per eligible anchor, including repeats. Both hosts must
        have a recognized registrable domain. The offline suffix list includes
        private suffixes. Links within the same registrable domain are omitted.

    Raises:
        ValueError: If the source URL or date is invalid.
        ImportError: If the optional collection dependencies are missing.
        ModuleNotFoundError: If the installed HTML parser lacks a dependency.
    """
    validate_date(observed_on)
    source = _domain(parse_address(source_url).hostname)
    source_url = source_url.strip()
    if not source or urlsplit(source_url).scheme not in {"http", "https"}:
        raise ValueError("Provide an absolute source URL with a registrable domain")
    try:
        soup = soup_from_html(content)
    except ModuleNotFoundError as exc:
        if exc.name != "bs4":
            raise
        raise ImportError("Install govdomains[collect] to extract links") from exc
    for tag in soup.select("script,style,template,noscript,iframe,[hidden]"):
        tag.decompose()
    base = soup.select_one("base[href]")
    base_url = _resolve(source_url, str(base["href"])) if base else None
    links = []
    excerpts: dict[int, str] = {}
    for tag in soup.select("a[href]"):
        resolved = _resolve(base_url[0] if base_url else source_url, str(tag["href"]))
        if not resolved:
            continue
        target, (host, page) = resolved
        domain = _domain(host)
        if not domain or domain == source:
            continue
        visible = tag.get_text(" ", strip=True)
        label = (
            visible
            or tag.get("aria-label")
            or tag.get("title")
            or " ".join(str(img["alt"]) for img in tag.select("img[alt]"))
        )
        block = tag.find_parent(["li", "p", "td", "dd", "article", "section", "div"])
        # A directory can put thousands of anchors in one block. Read it once.
        if block and id(block) not in excerpts:
            excerpts[id(block)] = block.get_text(" ", strip=True)[:301]
        context = excerpts.get(id(block), "")
        if len(context) > 300 or not block:
            before, after = tag.previous_sibling, tag.next_sibling
            context = " ".join(
                filter(
                    None,
                    [
                        before.get_text(" ", strip=True)[-90:] if before else "",
                        visible[:120],
                        after.get_text(" ", strip=True)[:88] if after else "",
                    ],
                )
            )
        links.append(
            OutboundLink(
                source_url=source_url,
                observed_on=observed_on,
                target_url=target,
                hostname=host,
                scope="page" if page else "root",
                anchor=str(label).strip()[:180],
                context=context,
            )
        )
    return links
