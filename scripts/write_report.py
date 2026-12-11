"""Write brain-scan/findings.html from brain-scan/scan.json.

Usage:  python write_report.py <project folder> [--out <folder>]

The report lists the problems the scan found, worst first, each with why it matters, where it is
(file and line) and how to fix it. The format of scan.json is in ../reference.md.
"""
import html
import json
from pathlib import Path
from string import Template

ORDER = {"high": 0, "medium": 1, "low": 2}
WORD = {"high": "High", "medium": "Medium", "low": "Low"}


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
    template = Template((Path(__file__).resolve().parent.parent / "templates" / "findings.html").read_text(encoding="utf-8"))
    page = template.substitute(
        project=html.escape(scan["project"]["name"]),
        scanned=html.escape(scan["project"].get("scanned", "")),
        folder=html.escape(scan["project"].get("path", str(project))),
        n_high=count["high"], n_medium=count["medium"], n_low=count["low"],
        n_skills=len(scan.get("skills", [])), n_apps=len(scan.get("connected_apps", [])),
        vitals=vitals, findings=cards)
    out = out_dir / "findings.html"
    out.write_text(page, encoding="utf-8")
    print(f"wrote {out} ({len(findings)} findings: {count['high']} high, {count['medium']} medium, {count['low']} low)")


if __name__ == "__main__":
    main()
