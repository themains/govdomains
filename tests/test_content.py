from unittest.mock import Mock

import pytest

from govdomains import content, score_content


def test_dispatch(monkeypatch):
    scorer = Mock()
    loader = Mock(return_value=scorer)
    monkeypatch.setattr(content, "import_module", loader)
    scorer.score_government.return_value = None
    assert score_content("short") is None
    loader.assert_called_once_with("piedomains.classify.government")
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
    with pytest.raises(ImportError, match="Install piedomains"):
        score_content("page")
    loader.side_effect = ModuleNotFoundError(name="lxml")
    with pytest.raises(ModuleNotFoundError):
        score_content("page")
