"""What Bricks says and shows."""
from conftest import said


def names(skill):
    return [name for name, _ in skill.said]


def test_find_a_red_two_by_four(skill):
    skill.handle_find(said(skill, "I need a red two by four brick"))
    name, data = skill.said[0]
    assert name == "found"
    assert data["name"] == "a 2 by 4 brick" and data["colour"] == "red" and data["element"] == "3 0 0 1 2 1"
    assert skill.shown == [("https://img/3001-red.jpg", "Brick 2 x 4", "red · 300121 · Pick a Brick: 300121")]


def test_find_in_danish(skill):
    skill.handle_find(said(skill, "jeg mangler en rød to-fire klods", "da-DK"))
    name, data = skill.said[0]
    assert name == "found" and data["name"] == "en 2 gange 4 klods" and data["colour"] == "rød"


def test_find_without_colour_gives_the_usual_one_and_the_newest_element(skill):
    skill.handle_find(said(skill, "find a two by four brick"))
    name, data = skill.said[0]
    assert name == "found_any_colour" and data["colour"] == "white" and data["element"] == "4 6 1 3 9 6 1"


def test_a_colour_it_does_not_come_in(skill):
    skill.handle_find(said(skill, "I need a dark grey two by four brick"))
    name, data = skill.said[0]
    assert name == "not_in_colour" and data["colour"] == "dark grey"
    assert "white" in data["others"] and "red" in data["others"]


def test_nothing_to_go_on(skill):
    skill.handle_find(said(skill, "find a lovely thing"))
    assert names(skill) == ["describe"]


def test_part_number(skill):
    skill.handle_part(said(skill, "what is part 3001"))
    name, data = skill.said[0]
    assert name == "part" and data["colours"] == 3 and data["sets"] == 3


def test_part_number_said_digit_by_digit(skill):
    skill.handle_part(said(skill, "what is part 3 0 0 1"))
    assert names(skill) == ["part"]


def test_unknown_part(skill):
    skill.handle_part(said(skill, "what is part 123456"))
    assert names(skill) == ["part_unknown"]


def test_element(skill):
    skill.handle_element(said(skill, "what is element 300121"))
    name, data = skill.said[0]
    assert name == "element" and data["colour"] == "red" and data["num"] == "3 0 0 1"


def test_colours(skill):
    skill.handle_colours(said(skill, "which colours does part 3001 come in"))
    name, data = skill.said[0]
    assert name == "colours" and data["count"] == 3 and data["top"].startswith("white, red")


def test_sets_with_the_part(skill):
    skill.handle_sets_with(said(skill, "which sets have part 3001"))
    name, data = skill.said[0]
    assert name == "sets_with" and data["count"] == 3
    assert data["examples"] == "Big Box, NASA Apollo 11 Lunar Lander and Small Box"


def test_set(skill):
    skill.handle_set(said(skill, "how many parts are in set 10266"))
    name, data = skill.said[0]
    assert name == "set" and data["parts"] == 1087 and data["year"] == 2019


def test_offline(skill, web):
    web.down = True
    skill.handle_part(said(skill, "what is part 3001"))
    assert names(skill) == ["offline"]


import json
import pytest
from conftest import LANGS, ROOT


@pytest.mark.parametrize("lang", LANGS)
def test_a_red_two_by_four_in_every_language(skill, lang):
    """Each language's first example is "I need a red two by four brick" in that language."""
    example = json.loads((ROOT / "locale" / lang / "skill.json").read_text(encoding="utf-8"))["examples"][0]
    skill.handle_find(said(skill, example, lang))
    name, data = skill.said[0]
    assert name == "found", (lang, example, skill.said)
    assert data["element"] == "3 0 0 1 2 1"
