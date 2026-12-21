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

"""Bricks – find LEGO bricks by voice.

Hold a brick, or miss one, and ask: "I need a red two by four brick", "what
is part 3001?", "what is element 300121?", "which colours does part 3023 come
in?", "which sets have part 3001?", "how many parts are in set 10266?".
Bricks says what it is and shows it on the screen with its element number –
the number to look for in LEGO's Pick a Brick.

The catalogue is Rebrickable's, rebuilt every week by bricks-data as small
files; Bricks fetches only what it's asked about and keeps it on the device
(catalogue.py). How people describe bricks, per language, is in
locale/<lang>/words.json (words.py).

No threads of its own and nothing that waits for the bus: Emkay runs in a
browser (Pyodide), where neither works. Made for Emkay, works on any
OpenVoiceOS. See README.md.
"""
import re

from ovos_utils import classproperty
from ovos_utils.process_utils import RuntimeRequirements
from ovos_workshop.decorators import intent_handler
from ovos_workshop.skills import OVOSSkill

from . import words
from .catalogue import DATA_URL, Catalogue, best_color, set_num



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
        self.gui.show_page("SYSTEM_ImageFrame", override_idle=60)

    def _caption(self, colour, element):
        if not element:
            return colour
        shop = f" · Pick a Brick: {element}" if self.settings.get("pick_a_brick", True) else ""
        return f"{colour} · {element}{shop}"

    def _safely(self, fn, message):
        try:
            fn(message)
        except Exception as e:
            self.log.warning(f"bricks-data: {e}")
            self.speak_dialog("offline")

    # ---- what was said -------------------------------------------------------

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
        hits = self.catalogue.find(wanted)
        if not hits and colours:                         # the shape exists, but not in that colour?
            shape = dict(wanted, colors=None)
            others = self.catalogue.find(shape, limit=1)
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
        part = self.catalogue.part(hits[0]["num"])
        name = words.part_name(part["name"], w)
        colour = best_color(part, colours)
        element = newest_element(colour["el"]) if colour else None
        data = {"name": name, "num": words.digits(part["num"])}
        if colour and element:
            data.update(colour=self._colour(colour["id"]), element=words.digits(element))
            self.speak_dialog("found" if colours else "found_any_colour", data)
        else:
            self.speak_dialog("found_no_element", data)
        if len(hits) > 1:
            self.speak_dialog("or_maybe", {"name": words.part_name(hits[1]["name"], w)})
        self._show(colour and colour["img"], part["name"],
                   self._caption(self._colour(colour["id"]), element) if colour else part["num"])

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
        part = self.catalogue.part(num) or {"name": num, "colors": []}
        self.speak_dialog("element", {"element": words.digits(el), "colour": self._colour(color_id),
                                      "name": words.part_name(part["name"], self.words),
                                      "num": words.digits(num)})
        colour = next((c for c in part["colors"] if c["id"] == color_id), None)
        if colour:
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
