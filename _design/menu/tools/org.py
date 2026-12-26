"""Writes the GitHub organisation's profile from the menu, so the two never disagree.

    python3 _design/menu/tools/org.py <a clone of lasagnapizza/.github>

It writes, inside that clone:

    profile/README.md       what github.com/lasagnapizza shows above the repositories
    profile/dishes/*.webp   one 400px photo per dish (a file whose dish left the menu is deleted)

The picture at the top of the profile, profile/menu.jpg, is made by og.mjs (see there).

GitHub strips styles from a README, so this is plain HTML tables: Primi and Dolci three across with
large photos, then Secondi and Contorni as rows, the way the page prints them. Pictures are
addressed by their full raw.githubusercontent.com address so they show wherever the README
is rendered. Needs PyYAML and Pillow.

What the layout leans on, measured on github.com/lasagnapizza in December 2026: the README
sits in a box 846px wide on a desk, 654px on a small laptop and 292px on a phone, in 14px
type. A photo in a table cell of its own gets squeezed to a few pixels on a phone, so in the
rows the photo floats inside the cell that holds the text. A row's table is only as wide as
its text unless the text cell asks for more: a width in pixels larger than the box makes it
fill the box at every size (a percentage does not, on github.com).
"""
import html, os, sys
import yaml
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
RAW = "https://raw.githubusercontent.com/lasagnapizza/.github/main/profile/"
HOME = "https://lasagna.pizza"
BANNER_ALT = (
    "A laminated menu lying on a red checkered tablecloth, photographed with a flash. It reads: "
    "Ristorante Lasagna Pizza (LUH-ZA-\u00d1A) (PEET-SUH). Under the name is a photo of an empty dining "
    "room at night with one slice on a plate. The caption says: Your table is ready. It has been "
    "ready for some time."
)
# How wide each course's photo is shown, in pixels, and how many dishes go across.
LARGE = {"photo": 230, "across": 3}
ROWS = {"medium": 96, "small": 64}
# Wider than the README box ever is, so a row's text cell stretches the table to the box.
FILL = 900


def esc(text):
    return html.escape(str(text), quote=True)


def price(dish):
    return esc(dish.get("price", "0.00"))


def photo(dish, width, align=""):
    return '<a href="%s"><img src="%sdishes/%s.webp" width="%d"%s alt="%s"></a>' % (
        esc(dish["url"]), RAW, dish["photo"], width, align and ' align="%s"' % align, esc(dish["alt"]))


def name(dish, number):
    return '<b><a href="%s">%d. %s</a></b>' % (esc(dish["url"]), number, esc(dish["name"]))


def grid(dishes, first):
    """Photo on top, three across. What does not fill a row of three ends in rows of two."""
    across, count = LARGE["across"], len(dishes)
    pairs = {0: 0, 1: 4, 2: 2}[count % across]
    threes = max(count - pairs, 0)
    split = [dishes[i:i + across] for i in range(0, threes, across)]
    split += [dishes[i:i + 2] for i in range(threes, count, 2)]
    # Rows of two and of three cells fit one table when it is six columns wide.
    out, number = ['<table align="center">'], first
    for row in split:
        out.append("  <tr>")
        for dish in row:
            span = 'colspan="%d" ' % (6 // len(row)) if pairs else ""
            out += [
                '    <td align="center" valign="top" %swidth="%d%%">' % (span, 100 // len(row)),
                "      " + photo(dish, LARGE["photo"]) + "<br>",
                "      " + name(dish, number) + "<br>",
                "      " + esc(dish["text"]) + "<br>",
                "      <b>" + price(dish) + "</b>",
                "    </td>",
            ]
            number += 1
        out.append("  </tr>")
    return out + ["</table>"]


def rows(dishes, first, width):
    """Photo on the left, one dish to a row."""
    out = ['<table align="center">']
    for i, dish in enumerate(dishes, first):
        out += [
            "  <tr>",
            '    <td width="%d">' % FILL + photo(dish, width, "left") + name(dish, i) + "<br>" + esc(dish["text"]) + "</td>",
            '    <td align="right"><b>' + price(dish) + "</b></td>",
            "  </tr>",
        ]
    return out + ["</table>"]


def readme(menu):
    out = [
        '<p align="center">',
        '  <a href="%s"><img src="%smenu.jpg" alt="%s"></a>' % (HOME, RAW, esc(BANNER_ALT)),
        "</p>",
        "",
    ]
    number = 1
    for course in menu["courses"]:
        dishes = course["dishes"]
        out += [
            '<h3 align="center">%s</h3>' % esc(course["title"]),
            "",
            '<p align="center"><em>%s</em></p>' % esc(course["note"]),
            "",
        ]
        out += grid(dishes, number) if course["size"] == "large" else rows(dishes, number, ROWS[course["size"]])
        out.append("")
        number += len(dishes)
    out += [
        '<p align="center">',
        "  No reservations. No waiters. Seat yourself.<br>",
        "  Family owned. The family is not here.<br>",
        "  The oven is on.<br>",
        '  Compliments to the chef: <a href="mailto:chef@lasagna.pizza">chef@lasagna.pizza</a>',
        "</p>",
    ]
    return "\n".join(out) + "\n"


def photos(menu, folder):
    os.makedirs(folder, exist_ok=True)
    wanted = set()
    for course in menu["courses"]:
        for dish in course["dishes"]:
            target = dish["photo"] + ".webp"
            wanted.add(target)
            source = Image.open(os.path.join(SITE, "assets", "menu", target)).convert("RGB")
            source.resize((400, 400), Image.LANCZOS).save(os.path.join(folder, target), quality=80, method=6)
    for stale in sorted(set(os.listdir(folder)) - wanted):
        os.remove(os.path.join(folder, stale))
        print("removed", stale)
    return len(wanted)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    clone = sys.argv[1]
    with open(os.path.join(SITE, "_data", "menu.yml"), encoding="utf-8") as f:
        menu = yaml.safe_load(f)
    count = photos(menu, os.path.join(clone, "profile", "dishes"))
    with open(os.path.join(clone, "profile", "README.md"), "w", encoding="utf-8") as f:
        f.write(readme(menu))
    print("wrote profile/README.md and %d photos" % count)
