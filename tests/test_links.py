import pytest

from govdomains import OutboundLink, extract_outbound_links

SOURCE = "https://county.gov/contacts"


def extract(html):
    return extract_outbound_links(html, source_url=SOURCE)


def test_occurrences_scope_and_context():
    html = b"""
    <p>Health department: <a href="//www.agency.org"><b>Contact</b> us</a></p>
    <a href="https://www.agency.org/?q=1">Search</a>
    <a href="https://www.agency.org/#contact">Jump</a>
    <a href="//www.agency.org">Again</a>
    """
    links = extract_outbound_links(html, source_url=SOURCE, observed_on="2020-04-19")
    assert links[0] == OutboundLink(
        SOURCE,
        "2020-04-19",
        "https://www.agency.org",
        "www.agency.org",
        "root",
        "Contact us",
        "Health department: Contact us",
    )
    assert [link.scope for link in links] == ["root", "page", "page", "root"]
    assert links[-1].anchor == "Again"


def test_reject_invalid_and_same_site_links():
    html = "".join(
        f'<a href="{url}">bad</a>'
        for url in [
            "",
            "/help",
            "https://dept.county.gov",
            "mailto:a@example.org",
            "tel:123",
            "javascript:void(0)",
            "https://user:pass@host.org",
            "https://bad.org:invalid",
            "https://[oops",
            "https://127.0.0.1",
            "https://host.invalid",
            "//host.org/a b",
            "https://host.org\\path",
            "https://bad\nhost.org",
        ]
    )
    assert extract(html) == []


def test_external_base_and_private_suffix():
    links = extract_outbound_links(
        '<base href="https://b.github.io/dir/"><base href="https://ignored.net/">'
        '<a href="../docs"><img alt="Minutes"></a><a href="//a.github.io">same</a>',
        source_url="https://a.github.io/",
    )
    assert len(links) == 1
    assert links[0].target_url == "https://b.github.io/docs"
    assert links[0].anchor == "Minutes"
    assert links[0].scope == "page"


def test_malformed_base_and_form_links():
    html = """
    <base href="https://[broken">
    <div hidden><a href="//hidden.org"></a></div>
    <template><a href="//template.org"></a></template>
    <form action="https://login.org">
    <a href="//bücher.de" aria-label="Library"></a></form>
    """
    (link,) = extract(html)
    assert link.hostname == "xn--bcher-kva.de"
    assert link.anchor == "Library"


def test_context_in_long_block():
    (link,) = extract(
        "<div>" + "x" * 500 + 'Office: <a href="//office.org">Call</a> today</div>'
    )
    assert len(link.context) <= 300
    assert link.context.endswith("Office: Call today")


@pytest.mark.parametrize(
    "source", ["county.gov", "//county.gov", "https://foo.invalid"]
)
def test_source_must_be_absolute(source):
    with pytest.raises(ValueError, match="absolute source URL"):
        extract_outbound_links("", source_url=source)


def test_invalid_date():
    with pytest.raises(ValueError, match="YYYY-MM-DD"):
        extract_outbound_links("", source_url=SOURCE, observed_on="20200102")


def test_directory_labels_next_to_url_anchors():
    links = extract(
        'City Council: <a href="https://council.org">council.org</a><br>'
        'Police Dept.: <a href="https://police.org">police.org</a><br>'
    )
    assert [r.context for r in links] == [
        "City Council: council.org",
        "Police Dept.: police.org",
    ]
