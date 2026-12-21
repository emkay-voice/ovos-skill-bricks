"""How people talk about bricks, per language: the words in locale/<lang>/words.json.

"A red two by four brick", "en rød to-fire klods", "a dark grey 1x2 plate
with a clip" -> categories, size, name words and colours to look for in the
catalogue. Rebrickable's names are English, so a feature ("klips") is matched
by the English word in its name ("clip").
"""
import json
import re
from pathlib import Path

LOCALE = Path(__file__).resolve().parent / "locale"
NAME = re.compile(r"^(Brick|Plate|Tile) (\d+) x (\d+)$")


def load(lang):
    path = LOCALE / lang / "words.json"
    if not path.exists():
        path = LOCALE / "en-US" / "words.json"
    return json.loads(path.read_text(encoding="utf-8"))


def _phrases(entries):
    """(phrase, entry), longest phrase first – so "dark red" wins over "red"."""
    pairs = [(w.lower(), e) for e in entries for w in e["words"]]
    return sorted(pairs, key=lambda p: -len(p[0]))


def _take(text, phrase):
    """Remove a whole-word phrase from text; returns (found, rest)."""
    pattern = r"(?<!\w)" + re.escape(phrase) + r"(?!\w)"
    rest, n = re.subn(pattern, " ", text)
    return bool(n), rest


def describe(text, words):
    """What to look for, from what was said."""
    text = " " + text.lower() + " "
    for word, value in sorted(words["numbers"].items(), key=lambda kv: -len(kv[0])):
        text = re.sub(r"(?<!\w)" + re.escape(word) + r"(?!\w)", str(value), text)
    wanted = {}

    by = "|".join(re.escape(b) for b in sorted(words["by"], key=len, reverse=True))
    m = re.search(rf"(\d+)\s*(?:{by})\s*(\d+)(?:\s*(?:{by})\s*(\d+))?", text)
    if m:
        wanted["size"] = [int(m.group(1)), int(m.group(2))]
        wanted["height"] = int(m.group(3)) if m.group(3) else None
        text = text[:m.start()] + " " + text[m.end():]

    colors = []
    for phrase, entry in _phrases(words["colors"]):
        found, text = _take(text, phrase)
        if found and not colors:
            colors = entry["ids"]
    if colors:
        wanted["colors"] = colors

    for phrase, entry in _phrases(words["kinds"]):
        found, text = _take(text, phrase)
        if found:
            wanted["categories"] = entry["categories"]
            break

    names = []
    for phrase, entry in _phrases(words["features"]):
        found, text = _take(text, phrase)
        if found and entry["name"] not in names:
            names.append(entry["name"])
    if names:
        wanted["words"] = names
    return wanted


def part_name(name, words, bare=False):
    """A plain brick, plate or tile in the user's words ("en 2 gange 4 klods"), else Rebrickable's English name."""
    m = NAME.match(name)
    if not m:
        return name
    key = m.group(1).lower()
    kind = words["names"].get(key, m.group(1))
    template = words["plain_bare" if bare else "plain"]
    if isinstance(template, dict):                  # languages where "a" depends on the word: ein Stein, eine Platte
        template = template[key]
    return template.format(a=m.group(2), b=m.group(3), kind=kind)


def item(colour, name, words):
    """A brick in a colour, in the language's order: "red 2 by 4 brick", "2 mal 4 Stein in Rot"."""
    return words["item"].format(colour=colour, name=name)


def color_name(color_id, rebrickable_name, words):
    for entry in words["colors"]:
        if color_id in entry["ids"]:
            return entry["words"][0]
    return rebrickable_name


def digits(number):
    """Say a part or element number digit by digit: '300121' -> '3 0 0 1 2 1'."""
    return " ".join(str(number))


def listing(items, words):
    items = list(items)
    if len(items) < 2:
        return "".join(items)
    return ", ".join(items[:-1]) + f" {words['and']} " + items[-1]


def count(text, words, default=1):
    """How many: "four of those", "fire af dem", "4" -> 4."""
    text = " " + (text or "").lower() + " "
    m = re.search(r"\d+", text)
    if m:
        return int(m.group(0))
    for word, value in sorted(words["numbers"].items(), key=lambda kv: -len(kv[0])):
        if re.search(r"(?<!\w)" + re.escape(word) + r"(?!\w)", text):
            return value
    return default


def choice(answer, labels, words):
    """Which of the choices on the screen was meant: "two", "the second", "nummer to",
    or words from its name ("the one with the clip"). Returns its index, or None."""
    text = " " + (answer or "").lower() + " "
    for phrase, n in sorted(words["ordinals"].items(), key=lambda kv: -len(kv[0])):
        if re.search(r"(?<!\w)" + re.escape(phrase) + r"(?!\w)", text):
            return len(labels) - 1 if n == -1 else (n - 1 if n <= len(labels) else None)
    features = {e["name"] for p, e in _phrases(words["features"]) if _take(text, p)[0]}
    if features:                                     # "the one with the clip": not the number one
        hits = [i for i, label in enumerate(labels) if any(f in label.lower() for f in features)]
        if len(hits) == 1:
            return hits[0]
    n = count(answer, words, default=None)
    if n is not None and 1 <= n <= len(labels):
        return n - 1
    return None


def negated(text, words):
    """Does the sentence say no – "ich habe Set 31062 nicht mehr", "I don't have set 31062"?"""
    text = " " + (text or "").lower() + " "
    return any(re.search(r"(?<!\w)" + re.escape(n) + r"(?!\w)", text) for n in words["negations"])
