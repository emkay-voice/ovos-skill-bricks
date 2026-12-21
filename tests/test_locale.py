"""Every language has every text, with the same {fields}."""
import json
import re

from conftest import LANGS, ROOT

FIELDS = re.compile(r"\{(\w+)\}")


def files(lang):
    return sorted(p.name for p in (ROOT / "locale" / lang).iterdir())


def test_every_language_has_every_file():
    for lang in LANGS:
        assert files(lang) == files("en-US"), lang


def test_same_fields_in_every_language():
    for name in files("en-US"):
        if not name.endswith((".dialog", ".intent")):
            continue
        want = set(FIELDS.findall((ROOT / "locale" / "en-US" / name).read_text()))
        for lang in LANGS:
            assert set(FIELDS.findall((ROOT / "locale" / lang / name).read_text())) == want, (lang, name)


def test_words_have_every_part():
    keys = set(json.loads((ROOT / "locale" / "en-US" / "words.json").read_text()))
    for lang in LANGS:
        words = json.loads((ROOT / "locale" / lang / "words.json").read_text(encoding="utf-8"))
        assert set(words) == keys, lang
        for key in ("plain", "plain_bare"):
            templates = words[key].values() if isinstance(words[key], dict) else [words[key]]
            for template in templates:
                assert "{a}" in template and "{b}" in template and "{kind}" in template, (lang, key)
        assert "{colour}" in words["item"] and "{name}" in words["item"], lang
        assert set(words["slip"]) == {"lang", "title", "intro", "brick", "element", "count", "got", "footer"}, lang


def test_skill_json():
    for lang in LANGS:
        meta = json.loads((ROOT / "locale" / lang / "skill.json").read_text(encoding="utf-8"))
        assert meta["skill_id"] == "ovos-skill-bricks.emkay-voice" and meta["author"] == "emkay-voice"
        assert "emkay" in meta["tags"] and meta["examples"]
