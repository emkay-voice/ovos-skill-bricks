"""How a brick is described, in English and Danish."""
import pytest

from ovos_skill_bricks import words


@pytest.mark.parametrize("lang, text, wanted", [
    ("en-US", "I need a red two by four brick", {"size": [2, 4], "colors": [4], "categories": [11, 5]}),
    ("en-US", "a dark grey 1x2 plate with a clip", {"size": [1, 2], "colors": [72, 8], "categories": [14, 9], "words": ["clip"]}),
    ("en-US", "a white one by one round tile", {"size": [1, 1], "colors": [15], "categories": [67]}),
    ("da-DK", "jeg mangler en rød to-fire klods", {"size": [2, 4], "colors": [4], "categories": [11, 5]}),
    ("da-DK", "find en mørkegrå 1 gange 2 plade med klips", {"size": [1, 2], "colors": [72, 8], "categories": [14, 9], "words": ["clip"]}),
    ("da-DK", "en gul skråklods to på to", {"size": [2, 2], "colors": [14], "categories": [3]}),
])
def test_describe(lang, text, wanted):
    got = words.describe(text, words.load(lang))
    got.pop("height", None)
    assert got == wanted


def test_dark_red_is_not_red():
    assert words.describe("a dark red brick", words.load("en-US"))["colors"] == [320]


def test_height_is_kept():
    assert words.describe("a 1 x 2 x 5 brick", words.load("en-US"))["height"] == 5


def test_plain_names_in_the_users_words():
    assert words.part_name("Brick 2 x 4", words.load("en-US")) == "a 2 by 4 brick"
    assert words.part_name("Brick 2 x 4", words.load("da-DK")) == "en 2 gange 4 klods"
    assert words.part_name("Plate Special 1 x 2 with Clip", words.load("da-DK")) == "Plate Special 1 x 2 with Clip"


def test_colour_names_and_digits():
    assert words.color_name(4, "Red", words.load("da-DK")) == "rød"
    assert words.color_name(9999, "Any", words.load("da-DK")) == "Any"
    assert words.digits("300121") == "3 0 0 1 2 1"
    assert words.listing(["a", "b", "c"], words.load("da-DK")) == "a, b og c"


def test_unknown_language_falls_back_to_english():
    assert words.load("xx-XX")["and"] == "and"


def test_choices():
    labels = ["Plate 1 x 2", "Plate Special 1 x 2 with Clip", "Plate Special 1 x 2 with Bar Handle"]
    en, da = words.load("en-US"), words.load("da-DK")
    assert words.choice("the second one", labels, en) == 1
    assert words.choice("number three", labels, en) == 2
    assert words.choice("the one with the clip", labels, en) == 1
    assert words.choice("two", labels, en) == 1
    assert words.choice("den sidste", labels, da) == 2
    assert words.choice("den med håndtag", labels, da) == 2
    assert words.choice("ved ikke", labels, da) is None
    assert words.choice("number nine", labels, en) is None


def test_count():
    assert words.count("i need four of those", words.load("en-US")) == 4
    assert words.count("put it on my brick list", words.load("en-US")) == 1
    assert words.count("jeg skal bruge 6 af dem", words.load("da-DK")) == 6


def test_german_names_and_order():
    de = words.load("de-DE")
    assert words.part_name("Brick 2 x 4", de) == "ein 2 mal 4 Stein"
    assert words.part_name("Plate 1 x 2", de) == "eine 1 mal 2 Platte"
    assert words.item("rot", words.part_name("Brick 2 x 4", de, bare=True), de) == "2 mal 4 Stein in rot"
    assert words.describe("ich brauche einen roten zwei mal vier stein", de) == {
        "size": [2, 4], "height": None, "colors": [4], "categories": [11, 5]}
