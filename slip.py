"""The order slip: my brick list as a page to print, to have in hand at the
PC when ordering in Pick a Brick – or to give to a grown-up.

One plain HTML page, made on the device: each brick's picture, name, colour
(with a swatch) and how many, the element number in big digits – what you
type into Pick a Brick's search – and a box to tick. The pictures come from
Rebrickable's image server, which the browser shows when it prints.
"""
from datetime import date
from html import escape

STYLE = """
@page { size: A4; margin: 14mm; }
body { font-family: system-ui, -apple-system, "Segoe UI", sans-serif; color: #111; margin: 0; }
h1 { font-size: 22pt; margin: 0 0 2mm; }
p.intro { margin: 0 0 6mm; color: #444; font-size: 11pt; }
table { width: 100%; border-collapse: collapse; font-size: 12pt; }
th { text-align: left; font-size: 9pt; text-transform: uppercase; letter-spacing: .04em; color: #555;
     border-bottom: 2px solid #111; padding: 2mm 2mm; }
td { border-bottom: 1px solid #ccc; padding: 2mm; vertical-align: middle; page-break-inside: avoid; }
td.pic img { width: 22mm; height: 22mm; object-fit: contain; }
td.element { font-size: 18pt; font-weight: 700; font-variant-numeric: tabular-nums; letter-spacing: .04em; }
td.count { font-size: 16pt; font-weight: 700; text-align: center; }
td.tick span { display: inline-block; width: 7mm; height: 7mm; border: 2px solid #111; border-radius: 1.5mm; }
.swatch { display: inline-block; width: 4mm; height: 4mm; border: 1px solid #888; border-radius: 1mm;
          vertical-align: -0.5mm; margin-right: 1.5mm; }
.name { font-size: 10pt; color: #444; }
footer { margin-top: 6mm; font-size: 9pt; color: #666; }
"""


def html(items, texts, colour_name, colour_rgb, part_name=lambda name: name, today=None):
    """The page. `texts` is words.json's "slip" for the user's language;
    colour_name(id) and colour_rgb(id) give a colour's name and hex, part_name(name)
    a part's name in the user's words."""
    today = today or date.today()
    rows = []
    for line in items:
        pic = f'<img src="{escape(line["img"])}" alt="">' if line.get("img") else ""
        rgb = colour_rgb(line["color"])
        swatch = f'<span class="swatch" style="background:#{escape(rgb)}"></span>' if rgb else ""
        rows.append(
            "<tr>"
            f'<td class="pic">{pic}</td>'
            f'<td>{swatch}{escape(colour_name(line["color"]))}<br><span class="name">{escape(part_name(line["name"]))}</span></td>'
            f'<td class="element">{escape(line.get("el") or "–")}</td>'
            f'<td class="count">{line["count"]}</td>'
            '<td class="tick"><span></span></td>'
            "</tr>")
    total = sum(line["count"] for line in items)
    return (
        "<!DOCTYPE html>"
        f'<html lang="{escape(texts["lang"])}"><head><meta charset="utf-8">'
        f"<title>{escape(texts['title'])}</title><style>{STYLE}</style></head><body>"
        f"<h1>{escape(texts['title'])}</h1>"
        f'<p class="intro">{escape(texts["intro"].format(count=total, date=today.isoformat()))}</p>'
        "<table><thead><tr>"
        f"<th></th><th>{escape(texts['brick'])}</th><th>{escape(texts['element'])}</th>"
        f"<th>{escape(texts['count'])}</th><th>{escape(texts['got'])}</th>"
        f"</tr></thead><tbody>{''.join(rows)}</tbody></table>"
        f"<footer>{escape(texts['footer'])}</footer>"
        "</body></html>")
