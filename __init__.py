# Copyright 2026 emkay-voice
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Bricks – find LEGO bricks by voice, and keep a list of the ones you need.

Hold a brick, or miss one, and ask: "I need a red two by four brick", "what
is part 3001?", "what is element 300121?", "which colours does part 3023 come
in?", "which sets have part 3001?", "how many parts are in set 10266?".
Bricks says what it is and shows it with its element number – the number to
look for in LEGO's Pick a Brick. When a few bricks fit, it shows them with
pictures and asks which one ("number two", "the one with the clip").

"Put it on my list" (or "I need four of those") keeps the brick on my brick
list; "print my list" makes the order slip – a page with pictures, colours,
element numbers and how many – to have in hand when ordering, or to give to
a grown-up (ovos.document.print; in Emkay a "Tap to print" button).

The catalogue is Rebrickable's, rebuilt every week by bricks-data as small
files; Bricks fetches only what it's asked about and keeps it on the device
(catalogue.py). How people describe bricks, per language, is in
locale/<lang>/words.json (words.py).

No threads of its own: Emkay runs in a browser (Pyodide). Made for Emkay,
works on any OpenVoiceOS. See README.md.
"""
import re

from ovos_bus_client.message import Message
from ovos_utils import classproperty
from ovos_utils.process_utils import RuntimeRequirements
from ovos_workshop.decorators import intent_handler
from ovos_workshop.skills import OVOSSkill

from . import slip, words
from . import ideas
from .bricklist import BrickList, MySets
from .catalogue import DATA_URL, Catalogue, best_color, set_num

#: a brick is offered as a choice only if it is in at least this share of the sets the best one is in
CHOICE_SHARE = 0.25
CHOICES = 4


def newest_element(elements):
    """The element number the shop sells today: the newest, which is the longest and highest."""
    return max(elements, key=lambda e: (len(e), int(e) if e.isdigit() else 0), default=None)


def number_in(message, key="number"):
    """The part, element or set number said: from the intent, else the digits in the sentence."""
    text = (message.data.get(key) or message.data.get("utterance") or "")
    text = re.sub(r"(?<=\d)[ .](?=\d)", "", text)          # "3 0 0 1" -> "3001"
    m = re.search(r"\d+[a-z]*\d*(?:-\d+)?", text.lower())
    if m:
        return m.group(0)
    try:
        from ovos_number_parser import extract_number
        n = extract_number(text, lang=message.data.get("lang", "en-US"))
        return str(int(n)) if n else None
    except Exception:
        return None


class BricksSkill(OVOSSkill):

    @classproperty
    def runtime_requirements(self):
        return RuntimeRequirements(
            internet_before_load=False, network_before_load=False,
            requires_internet=True, requires_network=True,
            no_internet_fallback=False, no_network_fallback=False,
        )

    def initialize(self):
        self.catalogue = Catalogue(self.file_system.path, self.settings.get("data_url") or DATA_URL)
        self.bricks = BrickList(self.file_system.path)
        self.my_sets = MySets(self.file_system.path)
        self.offered_sets = []    # the sets on the screen to choose from, after "what can I build?"
        self.last = None          # the brick last found or shown: what "put it on my list" means
        self.offered = []         # the bricks on the screen to choose from, while a choice is open
        self.add_event(f"{self.skill_id}.select", self.handle_tapped)      # a tap on a choice (GUI-1 legacy)
        self.add_event("gui.interaction", self.handle_interaction)          # a tap on a choice (GUI-1)
        self.add_event("ovos.document.print.response", self.handle_printing)

    # ---- helpers -------------------------------------------------------------

    @property
    def words(self):
        return words.load(self.lang)

    def _colour(self, color_id):
        c = self.catalogue.colors().get(color_id, {})
        return words.color_name(color_id, c.get("name", str(color_id)), self.words)

    def _show(self, image, title, caption=""):
        if not image:
            return
        self.gui["image"] = image
        self.gui["title"] = title
        self.gui["caption"] = caption
        self.gui["fill"] = "PreserveAspectFit"
        self.gui["background_color"] = "#ffffff"
        # in a frame, so the face's speech bubble fits beside it (ovos-gui-web; other screens show the picture)
        self.gui["frame"] = True
        self.gui.show_page("SYSTEM_ImageFrame", override_idle=60)

    def _caption(self, colour, element):
        if not element:
            return colour
        shop = f" · Pick a Brick: {element}" if self.settings.get("pick_a_brick", True) else ""
        return f"{colour} · {element}{shop}"

    def _text(self, dialog):
        """A dialog's text, to show on the screen."""
        try:
            return self.resources.render_dialog(dialog)
        except Exception:
            return ""

    def _safely(self, fn, message):
        try:
            fn(message)
        except Exception as e:
            self.log.warning(f"bricks-data: {e}")
            self.speak_dialog("offline")

    def _remember(self, part, colour):
        """The brick "put it on my list" will mean."""
        self.last = {"num": part["num"], "name": part["name"], "color": colour["id"],
                     "el": newest_element(colour["el"]), "img": colour["img"]} if colour else None

    def _tell(self, part, wanted_colours=None):
        """Say and show the brick found."""
        w = self.words
        name = words.part_name(part["name"], w)
        colour = best_color(part, wanted_colours)
        element = newest_element(colour["el"]) if colour else None
        data = {"name": name, "num": words.digits(part["num"])}
        if colour and element:
            data.update(colour=self._colour(colour["id"]), element=words.digits(element))
            self.speak_dialog("found" if wanted_colours else "found_any_colour", data)
        else:
            self.speak_dialog("found_no_element", data)
        self._remember(part, colour)
        self._show(colour and colour["img"], part["name"],
                   self._caption(self._colour(colour["id"]), element) if colour else part["num"])

    # ---- finding a brick ------------------------------------------------------

    @intent_handler("find.intent")
    def handle_find(self, message):
        self._safely(self._find, message)

    def _find(self, message):
        w = self.words
        wanted = words.describe(message.data.get("utterance", ""), w)
        if not wanted.get("categories") and not wanted.get("size") and not wanted.get("words"):
            self.speak_dialog("describe")
            return
        colours = wanted.get("colors")
        hits = self.catalogue.find(wanted, limit=CHOICES)
        if not hits and colours:                         # the shape exists, but not in that colour?
            others = self.catalogue.find(dict(wanted, colors=None), limit=1)
            if others:
                part = self.catalogue.part(others[0]["num"])
                best = sorted(part["colors"], key=lambda c: -len(c["sets"]))[:3]
                self.speak_dialog("not_in_colour", {
                    "name": words.part_name(part["name"], w), "colour": self._colour(colours[0]),
                    "others": words.listing([self._colour(c["id"]) for c in best], w)})
                return
        if not hits:
            self.speak_dialog("not_found")
            return
        choices = [h for h in hits if h["uses"] >= hits[0]["uses"] * CHOICE_SHARE]
        if len(choices) == 1:
            self._tell(self.catalogue.part(hits[0]["num"]), colours)
            return
        self._offer(choices, colours)

    def _offer(self, hits, colours):
        """A few bricks fit: show them with pictures and ask which one."""
        w = self.words
        parts = [p for p in (self.catalogue.part(h["num"]) for h in hits) if p]
        if len(parts) == 1:
            self._tell(parts[0], colours)
            return
        self.offered = [(p, colours) for p in parts]
        items = []
        for i, part in enumerate(parts, 1):
            colour = best_color(part, colours) or best_color(part)
            items.append({"label": f"{i}. {words.part_name(part['name'], w)}", "value": part["num"],
                          "image": colour and colour["img"] or ""})
        self.gui["prompt"] = self._text("which_one")
        self.gui["items"] = items
        self.gui.show_page("SYSTEM_select", override_idle=120)
        answer = self.get_response("which_one", num_retries=1)
        if not self.offered:                             # a tap on the screen answered first
            return
        picked = words.choice(answer, [p["name"] for p in parts], w) if answer else None
        self.offered = []
        if picked is None:
            self.speak_dialog("not_chosen")
            return
        self._tell(parts[picked], colours)

    def _picked(self, value):
        for idea in self.offered_sets:
            if idea["num"] == str(value):
                self.offered_sets = []
                self._tell_idea(idea)
                return
        for part, colours in self.offered:
            if part["num"] == str(value):
                self.offered = []
                self._tell(part, colours)
                return

    def handle_tapped(self, message):
        self._picked((message.data or {}).get("value"))

    def handle_interaction(self, message):
        data = message.data or {}
        if data.get("namespace") == self.skill_id and data.get("event") == "select":
            self._picked((data.get("data") or {}).get("value"))

    # ---- asking about a number ------------------------------------------------

    @intent_handler("part.intent")
    def handle_part(self, message):
        self._safely(self._part, message)

    def _part(self, message):
        num = number_in(message)
        part = num and self.catalogue.part(num)
        if not part:
            self.speak_dialog("part_unknown", {"num": words.digits(num or "?")})
            return
        in_sets = {s for c in part["colors"] for s, _ in c["sets"]}
        self.speak_dialog("part", {"name": words.part_name(part["name"], self.words),
                                   "num": words.digits(part["num"]),
                                   "colours": len(part["colors"]), "sets": len(in_sets)})
        colour = best_color(part)
        self._remember(part, colour)
        if colour:
            self._show(colour["img"], part["name"],
                       self._caption(self._colour(colour["id"]), newest_element(colour["el"])))

    @intent_handler("element.intent")
    def handle_element(self, message):
        self._safely(self._element, message)

    def _element(self, message):
        el = number_in(message)
        found = el and self.catalogue.element(el)
        if not found:
            self.speak_dialog("element_unknown", {"element": words.digits(el or "?")})
            return
        num, color_id = found
        part = self.catalogue.part(num) or {"num": num, "name": num, "colors": []}
        self.speak_dialog("element", {"element": words.digits(el), "colour": self._colour(color_id),
                                      "name": words.part_name(part["name"], self.words),
                                      "num": words.digits(num)})
        colour = next((c for c in part["colors"] if c["id"] == color_id), None)
        if colour:
            self._remember(part, dict(colour, el=[el]))
            self._show(colour["img"], part["name"], self._caption(self._colour(color_id), el))

    @intent_handler("colours.intent")
    def handle_colours(self, message):
        self._safely(self._colours, message)

    def _colours(self, message):
        num = number_in(message)
        part = num and self.catalogue.part(num)
        if not part:
            self.speak_dialog("part_unknown", {"num": words.digits(num or "?")})
            return
        best = sorted(part["colors"], key=lambda c: -len(c["sets"]))
        self.speak_dialog("colours", {
            "name": words.part_name(part["name"], self.words), "count": len(best),
            "top": words.listing([self._colour(c["id"]) for c in best[:4]], self.words)})

    @intent_handler("sets_with.intent")
    def handle_sets_with(self, message):
        self._safely(self._sets_with, message)

    def _sets_with(self, message):
        num = number_in(message)
        part = num and self.catalogue.part(num)
        if not part:
            self.speak_dialog("part_unknown", {"num": words.digits(num or "?")})
            return
        counts = {}
        for c in part["colors"]:
            for s, q in c["sets"]:
                counts[s] = counts.get(s, 0) + q
        name = words.part_name(part["name"], self.words)
        if not counts:
            self.speak_dialog("sets_with_none", {"name": name})
            return
        most = sorted(counts, key=lambda s: -counts[s])[:3]
        names = [(self.catalogue.set(s) or {}).get("name", s) for s in most]
        self.speak_dialog("sets_with", {"name": name, "count": len(counts),
                                        "examples": words.listing(names, self.words)})

    @intent_handler("set.intent")
    def handle_set(self, message):
        self._safely(self._set, message)

    def _set(self, message):
        num = number_in(message)
        s = num and self.catalogue.set(num)
        if not s:
            self.speak_dialog("set_unknown", {"num": words.digits((num or "?").split("-")[0])})
            return
        self.speak_dialog("set", {"num": words.digits(s["num"].split("-")[0]), "name": s["name"],
                                  "year": s["year"], "parts": s["parts_count"]})
        self._show(s["img"], s["name"], f"{set_num(s['num'])} · {s['year']} · {s['parts_count']}")

    # ---- my brick list --------------------------------------------------------

    def _line_text(self, line, spoken=False):
        """A line of the list: "4 × rød 2 gange 4 klods" on the screen, said without the ×."""
        name = words.part_name(line["name"], self.words, bare=True)
        return f"{line['count']}{'' if spoken else ' ×'} {words.item(self._colour(line['color']), name, self.words)}"

    @intent_handler("add.intent")
    def handle_add(self, message):
        if not self.last:
            self.speak_dialog("nothing_to_add")
            return
        n = words.count(message.data.get("count") or message.data.get("utterance"), self.words)
        line = self.bricks.add(self.last, n)
        self.speak_dialog("added", {"count": n, "colour": self._colour(line["color"]),
                                    "name": words.part_name(line["name"], self.words, bare=True),
                                    "total": self.bricks.total})

    @intent_handler("remove.intent")
    def handle_remove(self, message):
        line = self.bricks.remove_last()
        if not line:
            self.speak_dialog("list_empty")
            return
        self.speak_dialog("removed", {"line": self._line_text(line, spoken=True)})

    @intent_handler("read_list.intent")
    def handle_read_list(self, message):
        self._safely(self._read_list, message)

    def _read_list(self, message):
        if not self.bricks.items:
            self.speak_dialog("list_empty")
            return
        lines = [self._line_text(line, spoken=True) for line in self.bricks.items]
        self.speak_dialog("list", {"total": self.bricks.total, "lines": words.listing(lines, self.words)})
        self.gui["title"] = self.words["slip"]["title"]
        self.gui["items"] = [{"title": self._line_text(line), "subtitle": line.get("el") or line["num"],
                              "image": line.get("img") or ""} for line in self.bricks.items]
        self.gui.show_page("SYSTEM_list", override_idle=120)

    @intent_handler("clear_list.intent")
    def handle_clear_list(self, message):
        if not self.bricks.items:
            self.speak_dialog("list_empty")
            return
        if self.ask_yesno("clear_list_sure", {"total": self.bricks.total}) == "yes":
            self.bricks.clear()
            self.speak_dialog("list_cleared")

    @intent_handler("print.intent")
    def handle_print(self, message):
        self._safely(self._print, message)

    def _print(self, message):
        if not self.bricks.items:
            self.speak_dialog("list_empty")
            return
        colours = self.catalogue.colors()
        texts = self.words["slip"]
        page = slip.html(self.bricks.items, texts, self._colour,
                         lambda c: colours.get(c, {}).get("rgb"),
                         lambda name: words.part_name(name, self.words, bare=True))
        path = self.bricks.path.with_name("order-slip.html")
        path.write_text(page, encoding="utf-8")
        self.bus.emit(Message("ovos.document.print",
                              {"id": "bricks-order-slip", "title": texts["title"], "html": page}))
        self.speak_dialog("order_slip", {"total": self.bricks.total})

    # ---- my sets, and what I can build with them ------------------------------

    @intent_handler("own_set.intent")
    def handle_own_set(self, message):
        self._safely(self._own_set, message)

    def _own_set(self, message):
        if words.negated(message.data.get("utterance"), self.words):   # "ich habe Set 31062 nicht mehr"
            self.handle_forget_set(message)
            return
        num = number_in(message)
        s = num and self.catalogue.set(num)
        if not s:
            self.speak_dialog("set_unknown", {"num": words.digits((num or "?").split("-")[0])})
            return
        self.my_sets.add(s["num"])
        self.speak_dialog("my_set_added", {"num": words.digits(s["num"].split("-")[0]), "name": s["name"]})
        self._show(s["img"], s["name"], f"{s['num']} · {s['parts_count']}")

    @intent_handler("forget_set.intent")
    def handle_forget_set(self, message):
        num = number_in(message)
        full = set_num(num) if num else None
        if full and self.my_sets.remove(full):
            self.speak_dialog("my_set_removed", {"num": words.digits(full.split("-")[0])})
        else:
            self.speak_dialog("my_set_not_mine", {"num": words.digits((num or "?").split("-")[0])})

    @intent_handler("my_sets.intent")
    def handle_my_sets(self, message):
        self._safely(self._my_sets, message)

    def _my_sets(self, message):
        if not self.my_sets.sets:
            self.speak_dialog("my_sets_none")
            return
        names = [(self.catalogue.set(n) or {}).get("name", n) for n in self.my_sets.sets]
        self.speak_dialog("my_sets", {"count": len(names), "names": words.listing(names, self.words)})

    @intent_handler("ideas.intent")
    def handle_ideas(self, message):
        self._safely(self._ideas, message)

    def _ideas(self, message):
        if not self.my_sets.sets:
            self.speak_dialog("my_sets_none")
            return
        self.speak_dialog("thinking")
        found = ideas.ideas(self.catalogue, self.my_sets.sets)
        if not found:
            self.speak_dialog("ideas_none")
            return
        self.offered_sets = list(found)
        self.gui["prompt"] = self._text("which_set")
        self.gui["items"] = [{"label": f"{i}. {f['name']} – {f['percent']} %", "value": f["num"], "image": f["img"] or ""}
                             for i, f in enumerate(found, 1)]
        self.gui.show_page("SYSTEM_select", override_idle=120)
        self.speak_dialog("ideas", {"count": len(found)})
        answer = self.get_response("which_set", num_retries=1)
        if not self.offered_sets:                        # a tap on the screen answered first
            return
        picked = words.choice(answer, [f["name"] for f in found], self.words) if answer else None
        self.offered_sets = []
        if picked is None:
            self.speak_dialog("not_chosen")
            return
        self._tell_idea(found[picked])

    def _tell_idea(self, idea):
        missing = sum(q for *_, q in idea["missing"])
        num = idea["num"].split("-")[0]
        self._show(idea["img"], idea["name"], f"{idea['num']} · {idea['percent']} %")
        if not missing:
            self.speak_dialog("idea_complete", {"name": idea["name"]})
        else:
            self.speak_dialog("idea", {"name": idea["name"], "percent": idea["percent"], "missing": missing})
            if idea["exact"] < idea["percent"]:
                self.speak_dialog("idea_colours")
            if self.ask_yesno("add_missing_q", {"missing": missing}) == "yes":
                for part_num, colour_id, qty in idea["missing"]:
                    part = self.catalogue.part(part_num) or {"num": part_num, "name": part_num, "colors": []}
                    colour = next((c for c in part["colors"] if c["id"] == colour_id), None)
                    self.bricks.add({"num": part_num, "name": part["name"], "color": colour_id,
                                     "el": newest_element(colour["el"]) if colour else None,
                                     "img": colour["img"] if colour else None}, qty)
                self.speak_dialog("added_missing", {"count": missing, "total": self.bricks.total})
        self.bus.emit(Message("ovos.build_buddy.offer", {"source": "lego", "id": idea["num"], "name": idea["name"]}))
        self.speak_dialog("build_hint", {"num": words.digits(num)})

    def handle_printing(self, message):
        if (message.data or {}).get("id") == "bricks-order-slip" and message.data.get("shown") == "tap":
            self.speak_dialog("tap_to_print")
