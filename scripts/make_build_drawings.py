#!/usr/bin/env python3
"""Draw the build-guide assembly drawings from the hendl KiCad board.

Each drawing shows the whole board from the side you work on, with the parts
of that step in ink, parts fitted in earlier steps in mid grey and everything
else as a faint outline. Only footprint outlines and pads are drawn, never
copper, so the output is safe to publish.

    python scripts/make_build_drawings.py path/to/pcb.kicad_pcb

The SVGs land in docs/assets/assembly/ and are committed, so building the manual
does not need the hardware project.
"""

import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "assets" / "assembly"

INK = "#1a1a1a"
DONE = "#9a9a9a"
FAINT = "#d4d4d4"
PAPER = "#ffffff"
FONT = "Gill Sans, Gill Sans MT, Cabin, sans-serif"

PAD = 3.0          # mm of air around the board
LEADER = 7.0       # callout leader length beyond the board edge
FONT_SIZE = 3.4
SCALE = 0.70       # printed size relative to the real board
DETAIL = 0.55      # printed size of the hand-drawn details
CHAR = 0.62 * FONT_SIZE  # rough advance of one uppercase glyph


# ── s-expressions ────────────────────────────────────────────────────────────

def parse(text):
    token = re.compile(r'\(|\)|"(?:\\.|[^"\\])*"|[^\s()]+')
    stack = [[]]
    for match in token.finditer(text):
        t = match.group(0)
        if t == "(":
            stack.append([])
        elif t == ")":
            node = stack.pop()
            stack[-1].append(node)
        else:
            stack[-1].append(t[1:-1] if t[0] == '"' else t)
    return stack[0][0]


def kids(node, name):
    return [c for c in node if isinstance(c, list) and c and c[0] == name]


def kid(node, name):
    found = kids(node, name)
    return found[0] if found else None


def xy(node):
    return float(node[1]), float(node[2])


# ── geometry ─────────────────────────────────────────────────────────────────

class Footprint:
    def __init__(self, node):
        at = kid(node, "at")
        self.x, self.y = xy(at)
        self.rot = float(at[3]) if len(at) > 3 else 0.0
        self.layer = kid(node, "layer")[1]
        self.ref = next(p[2] for p in kids(node, "property") if p[1] == "Reference")
        self.node = node

    @property
    def back(self):
        return self.layer.startswith("B.")

    def to_board(self, lx, ly):
        a = math.radians(self.rot)
        return (self.x + lx * math.cos(a) + ly * math.sin(a),
                self.y - lx * math.sin(a) + ly * math.cos(a))


class View:
    """Board coordinates → drawing coordinates, mirrored when seen from the back."""

    def __init__(self, bbox, back, left, right):
        self.x0, self.y0, self.x1, self.y1 = bbox
        self.back = back
        self.left, self.right = left, right

    def __call__(self, x, y):
        if self.back:
            x = self.x1 - (x - self.x0)
        return x - self.x0 + self.left, y - self.y0 + PAD

    @property
    def size(self):
        return self.x1 - self.x0 + self.left + self.right, self.y1 - self.y0 + 2 * PAD


def f(v):
    return f"{v:.3f}".rstrip("0").rstrip(".")


def three_point_arc(p0, p1, p2):
    (ax, ay), (bx, by), (cx, cy) = p0, p1, p2
    d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    if abs(d) < 1e-9:
        return None
    ux = ((ax * ax + ay * ay) * (by - cy) + (bx * bx + by * by) * (cy - ay) + (cx * cx + cy * cy) * (ay - by)) / d
    uy = ((ax * ax + ay * ay) * (cx - bx) + (bx * bx + by * by) * (ax - cx) + (cx * cx + cy * cy) * (bx - ax)) / d
    r = math.hypot(ax - ux, ay - uy)
    cross = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
    large = 0
    a0 = math.atan2(ay - uy, ax - ux)
    a2 = math.atan2(cy - uy, cx - ux)
    a1 = math.atan2(by - uy, bx - ux)

    def between(a, s, e):  # counter-clockwise from s to e contains a
        return (a - s) % (2 * math.pi) <= (e - s) % (2 * math.pi)

    ccw = between(a1, a0, a2)
    span = (a2 - a0) % (2 * math.pi) if ccw else (a0 - a2) % (2 * math.pi)
    large = 1 if span > math.pi else 0
    sweep = 1 if cross > 0 else 0
    return r, large, sweep


# ── drawing ──────────────────────────────────────────────────────────────────

def graphics(fp, view, side_layers, stroke, width, fill_polys=True):
    out = []
    for g in fp.node:
        if not (isinstance(g, list) and g and g[0].startswith("fp_")):
            continue
        layer = kid(g, "layer")
        if layer is None or layer[1] not in side_layers:
            continue
        kind = g[0]
        P = lambda n: view(*fp.to_board(*xy(n)))
        if kind == "fp_line":
            (x0, y0), (x1, y1) = P(kid(g, "start")), P(kid(g, "end"))
            out.append(f'<line x1="{f(x0)}" y1="{f(y0)}" x2="{f(x1)}" y2="{f(y1)}"/>')
        elif kind == "fp_circle":
            cx, cy = P(kid(g, "center"))
            ex, ey = P(kid(g, "end"))
            out.append(f'<circle cx="{f(cx)}" cy="{f(cy)}" r="{f(math.hypot(ex - cx, ey - cy))}"/>')
        elif kind == "fp_arc":
            p0, p1, p2 = P(kid(g, "start")), P(kid(g, "mid")), P(kid(g, "end"))
            arc = three_point_arc(p0, p1, p2)
            if arc:
                r, large, sweep = arc
                out.append(f'<path d="M{f(p0[0])},{f(p0[1])} A{f(r)},{f(r)} 0 {large} {sweep} {f(p2[0])},{f(p2[1])}"/>')
        elif kind == "fp_rect":
            (x0, y0), (x1, y1) = P(kid(g, "start")), P(kid(g, "end"))
            out.append(f'<rect x="{f(min(x0, x1))}" y="{f(min(y0, y1))}" '
                       f'width="{f(abs(x1 - x0))}" height="{f(abs(y1 - y0))}"/>')
        elif kind == "fp_poly":
            pts = " ".join(f"{f(x)},{f(y)}" for x, y in (P(p) for p in kids(kid(g, "pts"), "xy")))
            fill = stroke if fill_polys else "none"
            out.append(f'<polygon points="{pts}" fill="{fill}"/>')
    if not out:
        return ""
    return (f'<g fill="none" stroke="{stroke}" stroke-width="{width}" '
            f'stroke-linecap="round" stroke-linejoin="round">' + "".join(out) + "</g>")


def pads(fp, view, colour, through_only=False):
    out = []
    for pad in kids(fp.node, "pad"):
        kind, shape = pad[2], pad[3]
        if through_only and kind not in ("thru_hole", "np_thru_hole"):
            continue
        at = kid(pad, "at")
        lx, ly = xy(at)
        angle = float(at[3]) if len(at) > 3 else 0.0
        w, h = (float(v) for v in kid(pad, "size")[1:3])
        cx, cy = view(*fp.to_board(lx, ly))
        rot = -angle if not view.back else angle
        if shape == "circle" or (shape == "custom"):
            out.append(f'<circle cx="{f(cx)}" cy="{f(cy)}" r="{f(min(w, h) / 2)}" fill="{colour}"/>')
        else:
            rx = min(w, h) / 2 if shape == "oval" else (0.25 * min(w, h) if shape == "roundrect" else 0)
            out.append(f'<rect x="{f(cx - w / 2)}" y="{f(cy - h / 2)}" width="{f(w)}" height="{f(h)}" '
                       f'rx="{f(rx)}" fill="{colour}" transform="rotate({f(rot)} {f(cx)} {f(cy)})"/>')
        drill = kid(pad, "drill")
        if drill and len(drill) > 1 and drill[1] != "oval":
            out.append(f'<circle cx="{f(cx)}" cy="{f(cy)}" r="{f(float(drill[1]) / 2)}" fill="{PAPER}"/>')
    return "".join(out)


# The power header footprint has no outline of its own; draw the plastic strip
# of the open 2×5 pin header.
BODIES = {"J7": ((1.27, -5.08), 5.08, 12.7)}


def body(fp, view, colour, width):
    (cx, cy), w, h = BODIES[fp.ref]
    corners = [(cx - w / 2, cy - h / 2), (cx + w / 2, cy - h / 2),
               (cx + w / 2, cy + h / 2), (cx - w / 2, cy + h / 2)]
    pts = " ".join(f"{f(x)},{f(y)}" for x, y in (view(*fp.to_board(*c)) for c in corners))
    return f'<polygon points="{pts}" fill="none" stroke="{colour}" stroke-width="{width}"/>'


def board_outline(board):
    for node in kids(board, "gr_poly"):
        if kid(node, "layer")[1] == "Edge.Cuts":
            pts = [xy(p) for p in kids(kid(node, "pts"), "xy")]
            xs, ys = [p[0] for p in pts], [p[1] for p in pts]
            return min(xs), min(ys), max(xs), max(ys)
    sys.exit("error: no board outline on Edge.Cuts")


def margin(notes, side):
    texts = [n[1] for n in notes if n[2] == side]
    if not texts:
        return PAD
    return LEADER + 1.2 + max(len(t) for t in texts) * CHAR + PAD


def callout(view, board_x, at, text, side):
    """A hairline leader from a board point out to a label beside the board."""
    x, y = view(*at)
    edge_l, _ = view(board_x[1] if view.back else board_x[0], 0)
    edge_r, _ = view(board_x[0] if view.back else board_x[1], 0)
    if side == "left":
        end, tx, anchor = edge_l - LEADER, edge_l - LEADER - 1.2, "end"
    else:
        end, tx, anchor = edge_r + LEADER, edge_r + LEADER + 1.2, "start"
    return (f'<line x1="{f(x)}" y1="{f(y)}" x2="{f(end)}" y2="{f(y)}" stroke="{INK}" stroke-width="0.22"/>'
            f'<circle cx="{f(x)}" cy="{f(y)}" r="0.6" fill="{INK}"/>'
            f'<text x="{f(tx)}" y="{f(y + FONT_SIZE * 0.35)}" text-anchor="{anchor}">{text}</text>')


def break_line(x0, x1, y):
    """A zig-zag cut where the drawing stops short of the bottom of the board."""
    teeth = 14
    step = (x1 - x0) / teeth
    pts = [(x0 - 1.5, y)]
    for i in range(teeth + 1):
        pts.append((x0 + i * step, y + (0.9 if i % 2 else -0.9)))
    pts.append((x1 + 1.5, y))
    return " ".join(f"{f(px)},{f(py)}" for px, py in pts)


def drawing(board, footprints, *, back, ink, done=(), notes=(), until=None):
    outline = board_outline(board)
    bottom = min(until, outline[3]) if until else outline[3]
    bbox = (outline[0], outline[1], outline[2], bottom)
    view = View(bbox, back, margin(notes, "left"), margin(notes, "right"))
    width, height = view.size
    bx0, by0 = view(outline[0], outline[1])
    bx1, _ = view(outline[2], outline[1])
    bx0, bx1 = min(bx0, bx1), max(bx0, bx1)
    by1 = view(0, bottom)[1]
    cut = bottom < outline[3]
    side = ("B.SilkS", "B.Fab") if back else ("F.SilkS", "F.Fab")

    layers = {"faint": [], "done": [], "ink": []}
    for fp in footprints:
        if fp.back != back:
            continue
        group = "ink" if fp.ref in ink else "done" if fp.ref in done else "faint"
        colour = {"ink": INK, "done": DONE, "faint": FAINT}[group]
        weight = {"ink": 0.32, "done": 0.22, "faint": 0.16}[group]
        layers[group].append(graphics(fp, view, side, colour, weight, fill_polys=group != "faint"))
        layers[group].append(pads(fp, view, colour))
        if fp.ref in BODIES:
            layers[group].append(body(fp, view, colour, weight * 1.4))

    if cut:
        edge = (f'<polyline points="{f(bx0)},{f(by1)} {f(bx0)},{f(by0)} {f(bx1)},{f(by0)} {f(bx1)},{f(by1)}" '
                f'fill="none" stroke="{INK}" stroke-width="0.35"/>')
        clip = (f'<clipPath id="cut"><rect x="0" y="0" width="{f(width)}" height="{f(by1)}"/></clipPath>')
        tear = (f'<polygon points="{break_line(bx0, bx1, by1)} {f(bx1 + 1.5)},{f(height)} {f(bx0 - 1.5)},{f(height)}" '
                f'fill="{PAPER}"/>'
                f'<polyline points="{break_line(bx0, bx1, by1)}" fill="none" stroke="{INK}" stroke-width="0.22"/>')
    else:
        edge = (f'<rect x="{f(bx0)}" y="{f(by0)}" width="{f(bx1 - bx0)}" height="{f(by1 - by0)}" '
                f'fill="none" stroke="{INK}" stroke-width="0.35"/>')
        clip = tear = ""

    svg = [
        svg_open(width, height),
        f'<defs>{clip}</defs>' if clip else "",
        f'<g clip-path="url(#cut)">' if clip else "<g>",
        *layers["faint"], *layers["done"], *layers["ink"],
        "</g>",
        tear,
        edge,
        f'<g font-family="{FONT}" font-style="italic" font-weight="700" font-size="{FONT_SIZE}" '
        f'letter-spacing="0.06" fill="{INK}">',
        *(callout(view, (outline[0], outline[2]), *n) for n in notes),
        "</g>",
        "</svg>",
    ]
    return "\n".join(s for s in svg if s)


def svg_open(width, height, scale=SCALE):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {f(width)} {f(height)}" '
            f'width="{f(width * scale)}mm" height="{f(height * scale)}mm">')


def text(x, y, body, anchor="start", size=FONT_SIZE * SCALE / DETAIL, colour=INK):
    return (f'<text x="{f(x)}" y="{f(y)}" text-anchor="{anchor}" font-family="{FONT}" '
            f'font-style="italic" font-weight="700" font-size="{f(size)}" letter-spacing="0.06" '
            f'fill="{colour}">{body}</text>')


# ── details, drawn by hand at a larger scale ────────────────────────────────

def led_detail():
    """A 3 mm LED from the side next to its footprint: long leg +, flat and short leg −."""
    s = ['<g fill="none" stroke="#1a1a1a" stroke-width="0.5" stroke-linejoin="round" stroke-linecap="round">',
         # dome and body
         '<path d="M14,26 L14,12 A7.5,7.5 0 0 1 29,12 L29,26"/>',
         # rim, cut flat on the cathode (left) side
         '<path d="M14,26 L31,26 L31,29 L14,29 Z"/>',
         '<line x1="14" y1="26" x2="14" y2="29" stroke-width="1.4"/>',
         # legs: cathode short, anode long
         '<line x1="18" y1="29" x2="18" y2="50"/>',
         '<line x1="25" y1="29" x2="25" y2="58"/>',
         '</g>',
         text(18, 56, "−", "middle", 6.0),
         text(25, 64.5, "+", "middle", 6.0),
         text(21.5, 72, "SHORT · LONG", "middle"),
         # footprint
         '<rect x="56" y="30" width="9" height="9" fill="#1a1a1a"/>',
         '<circle cx="60.5" cy="34.5" r="2" fill="#ffffff"/>',
         '<circle cx="74.2" cy="34.5" r="4.5" fill="#1a1a1a"/>',
         '<circle cx="74.2" cy="34.5" r="2" fill="#ffffff"/>',
         text(60.5, 49, "−", "middle", 6.0),
         text(74.2, 49, "+", "middle", 6.0),
         text(67.4, 72, "ON THE BOARD", "middle"),
         text(12, 28.6, "FLAT", "end")]
    return svg_open(92, 76, DETAIL) + "".join(s) + "</svg>"


def stack_detail():
    """The panel sandwich from the side: what holds what once the nuts are on."""
    line = 'fill="#ffffff" stroke="#1a1a1a" stroke-width="0.5" stroke-linejoin="round"'
    panel_top, panel_bot, board_top, board_bot = 12, 14, 30, 31.8
    parts = []

    def legs(*xs):
        return "".join(f'<line x1="{x}" y1="{board_top - 1}" x2="{x}" y2="{board_bot + 3}" '
                       f'stroke="#1a1a1a" stroke-width="0.5"/>' for x in xs)

    # jack: body on the board, bushing through the panel, nut on top
    parts += [legs(14, 22), f'<rect x="11" y="{panel_bot}" width="14" height="{board_top - panel_bot}" {line}/>',
              f'<rect x="14.5" y="7" width="7" height="{panel_bot - 7}" {line}/>',
              f'<rect x="12" y="9" width="12" height="3" {line}/>']
    # pot: body on the board, bushing and shaft through the panel, washer and nut on top
    parts += [legs(42, 48), f'<rect x="38" y="22" width="14" height="{board_top - 22}" {line}/>',
              f'<rect x="41.5" y="10" width="7" height="12" {line}/>',
              f'<rect x="43.5" y="0.5" width="3" height="9.5" {line}/>',
              f'<rect x="39.5" y="10.6" width="11" height="1.4" {line}/>',
              f'<rect x="40.5" y="8" width="9" height="2.6" {line}/>']
    # button: switch flush on the board, stem through the panel
    parts += [legs(64, 74), f'<rect x="62" y="25" width="14" height="{board_top - 25}" {line}/>',
              f'<rect x="66.5" y="9.5" width="5" height="15.5" {line}/>']
    # LED: rim against the back of the panel, dome through the hole
    parts += [legs(93, 97),
              "".join(f'<line x1="{x}" y1="{panel_bot + 1.3}" x2="{x}" y2="{board_top}" '
                      f'stroke="#1a1a1a" stroke-width="0.5"/>' for x in (93, 97)),
              f'<path d="M92.5,{panel_bot + 1} L92.5,{panel_top - 1.5} A2.5,2.5 0 0 1 97.5,{panel_top - 1.5} '
              f'L97.5,{panel_bot + 1}" {line}/>',
              f'<rect x="91.5" y="{panel_bot}" width="7" height="1.3" {line}/>']

    panel = (f'<path d="M4,{panel_top} H11.6 M24.4,{panel_top} H39.2 M50.8,{panel_top} H66 M72,{panel_top} H92.3 '
             f'M97.7,{panel_top} H106" stroke="#1a1a1a" stroke-width="0.5"/>'
             f'<rect x="4" y="{panel_top}" width="102" height="{panel_bot - panel_top}" fill="#1a1a1a"/>')
    holes = "".join(f'<rect x="{x0}" y="{panel_top - 0.1}" width="{x1 - x0}" height="{panel_bot - panel_top + 0.2}" '
                    f'fill="#ffffff"/>' for x0, x1 in ((14.4, 21.6), (41.4, 48.6), (66.3, 71.7), (92.4, 97.6)))
    board = f'<rect x="4" y="{board_top}" width="102" height="{board_bot - board_top}" {line}/>'
    labels = (text(18, 44, "JACK", "middle") + text(45, 44, "POT", "middle")
              + text(69, 44, "BUTTON", "middle") + text(95, 44, "LED", "middle")
              + text(109, panel_bot + 0.5, "PANEL") + text(109, board_bot + 0.6, "BOARD"))
    return svg_open(130, 48, DETAIL) + board + panel + holes + "".join(parts) + labels + "</svg>"


def switch_detail():
    """A tactile switch from the side: sitting flush is right, a gap is wrong."""
    def switch(x, tilt):
        return (f'<g transform="rotate({tilt} {x} 30)" fill="none" stroke="#1a1a1a" stroke-width="0.5" '
                f'stroke-linejoin="round">'
                f'<rect x="{x - 9}" y="21" width="18" height="9" fill="#ffffff"/>'
                f'<rect x="{x - 3.5}" y="9" width="7" height="12" fill="#ffffff"/>'
                f'<line x1="{x - 7}" y1="30" x2="{x - 7}" y2="37"/>'
                f'<line x1="{x + 7}" y1="30" x2="{x + 7}" y2="37"/></g>')
    board = ('<g fill="#ffffff" stroke="#1a1a1a" stroke-width="0.5">'
             '<rect x="2" y="30" width="38" height="4"/><rect x="50" y="30" width="38" height="4"/></g>')
    return (svg_open(90, 50, DETAIL) + board + switch(21, 0)
            + switch(69, -8)
            + text(21, 46, "FLUSH", "middle") + text(69, 46, "TILTED", "middle") + "</svg>")


# ── steps ────────────────────────────────────────────────────────────────────

def refs(prefix, numbers):
    return {f"{prefix}{n}" for n in numbers}


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    board = parse(Path(sys.argv[1]).read_text())
    footprints = [Footprint(n) for n in kids(board, "footprint")]
    by_ref = {fp.ref: fp for fp in footprints}

    power = by_ref["J7"]
    pico = by_ref["U8"]

    switches = refs("SW", range(1, 4))
    jacks = refs("J", [1, 2, 3, 4, 5, 6, 8, 9, 10])
    pots = refs("RV", range(1, 7))
    leds = refs("D", range(3, 12))

    stripe = power.to_board(1.27, -11.43)
    plus = power.to_board(1.27, 1.27)
    header = pico.to_board(17.78, -30.48)
    usb = pico.to_board(8.89, 1.5)

    steps = {
        "01-power-header.svg": dict(
            back=True, ink={"J7"}, until=66,
            notes=[(stripe, "RED STRIPE", "left"),
                   (plus, "+12 V", "right")]),
        "02-pico-headers.svg": dict(
            back=True, ink={"U8"}, done={"J7"}, until=98,
            notes=[(usb, "USB END", "left"),
                   (header, "1×20 SOCKETS", "left")]),
        "03-switches.svg": dict(
            back=False, ink=switches, until=98,
            notes=[(by_ref["SW1"].to_board(3.25, 2.25), "SW1", "right"),
                   (by_ref["SW2"].to_board(3.25, 2.25), "SW2", "right"),
                   (by_ref["SW3"].to_board(3.25, 2.25), "SW3", "right")]),
        "04-front-parts.svg": dict(
            back=False, ink=jacks | pots | leds, done=switches,
            notes=[(by_ref["RV1"].to_board(7.5, 2.5), "POTS", "left"),
                   (by_ref["J2"].to_board(0, 0), "JACKS", "left"),
                   (by_ref["D4"].to_board(2.54, 0), "LEDS", "right"),
                   (by_ref["D10"].to_board(0, 0), "SQUARE = −", "right")]),
    }

    files = {name: drawing(board, footprints, **spec) for name, spec in steps.items()}
    files["led-polarity.svg"] = led_detail()
    files["switch-flush.svg"] = switch_detail()
    files["panel-stack.svg"] = stack_detail()

    OUT.mkdir(parents=True, exist_ok=True)
    for name, svg in files.items():
        (OUT / name).write_text(svg + "\n")
        print(f"  {(OUT / name).relative_to(ROOT)}")


if __name__ == "__main__":
    main()
