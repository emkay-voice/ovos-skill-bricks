"""Choosing between bricks on the screen, my brick list and the order slip."""
from ovos_bus_client.message import Message

from conftest import said


def names(skill):
    return [name for name, _ in skill.said]


def test_a_few_bricks_fit_so_it_asks_which(skill):
    skill.replies = ["the second one"]
    skill.handle_find(said(skill, "I need a one by two brick"))
    assert names(skill)[0] == "which_one"
    assert skill.pages[0][0] == "SYSTEM_select" and skill.gui["prompt"].startswith("Which one")
    assert [i["value"] for i in skill.gui["items"]] == ["3004", "2453"]
    assert skill.said[1][0] == "found_any_colour" and skill.last["num"] == "2453"


def test_one_clear_answer_does_not_ask(skill):
    skill.handle_find(said(skill, "I need a red two by four brick"))
    assert names(skill) == ["found"]


def test_no_answer_to_which(skill):
    skill.replies = ["I don't know"]
    skill.handle_find(said(skill, "I need a one by two brick"))
    assert names(skill)[-1] == "not_chosen"


def test_a_tap_picks_it(skill):
    skill.offered = [(skill.catalogue.part("3001"), [4])]
    skill.handle_interaction(Message("gui.interaction", {"namespace": skill.skill_id, "event": "select",
                                                         "data": {"value": "3001"}}))
    assert names(skill) == ["found"] and skill.offered == []
    skill.handle_interaction(Message("gui.interaction", {"namespace": "someone.else", "event": "select",
                                                         "data": {"value": "3001"}}))
    assert names(skill) == ["found"]


def test_put_it_on_the_list_and_take_it_off(skill):
    skill.handle_find(said(skill, "I need a red two by four brick"))
    skill.handle_add(said(skill, "i need four of those"))
    name, data = skill.said[-1]
    assert name == "added" and data["count"] == 4 and data["total"] == 4 and data["name"] == "2 by 4 brick"
    skill.handle_add(said(skill, "put it on my brick list"))
    assert skill.bricks.items[0]["count"] == 5 and skill.bricks.items[0]["el"] == "300121"
    skill.handle_remove(said(skill, "take it off my brick list"))
    assert skill.said[-1] == ("removed", {"line": "5 red 2 by 4 brick"})
    skill.handle_remove(said(skill, "take it off my brick list"))
    assert names(skill)[-1] == "list_empty"


def test_nothing_found_yet(skill):
    skill.handle_add(said(skill, "put it on my brick list"))
    assert names(skill) == ["nothing_to_add"]


def test_read_the_list_in_danish(skill):
    skill.handle_find(said(skill, "jeg mangler en rød to-fire klods", "da-DK"))
    skill.handle_add(said(skill, "jeg skal bruge to af dem", "da-DK"))
    skill.handle_read_list(said(skill, "vis min klodsliste", "da-DK"))
    name, data = skill.said[-1]
    assert name == "list" and data["lines"] == "2 rød 2 gange 4 klods"
    assert skill.pages[-1][0] == "SYSTEM_list"
    assert skill.gui["items"][0]["title"] == "2 × rød 2 gange 4 klods"


def test_clear_the_list_asks_first(skill):
    skill.handle_find(said(skill, "I need a red two by four brick"))
    skill.handle_add(said(skill, "put it on my brick list"))
    skill.replies = ["no"]
    skill.handle_clear_list(said(skill, "clear my brick list"))
    assert skill.bricks.total == 1
    skill.replies = ["yes"]
    skill.handle_clear_list(said(skill, "clear my brick list"))
    assert skill.bricks.total == 0 and names(skill)[-1] == "list_cleared"


def test_print_the_order_slip(skill):
    skill.handle_find(said(skill, "I need a red two by four brick"))
    skill.handle_add(said(skill, "i need four of those"))
    skill.handle_print(said(skill, "print my brick list"))
    sent = [m for m in skill.bus.sent if m.msg_type == "ovos.document.print"]
    assert len(sent) == 1
    page = sent[0].data["html"]
    assert "300121" in page and "https://img/3001-red.jpg" in page and ">4<" in page and "C91A09" in page
    assert (skill.bricks.path.with_name("order-slip.html")).read_text() == page
    assert names(skill)[-1] == "order_slip"
    skill.handle_printing(Message("ovos.document.print.response", {"id": "bricks-order-slip", "shown": "tap"}))
    assert names(skill)[-1] == "tap_to_print"


def test_print_an_empty_list(skill):
    skill.handle_print(said(skill, "print my brick list"))
    assert names(skill) == ["list_empty"]
