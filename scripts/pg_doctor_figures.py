"""Regenerate the inline SVG figures of the PG-Doctor post.

Usage: python3 scripts/pg_doctor_figures.py [path/to/pg-doctor]

Release list: data/releases.json in pg-doctor. Runs: pgd:Statement nodes of the
built graph. Scores: docs/research/EXPERIMENTS.md, v2 test. Each figure replaces
the text between `<!-- fig:NAME -->` and `<!-- /fig:NAME -->` in the post.
"""

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
POST = ROOT / "src/content/blog/pg-doctor-postgresql-at-a-version.md"
PGD = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT.parent / "pg-doctor"

ON = 'style="fill:var(--accent)"'
OFF = 'style="fill:var(--ink);fill-opacity:.13"'
LINE = 'style="stroke:var(--muted);stroke-width:1.2;fill:none"'


def text(x, y, s, cls="lbl", extra=""):
    return f'<text class="{cls}" x="{x:g}" y="{y:g}"{extra}>{s}</text>'


def figure(w, h, label, body, caption):
    return "\n".join([
        '<figure class="anim">',
        '<div class="anim-stage">',
        f'<svg class="anim-svg" viewBox="0 0 {w} {h}" role="img" aria-label="{label}">',
        *body,
        "</svg>",
        "</div>",
        f"<figcaption>{caption}</figcaption>",
        "</figure>",
    ])


def pipeline():
    def box(x, y, w, title, *lines):
        out = [f'<rect x="{x}" y="{y}" width="{w}" height="78" '
               'style="fill:none;stroke:var(--muted)"/>',
               text(x + 12, y + 24, title)]
        return out + [text(x + 12, y + 45 + 18 * i, s, "lbl lbl-faint",
                           ' style="fill:var(--muted)"') for i, s in enumerate(lines)]

    def arrow(d, x, y):
        return [f'<path d="{d}" {LINE}/>',
                f'<path d="M{x - 8} {y - 4}L{x} {y}L{x - 8} {y + 4}" {LINE}/>']

    body = [
        *box(6, 66, 170, "Source tree", "57 release tags", "pinned by commit"),
        *arrow("M176 105H208", 208, 105),
        *box(208, 66, 170, "Parsers", "one snapshot", "per release"),
        *arrow("M378 105H410", 410, 105),
        *box(410, 66, 170, "Graph", "120,137 triples", "SHACL-checked"),
        *arrow("M580 105H598V45H616", 616, 45),
        *arrow("M598 105V165H616", 616, 165),
        *box(616, 6, 218, "Agent", "question + version", "SPARQL, cited answer"),
        *box(616, 126, 218, "Diagnostics", "pg_settings + target", "upgrade findings"),
    ]
    return figure(840, 210, "Source tree to parsers to graph, which the agent and the diagnostics both query",
                  body, "The agent uses a language model. Every other step is deterministic.")


def runs():
    releases = [tuple(map(int, r["version"].split(".")))
                for r in json.loads((PGD / "data/releases.json").read_text())["releases"]]
    releases = [((9.6, r[2]) if r[0] == 9 else r) for r in releases]
    xs, x, prev = {}, 6, None
    for r in releases:
        if prev is not None and r[0] != prev:
            x += 3
        xs[r], prev = x, r[0]
        x += 14

    def row(y, name, on, notes):
        out = [text(6, y, name)]
        for at, s, anchor in notes:
            shift = {"start": 0, "middle": 6, "end": 12}[anchor]
            out.append(text(xs[at] + shift, y + 24, s, "lbl lbl-faint",
                            f' style="fill:var(--muted);text-anchor:{anchor}"'))
        return out + [f'<rect x="{xs[r]}" y="{y + 32}" width="12" height="24" {ON if on(r) else OFF}/>'
                      for r in releases]

    codes = {(14, 25), (15, 20), (16, 16), (17, 12), (18, 7), (19, 0)}
    body = [
        *row(18, "wal_keep_segments", lambda r: r[0] <= 12,
             [((9.6, 0), "exists, 9.6.0 to 12.22", "start"), ((13, 0), "absent from 13.0", "start")]),
        *row(110, "checkpoint_completion_target", lambda r: r[0] >= 14,
             [((9.6, 0), "default 0.5, 9.6.0 to 13.23", "start"), ((14, 0), "default 0.9 from 14.0", "start")]),
        *row(202, "SQLSTATE 22P07", codes.__contains__,
             [((9.6, 0), "absent", "start"), ((14, 25), "14.25", "middle"), ((15, 20), "15.20", "middle"),
              ((16, 16), "16.16", "middle"), ((17, 12), "17.12", "middle"), ((19, 0), "18.7, 19.0", "end")]),
    ]
    for major in dict.fromkeys(r[0] for r in releases):
        first = next(r for r in releases if r[0] == major)
        body.append(text(xs[first], 282, f"{major:g}", "lbl lbl-faint", ' style="fill:var(--muted)"'))
    return figure(840, 292, "Values of three facts at each of the 57 ingested releases", body,
                  "One cell per ingested release, grouped by major version. "
                  "SQLSTATE 22P07 was back-patched, so it appears late in each branch from 14 to 18.")


def scores():
    rows = [("PG-Doctor", .921, .871, .964), ("Text RAG", .550, .464, .629),
            ("Version-filtered RAG", .550, .471, .629), ("Two-hop RAG", .464, .379, .543),
            ("Closed book", .336, .257, .421),
            ("One-shot SPARQL", .336, .257, .414)]
    x0, span = 200, 560
    body = []
    for t in (0, .25, .5, .75, 1):
        x = x0 + t * span
        body += [f'<path d="M{x:g} 8V221" style="stroke:var(--hairline)"/>',
                 text(x, 241, f"{t:g}", "lbl lbl-faint", ' style="fill:var(--muted);text-anchor:middle"')]
    for i, (name, v, lo, hi) in enumerate(rows):
        y = 26 + 35 * i
        color = "var(--accent)" if i == 0 else "var(--muted)"
        body += [text(188, y + 5, name, "lbl lbl-r"),
                 f'<path d="M{x0 + lo * span:g} {y}H{x0 + hi * span:g}" style="stroke:{color};stroke-width:2"/>',
                 f'<circle cx="{x0 + v * span:g}" cy="{y}" r="5.5" style="fill:{color}"/>',
                 text(x0 + hi * span + 10, y + 5, f"{v:.3f}")]
    return figure(840, 253, "Value accuracy on the v2 test set for six systems", body,
                  "Value accuracy on the 140 answerable v2 test questions, with bootstrap 95% intervals. "
                  "Two-hop RAG and one-shot SPARQL were run after the other four.")


def main():
    post = POST.read_text()
    for name, svg in (("pipeline", pipeline()), ("runs", runs()), ("scores", scores())):
        pattern = rf"(<!-- fig:{name} -->\n).*?(<!-- /fig:{name} -->)"
        post, n = re.subn(pattern, lambda m: m[1] + svg + "\n" + m[2], post, flags=re.S)
        if n != 1:
            sys.exit(f"expected one fig:{name} block, found {n}")
    POST.write_text(post)


if __name__ == "__main__":
    main()
