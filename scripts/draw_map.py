"""Draw brain-scan/brain-scan.drawio from brain-scan/scan.json.

Usage:  python draw_map.py <project folder> [--out <folder>]

--out writes everything to another folder (default: <project>/brain-scan), for example when scanning
someone else's project without leaving files in it. scan.json is read from that same folder.

Pages: Map, Access, Data map (if scan.json has one), then one reference page per skill, agent and app plugin.
The format of scan.json is in ../reference.md. After writing the file, it checks its own layout, then
runs check_drawio.py on the saved file, and stops with a list of problems if anything overlaps, an arrow
runs through a box, or two lines from different boxes come closer than 7px. That holds for every arrow,
including new ones not in the answer key yet (Josh, 2026-12-08: a map with an overlap is never done).

Visual rules:
- Color means only how much damage: green only looks, amber changes things, red sends, publishes or spends.
- Gray tags (three words max) name what can make something risky.
- The Map follows Josh's layout in ../map-layout.md (answer key: ../map-examples/arrows.drawio).
- On the Map, tags touch a corner of their box, filling top right, top left, bottom left, bottom right.
- On reference pages, a row's tags go right after its caption, never on the header pill at the top.
"""
import argparse
import json
import os
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_client_map as datamap  # noqa: E402  (bundled next to this file)
import check_drawio  # noqa: E402  (the overlap check on the saved file, bundled next to this file)

INK, MUTED = "#0F172A", "#475569"
RED, AMBER, GREEN, GREY = "#C62828", "#F9A825", "#2E7D32", "#9E9E9E"
LEVELS = {  # Access cell word, color, border width
    "looks": ("ONLY LOOKS", GREEN, 2),
    "changes": ("CHANGES", AMBER, 2),
    "sends": ("SENDS", RED, 3),
    "publishes": ("PUBLISHES", RED, 3),
    "spends": ("SPENDS", RED, 3),
    "byhand": ("BY HAND", "#BDBDBD", 1),
}
UNDO = {  # undo safety: word, color, border width
    "safe": ("SAFE", GREEN, 2),
    "partly": ("PARTLY", AMBER, 2),
    "none": ("NO UNDO", RED, 3),
}
RANK = {"byhand": 0, "looks": 1, "changes": 2, "sends": 3, "publishes": 3, "spends": 3}
RED_WORDS = (("sends", "sends"), ("publishes", "publishes"), ("spends", "spends money"))
DOT = {"looks": GREEN, "changes": AMBER, "sends": RED, "publishes": RED, "spends": RED, "byhand": GREY}
GRAY_TAGS = ("reads outside content", "skips approval", "starts itself", "runs unattended", "not yours")
OLD_TAG_NAMES = {"runs without asking": "skips approval"}  # renamed by Josh, 2026-12-10
OLD_VITALS_LABELS = {"Runs without asking": "Skips approval"}
TYPES = {  # fill, stroke, font
    "entry point": ("#F5E6C8", "#8B7355", INK),
    "skill": ("#67C6C0", "#4A9E9E", INK),
    "command": ("#67C6C0", "#4A9E9E", INK),
    "agent": ("#FFF176", "#F9A825", INK),
    "data file": ("#81C784", "#388E3C", INK),
    "reference": ("#BDBDBD", "#757575", INK),
    "tool": ("#FF7043", "#E64A19", "#FFFFFF"),
    "asset": ("#CE93D8", "#7B1FA2", INK),
    "folder": ("#BDBDBD", "#757575", INK),   # same gray as a reference: one gray only
    "outside service": ("#90CAF9", "#1565C0", INK),
    "connected app": ("#90CAF9", "#1565C0", INK),
    "workflow": ("#FF6666", "#CC0000", INK),
    "map app": ("#66B2FF", "#0066CC", INK),   # a connected app on the Map (Josh's blue)
    # Josh, 2026-12-11: each of an app's own plugins (CowAgent's chat plugins) is its own pill above
    # the connected apps, with its own page. Brown, so it can't pass for a skill, an app or an asset.
    "app plugin": ("#BCAAA4", "#6D4C41", INK),
}

TAG_H, TAG_TOUCH, GAP = 14, 5, 8
S_TAG = ("rounded=1;whiteSpace=wrap;html=1;arcSize=50;fillColor=#ECEFF1;strokeColor=#607D8B;"
         "fontColor=#0F172A;fontStyle=1;fontSize=8;spacing=0;")
S_RED_TAG = ("rounded=1;whiteSpace=wrap;html=1;arcSize=50;fillColor=#C62828;strokeColor=#C62828;"
             "fontColor=#FFFFFF;fontStyle=1;fontSize=10;")
S_BACK = ("rounded=1;whiteSpace=wrap;html=1;arcSize=50;fillColor=#ECEFF1;strokeColor=#607D8B;"
          "fontColor=#0F172A;fontStyle=4;fontSize=11;")


def text_style(size=11, color=MUTED, bold=False, align="left", italic=False):
    return (f"text;html=1;align={align};verticalAlign=middle;whiteSpace=wrap;fontColor={color};"
            f"fontSize={size};fontStyle={(1 if bold else 0) + (2 if italic else 0)};")


def pill_style(kind, size=12, bold=True, link=False):
    fill, stroke, font = TYPES[kind]
    style = 4 if link else 0
    style += 1 if bold else 0
    return (f"rounded=1;whiteSpace=wrap;html=1;arcSize=50;fillColor={fill};strokeColor={stroke};"
            f"fontColor={font};fontStyle={style};fontSize={size};")


def tag_w(t):
    return int(len(t) * 4.9) + 12


def red_w(t, small=False):
    return int(len(t) * (4.9 if small else 6.2)) + (12 if small else 18)


def words_w(t, per=5.3):
    return int(len(t) * per) + 10


def esc(t):
    return (t or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def short(label, n=44):
    return label if len(label) <= n else label[: n // 2 - 1] + "…" + label[-(n // 2 - 1):]


class Page:
    def __init__(self, mxfile, pid, name):
        self.pid = pid
        d = ET.SubElement(mxfile, "diagram", {"id": pid, "name": name})
        self.model = ET.SubElement(d, "mxGraphModel", {
            "dx": "1400", "dy": "900", "grid": "0", "gridSize": "10", "guides": "1", "tooltips": "1",
            "connect": "1", "arrows": "1", "fold": "1", "page": "1", "pageScale": "1",
            "pageWidth": "1100", "pageHeight": "850", "math": "0", "shadow": "0"})
        self.diagram = d
        self.root = ET.SubElement(self.model, "root")
        self.p = pid + "-"
        ET.SubElement(self.root, "mxCell", {"id": self.p + "0"})
        ET.SubElement(self.root, "mxCell", {"id": self.p + "1", "parent": self.p + "0"})
        self.n = 0
        self.shapes = []   # for the layout check
        self.segments = []

    def size(self, w, h):
        self.model.set("pageWidth", str(int(w)))
        self.model.set("pageHeight", str(int(h)))

    def add(self, value, style, x, y, w, h, kind="shape", host=None, link=None, attrs=None):
        self.n += 1
        cid = f"{self.p}v{self.n}"
        if link or attrs:
            ua = {"label": value}
            if link:
                ua["link"] = link
            ua.update(attrs or {})
            ua["id"] = cid
            uo = ET.SubElement(self.root, "UserObject", ua)
            cell = ET.SubElement(uo, "mxCell", {"parent": self.p + "1", "style": style, "vertex": "1"})
        else:
            cell = ET.SubElement(self.root, "mxCell", {"id": cid, "parent": self.p + "1", "style": style,
                                                       "value": value, "vertex": "1"})
        ET.SubElement(cell, "mxGeometry", {"x": f"{x:.0f}", "y": f"{y:.0f}", "width": f"{w:.0f}",
                                           "height": f"{h:.0f}", "as": "geometry"})
        self.shapes.append({"id": cid, "box": (x, y, w, h), "kind": kind, "host": host, "label": value})
        return cid

    def edge(self, src, tgt, style, points, kind="e"):
        """points: the full route, from the source's exit point to the target's entry point.
        kind: on the Map, the arrow type (A to F, or X for one not in the answer key yet)."""
        self.n += 1
        eid = f"{self.p}e{self.n}" if kind == "e" else f"{self.p}{kind}-{self.n}"
        cell = ET.SubElement(self.root, "mxCell", {"id": eid, "parent": self.p + "1",
                                                   "edge": "1", "source": src, "target": tgt, "style": style})
        geo = ET.SubElement(cell, "mxGeometry", {"relative": "1", "as": "geometry"})
        if len(points) > 2:
            arr = ET.SubElement(geo, "Array", {"as": "points"})
            for x, y in points[1:-1]:
                ET.SubElement(arr, "mxPoint", {"x": f"{x:.0f}", "y": f"{y:.0f}"})
        for a, b in zip(points, points[1:]):
            self.segments.append((a, b, src, tgt, eid))
        return eid

    def text(self, value, x, y, w, h, **kw):
        return self.add(value, text_style(**kw), x, y, w, h, kind="text")

    def gray_tag(self, t, x, y, host):
        return self.add(t, S_TAG, x, y, tag_w(t), TAG_H, kind="tag", host=host)

    def back_button(self, target):
        self.add("← Back to map", S_BACK, 40, 30, 150, 30, link=f"data:page/id,{target}")


# ---------------------------------------------------------------------------------------------- helpers

def plugin_tag(plugin):
    """The gray tag naming the plugin a skill, agent or connected app came from (Josh, 2026-12-10:
    "inbrowse plugin"). None when it came from no plugin."""
    if not plugin:
        return None
    return f"{short(plugin['name'], 20)} plugin"


def box_tags(tags, levels, plugin=None):
    """A box's tags in the order they take its corners (Josh, 2026-12-10): the red tags first, one per
    red word, then the gray tags, then the plugin tag. Each is (text, red)."""
    out = [(w, True) for lvl, w in RED_WORDS if lvl in levels]
    out += [(t, False) for t in GRAY_TAGS if t in tags]
    if plugin_tag(plugin):
        out.append((plugin_tag(plugin), False))
    return out


def entry_tags(e):
    """box_tags for a skill, agent, workflow or command entry in scan.json."""
    return box_tags(e.get("tags", []), {u["level"] for u in e["uses"] if u.get("level") in RED_LEVELS},
                    e.get("plugin"))


def corner_tags(pg, host, box, tags, arrows_top=(), arrows_bottom=(), inside_left=False, walls=()):
    """Place a box's tags (box_tags order) on its corners: top right, top left, bottom left, bottom right.
    A red tag first in line always takes the top right, 70px in from the corner. Tags touch the box and
    slide sideways to stay clear of arrows that meet the top or bottom edge.
    inside_left: keep left-corner tags inside the box's left edge (when a branch line runs just left of it).
    walls: x of arrows running down past the box's sides. A corner where the tag would have to slide
    into one is skipped, and the tag takes the next free corner in the same order.
    Returns the tags that found no corner (Josh: they go on the box's own page only)."""
    px, py, pw, ph = box
    free = ["tr", "tl", "bl", "br"]
    taken_right = taken_bottom_left = None

    def width(t, red):
        return red_w(t) if red else tag_w(t)

    def spot(t, red, slot):
        tw = width(t, red)
        top = slot[0] == "t"
        if red:
            # A red tag is 20px tall. Under the box it reaches no lower than a gray tag would, so it
            # keeps clear of the first tool or asset's tags below it.
            y = py - 12 if top else py + ph + (TAG_H - TAG_TOUCH) - 20
        else:
            y = py - TAG_H + TAG_TOUCH if top else py + ph - TAG_TOUCH
        arrows = arrows_top if top else arrows_bottom
        if slot[1] == "r":
            x = px + pw - tw + 14
            if not top and taken_bottom_left is not None:
                x = max(x, taken_bottom_left + GAP)
            for ax in sorted(arrows):
                if x - GAP < ax < x + tw + GAP:
                    x = ax + GAP
        else:
            x = px + 4 if inside_left else px - 14
            if top and taken_right is not None:
                x = min(x, taken_right - GAP - tw)
            for ax in sorted(arrows, reverse=True):
                if x - GAP < ax < x + tw + GAP:
                    x = ax - GAP - tw
        return x, y, not any(x - GAP < wx < x + tw + GAP for wx in walls)

    left_over = []
    for k, (t, red) in enumerate(tags):
        if not free:
            left_over.append(t)
            continue
        tw = width(t, red)
        if red and k == 0:
            # The first red tag: the top right, as it always was
            slot, x, y = "tr", px + pw - 70, py - 12
            for ax in sorted(arrows_top):
                if x - GAP < ax < x + tw + GAP:
                    x = ax + GAP
            taken_right = px + pw - 70
        else:
            slot = next((s for s in free if spot(t, red, s)[2]), free[0])
            x, y, _ = spot(t, red, slot)
            if slot == "tr":
                taken_right = x
        free.remove(slot)
        if slot == "bl":
            taken_bottom_left = x + tw
        if red:
            pg.add(t, S_RED_TAG, x, y, tw, 20, kind="tag", host=host)
        else:
            pg.gray_tag(t, x, y, host)
    return left_over


def key_line(pg, x, y, red_words=("sends", "publishes", "spends money"), plugin_tags=()):
    """Key: words first, then every tag the group can have, then the plugins on this map, if any."""
    pg.text("Key", 40, y, 40, 24, size=12, color=INK, bold=True)
    groups = [("Red tags: most risky", red_words, True), ("Gray tags: can be risky", GRAY_TAGS, False)]
    if plugin_tags:
        groups.append(("Plugin tags: where it came from", plugin_tags, False))
    for label, tags, red in groups:
        pg.text(label, x, y, words_w(label), 24)
        x += words_w(label) + 4
        for t in tags:
            if red:
                pg.add(t, S_RED_TAG, x, y + 2, red_w(t), 20, kind="tag")
                x += red_w(t) + 8
            else:
                pg.gray_tag(t, x, y + 5, None)
                x += tag_w(t) + 8
        x += 32
    return x


# ---------------------------------------------------------------------------------------------- Map
#
# Josh's layout, taught by hand on 2026-12-08. The rules are in ../map-layout.md and the answer key is
# ../map-examples/arrows.drawio; test_map_arrows.py checks this code against it.
#
# Only CLAUDE.md, connected apps, an app's own plugins, agents, workflows, skills, tools and assets go on
# the Map. Agents, workflows and the skills nothing else runs make the first row under CLAUDE.md (agents
# nearest, then workflows, then skills, alternating left and right). Whatever a pill runs sits straight
# below it, and its tools and assets hang off its bottom-right point. The app's own plugins sit in two
# columns above the connected apps. Every arrow is drawn by one function per arrow type (arrow_a to
# arrow_e, arrow_f for F and G, arrow_d_any, arrow_call for H and I, arrow_p for P). Each tries the answer key's shape
# first, then the straightest clean route; if none is clean, the pill it points to moves. An arrow that
# still has no clean route is drawn the nearest way, listed for Josh, and fails the overlap check.

ROOT_W, ROOT_H, PILL_H = 180, 80, 50
ROW1_GAP = 50                      # CLAUDE.md's bottom to the first row
SIDE_GAP = 20                      # CLAUDE.md's sides to the pills next to them
APP_GAP, APP_STEP = 70, 40         # connected apps: above CLAUDE.md, and side by side
CHILD_GAP = 40                     # a pill to the one it runs, below it
ITEM_IN, ITEM_TOP, ITEM_STEP, ITEM_H = 20, 20, 30, 20   # a tool and asset list (arrow E)
LANE_OUT, LANE_IN = 50, 20         # arrow D's lane: outside a left column, inside a right one
COL_GAP = 40                       # between two columns on the same side
CLEAR = 25                         # Josh: a pill that has to move keeps 25px from everything else
ARROW_CLEAR = 20                   # the room the code aims for between an arrow and a box it doesn't touch
LINE_MIN = check_drawio.LINE_MIN   # Josh: under 7px (line to line, or line to box) is a problem
MOVE_TRIES = 25                    # spots a stuck arrow's pill may try, in all (keeps a hard map to seconds)
TAG_ROOM = 14                      # corner tags stick out this far past a pill
LEFT = 40
# An app's own plugins (Josh, 2026-12-11, CowAgent): two columns above the connected apps. A trunk rises
# from CLAUDE.md's top at each quarter and branches into the side of each plugin facing it.
PLUG_BRANCH = 160                  # a trunk to the plugins' near edges (Josh's right column: about 160px)
PLUG_ROW_GAP = 50                  # between one plugin row (with its tools, assets and tags) and the next
PLUG_GAP = 60                      # the lowest plugin row to the connected apps' tags (or CLAUDE.md's top)
S_ARROW = "edgeStyle=none;html=1;"                    # A, B, C, D, F: black, rounded corners
S_ITEM_ARROW = "endArrow=classic;html=1;rounded=0;"   # E: square corners
NODE_TYPES = ("skill", "agent", "command", "workflow")   # a use of one of these is a call
ITEM_TYPES = ("tool", "asset")
RED_LEVELS = ("sends", "publishes", "spends")
ARROW_TYPES = ("A", "B", "C", "D", "E", "F", "G", "H", "I", "P", "X")   # X: no clean route found


def item_w(label):
    """Even, so the arrow into an item's middle lands on a whole pixel."""
    w = max(110, min(270, int(len(short(label)) * 5.6) + 24))
    return w + w % 2


def big_w(name):
    """A multiple of 4, so the 0.25, 0.5 and 0.75 points arrows use land on whole pixels."""
    w = max(160, int(len(name) * 7.2) + 30)
    return w + (-w) % 4


class MapBox:
    """A pill on the Map, in layout coordinates (CLAUDE.md's top-left corner is 0, 0)."""

    def __init__(self, label, kind, w, h, entry=None):
        self.label, self.kind, self.w, self.h, self.entry = label, kind, w, h, entry
        self.x = self.y = 0.0
        self.side = None          # "L" or "R": its column's side of CLAUDE.md
        self.parent = None        # the pill it sits under
        self.host = None          # a tool or asset: the pill whose list it's in
        self.children, self.items = [], []
        self.tags = []            # (text, red), in the order they take the corners (box_tags)
        self.id = None

    @property
    def box(self):
        return (self.x, self.y, self.w, self.h)

    @property
    def cx(self):
        return self.x + self.w / 2

    @property
    def bottom(self):
        return self.y + self.h

    def at(self, fx, fy):
        return (self.x + self.w * fx, self.y + self.h * fy)


def hang_of(tags, w):
    """How far a pill's corner tags (box_tags order) stick out past its left and right edges. A tag
    wider than half the pill slides past the arrow at the top or bottom center, so it can stick out well
    past 14px. A guess on the safe side: corner_tags may place them closer in."""
    left = right = TAG_ROOM
    for (t, red), slot in zip(tags, ("tr", "tl", "bl", "br")):
        if red and slot == "tr":
            right = max(right, red_w(t) - 70)
            continue
        hang = max(TAG_ROOM, (red_w(t) if red else tag_w(t)) + GAP - (w / 4 if slot == "br" else w / 2))
        if slot[1] == "r":
            right = max(right, hang)
        else:
            left = max(left, hang)
    return left, right


def box_gap(a, b):
    """The distance between two boxes (0 if they touch or overlap)."""
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    dx = max(bx - (ax + aw), ax - (bx + bw), 0)
    dy = max(by - (ay + ah), ay - (by + bh), 0)
    return (dx * dx + dy * dy) ** 0.5


def seg_near(p, q, box, gap):
    """Does the straight segment p-q come within `gap` of the box?"""
    (x1, y1), (x2, y2) = p, q
    bx, by, bw, bh = box
    return (min(x1, x2) < bx + bw + gap and bx - gap < max(x1, x2)
            and min(y1, y2) < by + bh + gap and by - gap < max(y1, y2))


def route_clear(points, boxes, skip):
    return not any(seg_near(p, q, b.box, ARROW_CLEAR - 0.5)
                   for p, q in zip(points, points[1:]) for b in boxes if b not in skip)


def map_arrow(kind, src, tgt, exit_, entry, points, style=S_ARROW, new=None):
    (ex, ey), (nx, ny) = exit_, entry
    style += (f"exitX={ex:g};exitY={ey:g};exitDx=0;exitDy=0;"
              f"entryX={nx:g};entryY={ny:g};entryDx=0;entryDy=0;")
    return {"type": kind, "src": src, "tgt": tgt, "style": style, "points": points, "new": new,
            "exit": (ex, ey), "entry": (nx, ny)}


# The six arrow types. Each one matches the arrows with the same letter in the answer key.

def arrow_a(root, pill):
    """A: CLAUDE.md -> a first-row pill. Leaves the middle of CLAUDE.md's side facing the pill, runs
    out, turns down into the pill's top center. Several A arrows share that point."""
    fx = 0 if pill.side == "L" else 1
    sx, sy = root.at(fx, 0.5)
    return map_arrow("A", root, pill, (fx, 0.5), (0.5, 0), [(sx, sy), (pill.cx, sy), pill.at(0.5, 0)])


def arrow_b(root, app):
    """B: CLAUDE.md -> a connected app. Leaves CLAUDE.md's side a quarter of the way down, runs out,
    turns up into the app's bottom center."""
    fx = 0 if app.side == "L" else 1
    sx, sy = root.at(fx, 0.25)
    return map_arrow("B", root, app, (fx, 0.25), (0.5, 1), [(sx, sy), (app.cx, sy), app.at(0.5, 1)])


def arrow_p(root, plug):
    """P: CLAUDE.md -> one of the app's own plugins (Josh, 2026-12-11). Leaves CLAUDE.md's top at the
    quarter on the plugin's side (0.25 left, 0.75 right), rises up a trunk past the connected apps, turns
    into the middle of the plugin's side facing the trunk. Every plugin on a side shares that trunk."""
    fx, nx = (0.25, 1) if plug.side == "L" else (0.75, 0)
    sx, sy = root.at(fx, 0)
    ex, ey = plug.at(nx, 0.5)
    return map_arrow("P", root, plug, (fx, 0), (nx, 0.5), [(sx, sy), (sx, ey), (ex, ey)])


def arrow_c(parent, child, boxes=(), drawn=()):
    """C: an agent, workflow or parent skill -> the skill it runs, straight down, center to center.
    A second skill (Josh's C-33): down the same trunk, across 20px above the first skill's top, and down
    into the second skill's top center, or its least crowded free spot if the center isn't clean."""
    if abs(parent.cx - child.cx) < 0.5:
        return map_arrow("C", parent, child, (0.5, 1), (0.5, 0), [parent.at(0.5, 1), child.at(0.5, 0)])
    mid = parent.bottom + CHILD_GAP / 2
    cands = []
    for nx in [0.5] + sorted((0.25, 0.75), key=lambda f: abs(child.x + child.w * f - parent.cx), reverse=True):
        tx = child.x + child.w * nx
        cands.append(("C", (0.5, 1), (nx, 0), [parent.at(0.5, 1), (parent.cx, mid), (tx, mid), (tx, child.y)]))
    # Center first; a quarter only when the center has no 20px of room (Josh: the cleanest free spot)
    for need in (ARROW_CLEAR, LINE_MIN):
        for kind, e, n, pts in cands:
            if is_clean(pts, parent, child, boxes, drawn, need):
                return map_arrow("C", parent, child, e, n, pts)
    # Josh's Zylos lesson 06 (2026-12-10): when the way across above the first skill isn't clean (it ran
    # along the top of the parent's own tools), leave the parent's side facing the child at mid height,
    # straight across to a lane beside the child, then down into the child's side facing that lane. The
    # lane beside the child's near side first, then one another arrow into the child's side already uses
    # (join it and ride it in), then the far side.
    fx = 1 if child.cx > parent.cx else 0
    sx, sy = parent.at(fx, 0.5)
    mid = child.y + child.h / 2
    near = child.x - ARROW_CLEAR if fx else child.x + child.w + ARROW_CLEAR
    far = child.x + child.w + ARROW_CLEAR if fx else child.x - ARROW_CLEAR
    joins = [p[0] for a in drawn if a["tgt"] is child and abs(a["points"][-1][1] - mid) < 0.5
             for p, q in legs_of(a["points"]) if abs(p[0] - q[0]) < 0.5 and abs(max(p[1], q[1]) - mid) < 0.5]
    side = []
    for lane in dict.fromkeys(round(v, 1) for v in [near] + joins + [far]):
        if ((lane > sx) if fx else (lane < sx)) and not child.x - 0.5 < lane < child.x + child.w + 0.5:
            nx = 1 if lane > child.cx else 0
            side.append(("C", (fx, 0.5), (nx, 0.5), [(sx, sy), (lane, sy), (lane, mid), child.at(nx, 0.5)]))
    for need in (ARROW_CLEAR, LINE_MIN):
        for kind, e, n, pts in side:
            if is_clean(pts, parent, child, boxes, drawn, need):
                return map_arrow("C", parent, child, e, n, pts)
    _, e, n, pts = cands[0]
    return map_arrow("C", parent, child, e, n, pts,
                     new=f"{parent.label} runs more than one skill: no clean way down to {child.label}")


def arrow_d(root, pill, lane, boxes):
    """D: CLAUDE.md -> a pill under something else that the user can also start. Runs down a lane left
    of the pill's column and into the middle of its side. If the lane would run along CLAUDE.md's edge it
    leaves CLAUDE.md's bottom corner. If something blocks the lane, it steps across above it and drops
    into the pill's top at its left quarter."""
    mid = pill.y + pill.h / 2
    on_edge = [fx for fx in (0, 1) if abs(lane - root.at(fx, 0)[0]) < 1]
    if on_edge:
        exit_ = (on_edge[0], 1)
        pts = [root.at(*exit_)]
    else:
        fx = 0 if pill.side == "L" else 1
        exit_ = (fx, 0.5)
        start = root.at(fx, 0.5)
        pts = [start, (lane, start[1])]
    top = pts[-1][1]
    hits = [b for b in boxes if b is not pill and b is not root
            and seg_near((lane, top), (lane, mid), b.box, ARROW_CLEAR - 0.5)]
    if not hits:
        return map_arrow("D", root, pill, exit_, (0, 0.5), pts + [(lane, mid), (pill.x, mid)])
    step = min(b.y for b in hits) - CLEAR
    ex = pill.x + pill.w * 0.25
    pts += [(lane, step), (ex, step), (ex, pill.y)]
    ok = step > top and route_clear(pts, boxes, {root, pill})
    return map_arrow("D", root, pill, exit_, (0.25, 0), pts,
                     new=None if ok else f"no clear way down from CLAUDE.md to {pill.label}")


def arrow_d_any(root, pill, lane, boxes, drawn):
    """D as the answer key draws it when that's clean. Otherwise (Josh's D-36 and D-37, "as straight as
    possible"): a lane beside either side of the pill, or straight down from CLAUDE.md's bottom (its
    corner, when the lane is at its edge), or the lane another D arrow already uses (one trunk), then one
    turn into the pill's side facing the lane."""
    key = arrow_d(root, pill, lane, boxes)
    if not key["new"] and is_clean(key["points"], root, pill, boxes, drawn):
        return key
    mid = pill.y + pill.h / 2
    lanes = [pill.x + pill.w + off for off in (ARROW_CLEAR, 13, 27, 34)]
    lanes += [pill.x - off for off in (ARROW_CLEAR, 13, 27, 34, LANE_OUT)]
    lanes += [root.x, root.x + root.w]
    lanes += [p[0] for a in drawn if a["src"] is root and a["type"] == "D"
              for p, q in legs_of(a["points"]) if abs(p[0] - q[0]) < 0.5]
    cands = []
    for x in dict.fromkeys(round(v, 1) for v in lanes):
        if pill.x - 0.5 < x < pill.x + pill.w + 0.5 or mid <= root.bottom:
            continue
        side = 1 if x > pill.cx else 0
        if root.x - 0.5 <= x <= root.x + root.w + 0.5:
            fx = (x - root.x) / root.w
            pts = [(x, root.bottom), (x, mid), pill.at(side, 0.5)]
            cands.append(("D", (round(fx, 4), 1), (side, 0.5), pts))
        else:
            fx = 0 if x < root.x else 1
            start = root.at(fx, 0.5)
            cands.append(("D", (fx, 0.5), (side, 0.5), [start, (x, start[1]), (x, mid), pill.at(side, 0.5)]))
    found = best_route(cands, root, pill, boxes, drawn)
    if found:
        _, e, n, pts = found
        return map_arrow("D", root, pill, e, n, pts)
    if not key["new"]:
        key["new"] = f"no clean way down from CLAUDE.md to {pill.label}"
    return key


def arrow_e(host, item):
    """E: a pill -> one of its tools or assets. One trunk from the pill's bottom-right point (0.75, 1),
    a short arrow right into the item's left end. Square corners."""
    tx = host.x + host.w * 0.75
    mid = item.y + item.h / 2
    return map_arrow("E", host, item, (0.75, 1), (0, 0.5), [host.at(0.75, 1), (tx, mid), (item.x, mid)],
                     style=S_ITEM_ARROW)


def facing_end(user, item):
    """Josh, 2026-12-10 (Zylos lesson 01): an arrow into a tool or asset comes into the end that faces
    its caller: the left end (0) when the caller sits to the left, the right end (1) otherwise. When that
    end has no clean way in, the other end (Josh's v9 on the website-builder map: the build workflow sits
    right over analyze-assets, so it comes into asset-report.json's right end)."""
    return 0 if user.cx < item.cx else 1


def route_l(user, item, drawn, nx):
    """Arrow F, the L (Josh's Zylos lessons 01, 02, 04 and 05, 2026-12-10): one turn. Out of the caller's
    top or bottom, whichever faces the item's row, straight up or down to the item's middle, then
    straight into the item's end nx (0 left, 1 right). The center first; when it's taken, the quarter
    nearer the item, then the other one."""
    mid = item.y + item.h / 2
    end = item.x + item.w * nx
    if mid < user.y:
        fy = 0
    elif mid > user.bottom:
        fy = 1
    else:
        return []
    out = []
    for fx in free_spots(user, fy, end, drawn, user):
        x = user.x + user.w * fx
        if (x < end) if nx == 0 else (x > end):   # it comes in from outside the item's end
            out.append(map_arrow("F", user, item, (fx, fy), (nx, 0.5), [user.at(fx, fy), (x, mid), (end, mid)]))
    return out


def routes_g(user, item, nx, spots):
    """Arrow G into the item's end nx: out of the caller's side facing the lane, at each height in spots,
    to a lane beside that end, up or down to the item's row, and in. Lanes 20, 40 and 60px past a right
    end; 40, 60 and 80px past a left end (the item's own trunk runs 20px out there). When another pill's
    arrow already uses a lane, the next one out is clean (Josh's two workflows reading
    asset-report.json)."""
    end = item.x + item.w * nx
    mid = item.y + item.h / 2
    out = []
    for k in ((1, 2, 3) if nx else (2, 3, 4)):
        lane = end + ARROW_CLEAR * k if nx else end - ARROW_CLEAR * k
        fx = 0 if lane < user.x else 1 if lane > user.x + user.w else None
        if fx is None:
            break
        for fy in spots:
            sx, sy = user.at(fx, fy)
            out.append(map_arrow("G", user, item, (fx, fy), (nx, 0.5),
                                 [(sx, sy), (lane, sy), (lane, mid), (end, mid)]))
    return out


def arrow_f(user, item, boxes, drawn=()):
    """Arrows F and G: a pill -> a tool or asset already drawn under something else (map-layout.md).
    The first clean one wins, in this order:
    1. With 20px of room, into the end facing the caller, then into the other end: the L (F; every L in
       Josh's Zylos lessons had 20px), then G leaving its side at 0.8 (Josh, 2026-12-08: the side facing
       its lane), then G leaving that side's corner (Zylos lesson 03: new-session's top corner, so it
       passes above upgrade-claude), top corner first when the item is above.
    2. Under the whole Map (Josh's G-49 on the website-builder map, not an L squeezed 10px past pills).
    3. The same as 1 with only 7px of room (Josh: "a necessary evil, and it's okay").
    The answer key's F leaves the top at three quarters into the right end: its other spots are taken.
    Josh approved G going up on another project's map and going down on the brain map. Nothing clean: the first G,
    listed for Josh."""
    near = facing_end(user, item)
    mid = item.y + item.h / 2
    corners = (0, 1) if mid < user.y + user.h * 0.8 else (1, 0)
    cands = []
    for nx in (near, 1 - near):
        cands += route_l(user, item, drawn, nx) + routes_g(user, item, nx, (0.8,)) + routes_g(user, item, nx, corners)
    for a in cands:
        if is_clean(a["points"], user, item, boxes, drawn, ARROW_CLEAR):
            return a
    found = best_route(route_under(user, item, boxes, drawn), user, item, boxes, drawn)
    if found:
        _, e, n, pts = found
        return map_arrow("G", user, item, e, n, pts)
    for a in cands:
        if is_clean(a["points"], user, item, boxes, drawn, LINE_MIN):
            return a
    first = next((a for a in cands if a["type"] == "G"), None)
    if first is None:
        sx, sy = user.at(0, 0.8)
        lane = item.x + item.w + ARROW_CLEAR
        first = map_arrow("G", user, item, (0, 0.8), (1, 0.5), [(sx, sy), (lane, sy), (lane, mid), (lane - ARROW_CLEAR, mid)])
    first["new"] = f"{user.label} uses {item.label}: neither F nor G has a clear way there"
    return first


def arrow_x(src, tgt, why):
    """Not in the answer key (for example a second skill running one that's already drawn): out of the
    side facing the target, across to it, then into its top or bottom."""
    fx = 1 if tgt.cx > src.cx else 0
    sx, sy = src.at(fx, 0.5)
    entry = (0.5, 0) if tgt.y > sy else (0.5, 1)
    ey = tgt.y if entry[1] == 0 else tgt.bottom
    return map_arrow("X", src, tgt, (fx, 0.5), entry, [(sx, sy), (tgt.cx, sy), (tgt.cx, ey)], new=why)


# Routes Josh taught on the website-builder map (2026-12-08, screenshots 12 to 27 in ../map-examples,
# his finished map is outputs/brain-scan/lessons/website-builder/brain-scan_josh-edit_v9.drawio):
# - Never through a pill, never closer than 7px to another line or a pill (the code aims for 20px).
# - The answer key's shape first. When it isn't clean: the straightest clean route, fewest turns first.
#   For a call: straight across, then a short U 40px under both pills, then under the whole Map, 40px
#   below its lowest pill.
# - A call into a first-row pill (a skill that starts a workflow) is arrow H; a call into a skill drawn
#   under something else (a second workflow running it) is arrow I, into the skill's facing side.
# - Arrows come into the least crowded free spot: a pill's edge has spots at 0.25, 0.5 and 0.75.

def legs_of(points):
    return [(p, q) for p, q in zip(points, points[1:]) if abs(p[0] - q[0]) > 0.5 or abs(p[1] - q[1]) > 0.5]


def turns(points):
    d = ["h" if abs(p[1] - q[1]) < 0.5 else "v" for p, q in legs_of(points)]
    return sum(1 for a, b in zip(d, d[1:]) if a != b)


def length(points):
    return sum(abs(p[0] - q[0]) + abs(p[1] - q[1]) for p, q in zip(points, points[1:]))


def too_close(p1, p2, q1, q2, gap, shared_ok=False):
    """Two straight legs running along each other closer than gap. shared_ok: lying exactly on top of
    each other is fine (one pill's lines sharing a trunk)."""
    if abs(p1[0] - p2[0]) < 0.5 and abs(q1[0] - q2[0]) < 0.5:        # both vertical
        d, a, b = abs(p1[0] - q1[0]), sorted((p1[1], p2[1])), sorted((q1[1], q2[1]))
    elif abs(p1[1] - p2[1]) < 0.5 and abs(q1[1] - q2[1]) < 0.5:      # both horizontal
        d, a, b = abs(p1[1] - q1[1]), sorted((p1[0], p2[0])), sorted((q1[0], q2[0]))
    else:
        return False
    if shared_ok and d < 0.5:
        return False
    return d < gap - 0.5 and min(a[1], b[1]) - max(a[0], b[0]) > 1


def is_clean(points, src, tgt, boxes, drawn, gap=LINE_MIN):
    """The same rules as check_drawio.py: no leg through a box or closer than gap to one (but the two it
    joins), none cutting across its own two boxes, no slanted leg, and no leg closer than LINE_MIN to a
    line of another pill's arrow. Two arrows into the same point may share their last 600px (Josh,
    2026-12-10): one can join the other's line and ride it in."""
    legs = legs_of(points)
    if any(abs(p[0] - q[0]) > 0.5 and abs(p[1] - q[1]) > 0.5 for p, q in legs):
        return False
    for b in boxes:
        if b is src or b is tgt:
            continue
        if any(check_drawio.seg_hits_box(p, q, b.box, edge=gap - 0.5) for p, q in legs):
            return False
    for b in (src, tgt):
        x, y, w, h = b.box
        if any(check_drawio.seg_hits_box(p, q, (x + 2, y + 2, w - 4, h - 4), edge=0) for p, q in legs):
            return False
    for a in drawn:
        mine, theirs = points, a["points"]
        tail, tm, tt = check_drawio.shared_tail(mine, theirs)
        if 0 < tail <= check_drawio.SHARED_END:
            mine, theirs = tm, tt
        same_src = a["src"] is src        # may share one line exactly, else 7px like any other
        if any(too_close(p1, p2, q1, q2, LINE_MIN, shared_ok=same_src)
               for p1, p2 in legs_of(mine) for q1, q2 in legs_of(theirs)):
            return False
    return True


def taken(box, fy, drawn, src=None):
    """The spots (0.25, 0.5 or 0.75) on box's top (fy=0) or bottom (fy=1) edge that arrows already use.
    Another arrow from the same pill may share its spot (one trunk), unless it's the tools' trunk (E)."""
    out = set()
    for a in drawn:
        for b, (fx, y) in ((a["src"], a["exit"]), (a["tgt"], a["entry"])):
            if b is box and abs(y - fy) < 0.01:
                if src is box and b is a["src"] and a["type"] != "E":
                    continue
                out.add(round(fx, 2))
    return out


def free_spots(box, fy, toward_x, drawn, src=None):
    """The free spots on one edge, center first, then the quarter nearer toward_x."""
    quarters = sorted((0.25, 0.75), key=lambda f: abs(box.x + box.w * f - toward_x))
    used = taken(box, fy, drawn, src)
    return [f for f in [0.5] + quarters if f not in used]


def best_route(cands, src, tgt, boxes, drawn):
    """cands: (kind, exit, entry, points), in Josh's order of preference (center spots first, lanes
    20px out first). The clean one with the fewest turns, the earliest in that order on a tie. None if
    none is clean."""
    ok = [(turns(p), k, (kind, e, n, p)) for k, (kind, e, n, p) in enumerate(cands)
          if is_clean(p, src, tgt, boxes, drawn)]
    return min(ok)[-1] if ok else None


def under_floor(boxes):
    """Josh: a route under the whole Map runs 40px below its lowest pill."""
    return max(b.bottom for b in boxes) + CHILD_GAP


def route_under(src, tgt, boxes, drawn):
    """Out of src's bottom, down below the whole Map, across, then up: into an item's end that faces the
    caller by its lane (like G), or into a pill's bottom."""
    out = []
    base = under_floor(boxes)
    for step in range(4):
        floor = base + ARROW_CLEAR * step
        for ex in free_spots(src, 1, tgt.cx, drawn, src):
            sx = src.x + src.w * ex
            if tgt.kind in ITEM_TYPES:
                nx = facing_end(src, tgt)
                mid, end = tgt.y + tgt.h / 2, tgt.x + tgt.w * nx
                for k in (1, 2, 3):
                    lane = end + ARROW_CLEAR * k if nx else end - ARROW_CLEAR * (k + 1)
                    out.append(("under", (ex, 1), (nx, 0.5),
                                [(sx, src.bottom), (sx, floor), (lane, floor), (lane, mid), (end, mid)]))
            else:
                for nx in free_spots(tgt, 1, src.cx, drawn):
                    tx = tgt.x + tgt.w * nx
                    out.append(("under", (ex, 1), (nx, 1),
                                [(sx, src.bottom), (sx, floor), (tx, floor), (tx, tgt.bottom)]))
    return out


def route_straight(src, tgt):
    """Josh's X-50 and X-51: side to side, when both pills sit at the same height."""
    if abs((src.y + src.h / 2) - (tgt.y + tgt.h / 2)) > 0.5:
        return []
    fx = 1 if tgt.cx > src.cx else 0
    return [("straight", (fx, 0.5), (1 - fx, 0.5), [src.at(fx, 0.5), tgt.at(1 - fx, 0.5)])]


def route_u(src, tgt, drawn):
    """Josh's first X-51: out of src's bottom, down 40px below both pills, across, up into tgt's bottom."""
    floor = max(src.bottom, tgt.bottom) + CHILD_GAP
    out = []
    for ex in free_spots(src, 1, tgt.cx, drawn, src):
        for nx in free_spots(tgt, 1, src.cx, drawn):
            sx, tx = src.x + src.w * ex, tgt.x + tgt.w * nx
            out.append(("U", (ex, 1), (nx, 1), [(sx, src.bottom), (sx, floor), (tx, floor), (tx, tgt.bottom)]))
    return out


def route_into_side(src, tgt, drawn):
    """Josh's X-52 and X-53: a second caller comes into the side of the skill that faces it. Either out
    of its bottom, down to the skill's middle and straight in (X-52), or out of its side to a lane just
    past the skill's near end, down, and in (X-53)."""
    side = 1 if src.cx > tgt.cx else 0               # the skill's side facing the caller
    mid = tgt.y + tgt.h / 2
    near = tgt.x + tgt.w if side else tgt.x
    out = []
    if mid > src.bottom:
        for ex in free_spots(src, 1, tgt.cx, drawn, src):
            x = src.x + src.w * ex
            if (x > near) if side else (x < near):
                out.append(("drop", (ex, 1), (side, 0.5), [(x, src.bottom), (x, mid), (near, mid)]))
        fx = 1 - side                                 # the caller's side facing the skill
        sx, sy = src.at(fx, 0.5)
        for off in (ARROW_CLEAR, 13, 27, 34, 41):
            lane = near + off if side else near - off
            if (lane < sx) if side else (lane > sx):
                out.append(("lane", (fx, 0.5), (side, 0.5), [(sx, sy), (lane, sy), (lane, mid), (near, mid)]))
    return out


def arrow_call(src, tgt, first_row, boxes, drawn):
    """A call the tree doesn't draw as arrow C: a skill that starts a workflow or agent (H), or a second
    caller of a skill drawn under something else (I). The straightest clean route wins."""
    kind = "H" if first_row else "I"
    cands = route_straight(src, tgt) + (route_u(src, tgt, drawn) if first_row else route_into_side(src, tgt, drawn))
    found = best_route(cands, src, tgt, boxes, drawn) or best_route(route_under(src, tgt, boxes, drawn),
                                                                     src, tgt, boxes, drawn)
    if found:
        _, e, n, pts = found
        return map_arrow(kind, src, tgt, e, n, pts)
    why = (f"{src.label} runs {tgt.label}: no clean route (straight, U or under the Map)" if first_row else
           f"{src.label} also runs {tgt.label}, which is drawn under something else: no clean route into its side")
    return arrow_x(src, tgt, why)


def map_tree(scan):
    """Who sits under whom. Returns (entries, names, calls, parent, roots, kids). An app's own plugins
    are left out: they sit in their own columns above the connected apps (layout_map)."""
    entries = {s["name"]: s for s in scan["skills"] if s["kind"] != "app plugin"}
    names = list(entries)
    rank = {"agent": 0, "workflow": 1, "skill": 2, "command": 2}
    calls = {n: list(dict.fromkeys(u["label"] for u in entries[n]["uses"]
                                   if u["type"] in NODE_TYPES and u["label"] in entries and u["label"] != n))
             for n in names}
    # A skill sits under the first thing that runs it: an agent, then a workflow, then a skill.
    # Agents and workflows always hang straight off CLAUDE.md.
    parent = {}

    def under(a, b):
        while a in parent:
            a = parent[a]
            if a == b:
                return True
        return False

    for n in names:
        if entries[n]["kind"] in ("agent", "workflow"):
            continue
        for c in sorted((c for c in names if n in calls[c]), key=lambda c: (rank[entries[c]["kind"]], names.index(c))):
            if not under(c, n):
                parent[n] = c
                break
    roots = sorted((n for n in names if n not in parent), key=lambda n: (rank[entries[n]["kind"]], names.index(n)))
    kids = {n: [c for c in calls[n] if parent.get(c) == n] for n in names}
    return entries, names, calls, parent, roots, kids


def layout_map(scan, root_label):
    """Place every pill and work out every arrow, in layout coordinates."""
    entries, names, calls, parent, roots, kids = map_tree(scan)
    plug_names = [s["name"] for s in scan["skills"] if s["kind"] == "app plugin"]
    every = dict(entries, **{s["name"]: s for s in scan["skills"] if s["kind"] == "app plugin"})
    order = []

    def walk(n):
        order.append(n)
        for c in kids[n]:
            walk(c)
    for r in roots:
        walk(r)

    # Tools and assets: each is drawn once. A file hangs under the pill that writes it; anything else
    # under the first pill (in drawing order) that uses it (Josh, 2026-12-08: a pill's trunk shows
    # what it owns). The app's own plugins come after every skill.
    owner, users_of, info, writer = {}, {}, {}, {}
    for n in order + plug_names:
        for u in every[n]["uses"]:
            if u["type"] not in ITEM_TYPES or u.get("hide_on_map"):
                continue
            lb = u["label"]
            owner.setdefault(lb, n)
            if u.get("writes"):
                writer.setdefault(lb, n)
            who = users_of.setdefault(lb, [])
            if n not in who:
                who.append(n)
            i = info.setdefault(lb, {"type": u["type"], "tags": []})
            i["tags"] += [t for t in u.get("tags", []) if t not in i["tags"]]
    owner.update(writer)
    own = {n: sorted((lb for lb in owner if owner[lb] == n), key=lambda lb: info[lb]["type"] != "tool")
           for n in names + plug_names}

    def direct(n):
        return n in parent and bool(entries[n].get("user_can_start"))

    def tag_hang(n):
        """How far n's tags stick out past its left and right edges (hang_of)."""
        return hang_of(entry_tags(every[n]), big_w(n))

    # How far each column reaches left and right of its pill's center
    child_off = {}

    def core(n):
        """Half the width of the widest pill straight down from n (its first child, theirs, and so on)."""
        return max([big_w(n) / 2] + [core(c) for c in kids[n] if child_off.get(c) == 0])

    def extent(n, side):
        w = big_w(n)
        hang_l, hang_r = tag_hang(n)
        left, right = w / 2 + hang_l, w / 2 + hang_r
        if own[n]:
            right = max(right, w / 4 + ITEM_IN + max(item_w(lb) for lb in own[n]) + TAG_ROOM)
        if direct(n):
            left = max(left, w / 2 + (LANE_OUT if side == "L" else LANE_IN))
        # A second skill sits beside the first one's pill (Josh's v9: frontend-design beside
        # analyze-assets); if the first one's tools and assets are in the way, place() moves it down
        # below them (map-layout.md, Spacing: never squeeze a pill in beside another pill's list)
        edge = None
        for c in kids[n]:
            cl, cr = extent(c, side)
            off = 0 if edge is None else edge + COL_GAP + cl
            child_off[c] = off
            left, right = max(left, cl - off), max(right, off + cr)
            edge = off + big_w(c) / 2 + tag_hang(c)[1]
        return left, right

    root = MapBox(root_label, "entry point", ROOT_W, ROOT_H)
    placed, boxes = [root], {}

    def clear(unit):
        return all(box_gap(m.box, o.box) >= CLEAR - 0.5 for m in unit for o in placed)

    def lay_items(b):
        tx = b.x + b.w * 0.75
        for k, it in enumerate(b.items):
            it.x, it.y = tx + ITEM_IN, b.bottom + ITEM_TOP + ITEM_STEP * k

    def place(n, cx, y, side, par):
        e = entries[n]
        b = MapBox(n, "skill" if e["kind"] == "command" else e["kind"], big_w(n), PILL_H, e)
        b.side, b.parent, b.x, b.y = side, par, cx - big_w(n) / 2, y
        b.tags = entry_tags(e)
        for lb in own[n]:
            it = MapBox(lb, info[lb]["type"], item_w(lb), ITEM_H)
            it.host, it.tags = b, box_tags(info[lb]["tags"], ())
            b.items.append(it)
        lay_items(b)
        # Josh: 40px by default; if anything is in the way, move it until it's 25px clear of everything.
        # A first-row pill moves outward, so the row stays level; anything else moves down.
        dx, dy = (0, 5) if par is not None else ((-5, 0) if side == "L" else (5, 0))
        for _ in range(4000):
            if clear([b] + b.items):
                break
            b.x, b.y = b.x + dx, b.y + dy
            lay_items(b)
        placed.extend([b] + b.items)
        boxes[n] = b
        below = max([b.bottom] + [it.y + it.h for it in b.items]) + CHILD_GAP
        for c in kids[n]:
            b.children.append(place(c, b.cx + child_off[c], below, side, b))
        return b

    edge, first_row = {"L": None, "R": None}, []
    for k, n in enumerate(roots):
        side = "LR"[k % 2]
        left, right = extent(n, side)
        w = big_w(n)
        # The column next to CLAUDE.md sits 20px out from it, measured to its widest pill
        if side == "L":
            cx = -SIDE_GAP - core(n) if edge["L"] is None else edge["L"] - COL_GAP - right
        else:
            cx = ROOT_W + SIDE_GAP + core(n) if edge["R"] is None else edge["R"] + COL_GAP + left
        b = place(n, cx, ROOT_H + ROW1_GAP, side, None)
        edge[side] = b.cx - left if side == "L" else b.cx + right
        first_row.append(b)

    # Connected apps: one pill each above CLAUDE.md, the first over the column next to it, the next ones
    # further out on the same row (Josh, 2026-12-11: "building horizontally"). Neighbors keep APP_STEP
    # between their pills, more when their corner tags would come within 8px of each other.
    apps, app_edge, app_hang = [], {"L": None, "R": None}, {"L": 0, "R": 0}
    inner = {s: next((b for b in first_row if b.side == s), None) for s in "LR"}
    for k, a in enumerate(scan.get("connected_apps", [])):
        side = "LR"[k % 2]
        b = MapBox(a["name"], "map app", big_w(a["name"]), PILL_H)
        b.side = side
        b.tags = box_tags(a.get("tags", []), {a.get("level")} & set(RED_LEVELS), a.get("plugin"))
        hang_l, hang_r = hang_of(b.tags, b.w)
        if app_edge[side] is None:
            cx = inner[side].cx if inner[side] else (
                -SIDE_GAP - b.w / 2 if side == "L" else ROOT_W + SIDE_GAP + b.w / 2)
        else:
            step = max(APP_STEP, app_hang[side] + (hang_r if side == "L" else hang_l) + GAP)
            cx = app_edge[side] - step - b.w / 2 if side == "L" else app_edge[side] + step + b.w / 2
        b.x, b.y = cx - b.w / 2, -APP_GAP - PILL_H
        app_edge[side] = b.x if side == "L" else b.x + b.w
        app_hang[side] = hang_l if side == "L" else hang_r
        apps.append(b)
    placed += apps

    # An app's own plugins (Josh, 2026-12-11, CowAgent's chat plugins): one brown pill each, in two
    # columns above the connected apps, in the order scan.json lists them: the first half on the left,
    # top to bottom, then the rest on the right. A trunk rises from CLAUDE.md's top at the quarter on its
    # side; each plugin's near edge sits PLUG_BRANCH out from it (further when its tags or a left
    # plugin's tools and assets need the room). Each one's tools and assets hang off it like a skill's.
    plugs = []
    if plug_names:
        half = (len(plug_names) + 1) // 2
        trunk = {"L": root.x + root.w * 0.25, "R": root.x + root.w * 0.75}
        for k, n in enumerate(plug_names):
            e = every[n]
            b = MapBox(n, "app plugin", big_w(n), PILL_H, e)
            b.side = "L" if k < half else "R"
            b.tags = entry_tags(e)
            for lb in own[n]:
                it = MapBox(lb, info[lb]["type"], item_w(lb), ITEM_H)
                it.host, it.tags = b, box_tags(info[lb]["tags"], ())
                b.items.append(it)
            plugs.append(b)

        def reach(b):
            """How far b's tags (and, on the left, its tools and assets) reach past its edge facing the trunk."""
            hang_l, hang_r = tag_hang(b.label)
            if b.side == "R":
                return hang_l
            items = max([b.w * 0.75 + ITEM_IN + it.w + TAG_ROOM - b.w for it in b.items], default=0)
            return max(hang_r, items)
        branch = max([PLUG_BRANCH] + [reach(b) + ARROW_CLEAR for b in plugs])

        def below(b):
            """From b's bottom edge to the lowest point of its tools, assets and tags."""
            if not b.items:
                return TAG_ROOM
            return ITEM_TOP + ITEM_STEP * (len(b.items) - 1) + ITEM_H + TAG_ROOM
        floor = min([a.y for a in apps] + [root.y]) - TAG_ROOM - PLUG_GAP
        for side in "LR":
            low = floor
            for b in reversed([b for b in plugs if b.side == side]):
                b.y = low - below(b) - PILL_H
                b.x = trunk["L"] - branch - b.w if side == "L" else trunk["R"] + branch
                lay_items(b)
                low = b.y - TAG_ROOM - PLUG_ROW_GAP
        for b in plugs:
            placed.extend([b] + b.items)
            boxes[b.label] = b

    def lane_for(b):
        xs, p = [b.x], b.parent
        while p is not None:
            if abs(p.cx - b.cx) < 0.5:
                xs.append(p.x)
            p = p.parent
        return min(xs) - (LANE_OUT if b.side == "L" else LANE_IN)

    pills = [boxes[n] for n in order] + plugs
    items = {it.label: it for b in pills for it in b.items}

    def route():
        # The fixed shapes first (A, B, P, C, E), then the ones that look for a clean way around them
        arrows = ([arrow_b(root, a) for a in apps] + [arrow_p(root, p) for p in plugs]
                  + [arrow_a(root, b) for b in first_row])
        for b in pills:
            for c in b.children:
                arrows.append(arrow_c(b, c, placed, arrows))
        for b in pills:
            arrows += [arrow_e(b, it) for it in b.items]
        for b in pills:
            if direct(b.label):
                arrows.append(arrow_d_any(root, b, lane_for(b), placed, arrows))
        for lb, who in users_of.items():
            for n in who:
                if n != owner[lb]:   # one at a time: each one sees the lanes the ones before it took
                    arrows.append(arrow_f(boxes[n], items[lb], placed, arrows))
        for n in names:
            for c in calls[n]:
                if parent.get(c) != n:
                    arrows.append(arrow_call(boxes[n], boxes[c], c not in parent, placed, arrows))
        # Keep the drawing order (and so the arrow ids) as before: B, A, C, D, E, then the rest. P comes
        # right after B, so a map without plugins keeps every id it had.
        rank = {"B": 0, "P": 0.5, "A": 1, "C": 2, "D": 3, "E": 4}
        arrows.sort(key=lambda a: rank.get(a["type"], 5))
        return arrows

    def unit_of(b):
        """A pill with its tools and assets and everything under it: they move together."""
        out = [b] + b.items
        for c in b.children:
            out += unit_of(c)
        return out

    # Josh, 2026-12-08: the pill moves, not the arrow. When an arrow has no clean route, the pill it
    # points to (never a first-row pill) tries the nearest spots, sideways or down, that keep it 25px
    # clear of everything else, and takes the first one that leaves fewer arrows without a clean route.
    # Capped, so a map this can't fix fails in seconds; the overlap check then lists what's left.
    arrows = route()
    budget = [MOVE_TRIES]
    for _ in range(len(pills)):
        stuck = [a for a in arrows if a["new"]]
        movers = []
        for a in stuck:
            p = a["tgt"].host if a["tgt"].kind in ITEM_TYPES else a["tgt"]
            if p is not None and p.parent is not None and p not in movers:
                movers.append(p)
        better = None
        for p in movers:
            unit = unit_of(p)
            others = [o for o in placed if o not in unit]
            for d in range(20, 220, 20):
                for dx, dy in ((-d, 0), (d, 0), (0, d), (-d, d), (d, d)):
                    if budget[0] <= 0:
                        break
                    for u in unit:
                        u.x, u.y = u.x + dx, u.y + dy
                    if all(box_gap(u.box, o.box) >= CLEAR - 0.5 for u in unit for o in others):
                        budget[0] -= 1
                        trial = route()
                        if sum(1 for t in trial if t["new"]) < len(stuck):
                            better = trial
                            break
                    for u in unit:
                        u.x, u.y = u.x - dx, u.y - dy
                if better:
                    break
            if better:
                break
        if not better:
            break
        arrows = better
    return root, apps, pills, arrows


def draw_map_page(mx, scan, pages):
    pg = Page(mx, "map", "Map")
    root_label = scan["project"].get("entry") or f"{scan['project']['name']} (no CLAUDE.md or AGENTS.md)"
    root, apps, pills, arrows = layout_map(scan, root_label)
    items = [it for b in pills for it in b.items]
    every = [root] + apps + pills + items

    # Move everything onto the page
    xs = [b.x for b in every] + [x for a in arrows for x, _ in a["points"]]
    ys = [b.y for b in every] + [y for a in arrows for _, y in a["points"]]
    dx, dy = LEFT + TAG_ROOM - min(xs), 40 + TAG_ROOM - min(ys)
    for b in every:
        b.x, b.y = b.x + dx, b.y + dy
    for a in arrows:
        a["points"] = [(x + dx, y + dy) for x, y in a["points"]]

    # With an overview, CLAUDE.md links to its own page and is underlined like the other pills that link
    entry_link = pages.get(ENTRY_KEY)
    root.id = pg.add(esc(root.label), "rounded=0;whiteSpace=wrap;html=1;fillColor=#F5E6C8;strokeColor=#8B7355;"
                     f"fontColor=#0F172A;fontStyle={5 if entry_link else 1};fontSize=14;verticalAlign=middle;",
                     *root.box, kind="pill", link=f"data:page/id,{entry_link}" if entry_link else None)
    for b in apps + pills:
        link = f"data:page/id,{pages[b.label]}" if b.kind != "map app" and b.label in pages else None
        b.id = pg.add(esc(b.label), pill_style(b.kind, 12, link=bool(link)), *b.box, kind="pill", link=link)
    for it in items:
        it.id = pg.add(esc(short(it.label)), pill_style(it.kind, 10, bold=False), *it.box, kind="pill",
                       host=it.host.id)

    # Arrows go in before the tags, so every tag sits on top of any arrow under it (Josh, 2026-12-10: an
    # arrow may start or end under its own pill's tag, and runs behind it)
    pg.flagged = []
    for a in arrows:
        eid = pg.edge(a["src"].id, a["tgt"].id, a["style"], a["points"], kind=a["type"])
        a["id"] = eid
        if a["new"]:
            pg.flagged.append((eid, a["new"]))
    pg.map_arrows = arrows

    # Tags keep clear of the arrows that meet a pill's top and bottom edges, and stay inside the left
    # edge when a lane runs just left of the pill.
    top, bottom = {}, {}
    for a in arrows:
        for b, (x, y) in ((a["src"], a["points"][0]), (a["tgt"], a["points"][-1])):
            if abs(y - b.y) < 0.5:
                top.setdefault(id(b), []).append(x)
            if abs(y - b.bottom) < 0.5:
                bottom.setdefault(id(b), []).append(x)
    verticals = [(p, q) for a in arrows for p, q in zip(a["points"], a["points"][1:]) if p[0] == q[0]]
    # Josh, 2026-12-10: four corners at most; the tags that don't fit go on the pill's own page only
    pg.overflow, pg.app_overflow = {}, {}
    for b in apps + pills + items:
        walls = [p[0] for p, q in verticals
                 if (b.x - 60 < p[0] < b.x or b.x + b.w < p[0] < b.x + b.w + 60)
                 and min(p[1], q[1]) < b.bottom + TAG_H and max(p[1], q[1]) > b.y - TAG_H]
        left_over = corner_tags(pg, b.id, b.box, b.tags, arrows_top=top.get(id(b), []),
                                arrows_bottom=bottom.get(id(b), []), inside_left=b.host is not None, walls=walls)
        if left_over:
            (pg.app_overflow if b in apps else pg.overflow)[b.label] = left_over

    # Key, then a dashed line, then the vitals check
    bottom_y = max([b.bottom for b in every] + [y for a in arrows for _, y in a["points"]])
    width = max([b.x + b.w for b in every] + [x for a in arrows for x, _ in a["points"]]) + TAG_ROOM + 60
    y = bottom_y + 60
    plugins = [plugin_tag(x.get("plugin")) for x in scan["skills"] + scan.get("connected_apps", [])]
    right = key_line(pg, 90, y, plugin_tags=list(dict.fromkeys(p for p in plugins if p)))
    width = max(width, right + 20)
    y += 46
    if scan.get("vitals"):   # the brain diagram's own Map has none
        pg.add("", "line;strokeWidth=1;html=1;strokeColor=#BDBDBD;dashed=1;", 40, y, width - 80, 10, kind="line")
        y += 30
        pg.text("VITALS CHECK", 40, y, 300, 26, size=13, color=INK, bold=True)
        y += 36
    for v in scan.get("vitals", []):
        where = f"&nbsp;&nbsp;<font color=\"{INK}\">&#8594; {esc(v['where'])}</font>" if v.get("where") else ""
        pg.text(f"<b>{esc(v['label'])}:</b> {esc(v['text'])}{where}", 40, y, width - 80, 28)
        y += 32
    pg.size(width, y + 50)
    return pg


def check_map(pg):
    """Josh's Map rules. Returns (problems, warnings). A new arrow (not in the answer key yet) is held to
    the same rules as any other: a map with an overlap is never done (Josh, 2026-12-08)."""
    problems, warnings = [], []
    for a in pg.map_arrows:
        if a["type"] not in ARROW_TYPES:
            problems.append(f"map: arrow {a['id']} isn't one of the arrow types")
        if a["src"].kind in ITEM_TYPES:
            problems.append(f"map: an arrow goes from {a['src'].label} (a {a['src'].kind}) to {a['tgt'].label}: "
                            "tools and assets never point to anything")
        # draw.io starts the line at the style's exit point and ends it at the entry point, so the
        # route must start and end there too, or the first and last legs come out slanted
        ex, ey, nx, ny = (float(re.search(rf"{k}=([\d.]+)", a["style"]).group(1))
                          for k in ("exitX", "exitY", "entryX", "entryY"))
        for end, want in ((a["points"][0], a["src"].at(ex, ey)), (a["points"][-1], a["tgt"].at(nx, ny))):
            if abs(end[0] - want[0]) > 0.5 or abs(end[1] - want[1]) > 0.5:
                problems.append(f"map: {a['src'].label} -> {a['tgt'].label}: the line doesn't start or end "
                                "where its style says")
        if a["type"] == "E" and ("exitX=0.75;exitY=1;" not in a["style"] or "entryX=0;entryY=0.5;" not in a["style"]
                                 or "rounded=0;" not in a["style"]):
            problems.append(f"map: {a['src'].label} -> {a['tgt'].label} must leave the bottom-right point (0.75, 1)")
    pills = [s for s in pg.shapes if s["kind"] == "pill"]

    def related(a, b):
        return a["host"] == b["id"] or b["host"] == a["id"] or (a["host"] and a["host"] == b["host"])
    for i, a in enumerate(pills):
        for b in pills[i + 1:]:
            if not related(a, b) and box_gap(a["box"], b["box"]) < CLEAR - 0.5:
                problems.append(f"map: '{a['label']}' and '{b['label']}' are closer than {CLEAR}px")
    return problems, warnings


# ---------------------------------------------------------------------------------------------- Access

def draw_access_page(mx, scan, pages):
    pg = Page(mx, "access", "Access")
    pg.back_button("map")
    pg.text("Access: what each skill and agent can touch outside this project", 40, 80, 900, 30,
            size=14, color=INK, bold=True)

    # Key line 1: the levels. Key line 2: the gray tags.
    pg.text("Key", 40, 125, 40, 24, size=12, color=INK)
    x = 90
    for word, lvl in (("Only looks  = green", "looks"), ("Changes  = amber", "changes"),
                      ("Publishes, sends or spends  = red", "sends"), ("By hand  = grey", "byhand")):
        _, color, wdt = LEVELS[lvl]
        pg.add("", f"rounded=1;whiteSpace=wrap;html=1;fillColor=#F5F5F5;strokeColor={color};strokeWidth={wdt};",
               x, 127, 36, 20, kind="shape")
        pg.text(word, x + 44, 125, words_w(word, 5.6), 24, size=12, color=INK)
        x += 44 + words_w(word, 5.6) + 22
    pg.text("Gray tags: can be risky", 40, 160, 170, 24, size=12, color=INK)
    x = 215
    for t in GRAY_TAGS:
        pg.gray_tag(t, x, 165, None)
        x += tag_w(t) + 10

    # Who reaches what
    skills = [s for s in scan["skills"] if s["kind"] not in ("agent", "app plugin")]  # skills, commands, workflows
    agents = [s for s in scan["skills"] if s["kind"] == "agent"]
    plugs = [s for s in scan["skills"] if s["kind"] == "app plugin"]
    services, cell = [], {}
    outside = set()
    for s in scan["skills"]:
        for u in s["uses"]:
            if u["type"] != "outside service":
                continue
            if u["label"] not in services:
                services.append(u["label"])
            k = (u["label"], s["name"])
            lvl = u.get("level") or "looks"
            if k not in cell or RANK[lvl] > RANK[cell[k]]:
                cell[k] = lvl
            if "reads outside content" in u.get("tags", []):
                outside.add(u["label"])
    apps = scan.get("connected_apps", [])
    for a in apps:
        if a["name"] not in services:
            services.append(a["name"])
        cell[(a["name"], "__chat__")] = a["level"]
        if "reads outside content" in a.get("tags", []):
            outside.add(a["name"])

    groups = [("SKILLS", [s for s in skills if any(k[1] == s["name"] for k in cell)]),
              ("AGENTS", [s for s in agents if any(k[1] == s["name"] for k in cell)])]
    if plugs:   # the app's own plugins, under the app's own word for them ("CHAT PLUGINS")
        groups.append((f"{plugs[0].get('group') or 'app plugin'}s".upper(),
                       [s for s in plugs if any(k[1] == s["name"] for k in cell)]))
    if apps:
        groups.append(("ANY CHAT (no skill)", [{"name": "__chat__", "kind": "chat"}]))
    groups = [(g, m) for g, m in groups if m]

    y_group, y_head, y0 = 230, 270, 320
    pg.text("SERVICES", 40, y_head, 200, 30, bold=True)
    colx, x = {}, 250
    for gi, (gname, members) in enumerate(groups):
        if gi:
            pg.add("", "line;strokeWidth=1;direction=south;html=1;strokeColor=#BDBDBD;dashed=1;",
                   x - 28, y_group, 6, 0, kind="line")  # height set below
            x += 0
        gx = x
        for m in members:
            colx[m["name"]] = x
            if m["name"] == "__chat__":
                pg.text("Connected apps", x, y_head, 170, 30, color=INK, bold=True, align="center")
            else:
                hid = pg.add(esc(m["name"]), text_style(11, INK, align="center").replace("fontStyle=0;", "fontStyle=5;"),
                             x, y_head, 170, 30, kind="text", link=f"data:page/id,{pages[m['name']]}")
                if "starts itself" in m.get("tags", []):
                    pg.gray_tag("starts itself", x + (170 - tag_w("starts itself")) / 2, y_head + 33, hid)
            x += 175
        pg.text(gname, gx, y_group, x - 5 - gx, 24, bold=True, align="center")
        x += 50
    grid_right = x - 50 - 5

    y = y0
    for svc in services:
        note = "<br><font style=\"font-size:10px;font-weight:normal;color:#475569\">reads outside content</font>" \
            if svc in outside else ""
        pg.text(esc(svc) + note, 40, y, 200, 36, color=INK, bold=True)
        for name, cx in colx.items():
            lvl = cell.get((svc, name))
            if lvl:
                word, color, wdt = LEVELS[lvl]
                pg.add(word, f"rounded=1;whiteSpace=wrap;html=1;fillColor=#F5F5F5;fontColor=#0F172A;fontStyle=1;"
                       f"fontSize=11;strokeColor={color};strokeWidth={wdt};", cx, y, 170, 36, kind="shape")
            else:
                pg.text("·", cx, y, 170, 36, size=14, color=GREY, align="center")
        y += 46
    grid_bottom = y
    for sh in pg.shapes:  # stretch the dividers down the grid
        if sh["kind"] == "line":
            x0, y0_, w0, _ = sh["box"]
            sh["box"] = (x0, y0_, w0, grid_bottom - y0_ - 10)
    for el in pg.root:
        if el.tag == "mxCell" and (el.get("style") or "").startswith("line;"):
            el.find("mxGeometry").set("height", f"{grid_bottom - y_group - 10:.0f}")
    if not services:
        pg.text("No outside services found.", 40, y0, 600, 30)
        grid_bottom = y0 + 40

    def section(title, y):
        pg.text(title, 40, y, 700, 24, bold=True)
        return y + 32

    def level_row(name, lvl, note, y):
        pg.text(esc(name), 40, y, 380, 36, color=INK, bold=True)
        if lvl:
            word, color, wdt = LEVELS.get(lvl) or UNDO[lvl]
            pg.add(word, f"rounded=1;whiteSpace=wrap;html=1;fillColor=#F5F5F5;fontColor=#0F172A;fontStyle=1;"
                   f"fontSize=11;strokeColor={color};strokeWidth={wdt};", 425, y, 170, 36, kind="shape")
        pg.text(esc(note), 610, y, max(560, grid_right - 610), 36)
        return y + 46

    def none_row(words, y):
        pg.text(words, 40, y, 900, 30)
        return y + 40

    y = section("SKIPS APPROVAL (allowed in settings)", grid_bottom + 24)
    rows = scan.get("runs_without_asking", [])
    for r in rows:
        y = level_row(r["command"], r.get("level"), r.get("note", ""), y)
    if not rows:
        y = none_row("None found: the AI asks before every command.", y)

    y = section("AUTOMATIC RUNS (runs unattended)", y + 12)
    rows = scan.get("automatic_runs", [])
    for r in rows:
        y = level_row(r["what"], r.get("level"), r.get("note", ""), y)
    if not rows:
        y = none_row("None found: no hooks, scheduled tasks or GitHub Actions.", y)

    y = section("KEYS AND PASSWORDS (what a leaked key could do)", y + 12)
    rows = scan.get("keys", [])
    for r in rows:
        y = level_row(f"{r['where']} · {r['name']}", r.get("level"), r.get("note", ""), y)
    if not rows:
        y = none_row("None found.", y)

    y = section("UNDO SAFETY", y + 12)
    undo = scan.get("undo", {})
    y = level_row("This project folder", undo.get("level"), undo.get("note", ""), y)

    y = section("SKILLS SOMEONE ELSE WROTE", y + 12)
    rows = scan.get("not_yours", [])
    for r in rows:
        pg.text(f"<b>{esc(r['name'])}</b> · {esc(r.get('note', ''))}", 40, y, 1100, 30)
        y += 34
    if not rows:
        y = none_row("None found.", y) - 6
    y += 10
    quiet = [s["name"] for s in scan["skills"]   # the app's own plugins are listed under automatic runs instead
             if s["kind"] != "app plugin" and not any(u["type"] == "outside service" for u in s["uses"])]
    if quiet:
        pg.text("No outside services: " + esc(", ".join(quiet)) + ".", 40, y, 1100, 30)
        y += 40
    pg.size(max(grid_right + 60, 1235), y + 50)
    return pg


# ---------------------------------------------------------------------------------------------- reference pages

ENTRY_KEY = "\0entry"     # pages[ENTRY_KEY]: the entry file's page id, when the scan has an overview
ENTRY_PID = "overview"


def entry_name(scan):
    return scan["project"].get("entry") or "Overview"


def draw_entry_page(mx, scan, pid, project, drawio_path):
    """The entry file's page (Josh, 2026-12-10): what the project does, in the simplest terms
    (scan.json's project.overview). The Map's CLAUDE.md links here. Double-clicking the box opens the file."""
    name = entry_name(scan)
    pg = Page(mx, pid, name)
    pg.back_button("map")
    style = ("rounded=0;whiteSpace=wrap;html=1;fillColor=#F5E6C8;strokeColor=#8B7355;fontColor=#0F172A;"
             "fontStyle=1;fontSize=14;verticalAlign=middle;")
    attrs = {}
    entry = scan["project"].get("entry")
    if entry and (project / entry).exists():
        try:
            rel = os.path.relpath(project / entry, start=drawio_path).replace("\\", "/")
        except ValueError:
            rel = str((project / entry).resolve()).replace("\\", "/")
        first = ((project / entry).read_text(encoding="utf-8", errors="replace").splitlines() or [""])[0]
        attrs = {"source_file": entry, "hedietLinkedDataV1_path": rel,
                 "hedietLinkedDataV1_start_line_x-num": "0", "hedietLinkedDataV1_start_col_x-num": "0",
                 "hedietLinkedDataV1_end_line_x-num": "0", "hedietLinkedDataV1_end_col_x-num": str(len(first))}
    pg.add(esc(name), style, 40, 80, 240, 50, kind="pill", attrs=attrs or None)
    desc = ("Entry file: the AI reads it first in every chat here. Double-click the box to open it." if attrs
            else "There's no CLAUDE.md or AGENTS.md in this folder.")
    pg.text(esc(desc), 300, 80, 640, 50, size=12)
    pg.add("<b>What this project does</b>", text_style(14, INK), 40, 160, 560, 30, kind="text")
    # One text box, paragraphs split by a single blank line (Josh, 2026-12-10: separate boxes left too
    # big a gap, since a box's height can only be guessed). Nothing sits below it, so the guess only
    # sizes the page.
    paras = [p.strip() for p in scan["project"].get("overview", "").split("\n\n") if p.strip()]
    lines = sum(max(1, -(-len(p) // 90)) for p in paras) + len(paras) - 1
    h = 20 * lines + 10
    pg.add("<br><br>".join(esc(p) for p in paras),
           text_style(14, INK).replace("verticalAlign=middle", "verticalAlign=top"), 40, 200, 560, h, kind="text")
    pg.size(1000, 200 + h + 60)
    return pg


def line_link(project, ufile, line, text, drawio_path):
    """The Draw.io extension's link to a line of a file: double-click the shape to open it there. The
    extension stores the path relative to the .drawio file itself (as if it were a folder). A plugin's
    file in Claude Code's plugin store can sit on another drive: then the full path."""
    try:
        rel = os.path.relpath(project / ufile, start=drawio_path).replace("\\", "/")
    except ValueError:
        rel = str((project / ufile).resolve()).replace("\\", "/")
    return {"hedietLinkedDataV1_path": rel,
            "hedietLinkedDataV1_start_line_x-num": str(line - 1),
            "hedietLinkedDataV1_start_col_x-num": "0",
            "hedietLinkedDataV1_end_line_x-num": str(line - 1),
            "hedietLinkedDataV1_end_col_x-num": str(len(text))}


def draw_reference_page(mx, scan, s, pid, pages, project, drawio_path, left_over=()):
    """left_over: the tags that found no corner on the Map (corner_tags)."""
    pg = Page(mx, pid, s["name"])
    pg.back_button("map")
    kind = {"agent": "agent", "workflow": "workflow", "entry": "entry point", "app plugin": "app plugin"}.get(s["kind"], "skill")
    style = pill_style(kind, 14)
    if kind == "entry point":
        style = style.replace("rounded=1;", "rounded=0;")
    texts = {s["file"]: (project / s["file"]).read_text(encoding="utf-8", errors="replace").splitlines()}
    first = texts[s["file"]][0] if texts[s["file"]] else ""
    head = pg.add(esc(s["name"]), style, 40, 80, 240, 50, kind="pill",
                  attrs={"source_file": s["file"], **line_link(project, s["file"], 1, first, drawio_path)})
    # Josh, 2026-12-11: the pill is its own file (a skill's instructions, a plugin's code), so say which
    # file that is, right under it
    own = "Its code" if s["kind"] == "app plugin" else "Its instructions"
    pg.add(f"{own}: {esc(s['file'])} · double-click the pill to open it",
           text_style(11, MUTED).replace("whiteSpace=wrap", "whiteSpace=nowrap"), 40, 136, 900, 20, kind="text")
    # An app's own plugin is named with the app's own word for it ("Chat plugin. ")
    group = (s.get("group") or "app plugin").capitalize() + ". " if s["kind"] == "app plugin" else ""
    desc = {"agent": "Agent. ", "workflow": "Workflow. ", "entry": "Entry file. "}.get(s["kind"], group) + s.get("description", "")
    pg.text(esc(desc), 300, 80, 640, 50, size=12)
    # Josh, 2026-12-10: the plugin tag, and any tag that found no corner on the Map, sit along the top
    # pill's top edge, ending where a top-right corner tag ends. The skill's other tags stay on the Map.
    plug = plugin_tag(s.get("plugin"))
    head_tags = list(left_over) + ([plug] if plug and plug not in left_over else [])
    if head_tags:
        tx = 40 + 240 + 14 - sum(tag_w(t) for t in head_tags) - GAP * (len(head_tags) - 1)
        for t in head_tags:
            pg.gray_tag(t, tx, 80 - TAG_H + TAG_TOUCH, head)
            tx += tag_w(t) + GAP

    levels = {u["level"] for u in s["uses"] if u["type"] == "outside service" and u.get("level")}
    used_tags = [t for t in GRAY_TAGS if any(t in u.get("tags", []) for u in s["uses"]) or t in left_over]
    y = 176
    width = 1000
    if levels or used_tags or plug:
        pg.text("Key", 40, 171, 40, 24, size=12, color=INK, bold=True)
        x = 90
        for words, lv in (("Sends, publishes or spends", ("sends", "publishes", "spends")),
                          ("Changes things", ("changes",)), ("Only looks", ("looks",)), ("By hand", ("byhand",))):
            if not levels & set(lv):
                continue
            pg.add("", f"ellipse;whiteSpace=wrap;html=1;aspect=fixed;fillColor={DOT[lv[0]]};strokeColor={DOT[lv[0]]};",
                   x, 177, 12, 12, kind="dot")
            pg.text(words, x + 18, 171, words_w(words, 5.9), 24, size=12, color=INK)
            x += 18 + words_w(words, 5.9) + 20
        if used_tags:
            pg.text("Gray tags: can be risky", x + 6, 171, 160, 24, size=12, color=INK)
            x += 170
            for t in used_tags:
                pg.gray_tag(t, x, 176, None)
                x += tag_w(t) + 10
        if plug:
            label = "Plugin tag: where it came from"
            pg.text(label, x + 6, 171, words_w(label, 5.9), 24, size=12, color=INK)
            x += 6 + words_w(label, 5.9) + 4
            pg.gray_tag(plug, x, 176, None)
            x += tag_w(plug) + 10
        width = max(width, x + 40)
        y = 212
    pg.add("<b>What it uses, in the order the file mentions it</b> · double-click a row to open its line",
           text_style(12, INK), 40, y, 900, 30, kind="text")
    y += 40

    for n, u in enumerate(s["uses"], 1):
        # A row points into the skill's own file, unless it names another (a plugin's second script)
        ufile = u.get("file") or s["file"]
        if ufile not in texts:
            texts[ufile] = (project / ufile).read_text(encoding="utf-8", errors="replace").splitlines()
        src_lines = texts[ufile]
        line = int(u["line"])
        if not 1 <= line <= len(src_lines):
            raise SystemExit(f"{s['name']}: '{u['label']}' points at line {line}, but {ufile} has {len(src_lines)} lines.")
        pg.text(f"{n}.", 40, y, 30, 30, size=12, color=INK, bold=True, align="right")
        ukind = u["type"] if u["type"] in TYPES else "folder"
        is_link = u["type"] in NODE_TYPES and u["label"] in pages
        attrs = line_link(project, ufile, line, src_lines[line - 1], drawio_path)
        rid = pg.add(esc(short(u["label"], 58)), pill_style(ukind, 11, bold=False, link=is_link), 80, y, 320, 30,
                     kind="pill", link=f"data:page/id,{pages[u['label']]}" if is_link else None, attrs=attrs)
        if u["type"] == "outside service" and u.get("level"):
            c = DOT[u["level"]]
            pg.add("", f"ellipse;whiteSpace=wrap;html=1;aspect=fixed;fillColor={c};strokeColor={c};",
                   390, y - 6, 14, 14, kind="dot", host=rid)
        kind = u["type"]
        if kind == "outside service" and "service" in u:
            # Josh, 2026-12-10: say what the service is ("unknown" when the code doesn't say)
            kind = f"outside service: {u['service'] or 'unknown'}"
        # Josh, 2026-12-11: say what the item does there, in plain words ("does"), not the heading it
        # sits under. A scan without "does" still shows the heading.
        middle = u.get("does") or u.get("heading") or "Intro"
        cap = f"{kind} · {middle} · line {line}"
        if ufile != s["file"]:   # a row in another file says which
            cap = f"{kind} · {middle} · {ufile}, line {line}"
        # Josh, 2026-12-10: a row's caption never wraps. It stays on one line and the page widens to fit.
        cap_w = len(cap) * 5.6 + 20
        cid = pg.add(esc(cap), text_style(color=MUTED).replace("whiteSpace=wrap", "whiteSpace=nowrap"),
                     415, y, max(540, cap_w), 30, kind="text")
        tx = 415 + cap_w
        for t in [t for t in GRAY_TAGS if t in u.get("tags", [])]:
            pg.gray_tag(t, tx, y + (30 - TAG_H) / 2, cid)
            tx += tag_w(t) + 8
        width = max(width, tx + 40)
        y += 40
    pg.size(width, y + 60)
    return pg


# ---------------------------------------------------------------------------------------------- checks

def overlaps(a, b, pad=0.5):
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    return ax + pad < bx + bw and bx + pad < ax + aw and ay + pad < by + bh and by + pad < ay + ah


def check(pages):
    """Returns (problems, warnings): the layout rules only the drawing code knows (the Map's arrow types
    and spacing, tags on their own box). Arrows through boxes and lines closer than 7px are checked by
    check_drawio.py, which the callers run on the drawn page or the saved file."""
    problems, warnings = [], []
    for pg in pages:
        solid = [s for s in pg.shapes if s["kind"] in ("pill", "tag", "dot", "shape")]
        for i, a in enumerate(solid):
            for b in solid[i + 1:]:
                if not overlaps(a["box"], b["box"]):
                    continue
                if a["host"] == b["id"] or b["host"] == a["id"]:
                    continue
                if a["host"] and a["host"] == b["host"]:
                    problems.append(f"{pg.pid}: tags '{a['label']}' and '{b['label']}' overlap")
                    continue
                problems.append(f"{pg.pid}: '{a['label']}' overlaps '{b['label']}'")
        # Count crossings (allowed where a route has to cut across a trunk, but kept few)
        crossing_points = set()
        segs = [(a, b, src, eid) for a, b, src, _, eid in pg.segments if a != b]
        def crosses(vert, horiz):
            (vx, va), (_, vb) = vert
            (ha, hy), (hb, _) = horiz
            return min(ha, hb) + 0.5 < vx < max(ha, hb) - 0.5 and min(va, vb) + 0.5 < hy < max(va, vb) - 0.5

        for i, (p1, p2, _, _) in enumerate(segs):
            for q1, q2, _, _ in segs[i + 1:]:
                a_vert, b_vert = p1[0] == p2[0], q1[0] == q2[0]
                a_horiz, b_horiz = p1[1] == p2[1], q1[1] == q2[1]
                if a_vert and b_horiz and crosses((p1, p2), (q1, q2)):
                    crossing_points.add((round(p1[0]), round(q1[1])))
                elif a_horiz and b_vert and crosses((q1, q2), (p1, p2)):
                    crossing_points.add((round(q1[0]), round(p1[1])))
        pg.crossings = len(crossing_points)   # a point counts once, however many arrows share the trunk there
        if pg.pid == "map":
            p, w = check_map(pg)
            problems += p
            warnings += w
    return problems, warnings


# ---------------------------------------------------------------------------------------------- main

def validate(scan, project):
    errs = []

    def check_plugin(name, x):
        p = x.get("plugin")
        if p is not None and not (isinstance(p, dict) and isinstance(p.get("name"), str) and p["name"].strip()):
            errs.append(f"{name}: 'plugin' must be {{\"name\": ..., \"by\": ..., \"where\": ...}} with a name")

    for s in scan.get("skills", []):
        if s.get("kind") not in ("skill", "command", "agent", "workflow", "app plugin"):
            errs.append(f"{s['name']}: kind must be skill, command, agent, workflow or app plugin"
                        + (" (Josh, 2026-12-11: the 'plugins' group pill is now one 'app plugin' entry per plugin)"
                           if s.get("kind") == "plugins" else ""))
        check_plugin(s["name"], s)
        path = (project / s["file"]).resolve()
        if not path.exists():
            errs.append(f"{s['name']}: file not found: {s['file']}")
        elif not path.is_relative_to(project) and not s.get("plugin"):
            errs.append(f"{s['name']}: {s['file']} is outside the project; only a plugin the project switches on "
                        "may be read from outside it (add its 'plugin')")
        for t in s.get("tags", []):
            if t not in GRAY_TAGS:
                errs.append(f"{s['name']}: unknown tag '{t}'")
        for u in s.get("uses", []):
            if u.get("level") and u["level"] not in LEVELS:
                errs.append(f"{s['name']}: unknown level '{u['level']}' on '{u['label']}'")
            if u["type"] not in TYPES and u["type"] not in NODE_TYPES:
                errs.append(f"{s['name']}: unknown type '{u['type']}' on '{u['label']}'")
            for t in u.get("tags", []):
                if t not in GRAY_TAGS:
                    errs.append(f"{s['name']}: unknown tag '{t}' on '{u['label']}'")
            if "does" in u and not (isinstance(u["does"], str) and u["does"].strip()):
                errs.append(f"{s['name']}: 'does' on '{u['label']}' must be a short sentence")
            if "writes" in u and not isinstance(u["writes"], bool):
                errs.append(f"{s['name']}: 'writes' on '{u['label']}' must be true or false")
    names = {s["name"] for s in scan.get("skills", [])}
    called = {u["label"] for s in scan.get("skills", []) for u in s.get("uses", [])
              if u["type"] in NODE_TYPES and u["label"] in names and u["label"] != s["name"]}
    for s in scan.get("skills", []):
        if s["name"] in called and s.get("kind") not in ("agent", "workflow") and \
                not isinstance(s.get("user_can_start"), bool):
            errs.append(f"{s['name']}: something else runs it, so set user_can_start (true if the user can "
                        "also start it with a prompt, false if it only runs from what calls it)")
    if scan.get("undo", {}).get("level") not in (None, *UNDO):
        errs.append(f"undo: level must be one of {', '.join(UNDO)}")
    for a in scan.get("connected_apps", []):
        if a.get("level") not in LEVELS:
            errs.append(f"connected app {a['name']}: unknown level '{a.get('level')}'")
        check_plugin(f"connected app {a['name']}", a)
    if errs:
        raise SystemExit("scan.json has problems:\n- " + "\n- ".join(errs))


def rename_old_tags(scan):
    """A scan.json written before a tag was renamed still draws, with the tag's new name."""
    for e in scan.get("skills", []) + scan.get("connected_apps", []):
        for o in [e] + e.get("uses", []):
            if o.get("tags"):
                o["tags"] = [OLD_TAG_NAMES.get(t, t) for t in o["tags"]]
    for v in scan.get("vitals", []):
        v["label"] = OLD_VITALS_LABELS.get(v.get("label"), v.get("label"))


def main():
    ap = argparse.ArgumentParser(description="Draw brain-scan.drawio from scan.json.")
    ap.add_argument("project")
    ap.add_argument("--out", help="folder for scan.json and the outputs (default: <project>/brain-scan)")
    args = ap.parse_args()
    project = Path(args.project).resolve()
    out_dir = Path(args.out).resolve() if args.out else project / "brain-scan"
    scan = json.loads((out_dir / "scan.json").read_text(encoding="utf-8"))
    rename_old_tags(scan)
    validate(scan, project)

    pages = {}  # skill/agent name -> page id
    for s in scan["skills"]:
        slug = "".join(ch if ch.isalnum() or ch in "-_" else "-" for ch in s["name"].lower())
        pages[s["name"]] = "ref-" + slug
    if scan["project"].get("overview"):
        pages[ENTRY_KEY] = ENTRY_PID

    mx = ET.Element("mxfile", {"host": "brain-scan", "compressed": "false"})
    drawn = [draw_map_page(mx, scan, pages), draw_access_page(mx, scan, pages)]
    if scan.get("data_map"):
        spec = dict(scan["data_map"])
        spec["back_link"] = "map"
        spec.setdefault("business", scan["project"]["name"])
        spec.setdefault("footer", f"Made by brain-scan on {scan['project'].get('scanned', '')}.")
        tmp = ET.Element("mxfile")
        datamap.draw_page(tmp, spec, "datamap", spec.get("title", f"{spec['business']} · Data map"),
                          spec["tools"], set(), False, name="Data map")
        tmp[0].find("mxGraphModel").set("grid", "0")   # Josh, 2026-12-10: no grid on any page
        mx.append(tmp[0])
    out = out_dir / "brain-scan.drawio"
    if ENTRY_KEY in pages:   # the entry file's own page, before the skill pages
        drawn.append(draw_entry_page(mx, scan, ENTRY_PID, project, out))
    left_over = drawn[0].overflow
    for s in scan["skills"]:
        drawn.append(draw_reference_page(mx, scan, s, pages[s["name"]], pages, project, out,
                                         left_over.get(s["name"], ())))
    # Connected apps, tools and assets have no page of their own, so a tag with no corner left is lost
    for name, tags in list(drawn[0].app_overflow.items()) + [(n, t) for n, t in left_over.items() if n not in pages]:
        print(f"warning: {name} has more tags than corners; not shown on the Map: {', '.join(tags)}")

    problems, warnings = check(drawn)
    ET.indent(mx, space="    ")
    out.write_bytes(ET.tostring(mx, encoding="utf-8"))
    if scan.get("data_map"):
        problems += datamap.check(str(out), only={"datamap"})
    # The overlap check on the file as saved (what the user will open)
    problems += [f"{name}: {p}" for name, found in check_drawio.check_file(str(out)) for p in found]
    mp = drawn[0]
    if mp.flagged:
        print("New arrows, not in the answer key yet (drawn the nearest way; show them to Josh):")
        for eid, why in mp.flagged:
            print(f"- {eid}: {why}")
    for w in warnings:
        print(f"warning: {w}")
    if problems:
        raise SystemExit(f"Wrote {out}, but the layout check failed, so the map isn't done:\n- "
                         + "\n- ".join(dict.fromkeys(problems)))
    print(f"wrote {out} ({len(mx)} pages, layout and overlap checks passed; Map: {len(mp.map_arrows)} arrows, "
          f"{mp.crossings} crossing{'s' if mp.crossings != 1 else ''}, {len(mp.flagged)} new)")


if __name__ == "__main__":
    main()
