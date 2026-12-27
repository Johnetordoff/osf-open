"""Vector owl and independent motifs for plugin icons. Every motif fits a 100 x 100 box.

C is the main color, A the accent and B the tile background.
"""
from math import cos, pi, sin

GREEN, SILVER, IVORY = "#175C43", "#BFC8CB", "#FBF7EA"

_PAGE = ("M196 763Q206 755 225 755C400 760 545 850 620 992L552 984C450 890 330 846 184 853Q166 853 170 840Z"
         "M160 938Q172 908 215 907C340 903 450 930 552 984L620 988L624 1074C470 975 320 968 165 1013Q143 1016 146 992Z")
# Traced from master.png, whose canvas is 1254 x 1254.
OWL = (f'<g fill="{SILVER}"><path d="{_PAGE}"/><path transform="matrix(-1 0 0 1 1248 0)" d="{_PAGE}"/></g>'
       f'<path fill="{GREEN}" fill-rule="evenodd" d="M306 246C340 300 380 330 438 326C495 292 560 274 624 274C688 274 753 292 '
       '810 326C868 330 908 300 942 246Q955 232 966 250C985 310 980 372 912 418C950 465 970 520 970 580C970 660 935 725 878 752'
       'C780 770 690 810 624 902C558 810 468 770 370 752C313 725 278 660 278 580C278 520 298 465 336 418C268 372 263 310 282 250'
       'Q293 232 306 246ZM624 545C600 470 555 426 490 426C410 426 358 485 358 555C358 625 405 670 470 695C550 722 595 770 624 '
       '835C653 770 698 722 778 695C843 670 890 625 890 555C890 485 838 426 758 426C693 426 648 470 624 545Z"/>'
       f'<g fill="{GREEN}"><circle cx="495" cy="554" r="56"/><circle cx="753" cy="554" r="56"/>'
       '<path d="M584 621H666Q688 626 678 646L637 720Q624 737 611 720L572 646Q562 626 584 621Z"/></g>')


def _poly(points, fill="C", extra=""):
    return f'<polygon fill="{fill}" {extra}points="' + " ".join(f"{x:.4g},{y:.4g}" for x, y in points) + '"/>'


def _ring(cx, cy, r, n, start=-90):
    return [(cx + r * cos((start + 360 * i / n) * pi / 180), cy + r * sin((start + 360 * i / n) * pi / 180))
            for i in range(n)]


def _star(cx, cy, r, n=5, inner=.42, fill="C"):
    a, b = _ring(cx, cy, r, n), _ring(cx, cy, r * inner, n, -90 + 180 / n)
    return _poly([p for pair in zip(a, b) for p in pair], fill)


def _line(d, width=8, color="C"):
    return f'<path fill="none" stroke="{color}" stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round" d="{d}"/>'


def _fill(d, color="C"):
    return f'<path fill="{color}" d="{d}"/>'


def _rects(items, color="C", rx=2):
    return "".join(f'<rect fill="{color}" x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}"/>' for x, y, w, h in items)


def _dot(x, y, r, color="C"):
    return f'<circle fill="{color}" cx="{x}" cy="{y}" r="{r}"/>'


MOTIFS = {
    "mountain": _fill("M0 88L26 44L36 58L56 14L100 88Z") + _fill("M56 14L44 41L52 36L57 46L63 37L71 40Z", "A"),
    "hive": "".join(_poly(_ring(x, y, 19, 6, 0), c) for x, y, c in
                    [(50, 20, "C"), (19, 37, "C"), (81, 37, "C"), (50, 55, "A"), (19, 72, "C"), (81, 72, "C")]),
    "wave": _line("M4 32Q19 12 34 32T64 32T96 32", 10) + _line("M4 56Q19 36 34 56T64 56T96 56", 10, "A")
            + _line("M4 80Q19 60 34 80T64 80T96 80", 10),
    "sun": _dot(50, 50, 21) + "".join(f'<rect fill="A" x="46" y="2" width="8" height="18" rx="4" transform="rotate({a} 50 50)"/>'
                                      for a in range(0, 360, 45)),
    "palm": _line("M50 94Q56 66 50 40", 9, "A") + _fill("M50 40Q30 8 4 34Q28 28 50 40ZM50 40Q70 8 96 34Q72 28 50 40Z"
            "M50 40Q22 34 14 66Q30 44 50 40ZM50 40Q78 34 86 66Q70 44 50 40ZM50 40Q38 18 54 4Q60 22 50 40Z"),
    "pine": _rects([(44, 80, 12, 16)], "A") + _fill("M50 4L72 34H62L80 58H68L88 84H12L32 58H20L38 34H28Z"),
    "oak": _rects([(44, 58, 12, 38)], "A") + _dot(50, 26, 22) + _dot(27, 44, 20) + _dot(73, 44, 20) + _dot(50, 48, 20),
    "leaf": _fill("M12 88C4 40 34 8 92 8C94 62 62 94 24 82Z") + _line("M12 94L66 36", 6, "B"),
    "star": _star(50, 52, 48) + _star(50, 52, 24, fill="A"),
    "spark": _star(50, 50, 48, 4, .3) + _star(50, 50, 22, 4, .3, "A"),
    "cube": _poly([(50, 3), (92, 26), (50, 49), (8, 26)], "A") + _poly([(6, 33), (46, 55), (46, 98), (6, 76)])
            + _poly([(94, 33), (54, 55), (54, 98), (94, 76)]),
    "columns": _poly([(50, 6), (96, 32), (4, 32)]) + _rects([(12, 40, 12, 38), (34, 40, 12, 38), (55, 40, 12, 38), (76, 40, 12, 38)], "A")
               + _rects([(4, 84, 92, 11)]),
    "grid": _rects([(x, y, 28, 28) for y in (4, 36, 68) for x in (4, 36, 68) if (x + y) // 32 % 2 == 0])
            + _rects([(x, y, 28, 28) for y in (4, 36, 68) for x in (4, 36, 68) if (x + y) // 32 % 2], "A"),
    "table": _rects([(4 + 32 * i, 8, 28, 16) for i in range(3)], "A")
             + _rects([(4 + 32 * i, 28 + 22 * j, 28, 18) for i in range(3) for j in range(3)]),
    "box": _rects([(2, 14, 96, 22)], "A", 4) + _fill("M8 42H92V88Q92 94 86 94H14Q8 94 8 88Z") + _rects([(34, 54, 32, 11)], "B", 5),
    "database": _fill("M8 22V80C8 100 92 100 92 80V22Z") + '<ellipse fill="A" cx="50" cy="20" rx="42" ry="16"/>'
                + _line("M8 44C8 62 92 62 92 44M8 66C8 84 92 84 92 66", 5, "B"),
    "contour": _line("M8 56C4 24 38 4 60 12S98 40 92 64S44 96 24 88S10 72 8 56Z", 6)
               + _line("M26 54C24 36 46 24 58 30S78 46 74 58S48 76 38 72S27 62 26 54Z", 6, "A") + _dot(51, 51, 7),
    "globe": _dot(50, 50, 46) + _line("M4 50H96M50 4V96M50 4C20 28 20 72 50 96C80 72 80 28 50 4M12 27H88M12 73H88", 4, "B"),
    "orbit": _dot(50, 50, 13, "A") + "".join(f'<ellipse fill="none" stroke="C" stroke-width="6" cx="50" cy="50" rx="46" ry="18" '
                                             f'transform="rotate({a} 50 50)"/>' for a in (0, 60, 120)),
    "bolt": _poly([(62, 0), (12, 58), (44, 58), (32, 100), (88, 38), (56, 38)]),
    "helix": _line("M28 4C28 36 72 32 72 54S28 70 28 96", 9) + _line("M72 4C72 36 28 32 28 54S72 70 72 96", 9, "A")
             + _line("M34 14H66M36 86H64M38 54H62", 5),
    "cross": _fill("M35 6H65V35H94V65H65V94H35V65H6V35H35Z"),
    "torch": _fill("M50 2C78 26 72 50 50 52C28 50 24 30 50 2Z", "A") + _fill("M26 56H74L64 72H36ZM40 76H60L55 98H45Z"),
    "gear": "".join(f'<rect fill="C" x="41" y="2" width="18" height="96" rx="4" transform="rotate({a} 50 50)"/>' for a in (0, 45, 90, 135))
            + _dot(50, 50, 35) + _dot(50, 50, 16, "A"),
    "anchor": _line("M50 28V92M30 42H70M10 60C12 84 34 92 50 92S88 84 90 60", 10) + '<circle fill="none" stroke="A" stroke-width="9" cx="50" cy="16" r="11"/>',
    "ship": _fill("M46 6V62H8Z") + _fill("M54 18V62H88Z", "A") + _fill("M4 70H96L82 94H18Z"),
    "bridge": _line("M2 72H98M24 18V92M76 18V92", 9) + _line("M2 56Q16 50 24 22Q50 92 76 22Q84 50 98 56", 5, "A"),
    "key": '<circle fill="none" stroke="C" stroke-width="13" cx="28" cy="50" r="20"/>' + _line("M48 50H94M76 50V70M92 50V66", 11, "A"),
    "bell": _fill("M50 6C78 6 80 34 82 56L94 76H6L18 56C20 34 22 6 50 6Z") + _dot(50, 86, 11, "A"),
    "compass": '<circle fill="none" stroke="C" stroke-width="9" cx="50" cy="50" r="43"/>'
               + _poly([(68, 24), (58, 58), (42, 42)], "A") + _poly([(32, 76), (58, 58), (42, 42)]),
    "wheat": _line("M50 98V30", 6, "A") + _fill("M50 28Q36 14 50 0Q64 14 50 28Z"
             + "".join(f"M46 {y}Q24 {y} 20 {y - 24}Q42 {y - 22} 46 {y}ZM54 {y}Q76 {y} 80 {y - 24}Q58 {y - 22} 54 {y}Z" for y in (44, 64, 84))),
    "cactus": _line("M50 94V14", 19) + _line("M20 34V48Q20 60 34 60H50M80 26V40Q80 52 66 52H50", 13) + _line("M10 95H90", 6, "A"),
    "diamond": _poly([(24, 12), (76, 12), (98, 40), (50, 96), (2, 40)]) + _line("M4 40H96M24 12L36 40L50 94L64 40L76 12M36 40L50 12L64 40", 4, "B"),
    "book": _fill("M4 18Q28 6 47 20V90Q28 76 4 88Z") + _fill("M96 18Q72 6 53 20V90Q72 76 96 88Z", "A"),
    "skyline": _rects([(4, 44, 20, 50), (52, 32, 20, 62)]) + _rects([(28, 10, 20, 84), (76, 54, 20, 40)], "A"),
    "lamp": _fill("M50 4C80 4 90 38 66 60V72H34V60C10 38 20 4 50 4Z", "A") + _rects([(34, 77, 32, 8), (40, 89, 20, 8)], "C", 4),
    "feather": _fill("M92 6C46 6 14 36 20 82C66 82 94 52 92 6Z") + _line("M8 96L70 28", 6, "A"),

    "lighthouse": _fill("M38 34H62L70 94H30Z") + _rects([(36, 14, 28, 16)], "A") + _poly([(50, 0), (70, 14), (30, 14)])
                  + _line("M28 20L6 12M28 26L6 32M72 20L94 12M72 26L94 32", 5, "A") + _line("M36 54H64M33 74H67", 6, "B"),
    "snowflake": "".join(f'<g transform="rotate({a} 50 50)">' + _line("M50 50V6M38 14L50 26L62 14", 7) + "</g>" for a in range(0, 360, 60)) + _dot(50, 50, 9, "A"),
    "rocket": _fill("M50 2C74 22 74 52 68 72H32C26 52 26 22 50 2Z") + _dot(50, 36, 10, "B") + _fill("M28 52L10 80L30 76ZM72 52L90 80L70 76ZM40 78H60L50 100Z", "A"),
    "pin": _fill("M50 2C78 2 90 22 86 42C80 66 60 84 50 98C40 84 20 66 14 42C10 22 22 2 50 2Z") + _dot(50, 38, 15, "A"),
    "network": _line("M50 50L16 18M50 50L84 18M50 50L14 78M50 50L86 78M16 18H84", 6) + "".join(_dot(x, y, 12) for x, y in [(16, 18), (84, 18), (14, 78), (86, 78)]) + _dot(50, 50, 16, "A"),
    "flask": _fill("M36 4H64V14H60V38L88 84Q92 96 80 96H20Q8 96 12 84L40 38V14H36Z") + _fill("M34 62H66L78 84H22Z", "A"),
    "chart": _rects([(6, 56, 24, 38), (70, 6, 24, 88)]) + _rects([(38, 32, 24, 62)], "A"),
    "shell": _fill("M50 94L6 48C6 0 94 0 94 48Z") + _line("M50 92L24 26M50 92V16M50 92L76 26", 5, "B") + _rects([(34, 86, 32, 10)], "A", 5),
    "flower": "".join(_dot(x, y, 19) for x, y in _ring(50, 50, 29, 6)) + _dot(50, 50, 15, "A"),
    "fish": _fill("M2 50C24 14 58 14 74 46L98 22V78L74 54C58 86 24 86 2 50Z") + _dot(24, 44, 6, "A"),
    "layers": _poly([(50, 4), (96, 28), (50, 52), (4, 28)], "A") + _line("M6 50L50 72L94 50M6 70L50 92L94 70", 9),
    "document": _fill("M14 2H62L88 28V98H14Z") + _fill("M62 2L88 28H62Z", "A") + _line("M28 46H74M28 62H74M28 78H58", 6, "B"),
    "folders": _rects([(20, 6, 60, 40)], "A", 5) + _rects([(12, 20, 76, 40)], "C", 5) + _line("M12 40H88", 4, "B")
               + _fill("M4 44H96V88Q96 94 90 94H10Q4 94 4 88Z") + _rects([(34, 58, 32, 10)], "B", 5),
    "neuron": "".join(_line(f"M50 50L{x:.3g} {y:.3g}", 6) + _dot(round(x, 1), round(y, 1), 7, "A") for x, y in _ring(50, 50, 41, 7)) + _dot(50, 50, 20) + _dot(50, 50, 8, "B"),
    "translate": _fill("M4 6H60V56H34L18 72V56H4Z") + _fill("M66 34H96V82H84V98L68 82H42V62H66Z", "A") + _line("M18 24H46M18 38H38", 6, "B"),
    "heart": _fill("M50 94C6 60 0 36 12 18S44 8 50 28C56 8 76 0 88 18S94 60 50 94Z") + _line("M10 50H34L42 34L54 66L62 50H90", 6, "B"),
    "capitol": _fill("M50 2L54 14C74 18 76 34 76 42H24C24 34 26 18 46 14Z") + _rects([(18, 46, 64, 8), (6, 84, 88, 10)])
               + _rects([(22, 58, 10, 22), (38, 58, 10, 22), (53, 58, 10, 22), (68, 58, 10, 22)], "A"),
    "canal": _line("M10 10H90M10 30H90M26 6V34M74 6V34", 7, "A") + _line("M4 56Q19 42 34 56T64 56T96 56M4 80Q19 66 34 80T64 80T96 80", 9),
    "open-cube": _line("M50 11L88 31V73L50 93L12 73V31ZM12 31L50 52L88 31M50 52V93", 8)
                 + "".join(_dot(x, y, 7) for x, y in [(50, 11), (88, 31), (88, 73), (50, 93), (12, 73), (12, 31)]) + _dot(50, 52, 13, "A"),
    "records": _rects([(4, 4, 38, 60), (58, 4, 38, 60)], "C", 5) + _line("M40 34H60", 8, "A")
               + _line("M14 19H32M14 34H29M68 19H86M71 34H86M14 49H32M68 49H86", 6, "B") + _line("M34 83L46 95L68 76", 9, "A"),
}
