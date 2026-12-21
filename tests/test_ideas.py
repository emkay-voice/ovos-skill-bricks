"""What can I build with my sets?"""
from ovos_skill_bricks import ideas

from conftest import said


def names(skill):
    return [name for name, _ in skill.said]


def test_ideas_from_my_sets(catalogue):
    found = ideas.ideas(catalogue, ["6000"])
    assert [f["num"] for f in found][:1] == ["7000-1"] or [f["num"] for f in found][:1] == ["10266-1"]
    lander = next(f for f in found if f["num"] == "10266-1")
    # needs 3001 red ×3 (have), 3001 white ×1 (have), 63868 grey ×2 (no), 3023 white ×1 (have it in black)
    assert lander["percent"] == round(100 * 5 / 7) and lander["exact"] == round(100 * 4 / 7)
    assert lander["missing"] == [("63868", 72, 2)]


def test_my_own_set_is_not_an_idea(catalogue):
    assert "6000-1" not in [f["num"] for f in ideas.ideas(catalogue, ["6000"])]


def test_no_sets_no_ideas(catalogue):
    assert ideas.ideas(catalogue, []) == []


def test_tell_me_my_sets_and_build(skill):
    skill.handle_ideas(said(skill, "what can i build"))
    assert names(skill) == ["my_sets_none"]
    skill.handle_own_set(said(skill, "i have set 6000"))
    assert skill.said[-1] == ("my_set_added", {"num": "6 0 0 0", "name": "Big Box"})
    skill.handle_my_sets(said(skill, "which sets do i have"))
    assert skill.said[-1] == ("my_sets", {"count": 1, "names": "Big Box"})
    skill.replies = ["the first one", "yes"]
    skill.handle_ideas(said(skill, "what can i build with my bricks"))
    assert names(skill)[:3] == ["thinking", "ideas", "which_set"]
    assert skill.pages[-1][0] == "SYSTEM_select"
    chosen = skill.gui["items"][0]["value"]
    assert any(n in ("idea", "idea_complete") for n in names(skill))
    offers = [m for m in skill.bus.sent if m.msg_type == "ovos.build_buddy.offer"]
    assert offers and offers[-1].data["id"] == chosen and offers[-1].data["source"] == "lego"
    assert names(skill)[-1] == "build_hint"


def test_missing_bricks_go_on_the_list(skill):
    skill.handle_own_set(said(skill, "i have set 6000"))
    idea = next(f for f in ideas.ideas(skill.catalogue, ["6000"]) if f["num"] == "10266-1")
    skill.replies = ["yes"]
    skill.said.clear()
    skill._tell_idea(idea)
    assert names(skill) == ["idea", "idea_colours", "add_missing_q", "added_missing", "build_hint"]
    line = skill.bricks.items[0]
    assert (line["num"], line["color"], line["count"], line["el"]) == ("63868", 72, 2, "6336990")


def test_forget_a_set(skill):
    skill.handle_own_set(said(skill, "i have set 6000"))
    skill.handle_forget_set(said(skill, "remove set 6000 from my sets"))
    assert names(skill)[-1] == "my_set_removed" and skill.my_sets.sets == []
    skill.handle_forget_set(said(skill, "remove set 6000 from my sets"))
    assert names(skill)[-1] == "my_set_not_mine"


def test_i_have_it_no_more(skill):
    skill.handle_own_set(said(skill, "ich habe Set 6000", "de-DE"))
    assert skill.my_sets.sets == ["6000-1"]
    skill.handle_own_set(said(skill, "ich habe Set 6000 nicht mehr", "de-DE"))
    assert skill.my_sets.sets == [] and names(skill)[-1] == "my_set_removed"
