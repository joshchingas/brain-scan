"""Check the Map's arrows against Josh's answer key.

Usage:  python test_map_arrows.py

Redraws each example in ../map-examples/arrows.drawio (one per page) from a small made-up scan, then
compares every arrow with the key: its type, where it leaves and where it enters, its style (rounded or square corners)
and which way each bend turns. It also checks the spacing Josh's drawing fixes, and that the layout check
passes. Run it after every change to the Map code in draw_map.py.

Exact distances may differ from the key where a pill had to move (Josh: 40px unless something is in the
way, then at least 25px clear), so those are checked as rules, not as numbers copied from the key.
"""
import json
import math
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import draw_map as dm  # noqa: E402

KEY = HERE.parent / "map-examples" / "arrows.drawio"

# Tool and asset names as long as Josh's pills are wide, so the lists reach as far as his did: the left
# skill's asset reaches under the right column, which is what pushes the right skill down and makes its
# arrow D step over.
ITEM_WIDTHS = {"tool-left-1": 140, "tool-left-2": 150, "tool-left-3": 100, "asset-left-1": 240,
               "tool-right-1": 140, "tool-right-2": 150, "tool-right-3": 100, "asset-right-1": 240}


def item_label(key_id, width):
    n = max(len(key_id), math.ceil((width - 24) / 5.6))
    return key_id + "x" * (n - len(key_id))


LABEL = {k: item_label(k, w) for k, w in ITEM_WIDTHS.items()}
LABEL.update({"claude": "CLAUDE.md"})


def made_up_scan():
    def use(key_id, kind):
        return {"label": LABEL.get(key_id, key_id), "type": kind, "line": 1}
    tools = lambda side: [use(f"tool-{side}-{i}", "tool") for i in (1, 2, 3)] + [use(f"asset-{side}-1", "asset")]
    skills = [
        {"name": "agent-left", "kind": "agent", "uses": [use("skill-left", "skill")]},
        {"name": "agent-right", "kind": "agent", "uses": tools("right") + [use("skill-right", "skill")]},
        {"name": "workflow", "kind": "workflow", "uses": []},
        {"name": "skill-left", "kind": "skill", "user_can_start": True, "uses": tools("left")},
        {"name": "skill-right", "kind": "skill", "user_can_start": True, "uses": [use("tool-left-2", "tool")]},
        {"name": "skill-parent", "kind": "skill", "uses": [use("skill-child", "skill")]},
        {"name": "skill-child", "kind": "skill", "user_can_start": True, "uses": []},
    ]
    for s in skills:
        s.update(file="x", description="", tags=[])
    return {"project": {"name": "Arrow key", "entry": "CLAUDE.md"}, "skills": skills,
            "connected_apps": [{"name": "app", "level": "looks"}], "vitals": []}


def made_up_scan_g():
    """Page "G": the AL case Josh approved on 2026-12-08. skill-d uses a tool drawn under skill-a, and
    F's way up is blocked by skill-c and its tools, so it takes arrow G."""
    def use(label, kind):
        return {"label": label, "type": kind, "line": 1}
    skills = [
        {"name": "skill-a", "kind": "skill", "uses": [use("tool-shared", "tool")]},
        {"name": "skill-b", "kind": "skill", "uses": [use("skill-c", "skill")]},
        {"name": "skill-c", "kind": "skill", "user_can_start": True,
         "uses": [use("tool-c-1", "tool"), use("tool-c-2", "tool"), use("skill-d", "skill")]},
        {"name": "skill-d", "kind": "skill", "user_can_start": True, "uses": [use("tool-shared", "tool")]},
    ]
    for s in skills:
        s.update(file="x", description="", tags=[])
    return {"project": {"name": "Arrow key G", "entry": "CLAUDE.md"}, "skills": skills, "connected_apps": [],
            "vitals": []}


def made_up_scan_g_down():
    """Page "G: going down": the brain map case Josh approved on 2026-12-08. user-skill (outer right)
    uses a tool drawn under owner-skill (inner right), lower than user-skill, so F can't reach it and
    arrow G goes down to it."""
    def use(label, kind):
        return {"label": label, "type": kind, "line": 1}
    skills = [
        {"name": "left-skill-1", "kind": "skill", "uses": []},
        {"name": "owner-skill", "kind": "skill", "uses": [use("tool-shared", "tool"), use("tool-own", "tool")]},
        {"name": "left-skill-2", "kind": "skill", "uses": []},
        {"name": "user-skill", "kind": "skill", "uses": [use("tool-shared", "tool")]},
    ]
    for s in skills:
        s.update(file="x", description="", tags=[])
    return {"project": {"name": "Arrow key G down", "entry": "CLAUDE.md"}, "skills": skills, "connected_apps": [],
            "vitals": []}


PAGES = {"Arrow key": made_up_scan, "G: way up blocked": made_up_scan_g, "G: going down": made_up_scan_g_down}

# Josh's lesson maps: a folder in ../map-examples with key.drawio (his finished Map, fixed by hand) and
# scan.json (only what the Map is drawn from). The code must draw every arrow the way he did: where it
# leaves, where it enters, which way each bend turns. The exceptions are listed with the reason. These
# folders stay out of the client download, so a missing one is skipped.
LESSON_MAPS = {
    "website-builder": {   # 2026-12-08, his v9: data/brain-scan-lessons/website-builder/
        ("build-website workflow", "assets/asset-report.json"):
            "leaves at 0.8 of its side, Josh's rule for G ('just go with .8'); he drew it at 0.5",
        ("enhance-website workflow", "analyze-assets"):
            "website-optimizer sits the usual 40px under the enhance workflow here, where Josh's drop from "
            "the bottom would cut through it, so the code takes his other route into the side (X-53's)",
    },
    # 2026-12-10: the Zylos scan (13 skills, five reaching into comm-bridge's scripts), whose Map failed
    # with 12 problems. Josh redrew six arrows, one at a time: data/brain-scan-lessons/zylos/ (his file,
    # and a before/after screenshot pair for each). key.drawio is his file with one 3px slip leveled
    # (restart-claude -> c4-send.js ran 297.3 -> 294).
    "zylos": {},
    # 2026-12-11: CowAgent's 10 chat plugins, one pill each in two columns above the connected apps (arrow
    # P), plus a third connected app built out sideways. Josh sketched it on test map B
    # (data/brain-scan-lessons/plugin-pills/); key.drawio is the code's Map he approved ("Everything
    # turned out perfect").
    "plugin-pills": {},
    # 2026-12-14: julirsch/Claude-setup drawn as if every optional add-on were installed: an agent, an
    # index skill with five guides under it, two more index skills, five connected apps with plugin tags
    # and 'not yours' corners. key.drawio is the code's Map Josh approved ("It is great! Save it as a good
    # example of a map to refer to"); his screenshot is in data/brain-scan-lessons/claude-setup/. Two pills
    # are named blender (the connected app and the skill), so 17 of its 18 arrows are checked by name.
    "claude-setup": {},
}


def anchors(style):
    get = lambda k: float(re.search(rf"{k}=([\d.]+)", style).group(1))
    return (get("exitX"), get("exitY")), (get("entryX"), get("entryY"))


def family(style):
    return "square" if "rounded=0" in style else "rounded"


def bends(points, tol=0.5):
    """The directions the route takes, in order: R, L, D or U. tol: how far off straight a leg may be
    (a hand-drawn key can wobble a pixel or two)."""
    out = []
    for (x1, y1), (x2, y2) in zip(points, points[1:]):
        if abs(x2 - x1) < tol and abs(y2 - y1) < tol:
            continue
        if abs(y2 - y1) < tol:
            d = "R" if x2 > x1 else "L"
        elif abs(x2 - x1) < tol:
            d = "D" if y2 > y1 else "U"
        else:
            d = "slanted"
        if not out or out[-1] != d:
            out.append(d)
    return out


def read_key(page):
    d = next(d for d in ET.parse(KEY).getroot().findall("diagram") if d.get("name") == page)
    model = d.find("mxGraphModel").find("root")
    boxes, edges = {}, []
    for c in model:
        g = c.find("mxGeometry")
        if c.get("vertex") == "1" and c.get("id") != "note":
            boxes[c.get("id")] = tuple(float(g.get(k)) for k in ("x", "y", "width", "height"))
        elif c.get("edge") == "1":
            edges.append(c)
    key = []
    for c in edges:
        style = c.get("style")
        (ex, ey), (nx, ny) = anchors(style)
        sx, sy, sw, sh = boxes[c.get("source")]
        tx, ty, tw, th = boxes[c.get("target")]
        pts = [(float(p.get("x")), float(p.get("y"))) for p in c.find("mxGeometry").iter("mxPoint")]
        route = [(sx + sw * ex, sy + sh * ey)] + pts + [(tx + tw * nx, ty + th * ny)]
        key.append({"id": c.get("id"), "type": c.get("id")[0], "src": c.get("source"), "tgt": c.get("target"),
                    "anchors": ((ex, ey), (nx, ny)), "family": family(style), "bends": bends(route)})
    return key


def draw(scan):
    mx = ET.Element("mxfile")
    return dm.draw_map_page(mx, scan, {s["name"]: "ref-" + s["name"] for s in scan["skills"]})


def compare(page, pg):
    """Every arrow on one page of the key against the drawn Map. Returns (fails, arrows matched)."""
    problems, warnings = dm.check([pg])
    problems += dm.check_drawio.check_diagram(pg.diagram)[0]   # the overlap check, as run on saved files
    fails = [f"{page}: layout check: {p}" for p in problems] + [f"{page}: layout warning: {w}" for w in warnings]
    fails += [f"{page}: new arrow drawn: {why}" for _, why in pg.flagged]
    made = pg.map_arrows
    used = set()
    for k in read_key(page):
        src, tgt = LABEL.get(k["src"], k["src"]), LABEL.get(k["tgt"], k["tgt"])
        hits = [i for i, a in enumerate(made) if a["type"] == k["type"] and a["src"].label == src
                and a["tgt"].label == tgt]
        if len(hits) != 1:
            fails.append(f"{page}: {k['id']}: expected one {k['type']} arrow {k['src']} -> {k['tgt']}, found {len(hits)}")
            continue
        used.add(hits[0])
        a = made[hits[0]]
        # The line as draw.io draws it: from the style's exit point, through the bends, to its entry point
        (ex, ey), (nx, ny) = anchors(a["style"])
        drawn = [a["src"].at(ex, ey)] + a["points"][1:-1] + [a["tgt"].at(nx, ny)]
        got = (anchors(a["style"]), family(a["style"]), bends(drawn))
        want = (k["anchors"], k["family"], k["bends"])
        for what, g, w in zip(("leaves/enters at", "corners", "bends"), got, want):
            if g != w:
                fails.append(f"{page}: {k['id']}: {what} {g}, the key has {w}")
    for i, a in enumerate(made):
        if i not in used:
            fails.append(f"{page}: extra arrow not in the key: {a['type']} {a['src'].label} -> {a['tgt'].label}")
    return fails, len(used)


def shapes(diagram, tol=0.5):
    """{(source label, target label): (exit, entry, bends)} for every arrow on a drawn Map page."""
    cells = dm.check_drawio.all_cells(diagram)
    label = {cid: dm.check_drawio.clean(v, limit=None) for cid, (_, v) in cells.items()}
    _, arrows = dm.check_drawio.read_page(diagram)
    out = {}
    for a in arrows:
        style = cells[a["id"]][0].get("style")
        (ex, ey), (nx, ny) = anchors(style)
        out[(label[a["src"]["id"]], label[a["tgt"]["id"]])] = (
            (round(ex, 2), round(ey, 2)), (round(nx, 2), round(ny, 2)), bends(a["route"], tol))
    return out


def compare_lesson(name, allowed):
    """The code's Map for one of Josh's lesson scans against his finished drawing. Returns (fails,
    arrows matched, skipped)."""
    folder = HERE.parent / "map-examples" / name
    if not (folder / "key.drawio").exists():
        return [], 0, True
    scan = json.loads((folder / "scan.json").read_text(encoding="utf-8"))
    for s in scan["skills"]:
        s.update(file="x", description="")
    pg = draw(scan)
    problems, warnings = dm.check([pg])
    problems += dm.check_drawio.check_diagram(pg.diagram)[0]
    fails = [f"{name}: layout check: {p}" for p in problems] + [f"{name}: layout warning: {w}" for w in warnings]
    fails += [f"{name}: no clean route: {why}" for _, why in pg.flagged]
    key = shapes(ET.parse(folder / "key.drawio").getroot().find("diagram"), tol=2.5)   # drawn by hand
    made = shapes(pg.diagram)
    matched = 0
    for k, want in key.items():
        if k not in made:
            fails.append(f"{name}: no arrow {k[0]} -> {k[1]}")
        elif k not in allowed and made[k] != want:
            fails.append(f"{name}: {k[0]} -> {k[1]}: leaves, enters and bends {made[k]}, Josh drew {want}")
        else:
            matched += 1
    fails += [f"{name}: extra arrow {k[0]} -> {k[1]}" for k in made if k not in key]
    return fails, matched, False


def main():
    fails, total = [], 0
    for page, make_scan in PAGES.items():
        f, n = compare(page, draw(make_scan()))
        fails += f
        total += n
    lessons, skipped = 0, []
    for name, allowed in LESSON_MAPS.items():
        f, n, skip = compare_lesson(name, allowed)
        fails += f
        lessons += n
        if skip:
            skipped.append(name)
    pg = draw(made_up_scan())
    made = pg.map_arrows

    # The spacing Josh's drawing fixes (page 1)
    box = {}
    for a in made:
        box[a["src"].label], box[a["tgt"].label] = a["src"], a["tgt"]
    c = box["CLAUDE.md"]

    def expect(what, got, want):
        if abs(got - want) > 0.5:
            fails.append(f"spacing: {what} is {got:g}, should be {want:g}")
    for n in ("agent-left", "agent-right", "workflow", "skill-parent"):
        expect(f"{n} below CLAUDE.md", box[n].y - c.bottom, dm.ROW1_GAP)
    expect("agent-left out from CLAUDE.md", c.x - (box["agent-left"].x + box["agent-left"].w), dm.SIDE_GAP)
    expect("agent-right out from CLAUDE.md", box["agent-right"].x - (c.x + c.w), dm.SIDE_GAP)
    expect("app above CLAUDE.md", c.y - box["app"].bottom, dm.APP_GAP)
    expect("app over agent-left (center)", box["app"].cx, box["agent-left"].cx)
    expect("skill-left under agent-left", box["skill-left"].y - box["agent-left"].bottom, dm.CHILD_GAP)
    expect("skill-child under skill-parent", box["skill-child"].y - box["skill-parent"].bottom, dm.CHILD_GAP)
    for host in ("skill-left", "agent-right"):
        h = box[host]
        for k, it in enumerate(h.items):
            expect(f"{host} item {k + 1} right of the trunk", it.x - (h.x + h.w * 0.75), dm.ITEM_IN)
            expect(f"{host} item {k + 1} below the pill", it.y - h.bottom, dm.ITEM_TOP + dm.ITEM_STEP * k)
    gap = dm.box_gap(box["skill-right"].box, box[LABEL["asset-left-1"]].box)
    if gap < dm.CLEAR - 0.5:
        fails.append(f"spacing: skill-right is {gap:g}px from the left asset, needs {dm.CLEAR}")

    if fails:
        print("FAILED: the Map doesn't match the answer key\n- " + "\n- ".join(fails))
        sys.exit(1)
    print(f"passed: all {total} arrows on {len(PAGES)} pages match the answer key (type, where they leave and enter, corners, "
          f"bends), the spacing matches, and the layout and overlap checks pass")
    done = [n for n in LESSON_MAPS if n not in skipped]
    if done:
        print(f"passed: Josh's lesson maps ({', '.join(done)}): {lessons} arrows drawn the way he drew them "
              f"({sum(len(LESSON_MAPS[n]) for n in done)} with a listed reason to differ), and the map is clean")
    if skipped:
        print(f"skipped (not in this copy): {', '.join(skipped)}")


if __name__ == "__main__":
    main()
