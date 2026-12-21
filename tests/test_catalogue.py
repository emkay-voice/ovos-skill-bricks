"""Fetching from bricks-data only what's asked for, and keeping it."""
from ovos_skill_bricks.catalogue import Catalogue, best_color, set_num


def test_part_is_fetched_once_and_kept(catalogue, web, tmp_path):
    assert catalogue.part("3001")["name"] == "Brick 2 x 4"
    assert catalogue.part("3001")["name"] == "Brick 2 x 4"
    assert web.asked.count("parts/3001.json") == 1
    # a new start reads it from the device
    again = Catalogue(tmp_path, "https://emkay.ai/bricks-data/", get=web)
    again.part("3001")
    assert web.asked.count("parts/3001.json") == 1


def test_a_new_build_of_bricks_data_empties_the_cache(catalogue, web, tmp_path):
    catalogue.part("3001")
    (tmp_path / "bricks-data" / "version.json").write_text('{"source": "older"}')
    again = Catalogue(tmp_path, "https://emkay.ai/bricks-data/", get=web)
    again.part("3001")
    assert web.asked.count("parts/3001.json") == 2


def test_offline_uses_what_is_kept(catalogue, web, tmp_path):
    catalogue.part("3001")
    web.down = True
    again = Catalogue(tmp_path, "https://emkay.ai/bricks-data/", get=web)
    assert again.part("3001")["name"] == "Brick 2 x 4"


def test_unknown_things_are_none(catalogue):
    assert catalogue.part("nope") is None
    assert catalogue.element("9999999") is None


def test_element_and_set(catalogue):
    assert catalogue.element("300121") == ("3001", 4)
    assert catalogue.set("10266")["name"] == "NASA Apollo 11 Lunar Lander"
    assert set_num("10266") == "10266-1" and set_num("10266-2") == "10266-2"


def test_find_by_size_kind_and_colour(catalogue):
    assert [h["num"] for h in catalogue.find({"size": [4, 2], "categories": [11, 5]})] == ["3001"]
    assert [h["num"] for h in catalogue.find({"size": [1, 2], "categories": [14, 9], "words": ["clip"]})] == ["63868"]
    assert catalogue.find({"size": [2, 4], "categories": [11], "colors": [1]}) == []


def test_a_tall_brick_comes_after_the_plain_one(catalogue):
    found = [h["num"] for h in catalogue.find({"size": [1, 2], "categories": [11, 5], "height": None})]
    assert found == ["3004", "2453"]


def test_best_colour(catalogue):
    part = catalogue.part("3001")
    assert best_color(part)["id"] == 15                 # in the most sets
    assert best_color(part, [1, 4])["id"] == 1          # the one asked for first
    assert best_color(part, [72]) is None
