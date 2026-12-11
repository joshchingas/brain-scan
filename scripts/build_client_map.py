"""Draw a business data map (.drawio) from a JSON spec: apps -> data -> AI tools.

Bundled with brain-scan, which imports draw_page() and check() to draw the Data map tab
(see draw_map.py). It also runs on its own:
    python build_client_map.py <spec>.json <out>.drawio
After writing the file, it checks every page: arrows straight, no shapes overlapping, no arrow through a shape.

Only the three risk colors carry meaning. Apps, data and AI tools are neutral grey, told apart by
shape and column heading. Arrows are straight and horizontal, so none cross. Order the data rows so
each app's rows sit next to each other; the tool stops with an error if two app boxes would overlap.
"""
import datetime
import json
import sys
import xml.etree.ElementTree as ET

LEVELS = {  # word on the arrow, color, width
    "looks": ("looks", "#2E7D32", 2),
    "changes": ("changes", "#F9A825", 2),
    "sends": ("sends", "#C62828", 3),
    "posts": ("posts", "#C62828", 3),
    "publishes": ("publishes", "#C62828", 3),
    "spends": ("spends", "#C62828", 3),
    "byhand": ("by hand", "#9E9E9E", 2),   # a person does it by hand: neutral grey, not a risk color
}
NEUTRAL = "fillColor=#F5F5F5;strokeColor=#9E9E9E;fontColor=#0F172A;"
APP_X, APP_W = 40, 240
DATA_X, DATA_W = 420, 260
TOOL_X, TOOL_W = 900, 250
SAVE_X = 1170
SLOT = 60          # vertical space per arrow slot on a data row
ROW_GAP = 20
TOP = 150
NOTE = "Example only: a made-up business, not a real company."


class Page:
    def __init__(self, mxfile, pid, name, height):
        d = ET.SubElement(mxfile, "diagram", {"id": pid, "name": name})
        m = ET.SubElement(d, "mxGraphModel", {
            "dx": "1200", "dy": "900", "grid": "1", "gridSize": "10", "guides": "1", "tooltips": "1",
            "connect": "1", "arrows": "1", "fold": "1", "page": "1", "pageScale": "1",
            "pageWidth": "1400", "pageHeight": str(height), "math": "0", "shadow": "0"})
        self.root = ET.SubElement(m, "root")
        self.p = pid + "-"
        ET.SubElement(self.root, "mxCell", {"id": self.p + "0"})
        ET.SubElement(self.root, "mxCell", {"id": self.p + "1", "parent": self.p + "0"})
        self.n = 0

    def vertex(self, value, style, x, y, w, h):
        self.n += 1
        cid = f"{self.p}v{self.n}"
        c = ET.SubElement(self.root, "mxCell", {"id": cid, "parent": self.p + "1", "style": style,
                                                "value": value, "vertex": "1"})
        ET.SubElement(c, "mxGeometry", {"x": str(round(x)), "y": str(round(y)), "width": str(round(w)),
                                        "height": str(round(h)), "as": "geometry"})
        return cid

    def edge(self, src, tgt, style, value=""):
        self.n += 1
        c = ET.SubElement(self.root, "mxCell", {"id": f"{self.p}e{self.n}", "parent": self.p + "1",
                                                "edge": "1", "source": src, "target": tgt,
                                                "style": style, "value": value})
        ET.SubElement(c, "mxGeometry", {"relative": "1", "as": "geometry"})


def text(size=12, color="#0F172A", bold=False, italic=False, align="left"):
    style = 1 if bold else 0
    style += 2 if italic else 0
    return (f"text;html=1;align={align};verticalAlign=middle;whiteSpace=wrap;fontColor={color};"
            f"fontSize={size};fontStyle={style};")


def tool_height(name):
    """Tool boxes grow for 3+ line labels (several skills listed in one box)."""
    lines = name.count("<br>") + 1
    return 44 if lines <= 2 else 16 * lines + 12


def layout(spec, tools, top=TOP):
    """Return data rows with y positions and slot ys, app boxes, and tool rows."""
    rows, y = {}, top
    for d in spec["data"]:
        apps = [a["id"] for a in spec["apps"] if d["id"] in a["data"]]
        dtools = [t for t in tools if t["data"] == d["id"]]
        k = max(len(apps), len(dtools), 1)
        slot = max([SLOT] + [tool_height(t["name"]) + 16 for t in dtools])
        h = slot * k
        rows[d["id"]] = {"y": y, "h": h, "apps": apps, "tools": dtools,
                         "slots": [y + slot / 2 + slot * j for j in range(k)]}
        y += h + ROW_GAP
    bottom = y
    boxes, used = {}, {d: 0 for d in rows}
    for a in spec["apps"]:
        ys = []
        for did in a["data"]:
            r = rows[did]
            # spread this row's app arrows across its slots in app order
            j = r["apps"].index(a["id"]) * len(r["slots"]) // max(len(r["apps"]), 1)
            ys.append((did, r["slots"][j]))
        lo, hi = min(s for _, s in ys), max(s for _, s in ys)
        boxes[a["id"]] = {"y": lo - 22, "h": hi - lo + 44, "arrows": ys}
    # check app boxes don't overlap
    ordered = sorted(boxes.values(), key=lambda b: b["y"])
    for b1, b2 in zip(ordered, ordered[1:]):
        if b1["y"] + b1["h"] > b2["y"]:
            raise SystemExit("App boxes overlap: reorder the data rows so each app's rows sit next to each other.")
    return rows, boxes, bottom


def draw_page(mxfile, spec, pid, title, tools, proposed_names, show_saves, name=None):
    # A back link (when the page lives inside another diagram) pushes everything down 44px.
    off = 44 if spec.get("back_link") else 0
    # "kind" tags sit right of the tool boxes, so the time-saved column moves over when they are used
    save_x = SAVE_X + (220 if any(t.get("kind") for t in tools) else 0)
    rows, boxes, bottom = layout(spec, tools, TOP + off)
    height = bottom + 200
    pg = Page(mxfile, pid, name or title.split(" · ")[-1], height)
    if off:
        pg.vertex("← Back to map", "rounded=1;whiteSpace=wrap;html=1;arcSize=50;fillColor=#ECEFF1;"
                  "strokeColor=#607D8B;fontColor=#0F172A;fontStyle=4;fontSize=11;", 40, 24, 150, 30)
        back = pg.root[-1]
        back.attrib.pop("value")
        uo = ET.Element("UserObject", {"label": "← Back to map", "link": f"data:page/id,{spec['back_link']}",
                                       "id": back.attrib.pop("id")})
        pg.root.remove(back)
        uo.append(back)
        pg.root.append(uo)
    pg.vertex(title, text(18, bold=True), 40, 30 + off, 1100, 34)
    pg.vertex(spec["subtitle"], text(12, "#475569"), 40, 64 + off, 1100, 26)
    heads = spec.get("headings", ["THEIR APPS", "WHAT'S STORED IN THEM", "AI TOOLS I'D BUILD"])
    for x, w, head in [(APP_X, APP_W, heads[0]), (DATA_X, DATA_W, heads[1]), (TOOL_X, TOOL_W, heads[2])]:
        pg.vertex(head, text(12, bold=True), x, 104 + off, w + 40, 30)
    if show_saves:
        pg.vertex("TIME SAVED (EST.)", text(12, bold=True), save_x, 104 + off, 200, 30)

    data_ids = {}
    for d in spec["data"]:
        r = rows[d["id"]]
        label = d["name"]
        style = ("shape=cylinder3;whiteSpace=wrap;html=1;boundedLbl=1;backgroundOutline=1;size=8;"
                 + NEUTRAL + "fontSize=12;")
        if d.get("dup"):
            label += f"<br><i style='font-size:10px'>! {d['dup']}</i>"
            style += "dashed=1;dashPattern=6 3;"
        data_ids[d["id"]] = pg.vertex(label, style, DATA_X, r["y"] + 4, DATA_W, r["h"] - 8)

    for a in spec["apps"]:
        b = boxes[a["id"]]
        aid = pg.vertex(a["name"], "rounded=1;arcSize=18;whiteSpace=wrap;html=1;" + NEUTRAL + "fontSize=12;",
                        APP_X, b["y"], APP_W, b["h"])
        for did, sy in b["arrows"]:
            r = rows[did]
            ey = (sy - (r["y"] + 4)) / (r["h"] - 8)
            xy = (sy - b["y"]) / b["h"]
            pg.edge(aid, data_ids[did],
                    f"endArrow=classic;html=1;rounded=0;strokeColor=#9E9E9E;exitX=1;exitY={xy:.4f};exitDx=0;"
                    f"exitDy=0;entryX=0;entryY={ey:.4f};entryDx=0;entryDy=0;")

    total = 0.0
    for d in spec["data"]:
        r = rows[d["id"]]
        for j, t in enumerate(r["tools"]):
            sy = r["slots"][j * len(r["slots"]) // len(r["tools"])]
            word, color, width = LEVELS[t["level"]]
            # AI tool box takes its access color. Dark text on amber, white on green/red.
            # "By hand" stays neutral grey with dark text.
            font = "#0F172A" if t["level"] in ("changes", "byhand") else "#FFFFFF"
            fill = "#F5F5F5" if t["level"] == "byhand" else color
            th = tool_height(t["name"])
            tid = pg.vertex(t["name"], "rounded=1;arcSize=50;whiteSpace=wrap;html=1;"
                            f"fillColor={fill};strokeColor={color};fontColor={font};fontStyle=1;fontSize=12;",
                            TOOL_X, sy - th / 2, TOOL_W, th)
            if t.get("kind"):
                # What it is (skill, agent, done in chat) in its own small tag to the right, same colors as
                # the box so it's easy to read.
                kw = max(60, int(6.2 * len(t["kind"])) + 20)
                pg.vertex(t["kind"], "rounded=1;arcSize=50;whiteSpace=wrap;html=1;"
                          f"fillColor={fill};strokeColor={color};fontColor={font};fontSize=11;",
                          TOOL_X + TOOL_W + 12, sy - 12, kw, 24)
            ey = (sy - (r["y"] + 4)) / (r["h"] - 8)
            dashed = "dashed=1;dashPattern=8 4;" if t["name"] in proposed_names else ""
            pg.edge(tid, data_ids[d["id"]],
                    f"endArrow=classic;html=1;rounded=0;strokeColor={color};strokeWidth={width};{dashed}"
                    f"fontColor={color};fontStyle=1;fontSize=11;labelBackgroundColor=#FFFFFF;exitX=0;exitY=0.5;"
                    f"exitDx=0;exitDy=0;entryX=1;entryY={ey:.4f};entryDx=0;entryDy=0;", word)
            if show_saves:
                pg.vertex(f"{t['saves']}" + (" &nbsp;<i>(new connection)</i>" if dashed else ""),
                          text(12, "#475569"), save_x, sy - 15, 220, 30)
                total += float(t["saves"].split()[0].lstrip("~"))

    y = bottom + 10
    if show_saves:
        pg.vertex(f"Estimated total: ~{total:g} hours a week back", text(13, bold=True), 40, y, 600, 30)
        y += 34
        pg.vertex("Dashed arrow = a new connection between their apps. Estimates are examples, "
                  "to confirm with the owner.", text(11, "#475569"), 40, y, 1000, 26)
        y += 30
    grey = "grey = where the data is stored" + (", or done by hand" if any(t["level"] == "byhand" for t in tools) else "")
    pg.vertex(spec.get("key_label", "Colors (AI tools and their arrows)") + ": "
              "<b><font color='#2E7D32'>green = only looks</font></b> &nbsp;·&nbsp; "
              "<b><font color='#B7791F'>amber = changes things</font></b> &nbsp;·&nbsp; "
              "<b><font color='#C62828'>red = sends, posts or spends</font></b> &nbsp;·&nbsp; "
              + grey, text(12, "#0F172A"), 40, y, 1100, 28)
    y += 34
    # Samples must say they're made up. Real maps get a dated footer instead.
    footer = NOTE if spec.get("sample") else spec.get("footer") or (
        f"Prepared for {spec['business']} · {datetime.date.today():%B %d, %Y}. Estimates to confirm with the owner.")
    pg.vertex(footer, text(12, "#475569", italic=True), 40, y, 1000, 26)


def check(path, only=None):
    """Fail loudly if any page has a bent arrow, overlapping shapes, or an arrow through a shape.
    `only`: page ids to check (when the map is one tab inside a bigger diagram)."""
    r = ET.parse(path).getroot()
    problems = []
    for d in r.findall("diagram"):
        if only and d.get("id") not in only:
            continue
        root = d.find("mxGraphModel/root")
        verts = {}
        for c in root:
            if c.tag == "UserObject":  # linked shapes keep their cell inside a wrapper
                inner = c.find("mxCell")
                inner.set("id", c.get("id"))
                inner.set("value", c.get("label"))
                c = inner
            if c.get("vertex") == "1":
                verts[c.get("id")] = c
        edges = [c for c in root if c.get("edge") == "1"]

        def box(c):
            g = c.find("mxGeometry")
            return tuple(float(g.get(k)) for k in ("x", "y", "width", "height"))
        segs = []
        for e in edges:
            st = dict(kv.split("=", 1) for kv in e.get("style").split(";") if "=" in kv)
            sx, sy, sw, sh = box(verts[e.get("source")])
            tx, ty, tw, th = box(verts[e.get("target")])
            y1, y2 = sy + float(st["exitY"]) * sh, ty + float(st["entryY"]) * th
            x1, x2 = sx + float(st["exitX"]) * sw, tx + float(st["entryX"]) * tw
            if abs(y1 - y2) > 0.5:
                problems.append(f"{d.get('name')}: bent arrow {e.get('id')}")
            segs.append((min(x1, x2), max(x1, x2), y1))
        shapes = [(c.get("value"), box(c)) for c in verts.values() if not c.get("style").startswith("text")]
        for i, (a, A) in enumerate(shapes):
            for b, B in shapes[i + 1:]:
                if A[0] < B[0] + B[2] and B[0] < A[0] + A[2] and A[1] < B[1] + B[3] and B[1] < A[1] + A[3]:
                    problems.append(f"{d.get('name')}: '{a}' overlaps '{b}'")
        for x1, x2, y in segs:
            for n, (bx, by, bw, bh) in shapes:
                if bx + 1 < x2 - 1 and x1 + 1 < bx + bw - 1 and by + 1 < y < by + bh - 1:
                    problems.append(f"{d.get('name')}: an arrow runs through '{n}'")
    return problems


def main():
    import argparse
    ap = argparse.ArgumentParser(description="Draw a business data map (.drawio) from a JSON spec.")
    ap.add_argument("spec")
    ap.add_argument("out", nargs="?", help="new .drawio file with Today and Proposed pages")
    ap.add_argument("--into", help="add one page (Today only) to this existing .drawio instead")
    ap.add_argument("--page-id", default="datamap")
    ap.add_argument("--page-name", default="Data map")
    ap.add_argument("--after", help="page id to place the new page after (default: last)")
    args = ap.parse_args()
    spec = json.load(open(args.spec, encoding="utf-8"))
    today = spec["tools"]

    if args.into:
        # One tab inside an existing diagram, e.g. the brain diagram's "Data map" tab.
        tree = ET.parse(args.into)
        mxfile = tree.getroot()
        for d in mxfile.findall("diagram"):
            if d.get("id") == args.page_id:
                mxfile.remove(d)
        tmp = ET.Element("mxfile")
        draw_page(tmp, spec, args.page_id, spec.get("title", spec["business"]), today, set(), False,
                  name=args.page_name)
        ids = [d.get("id") for d in mxfile.findall("diagram")]
        pos = ids.index(args.after) + 1 if args.after in ids else len(ids)
        mxfile.insert(pos, tmp[0])
        ET.indent(tree, space="    ")
        tree.write(args.into, encoding="unicode", xml_declaration=False)
        problems = check(args.into, only={args.page_id})
        target = f"{args.into} (page '{args.page_name}')"
    else:
        mxfile = ET.Element("mxfile", {"host": "Claude"})
        proposed = spec.get("proposed", [])
        draw_page(mxfile, spec, "today", f"{spec['business']} · Today", today, set(), False)
        draw_page(mxfile, spec, "proposed", f"{spec['business']} · Proposed", today + proposed,
                  {t["name"] for t in proposed}, True)
        tree = ET.ElementTree(mxfile)
        ET.indent(tree, space="    ")
        tree.write(args.out, encoding="unicode", xml_declaration=False)
        problems = check(args.out)
        target = args.out
    if problems:
        raise SystemExit("Layout check failed:\n- " + "\n- ".join(problems))
    print("wrote", target, "(layout check passed)")


if __name__ == "__main__":
    main()
