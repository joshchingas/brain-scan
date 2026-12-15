"""Write brain-scan/findings.html from brain-scan/scan.json.

Usage:  python write_report.py <project folder> [--out <folder>]

The report lists the problems the scan found, worst first, each with why it matters, where it is
(file and line) and how to fix it. The format of scan.json is in ../reference.md.
"""
import base64
import html
import json
import re
import urllib.parse
import zlib
from pathlib import Path
from string import Template

ORDER = {"high": 0, "medium": 1, "low": 2}
WORD = {"high": "High", "medium": "Medium", "low": "Low"}
MAX_LINK = 1_500_000   # browsers take links up to about 2 MB; past this, open the file by hand
SAFE = "-_.!~*'()"     # what JavaScript's encodeURIComponent leaves alone


def drawio_link(drawio):
    """A link that opens the map in draw.io in the browser, the map itself carried inside it (Josh,
    2026-12-14: the desktop app can't show a .drawio, so give a link). Each page is packed the way
    draw.io's own files pack it (URI-encode, raw deflate, base64), and the whole file goes after '#R'.
    A browser never sends the part after '#', so nothing is uploaded. None if the map is missing or the
    link would be too long."""
    if not drawio.exists():
        return None

    def pack(m):
        c = zlib.compressobj(9, zlib.DEFLATED, -15)
        raw = c.compress(urllib.parse.quote(m.group(2), safe=SAFE).encode("ascii")) + c.flush()
        return m.group(1) + base64.b64encode(raw).decode("ascii") + m.group(3)

    xml = re.sub(r"(<diagram\b[^>]*>)(.*?)(</diagram>)", pack, drawio.read_text(encoding="utf-8"), flags=re.S)
    link = ("https://app.diagrams.net/?title=" + urllib.parse.quote(drawio.name)
            + "#R" + urllib.parse.quote(xml, safe=SAFE))
    return link if len(link) <= MAX_LINK else None


def open_map_block(link):
    if not link:
        return ('<p class="note">To see the map, open <code>brain-scan/brain-scan.drawio</code> '
                '(<a href="#open-map">how</a>).</p>')
    return ('<p class="open-map"><a class="btn" href="' + html.escape(link) + '" target="_blank" rel="noopener">'
            '<svg aria-hidden="true" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" '
            'stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M15 3h6v6"/>'
            '<path d="M10 14 21 3"/><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/></svg>'
            'Open the map in draw.io<span class="sr"> (opens in a new tab)</span></a>'
            '<span class="note">Opens in your browser. The map travels inside the link, so nothing is uploaded. '
            'In the browser, double-clicking can\'t open your files. Open the map in VS Code for that.'
            '</span></p>')


def open_results(report, drawio):
    """Open the results where the user can use them (Josh, 2026-12-14). In VS Code the map opens there:
    with the Draw.io Integration extension, double-clicking a pill or row opens its file at that line,
    which a browser can't do. Anywhere else (the desktop app) the report opens in the browser, and its
    button shows the map. Returns what happened, in words."""
    import os
    import shutil
    import subprocess
    import webbrowser
    in_vscode = (os.environ.get("TERM_PROGRAM") == "vscode" or "VSCODE_PID" in os.environ
                 or os.environ.get("CLAUDE_CODE_ENTRYPOINT") == "claude-vscode")
    code = shutil.which("code")
    if in_vscode and code and drawio.exists():
        try:
            subprocess.run([code, "-r", str(drawio)], check=True, capture_output=True, timeout=60)
            return "opened the map in VS Code: double-click a pill or row to open its file at that line"
        except Exception:
            pass   # fall back to the browser
    try:
        if webbrowser.open(report.resolve().as_uri()):
            return "opened the report in the browser"
    except Exception:
        pass
    return "couldn't open anything here: open the report by hand"


def where_item(w):
    spot = f"<code>{html.escape(w['file'])}</code>"
    if w.get("line"):
        spot += f" · line {int(w['line'])}"
    if w.get("note"):
        spot += f" · {html.escape(w['note'])}"
    return f"<li>{spot}</li>"


def finding_card(f):
    sev = f["severity"]
    where = "".join(where_item(w) for w in f.get("where", []))
    return f"""  <article class="finding {sev}">
    <div class="head"><span class="badge {sev}">{WORD[sev]}</span><h3>{html.escape(f['title'])}</h3></div>
    <p><span class="label">Why it matters:</span> {html.escape(f['why'])}</p>
    {f'<p class="label">Where:</p><ul>{where}</ul>' if where else ''}
    <p class="fix"><span class="label">Fix:</span> {html.escape(f['fix'])}</p>
  </article>"""


def main():
    import argparse
    ap = argparse.ArgumentParser(description="Write findings.html from scan.json.")
    ap.add_argument("project")
    ap.add_argument("--out", help="folder holding scan.json, where the report goes (default: <project>/brain-scan)")
    # Josh, 2026-12-14: the desktop app's chat shows paths as plain text, so the scan opens the results
    # itself: the map in VS Code when it runs there, otherwise the report in the browser.
    ap.add_argument("--open", action="store_true",
                    help="open the results when done: the map in VS Code, or else the report in the browser")
    args = ap.parse_args()
    project = Path(args.project).resolve()
    out_dir = Path(args.out).resolve() if args.out else project / "brain-scan"
    scan = json.loads((out_dir / "scan.json").read_text(encoding="utf-8"))
    findings = scan.get("findings", [])
    bad = [f.get("title", "?") for f in findings if f.get("severity") not in ORDER]
    if bad:
        raise SystemExit("Each finding needs a severity of high, medium or low: " + ", ".join(bad))
    findings.sort(key=lambda f: ORDER[f["severity"]])

    old_labels = {"Runs without asking": "Skips approval"}  # renamed by Josh, 2026-12-10
    vitals = "\n".join(
        f"    <li><b>{html.escape(old_labels.get(v['label'], v['label']))}:</b> {html.escape(v['text'])}"
        + (f"<span class=\"where\">&#8594; {html.escape(v['where'])}</span>" if v.get("where") else "")
        + "</li>" for v in scan.get("vitals", []))
    cards = "\n".join(finding_card(f) for f in findings) or \
        '  <p>No problems found. Keep the map handy and run brain-scan again after you add a skill, an agent or a connection.</p>'

    count = {s: sum(f["severity"] == s for f in findings) for s in ORDER}
    link = drawio_link(out_dir / "brain-scan.drawio")   # draw_map.py runs first and saves the map here
    template = Template((Path(__file__).resolve().parent.parent / "templates" / "findings.html").read_text(encoding="utf-8"))
    page = template.substitute(
        project=html.escape(scan["project"]["name"]),
        scanned=html.escape(scan["project"].get("scanned", "")),
        folder=html.escape(scan["project"].get("path", str(project))),
        n_high=count["high"], n_medium=count["medium"], n_low=count["low"],
        n_skills=len(scan.get("skills", [])), n_apps=len(scan.get("connected_apps", [])),
        vitals=vitals, findings=cards, open_map=open_map_block(link))
    out = out_dir / "findings.html"
    out.write_text(page, encoding="utf-8")
    print(f"wrote {out} ({len(findings)} findings: {count['high']} high, {count['medium']} medium, {count['low']} low; "
          + ("'Open the map in draw.io' button added)" if link else "no map link: map missing or too big)"))
    if args.open:
        print(open_results(out, out_dir / "brain-scan.drawio"))


if __name__ == "__main__":
    main()
