"""Writes docs/img/schema.svg (run: python scripts/schema_svg.py docs/img/schema.svg): BitaBu's graph schema, with the labels and relationship types of the demo's graph; tests/test_readme_queries.py checks they match."""
import math
import sys

GIT, BIT = "#2f6fb0", "#b8700a"
W, H = 1040, 640
BW, BH = 150, 46

nodes = {  # name: (x, y, color, label, sublabel)
    "Person": (600, 70, GIT, "Person", ""),
    "Commit": (600, 250, GIT, "Commit", ""),
    "File": (600, 480, GIT, "File", ""),
    "Spec": (110, 70, BIT, "Spec", ""),
    "Requirement": (370, 70, BIT, "Requirement", ""),
    "Task": (220, 250, BIT, "Task", ""),
    "Doc": (110, 520, BIT, "File:Doc", "design, steering, ADR, README"),
    "Entry": (820, 400, BIT, "Entry", "Decision · Pitfall · Handover · Change"),
    "Stage": (820, 150, BIT, "Entry:Stage", "the entry that opened it"),
    "Machine": (930, 45, BIT, "Machine", ""),
}

edges = [  # (from, to, label, color, label offset along, perpendicular offset)
    ("Person", "Commit", "AUTHORED", GIT, 0.3, 0),
    ("Commit", "File", "TOUCHED", GIT, 0.5, 0),
    ("Spec", "Requirement", "HAS_REQUIREMENT", BIT, 0.5, -15),
    ("Spec", "Task", "HAS_TASK", BIT, 0.5, 0),
    ("Task", "Requirement", "COVERS", BIT, 0.5, 0),
    ("Task", "Commit", "COMPLETED_IN", BIT, 0.5, -12),
    ("Commit", "Task", "REVISITED · LEFT_STALE", BIT, 0.5, -12),
    ("Task", "File", "IMPLEMENTED_IN · MENTIONS", BIT, 0.62, 0),
    ("Doc", "File", "MENTIONS", BIT, 0.5, -12),
    ("Doc", "Commit", "LAST_CHANGED_IN", BIT, 0.8, 0),
    ("Spec", "Doc", "HAS_DOC", BIT, 0.5, 0),
    ("Entry", "File", "AFFECTS · RECORDED_IN", BIT, 0.5, 0),
    ("Entry", "Commit", "ADDED_IN", BIT, 0.5, 0),
    ("Entry", "Stage", "PART_OF", BIT, 0.5, 0),
    ("Commit", "Stage", "IN_STAGE", BIT, 0.5, -12),
    ("Task", "Stage", "IN_STAGE {effect}", BIT, 0.72, -12),
    ("Stage", "Machine", "ON_MACHINE", BIT, 0.5, 0),
]

loops = [  # (node, label, color, side)
    ("File", "CO_CHANGED", GIT, "below"),
    ("File", "RENAMED_TO", BIT, "right"),
    ("Requirement", "HAS_CRITERION", BIT, "right"),
    ("Entry", "SUPERSEDES", BIT, "below"),
]


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def edge_point(x, y, dx, dy):
    """Where a line from the box center (x, y) in direction (dx, dy) leaves the box."""
    tx = (BW / 2) / abs(dx) if dx else math.inf
    ty = (BH / 2) / abs(dy) if dy else math.inf
    t = min(tx, ty)
    return x + dx * t, y + dy * t


out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
       'font-family="Segoe UI, Helvetica, Arial, sans-serif">',
       f'<rect width="{W}" height="{H}" fill="#ffffff"/>',
       '<defs>']
for name, color in (("g", GIT), ("b", BIT)):
    out.append(f'<marker id="a{name}" viewBox="0 0 10 10" refX="10" refY="5" markerWidth="7" markerHeight="7" '
               f'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{color}"/></marker>')
out.append('</defs>')

for a, b, label, color, along, perp in edges:
    x1, y1 = nodes[a][:2]
    x2, y2 = nodes[b][:2]
    dx, dy = x2 - x1, y2 - y1
    n = math.hypot(dx, dy)
    ux, uy = dx / n, dy / n
    # two edges between the same pair (Task<->Commit) are drawn side by side
    shift = 7 if (b, a) in {(e[0], e[1]) for e in edges} else 0
    px, py = -uy * shift, ux * shift
    sx, sy = edge_point(x1, y1, ux, uy)
    ex, ey = edge_point(x2, y2, -ux, -uy)
    sx, sy, ex, ey = sx + px, sy + py, ex + px, ey + py
    m = "ag" if color == GIT else "ab"
    out.append(f'<line x1="{sx:.1f}" y1="{sy:.1f}" x2="{ex:.1f}" y2="{ey:.1f}" stroke="{color}" stroke-width="1.8" '
               f'marker-end="url(#{m})"/>')
    lx, ly = sx + (ex - sx) * along - uy * perp * (1 if shift == 0 else math.copysign(1, shift)), \
        sy + (ey - sy) * along + ux * perp
    if shift:
        lx, ly = sx + (ex - sx) * along + px * 2.2, sy + (ey - sy) * along + py * 2.2
    w = 7.2 * len(label) + 10
    out.append(f'<rect x="{lx - w / 2:.1f}" y="{ly - 10:.1f}" width="{w:.1f}" height="18" rx="4" fill="#ffffff" '
               f'opacity="0.92"/>')
    out.append(f'<text x="{lx:.1f}" y="{ly + 4:.1f}" font-size="12" fill="{color}" text-anchor="middle">{esc(label)}</text>')

for node, label, color, side in loops:
    x, y = nodes[node][:2]
    if side == "below":
        y0 = y + BH / 2
        d = f"M{x - 30},{y0} C{x - 50},{y0 + 45} {x + 50},{y0 + 45} {x + 30},{y0}"
        lx, ly = x, y0 + 50
        if node == "File":
            d = f"M{x - 55},{y0} C{x - 75},{y0 + 45} {x - 5},{y0 + 45} {x - 15},{y0}"
            lx = x - 40
    else:
        x0 = x + BW / 2
        d = f"M{x0},{y - 12} C{x0 + 50},{y - 30} {x0 + 50},{y + 30} {x0},{y + 12}"
        lx, ly = (x0 + 30, y - 32) if node == "Requirement" else (x0 + 50, y + 42)
    m = "ag" if color == GIT else "ab"
    out.append(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="1.8" marker-end="url(#{m})"/>')
    out.append(f'<text x="{lx}" y="{ly + 4}" font-size="12" fill="{color}" text-anchor="middle">{esc(label)}</text>')

for name, (x, y, color, label, sub) in nodes.items():
    out.append(f'<rect x="{x - BW / 2}" y="{y - BH / 2}" width="{BW}" height="{BH}" rx="9" fill="{color}"/>')
    ty = y + 5 if not sub else y - 2
    out.append(f'<text x="{x}" y="{ty}" font-size="15" font-weight="600" fill="#ffffff" text-anchor="middle">'
               f'{esc(label)}</text>')
    if sub:
        out.append(f'<text x="{x}" y="{y + 15}" font-size="9.5" fill="#ffffff" text-anchor="middle">{esc(sub)}</text>')

# legend
out.append(f'<rect x="20" y="{H - 62}" width="14" height="14" rx="3" fill="{GIT}"/>')
out.append(f'<text x="42" y="{H - 50}" font-size="13" fill="#222">Relate\'s git-to-graph writes the history</text>')
out.append(f'<rect x="20" y="{H - 38}" width="14" height="14" rx="3" fill="{BIT}"/>')
out.append(f'<text x="42" y="{H - 26}" font-size="13" fill="#222">BitaBu adds the spec, docs, log and stages, '
           'joined to it by the file path</text>')
out.append('</svg>')
open(sys.argv[1], "w", encoding="utf-8", newline="\n").write("\n".join(out) + "\n")
