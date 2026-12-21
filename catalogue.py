"""The LEGO catalogue Bricks talks about: bricks-data's small files, fetched
when asked and kept on the device.

bricks-data (github.com/emkay-voice/bricks-data) rebuilds Rebrickable's
downloads every week as one file per part, set and minifig, element numbers in
buckets, and a small index of the parts people look for. Only the index is
fetched up front; a part or a set is fetched the first time it's asked about.

Nothing here knows OVOS, so it can be tested on its own. Plain `requests`:
in Emkay, pyodide-http sends it through the browser, and bricks-data allows that.
"""
import json
import re
from pathlib import Path

DATA_URL = "https://emkay.ai/bricks-data/"
SIZE = re.compile(r"(\d+)\s*(?:x|×|\*)\s*(\d+)")


def set_num(text):
    """'10266' -> '10266-1'; '10266-2' stays."""
    text = str(text).strip()
    return text if "-" in text else f"{text}-1"


class Catalogue:
    def __init__(self, cache_dir, base_url=DATA_URL, get=None):
        self.cache = Path(cache_dir) / "bricks-data"
        self.base = base_url.rstrip("/") + "/"
        if get is None:
            import requests
            get = requests.get
        self._get = get
        self._checked = False
        self._mem = {}

    # ---- fetching -----------------------------------------------------------

    def _fetch(self, path):
        r = self._get(self.base + path, timeout=20)
        if getattr(r, "status_code", 200) == 404:
            return None
        r.raise_for_status()
        return r.json()

    def _check_version(self):
        """Once per start: if bricks-data has been rebuilt, forget what's cached."""
        if self._checked:
            return
        self._checked = True
        try:
            new = self._fetch("version.json") or {}
        except Exception:
            return                                   # offline: keep what we have
        mark = self.cache / "version.json"
        old = json.loads(mark.read_text()) if mark.exists() else {}
        if new.get("source") != old.get("source"):
            for f in self.cache.rglob("*.json"):
                f.unlink()
            self._mem.clear()
            self.cache.mkdir(parents=True, exist_ok=True)
            mark.write_text(json.dumps(new))

    def json(self, path):
        """A file from bricks-data, from the device if it's been fetched before. None if there's no such file."""
        if path in self._mem:
            return self._mem[path]
        self._check_version()
        local = self.cache / path
        if local.exists():
            data = json.loads(local.read_text(encoding="utf-8"))
        else:
            data = self._fetch(path)
            if data is not None:
                local.parent.mkdir(parents=True, exist_ok=True)
                local.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        self._mem[path] = data
        return data

    # ---- looking things up --------------------------------------------------

    def part(self, num):
        return self.json(f"parts/{num}.json")

    def set(self, num):
        return self.json(f"sets/{set_num(num)}.json")

    def element(self, element_id):
        """'300121' -> (part number, colour id), or None."""
        element_id = str(element_id).strip()
        bucket = self.json(f"elements/{element_id[:4]}.json") or {}
        found = bucket.get(element_id)
        return tuple(found) if found else None

    def colors(self):
        return {c["id"]: c for c in self.json("colors.json") or []}

    def index(self):
        return self.json("index.json") or []

    def set_index(self):
        """Every set: [number, name, year, theme, number of parts]."""
        return self.json("set-index.json") or []

    # ---- finding a part from a description ----------------------------------

    def find(self, wanted, limit=5):
        """Parts that fit a description, the most used first.

        `wanted` comes from words.Description: categories (any of), size
        (two numbers, either way round), name words (all of) and colours
        (any of – the part must come in one of them).
        """
        hits = []
        for num, name, cat, size, uses, colors in self.index():
            if wanted.get("categories") and cat not in wanted["categories"]:
                continue
            if wanted.get("size"):
                m = SIZE.match(size)
                if not m or sorted(map(int, m.groups())) != sorted(wanted["size"]):
                    continue
                if wanted.get("height") is None and size.count("x") > 1 and cat in (3, 5, 11, 20):
                    uses //= 4                   # a 1 x 2 x 3 is rarely the 1 x 2 someone means
            low = name.lower()
            if any(w not in low for w in wanted.get("words", [])):
                continue
            if wanted.get("colors") and not set(wanted["colors"]) & set(colors):
                continue
            hits.append((uses, num, name, colors))
        hits.sort(key=lambda h: (-h[0], h[1]))
        return [{"num": n, "name": nm, "colors": cs, "uses": u} for u, n, nm, cs in hits[:limit]]


def best_color(part, wanted=None):
    """The colour to talk about: the one asked for if the part comes in it,
    else the one it is in most sets in. Returns the part's colour entry or None."""
    colors = part.get("colors") or []
    if wanted:
        by_id = {c["id"]: c for c in colors}
        return next((by_id[w] for w in wanted if w in by_id), None)
    return max(colors, key=lambda c: len(c["sets"]), default=None)
