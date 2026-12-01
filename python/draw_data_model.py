"""
Draw the star schema the way Power BI Desktop's model view shows it:
white table cards with a grey header, fields listed alphabetically with the
sigma icon on summable numbers and a calendar icon on dates, and straight
relationship lines marked 1 and * with the filter direction arrow in the middle.

Tables, columns, types and relationships come from the DuckDB catalogue,
so the picture always matches the database.

Output: images/model_mgh.png. The link from fact_procedure to fact_encounter is drawn dashed (inactive).   (needs Playwright + Chrome)
"""
from __future__ import annotations

from pathlib import Path

import duckdb
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
con = duckdb.connect(str(ROOT / "data" / "mgh.duckdb"), read_only=True)

# card positions on the canvas (x, y), like a tidy Power BI model view
POS = {"dim_payer": (30, 250), "fact_encounter": (310, 150), "dim_date": (600, 20), "dim_patient": (600, 400), "fact_procedure": (890, 150)}
# fact_procedure also reaches dim_patient and dim_date directly, so Power BI keeps its link to fact_encounter inactive
INACTIVE = {("fact_procedure", "fact_encounter")}
W, ROW, HEAD = 210, 26, 38
NUMERIC = ("DECIMAL", "INTEGER", "SMALLINT", "BIGINT", "DOUBLE")
NOT_SUMMED = {"year_no", "quarter_no", "month_no", "date_key", "patient_key", "payer_key", "encounter_key", "procedure_key",
              "procedure_code", "age_at_last_record"}

SIGMA = '<span class="ic">&#931;</span>'
CAL = ('<svg class="ic" viewBox="0 0 16 16"><rect x="2" y="3" width="12" height="11" rx="1" fill="none" '
       'stroke="#605E5C" stroke-width="1.2"/><path d="M2 6.5h12M5.5 1.5v3M10.5 1.5v3" stroke="#605E5C" stroke-width="1.2"/></svg>')


def columns(t):
    return con.execute("SELECT column_name, data_type FROM information_schema.columns WHERE table_name = ? "
                       "ORDER BY lower(column_name)", [t]).fetchall()


cards, heights = [], {}
for t, (x, y) in POS.items():
    rows = []
    for name, dtype in columns(t):
        if dtype in ("DATE", "TIMESTAMP"):
            icon = CAL
        elif dtype.startswith(NUMERIC) and name not in NOT_SUMMED:
            icon = SIGMA
        else:
            icon = '<span class="ic"></span>'
        rows.append(f'<div class="f">{icon}<span>{name}</span></div>')
    heights[t] = HEAD + ROW * len(rows) + 10
    cards.append(f'<div class="card" style="left:{x}px;top:{y}px;width:{W}px">'
                 f'<div class="h">{t}</div>{"".join(rows)}</div>')

import math


def edge(t, tx, ty):
    """Point where the line from the centre of card t towards (tx, ty) leaves the card."""
    x, y = POS[t]
    cx, cy, hw, hh = x + W / 2, y + heights[t] / 2, W / 2, heights[t] / 2
    dx, dy = tx - cx, ty - cy
    k = min(hw / abs(dx) if dx else 1e9, hh / abs(dy) if dy else 1e9)
    return cx + dx * k, cy + dy * k


def centre(t):
    return POS[t][0] + W / 2, POS[t][1] + heights[t] / 2


fks = con.execute("SELECT table_name, referenced_table FROM duckdb_constraints() WHERE constraint_type = 'FOREIGN KEY'").fetchall()
lines = []
for many_t, one_t in fks:
    (ox, oy), (mx_, my_) = centre(one_t), centre(many_t)
    x1, y1 = edge(one_t, mx_, my_)
    x2, y2 = edge(many_t, ox, oy)
    ang = math.degrees(math.atan2(y2 - y1, x2 - x1))
    ux, uy = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    nx, ny = -uy, ux   # offset the 1 and * marks to the side of the line
    dash = ' stroke-dasharray="6 5"' if (many_t, one_t) in INACTIVE else ""
    lines.append(
        f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="#8A8886" stroke-width="1.4"{dash}/>'
        f'<g transform="translate({(x1 + x2) / 2:.1f},{(y1 + y2) / 2:.1f}) rotate({ang:.1f})"><path d="M-6,-5 L5,0 L-6,5 z" fill="#605E5C"/></g>'
        f'<text x="{x1 + ux * 14 + nx * 11 - 4:.1f}" y="{y1 + uy * 14 + ny * 11 + 5:.1f}" class="m">1</text>'
        f'<text x="{x2 - ux * 14 + nx * 11 - 4:.1f}" y="{y2 - uy * 14 + ny * 11 + 8:.1f}" class="m">*</text>')

CW, CH = 1130, max(POS[t][1] + heights[t] for t in POS) + 40
html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
body {{ margin:0; font-family:'Open Sans','Segoe UI',sans-serif; }}
.canvas {{ position:relative; width:{CW}px; height:{CH}px; background:#FFFFFF; }}
svg.rel {{ position:absolute; left:0; top:0; }}
.card {{ position:absolute; background:#fff; border:1px solid #C8C6C4; border-radius:4px;
         box-shadow:0 1.6px 3.6px rgba(0,0,0,.13),0 .3px .9px rgba(0,0,0,.11); padding-bottom:10px; }}
.h {{ height:{HEAD}px; line-height:{HEAD}px; padding:0 12px; background:#F3F2F1; border-bottom:1px solid #E1DFDD;
      border-radius:4px 4px 0 0; font-size:14px; font-weight:600; color:#252423; }}
.f {{ height:{ROW}px; display:flex; align-items:center; padding:0 12px; font-size:13px; color:#252423; }}
.ic {{ display:inline-flex; width:16px; height:16px; margin-right:8px; font-size:12px; color:#605E5C;
       justify-content:center; align-items:center; }}
.m {{ font-size:15px; fill:#323130; font-weight:600; }}
</style></head><body><div class="canvas">
<svg class="rel" width="{CW}" height="{CH}">{''.join(lines)}</svg>{''.join(cards)}</div></body></html>"""

tmp = ROOT / "images" / "_model.html"
tmp.write_text(html)
out = ROOT / "images" / "model_mgh.png"
with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome")
    pg = b.new_page(viewport={"width": CW, "height": CH}, device_scale_factor=2)
    pg.goto(tmp.as_uri())
    pg.wait_for_timeout(300)
    pg.locator(".canvas").screenshot(path=str(out))
    b.close()
tmp.unlink()
print("wrote", out)
