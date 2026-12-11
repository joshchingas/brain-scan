"""Check a finished .drawio for a jumbled layout: arrows through boxes, boxes on top of each other, and
arrows on top of each other.

Usage:  python check_drawio.py FILE.drawio [--page NAME]

It reads the file as saved (what you see when you open it), not the drawing code's notes, so it also
works on maps Josh has edited by hand. It names every arrow by its id (on the Map, the letter after
"map-" is its type). Exit code 1 if anything is found. draw_map.py runs it on every map it writes.

What counts (Josh, 2026-12-08: "the real issues is where the lines or the arrows go through the pill or
cell body, or if the spacing is anything below 7px"):
- An arrow runs through a box: any part of the line inside a box or on its border, other than the two
  boxes it joins. It may touch those two only where it starts and ends, never cut across their inside.
  It also keeps 7px from any other pill (the code aims for 20px). One exception (Josh, 2026-12-10): an
  arrow may start or end under a tag of its own pill, and run behind that tag on its first or last
  leg. Crossing any other tag still counts.
- Boxes overlap: two boxes cover each other. A tag or dot may sit on the corner or edge of its own box
  (that's where they go), but never on a second box or on another tag.
- Arrows on top of each other: lines from two different boxes running along each other less than 7px
  apart. 7px is "a necessary evil, and it's okay". Lines from the same box may share one trunk
  exactly (otherwise they keep 7px apart too, or they read as a blurred double line), and two
  arrows that end at the same point may share their last stretch into it, up to 600px back from that
  point (Josh, 2026-12-10; it was 40px), however many legs that takes: one arrow can join another's
  line and ride it in.
"""
import argparse
import re
import sys
import xml.etree.ElementTree as ET

EDGE = 0.5         # a line within this of a box's border counts as touching it
LINE_MIN = 7       # Josh: lines from different boxes at least 7px apart
SHARED_END = 600   # two arrows into the same point may share their last 600px (Josh, 2026-12-10; was 40)


def clean(label, limit=40):
    text = re.sub(r"<[^>]+>", " ", label or "")
    text = re.sub(r"&nbsp;|&#\d+;|&\w+;", " ", text)
    return " ".join(text.split())[:limit] or "(no label)"


def num(style, key):
    m = re.search(rf"(?:^|;){key}=([-\d.]+)", style or "")
    return float(m.group(1)) if m else None


def is_badge(style, w):
    """brain-scan's badges, which sit on a corner of their own box by design: gray tags (font size 8),
    red tags (fill #C62828) and the small dots on reference pages."""
    return "fillColor=#C62828" in style or "fontSize=8;" in style or (style.startswith("ellipse") and w <= 20)


def all_cells(diagram):
    """id -> (mxCell, label). A box with a link is stored as <UserObject id=.. label=..><mxCell/>
    </UserObject>: its id and label are on the wrapper. Nothing in the file is changed."""
    cells = {}
    for el in diagram.iter():
        if el.tag in ("UserObject", "object"):
            c = el.find("mxCell")
            if c is not None:
                cells[el.get("id")] = (c, el.get("label", ""))
        elif el.tag == "mxCell" and el.get("id"):
            cells[el.get("id")] = (el, el.get("value", ""))
    return cells


def read_page(diagram):
    cells = all_cells(diagram)

    def origin(cid):
        """Absolute top-left of a cell's parent chain (draw.io stores children relative to their parent)."""
        x = y = 0.0
        c = cells.get(cid, (None, ""))[0]
        while c is not None and c.get("vertex") == "1":
            g = c.find("mxGeometry")
            x += float(g.get("x", 0))
            y += float(g.get("y", 0))
            c = cells.get(c.get("parent"), (None, ""))[0]
        return x, y

    boxes = {}
    for cid, (c, value) in cells.items():
        if c.get("vertex") != "1":
            continue
        g = c.find("mxGeometry")
        style = c.get("style") or ""
        if g is None or style.startswith("line;") or "group" in style.split(";"):
            continue
        px, py = origin(c.get("parent"))
        w = float(g.get("width", 0))
        if style.startswith("text;") and "align=left" in style:
            # Plain left-aligned text: only the words show, so measure them, not the invisible box
            w = min(w, len(clean(value, limit=None)) * (num(style, "fontSize") or 12) * 0.62 + 8)
        boxes[cid] = {"id": cid, "label": clean(value), "parent": c.get("parent"), "badge": is_badge(style, w),
                      "box": (px + float(g.get("x", 0)), py + float(g.get("y", 0)), w, float(g.get("height", 0)))}

    arrows = []
    for cid, (c, _) in cells.items():
        if c.get("edge") != "1":
            continue
        style = c.get("style") or ""
        src, tgt = boxes.get(c.get("source")), boxes.get(c.get("target"))
        if not src or not tgt:
            continue
        pts = [(float(p.get("x")), float(p.get("y"))) for p in c.iter("mxPoint") if p.get("as") is None]

        def end(b, kx, ky):
            x, y, w, h = b["box"]
            fx, fy = num(style, kx), num(style, ky)
            if fx is not None and fy is not None:
                return x + w * fx, y + h * fy
            return x + w / 2, y + h / 2   # no fixed point: draw.io aims at the center

        route = [end(src, "exitX", "exitY")] + pts + [end(tgt, "entryX", "entryY")]
        auto = not pts and "orthogonalEdgeStyle" in style
        arrows.append({"id": cid, "src": src, "tgt": tgt, "route": route, "auto": auto,
                       "name": f"{cid} ({src['label']} -> {tgt['label']})"})
    return boxes, arrows


def seg_hits_box(p, q, box, edge=EDGE):
    """True if the segment p-q touches or passes through box (Liang-Barsky clip)."""
    x, y, w, h = box
    x0, y0, x1, y1 = x - edge, y - edge, x + w + edge, y + h + edge
    if x1 <= x0 or y1 <= y0:
        return False
    (px, py), (qx, qy) = p, q
    dx, dy = qx - px, qy - py
    t0, t1 = 0.0, 1.0
    for d, lo, hi, v in ((dx, x0, x1, px), (dy, y0, y1, py)):
        if abs(d) < 1e-9:
            if not lo <= v <= hi:
                return False
            continue
        a, b = sorted(((lo - v) / d, (hi - v) / d))
        t0, t1 = max(t0, a), min(t1, b)
        if t0 > t1:
            return False
    return True


def dedupe(points):
    """The route without zero-length legs."""
    out = [points[0]]
    for p in points[1:]:
        if abs(p[0] - out[-1][0]) > 0.5 or abs(p[1] - out[-1][1]) > 0.5:
            out.append(p)
    return out


def shared_tail(r1, r2):
    """Two routes that end at the same point: how far back from it they run exactly on top of each other,
    and both routes with that shared stretch cut off (each then ends where they split).
    Returns (0, r1, r2) when the ends differ."""
    a, b = dedupe(list(reversed(r1))), dedupe(list(reversed(r2)))
    if abs(a[0][0] - b[0][0]) > 0.5 or abs(a[0][1] - b[0][1]) > 0.5:
        return 0.0, r1, r2

    def step_to(p, q):
        d = ((q[0] - p[0]) ** 2 + (q[1] - p[1]) ** 2) ** 0.5
        return d, ((q[0] - p[0]) / d, (q[1] - p[1]) / d) if d > 0.5 else None

    cur, i, j, total = a[0], 1, 1, 0.0
    while i < len(a) and j < len(b):
        la, ua = step_to(cur, a[i])
        lb, ub = step_to(cur, b[j])
        if ua is None:
            i += 1
            continue
        if ub is None:
            j += 1
            continue
        if abs(ua[0] - ub[0]) > 0.01 or abs(ua[1] - ub[1]) > 0.01:
            break
        s = min(la, lb)
        cur = (cur[0] + ua[0] * s, cur[1] + ua[1] * s)
        total += s
        if la - s < 0.5:
            cur, i = a[i], i + 1
        if lb - s < 0.5:
            j += 1
    if total < 0.5:
        return 0.0, r1, r2
    return total, list(reversed([cur] + a[i:])), list(reversed([cur] + b[j:]))


def overlap(a, b):
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    return ax + 0.5 < bx + bw and bx + 0.5 < ax + aw and ay + 0.5 < by + bh and by + 0.5 < ay + ah


def inside(inner, outer):
    ix, iy, iw, ih = inner
    ox, oy, ow, oh = outer
    return ox <= ix and oy <= iy and ix + iw <= ox + ow and iy + ih <= oy + oh


def check_diagram(diagram):
    """Returns (problems, number of arrows checked, number left to draw.io to route)."""
    boxes, arrows = read_page(diagram)
    found = []
    # The boxes each tag or dot sits on (they're stored beside their box, not inside it)
    sits_on = {b["id"]: {o["id"] for o in boxes.values() if not o["badge"] and overlap(b["box"], o["box"])}
               for b in boxes.values() if b["badge"]}

    def behind_own_tag(a, tag, legs):
        """Josh, 2026-12-10: an arrow may start or end at a spot one of its own pill's tags covers, and
        run behind that tag. Only the leg that starts (or ends) under the tag may cross it."""
        x, y, w, h = tag["box"]
        under = lambda p: x - EDGE <= p[0] <= x + w + EDGE and y - EDGE <= p[1] <= y + h + EDGE
        ok = []
        if a["src"]["id"] in sits_on[tag["id"]] and under(legs[0][0]):
            ok.append(0)
        if a["tgt"]["id"] in sits_on[tag["id"]] and under(legs[-1][1]):
            ok.append(len(legs) - 1)
        return all(k in ok for k, (p, q) in enumerate(legs) if seg_hits_box(p, q, tag["box"]))

    # 1. Arrows through boxes
    for a in arrows:
        if a["auto"]:
            continue   # draw.io routes it when the file opens; its path isn't in the file
        route = dedupe(a["route"])
        legs = list(zip(route, route[1:])) or [(route[0], route[0])]
        ends = (a["src"]["id"], a["tgt"]["id"])
        hit, near = [], []
        for b in boxes.values():
            if b["id"] in ends or b["parent"] in ends:
                continue
            if any(seg_hits_box(p, q, b["box"]) for p, q in legs):
                if b["badge"] and behind_own_tag(a, b, legs):
                    continue
                hit.append(f"'{b['label']}'")
            elif not b["badge"] and any(seg_hits_box(p, q, b["box"], edge=LINE_MIN - 0.5) for p, q in legs):
                near.append(f"'{b['label']}'")
        for b in (a["src"], a["tgt"]):
            x, y, w, h = b["box"]
            if any(seg_hits_box(p, q, (x + 2, y + 2, w - 4, h - 4), edge=0) for p, q in legs):
                hit.append(f"its own box '{b['label']}'")
        if hit:
            found.append(f"arrow {a['name']} runs through {', '.join(hit)}")
        if near:
            found.append(f"arrow {a['name']} passes closer than {LINE_MIN}px to {', '.join(near)}")

    # 2. Boxes on top of each other
    items = list(boxes.values())
    on = {b["id"]: [] for b in items}   # badge id -> the boxes it sits on
    for i, a in enumerate(items):
        for b in items[i + 1:]:
            if a["parent"] == b["id"] or b["parent"] == a["id"] or not overlap(a["box"], b["box"]):
                continue
            if not a["badge"] and not b["badge"] and (inside(a["box"], b["box"]) or inside(b["box"], a["box"])):
                continue   # a label drawn on its own box
            if a["badge"] != b["badge"]:
                t, host = (a, b) if a["badge"] else (b, a)
                on[t["id"]].append(host["label"])
                continue
            found.append(f"boxes overlap: '{a['label']}' and '{b['label']}'")
    for tid, hosts in on.items():
        if len(hosts) > 1:
            found.append(f"tag '{boxes[tid]['label']}' sits on more than one box: "
                         + ", ".join(f"'{h}'" for h in hosts))

    # 3. Arrows from different boxes on top of each other
    live = [a for a in arrows if not a["auto"]]
    for i, a in enumerate(live):
        for b in live[i + 1:]:
            same_src = a["src"]["id"] == b["src"]["id"]   # may share one line exactly, else 7px like any
            ra, rb = a["route"], b["route"]
            tail, ta, tb = shared_tail(ra, rb)
            if 0 < tail <= SHARED_END:
                ra, rb = ta, tb   # the last stretch into the same point: allowed (Josh, 2026-12-10: 600px)
            how = legs_too_close(ra, rb, same_src)
            if how:
                found.append(f"arrows {a['name']} and {b['name']} run {how}")
    return found, len(arrows), sum(a["auto"] for a in arrows)


def legs_too_close(r1, r2, same_src=False):
    """The first pair of legs from two routes running along each other closer than LINE_MIN, as words
    ("on top of each other" or "side by side, 4px apart"), or None. same_src: lying exactly on top of
    each other is fine (one pill's lines sharing a trunk)."""
    for p1, p2 in zip(r1, r1[1:]):
        for q1, q2 in zip(r2, r2[1:]):
            if p1 == p2 or q1 == q2:
                continue
            if abs(p1[0] - p2[0]) < 0.5 and abs(q1[0] - q2[0]) < 0.5:        # both vertical
                gap, span = abs(p1[0] - q1[0]), (sorted((p1[1], p2[1])), sorted((q1[1], q2[1])))
            elif abs(p1[1] - p2[1]) < 0.5 and abs(q1[1] - q2[1]) < 0.5:      # both horizontal
                gap, span = abs(p1[1] - q1[1]), (sorted((p1[0], p2[0])), sorted((q1[0], q2[0])))
            else:
                continue
            shared = min(span[0][1], span[1][1]) - max(span[0][0], span[1][0])
            if same_src and gap < 0.5:
                continue
            if gap < LINE_MIN - 0.5 and shared > 1:
                return "on top of each other" if gap < 1 else f"side by side, {gap:.0f}px apart"
    return None


def check_file(path, page=None):
    """[(page name, problems)] for every page (or just one)."""
    out = []
    for d in ET.parse(path).getroot().findall("diagram"):
        if page and d.get("name") != page:
            continue
        out.append((d.get("name"), check_diagram(d)[0]))
    return out


def main():
    ap = argparse.ArgumentParser(description="Check a .drawio for arrows through boxes and lines on top of each other.")
    ap.add_argument("file")
    ap.add_argument("--page", help="check only this page (by name)")
    args = ap.parse_args()
    bad = 0
    for d in ET.parse(args.file).getroot().findall("diagram"):
        if args.page and d.get("name") != args.page:
            continue
        found, n, skipped = check_diagram(d)
        note = f", {skipped} routed by draw.io (not checked)" if skipped else ""
        print(f"{d.get('name')}: {n} arrows{note}: " + ("clean" if not found else f"{len(found)} problems"))
        for f in found:
            print(f"  - {f}")
        bad += len(found)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
