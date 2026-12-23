"""Shared fixtures. The package is installed (pip install -e .), so it is
imported as ovos_skill_bricks. The catalogue reads tests/data instead of
bricks-data, so no test needs the network."""
import itertools
import json
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

_TMP = tempfile.mkdtemp(prefix="bricks-tests-")
os.environ["XDG_CONFIG_HOME"] = os.path.join(_TMP, "config")
os.environ["XDG_DATA_HOME"] = os.path.join(_TMP, "data")

import pytest  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DATA = Path(__file__).resolve().parent / "data"
#: Emkay's languages (emkay-voice/design's languages.json) have every text. Other
#: languages come one file at a time from OVOS Localize, so they may be partial.
LANGS = ["ca-ES", "da-DK", "de-DE", "en-US", "es-ES", "eu-ES", "fr-FR", "gl-ES", "it-IT", "nb-NO", "nl-NL",
         "pt-BR", "pt-PT", "sv-SE"]
_ids = itertools.count(1)


class Answer:
    def __init__(self, path):
        self.path = path
        self.status_code = 200 if path.exists() else 404

    def raise_for_status(self):
        pass

    def json(self):
        return json.loads(self.path.read_text(encoding="utf-8"))


class Web:
    """Answers bricks-data's addresses from tests/data and remembers what was asked for."""

    def __init__(self):
        self.asked = []
        self.down = False

    def __call__(self, url, timeout=None):
        if self.down:
            raise ConnectionError("offline")
        path = url.split("bricks-data/", 1)[1]
        self.asked.append(path)
        return Answer(DATA / path)


@pytest.fixture
def web():
    return Web()


@pytest.fixture
def catalogue(tmp_path, web):
    from ovos_skill_bricks.catalogue import Catalogue
    return Catalogue(tmp_path, "https://emkay.ai/bricks-data/", get=web)


@pytest.fixture
def skill(tmp_path, web):
    from ovos_utils.fakebus import FakeBus
    from ovos_skill_bricks import BricksSkill
    from ovos_skill_bricks.catalogue import Catalogue
    BricksSkill.__del__ = lambda self: None
    BricksSkill.lang = property(lambda self: getattr(self, "_test_lang", "en-US"),
                                lambda self, value: setattr(self, "_test_lang", value))
    bus = FakeBus()
    bus.sent = []
    original_emit = bus.emit

    def emit(message):
        bus.sent.append(message)
        return original_emit(message)
    bus.emit = emit
    s = BricksSkill(bus=bus, skill_id=f"ovos-skill-bricks.test{next(_ids)}")
    s.catalogue = Catalogue(tmp_path, "https://emkay.ai/bricks-data/", get=web)
    from ovos_skill_bricks.bricklist import BrickList
    s.bricks = BrickList(tmp_path / "list")
    from ovos_skill_bricks.bricklist import MySets
    s.my_sets = MySets(tmp_path / "list")
    s.said, s.shown, s.replies, s.pages = [], [], [], []
    s.speak_dialog = lambda name, data=None, *a, **k: s.said.append((name, data or {}))
    s.get_response = lambda dialog="", *a, **k: (s.said.append((dialog, {})), s.replies.pop(0) if s.replies else None)[1]
    s.ask_yesno = lambda dialog, data=None, *a, **k: (s.said.append((dialog, data or {})), s.replies.pop(0) if s.replies else None)[1]
    s.gui.show_page = lambda name, *a, **k: s.pages.append((name, dict(s.gui.items()) if hasattr(s.gui, "items") else {}))

    def show(image, title, caption=""):
        if image:
            s.shown.append((image, title, caption))
    s._show = show
    yield s
    s.shutdown()


def said(skill, utterance, lang="en-US"):
    """Run the intent that a test names, with what was said, and return the dialogs spoken."""
    from ovos_bus_client.message import Message
    skill.lang = lang
    skill.said.clear()
    return Message("test", {"utterance": utterance, "lang": lang})
