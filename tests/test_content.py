from unittest.mock import Mock

import pytest

from govdomains import content, score_content


def test_dispatch(monkeypatch):
    scorer = Mock()
    loader = Mock(return_value=scorer)
    monkeypatch.setattr(content, "import_module", loader)
    scorer.score_government.return_value = None
    assert score_content("short") is None
    loader.assert_called_once_with("piedomains")
    scorer.score_government.assert_called_once_with("short", model="us")
    page = b"<p>City</p>"
    assert (
        score_content(page, model="international")
        is scorer.score_government_html.return_value
    )
    scorer.score_government_html.assert_called_once_with(page, model="international")
    with pytest.raises(TypeError):
        score_content(None)


def test_optional_dependency(monkeypatch):
    loader = Mock(side_effect=ModuleNotFoundError(name="piedomains"))
    monkeypatch.setattr(content, "import_module", loader)
    with pytest.raises(ImportError, match="govdomains"):
        score_content("page")
    loader.side_effect = ModuleNotFoundError(name="lxml")
    with pytest.raises(ModuleNotFoundError):
        score_content("page")


def test_older_piedomains(monkeypatch):
    monkeypatch.setattr(content, "import_module", Mock(return_value=object()))
    with pytest.raises(ImportError, match="govdomains\\[content\\]"):
        score_content("page")


def test_installed_piedomains():
    piedomains = pytest.importorskip("piedomains")
    text = (
        "City of Example official website. City council meetings and agendas. "
        "Contact your mayor, clerk or city manager. Review the public hearings "
        "calendar and the annual budget. Apply for building permits and pay "
        "your water bill online. City departments include public works, parks, "
        "recreation, planning, police, fire and community development. "
        "Find election dates and voter registration information at city hall."
    )
    for model in ("us", "international"):
        expected = piedomains.score_government(text, model=model)
        assert expected is not None
        assert score_content(text, model=model) == expected
        page = f"<html><body><p>{text}</p></body></html>".encode()
        assert score_content(page, model=model) == expected
    assert score_content(b"") is None
