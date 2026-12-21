"""What can I build? Sets you can (almost) build with the bricks from your own sets.

A handful of fetches, not hundreds: a 1 x 2 plate is in thousands of sets
and says nothing about what you can build, so only the rarer bricks you have
(by how many sets they're in, from the index) are used to find candidate
sets – weighed by how big a share of each set they are, so a huge set that
shares a few bricks with everything doesn't win. Then only the best
candidates' parts lists are fetched and counted exactly.

Children build in whatever colour they have, so sets are ranked by the
bricks you have *in any colour*; the share in the right colours is given too.
"""
from collections import Counter

#: how many of your rarer bricks are looked up to find candidates
LOOKUPS = 40
#: how many candidate sets are fetched and counted exactly
CANDIDATES = 10
#: sets smaller than this are left out – a polybag with three bricks isn't much of an idea
MIN_PARTS = 15
#: themes that aren't models to build: spare-part packs, books, key chains, minifigure series
SKIP_THEMES = {"supplemental", "bulk bricks", "service packs", "books", "gear", "key chain",
               "collectible minifigures", "value packs", "parts"}


def models(catalogue):
    """The themes whose sets are things to build (not parts packs and the like)."""
    themes = catalogue.json("themes.json") or {}

    def skipped(tid, depth=0):
        theme = themes.get(str(tid))
        if not theme or depth > 5:
            return False
        return theme["name"].lower() in SKIP_THEMES or skipped(theme["parent"], depth + 1)
    return {tid for tid in themes if not skipped(tid)}


def inventory(catalogue, set_nums):
    """The bricks of your sets: Counter of (part, colour) -> how many. Spares are not counted."""
    have = Counter()
    for num in set_nums:
        have.update(needs(catalogue.set(num) or {}))
    return have


def needs(s):
    need = Counter()
    for row in s.get("parts", []):
        if len(row) == 3:                            # [part, colour, qty]; a fourth field marks a spare
            need[(row[0], row[1])] += row[2]
    return need


def by_shape(counter):
    shape = Counter()
    for (part, _), qty in counter.items():
        shape[part] += qty
    return shape


def ideas(catalogue, own_sets, limit=3):
    """The sets you can build most of, best first: [{"num", "name", "img", "percent"
    (any colour), "exact" (right colours), "missing": [(part, colour, qty)]}]."""
    have = inventory(catalogue, own_sets)
    if not have:
        return []
    have_shape = by_shape(have)
    total_have = sum(have.values())
    uses = {row[0]: row[4] for row in catalogue.index()}
    good = models(catalogue)
    sizes = {row[0]: row[4] for row in catalogue.set_index() if len(row) > 4 and str(row[3]) in good}
    rare = sorted({p for p, _ in have if p in uses}, key=lambda p: uses[p])[:LOOKUPS]
    owned = {num if "-" in str(num) else f"{num}-1" for num in own_sets}
    score = Counter()
    for num in rare:
        part = catalogue.part(num) or {}
        mine = have_shape[num]
        for colour in part.get("colors", []):
            for set_num, qty in colour["sets"]:
                size = sizes.get(set_num, 0)
                if set_num not in owned and MIN_PARTS <= size <= max(3 * total_have, MIN_PARTS):
                    score[set_num] += min(mine, qty) / size
    found = []
    for set_num, _ in score.most_common(CANDIDATES):
        s = catalogue.set(set_num)
        if not s:
            continue
        need = needs(s)
        total = sum(need.values())
        if not total:
            continue
        shape_got = sum(min(have_shape[p], q) for p, q in by_shape(need).items())
        exact_got = sum(min(have.get(k, 0), q) for k, q in need.items())
        left = Counter(have_shape)
        missing = []
        for (p, c), q in sorted(need.items(), key=lambda kv: -have.get(kv[0], 0)):
            take = min(left[p], q)                    # use bricks of another colour where the right one runs out
            left[p] -= take
            if take < q:
                missing.append((p, c, q - take))
        found.append({"num": s["num"], "name": s["name"], "img": s.get("img"),
                      "percent": round(100 * shape_got / total), "exact": round(100 * exact_got / total),
                      "missing": missing})
    found.sort(key=lambda f: (-f["percent"], sum(q for _, _, q in f["missing"])))
    return found[:limit]
