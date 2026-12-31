"""Government hostname inference and evidence collection."""

from importlib.metadata import version

from .bundled import bundled_sources, load_bundled
from .content import ContentScore, score_content
from .core import Classifier, Evidence, Result, Rule, load_rules
from .links import OutboundLink, extract_outbound_links
from .normalize import normalize_hostname
from .snapshot import Snapshot

__all__ = [
    "Classifier",
    "ContentScore",
    "Evidence",
    "OutboundLink",
    "Result",
    "Rule",
    "Snapshot",
    "bundled_sources",
    "extract_outbound_links",
    "load_bundled",
    "load_rules",
    "normalize_hostname",
    "score_content",
]

__version__ = version("govdomains")
