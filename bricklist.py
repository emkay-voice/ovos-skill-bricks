"""My brick list: the bricks you need, kept on the device until you've got them.

Each line is a part in a colour, with how many – "four red 2 x 4 bricks" –
and what's needed to show and print it: the element number (what LEGO's
shop uses), the name and the picture. A small JSON file in the skill's own
folder.
"""
import json
from pathlib import Path


class BrickList:
    def __init__(self, folder):
        self.path = Path(folder) / "bricks-list.json"
        self.items = []
        if self.path.exists():
            try:
                self.items = json.loads(self.path.read_text(encoding="utf-8"))
            except ValueError:
                self.items = []

    def _save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.items, ensure_ascii=False, indent=1), encoding="utf-8")

    def add(self, item, count=1):
        """Add `count` of a part in a colour; the same brick again adds to its line. Returns the line."""
        for line in self.items:
            if line["num"] == item["num"] and line["color"] == item["color"]:
                line["count"] += count
                self.items.remove(line)
                self.items.append(line)          # the last one added is last: "take it off" takes it
                break
        else:
            line = {**item, "count": count}
            self.items.append(line)
        self._save()
        return line

    def remove_last(self):
        """Take the last line added off the list. Returns it, or None."""
        if not self.items:
            return None
        line = self.items.pop()
        self._save()
        return line

    def clear(self):
        self.items = []
        self._save()

    @property
    def total(self):
        return sum(line["count"] for line in self.items)


class MySets:
    """The sets you have – told by voice ("I have set 31062"), kept on the device."""

    def __init__(self, folder):
        self.path = Path(folder) / "my-sets.json"
        self.sets = []
        if self.path.exists():
            try:
                self.sets = json.loads(self.path.read_text(encoding="utf-8"))
            except ValueError:
                self.sets = []

    def _save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.sets, indent=1), encoding="utf-8")

    def add(self, num):
        if num not in self.sets:
            self.sets.append(num)
            self._save()

    def remove(self, num):
        if num in self.sets:
            self.sets.remove(num)
            self._save()
            return True
        return False
