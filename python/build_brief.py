"""
Write report/executive_brief.html (preview) and report/brief_content.json (read by build_pptx.js).
All figures were checked by validate_findings.py. Render page images with render_brief.py.
Layout: one KPI banner, a tall feature visual beside a 2 x 2 grid, insight below every visual.
"""
import json
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent

CSS = """
<style>
  @font-face { font-family: "Source Sans 3"; src: url("../assets/fonts/source-sans-3-latin-400-normal.woff2") format("woff2"); font-weight: 400; }
  @font-face { font-family: "Source Sans 3"; src: url("../assets/fonts/source-sans-3-latin-600-normal.woff2") format("woff2"); font-weight: 600; }
  @font-face { font-family: "Source Sans 3"; src: url("../assets/fonts/source-sans-3-latin-700-normal.woff2") format("woff2"); font-weight: 700; }
  @font-face { font-family: "Source Sans 3"; src: url("../assets/fonts/source-sans-3-latin-800-normal.woff2") format("woff2"); font-weight: 800; }
  :root { --navy: #1E2A8A; --teal: #2E9C93; --teal-tint: #E3F2F0; --navy-tint: #E8EAF7; --line: #D6DAE6;
          --red: #C0392B; --red-tint: #F8E3E0; --ink: #14182B; --sub: #3B4058; --page: #F7F8FB; }
  @page { size: 1600px 1680px; margin: 0; }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body { font-family: "Source Sans 3", Arial, sans-serif; color: var(--ink); width: 1600px; font-variant-numeric: tabular-nums; }
  .page { width: 1600px; height: 1680px; position: relative; background: var(--page); }
  .band { padding: 38px 60px 0; }
  .meta { display: flex; justify-content: space-between; font-size: 15px; font-weight: 600; color: var(--sub); }
  .meta { align-items: center; background: #FFFFFF; border: 1px solid var(--line); border-radius: 12px; padding: 12px 22px; margin-bottom: 6px; }
  .meta .where .ds { font-size: 24px; font-weight: 700; color: var(--ink); margin-right: 22px; }
  .meta .where .dm { font-size: 14px; font-weight: 500; color: var(--sub); }
  .meta .where .sec { margin-left: 22px; }
  .meta .who { text-align: right; line-height: 1.45; font-weight: 400; color: var(--ink); }
  h1 { font-weight: 800; font-size: 40px; line-height: 1.12; margin-top: 10px; max-width: 1420px; }
  .lede { font-size: 18px; line-height: 1.5; margin-top: 10px; max-width: 1440px; }
  .strip { display: grid; gap: 14px; margin-top: 20px; }
  .strip .kpi { background: #fff; border: 1.5px solid var(--line); border-top: 4px solid var(--navy); border-radius: 10px; padding: 14px 18px 14px; }
  .strip .kpi.alert { border-top-color: var(--red); }
  .strip .top { display: flex; justify-content: space-between; align-items: center; }
  .strip .ic { width: 30px; height: 30px; border-radius: 50%; background: var(--navy-tint); color: var(--navy); display: flex; align-items: center; justify-content: center; flex: none; }
  .strip .ic svg { width: 18px; height: 18px; }
  .strip .alert .ic { background: var(--red-tint); color: var(--red); }
  .strip .l { font-size: 15px; font-weight: 700; color: var(--teal); }
  .strip .alert .l { color: var(--red); }
  .strip .v { font-size: 36px; font-weight: 800; color: var(--navy); line-height: 1.1; margin-top: 8px; }
  .strip .alert .v { color: var(--red); }
  .strip .s { font-size: 14px; font-weight: 600; color: var(--sub); margin-top: 8px; min-height: 18px; }
  .content { padding: 18px 60px 0; }
  .grid { display: grid; grid-template-columns: 1.05fr 1fr 1fr; grid-template-rows: 610px 610px; gap: 16px; }
  .grid .tall { grid-row: span 2; }
  .card { background: #fff; border: 1.5px solid var(--line); border-top: 5px solid var(--navy); border-radius: 10px; overflow: hidden; display: flex; flex-direction: column; }
  .card.alert { border-top-color: var(--red); }
  .card .head { padding: 14px 20px 0; }
  .card .k { font-size: 14px; font-weight: 700; color: var(--teal); }
  .card.alert .k { color: var(--red); }
  .card h3 { font-size: 23px; line-height: 1.15; font-weight: 800; margin-top: 3px; }
  .card .sub { font-size: 14.5px; color: var(--sub); padding-top: 4px; }
  .card img { width: 100%; display: block; padding: 6px 10px 0; flex: 1 1 0; min-height: 0; object-fit: contain; }
  .card .story { margin: 8px 16px 16px; padding: 13px 16px; background: var(--navy-tint); border-radius: 6px; font-size: 17px; line-height: 1.45; font-weight: 600; }
  .card.alert .story { background: var(--red-tint); }
  .foot { position: absolute; left: 60px; right: 60px; bottom: 18px; font-size: 13px; color: var(--sub); display: flex; justify-content: space-between; }
  h2 { font-size: 27px; font-weight: 800; margin: 4px 0 10px; }
  .pairs { display: grid; gap: 10px; }
  .pair { background: #fff; display: grid; grid-template-columns: 0.9fr 1.55fr; border: 1.5px solid var(--line); border-radius: 10px; overflow: hidden; }
  .pair .f { background: var(--navy-tint); padding: 12px 18px; font-weight: 700; font-size: 16.5px; line-height: 1.42; }
  .pair.alert .f { background: var(--red-tint); }
  .pair .a { padding: 12px 18px; font-size: 16.5px; line-height: 1.42; font-weight: 600; }
  .pair.head { background: none; border: none; }
  .pair.head .f, .pair.head .a { background: none; font-size: 22px; font-weight: 800; padding: 0 18px 2px; }
  .two { display: grid; grid-template-columns: 1fr 1fr; gap: 22px; margin-top: 20px; align-items: start; }
  .panel { background: #fff; border: 1.5px solid var(--line); border-radius: 10px; padding: 16px 20px; }
  .panel p { font-size: 16px; line-height: 1.5; margin-bottom: 9px; }
  .panel.note { background: var(--red-tint); border-color: #EFC8C2; margin-top: 16px; }
  .panel img { width: 100%; display: block; margin-top: 6px; }
  .panel .sub { font-size: 13.5px; color: var(--sub); }
</style>
"""

ICONS = {
    "people": '<circle cx="9" cy="8" r="3.2"/><path d="M3 20a6 6 0 0 1 12 0"/><circle cx="17" cy="9" r="2.5"/><path d="M15.5 14.2A5 5 0 0 1 21 19"/>',
    "visit": '<rect x="4" y="4" width="16" height="17" rx="2"/><path d="M8 2.5v3M16 2.5v3M4 9h16M12 12v6M9 15h6"/>',
    "return": '<path d="M4 12a8 8 0 1 0 2.4-5.7"/><path d="M4 4v4h4"/>',
    "bed": '<path d="M3 18V7M3 14h18v4M21 14v-3a3 3 0 0 0-3-3h-7v6"/><circle cx="7" cy="11" r="2"/>',
    "readmit": '<path d="M3 7h13l-3-3M21 17H8l3 3"/>',
    "clock": '<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3 2"/>',
    "money": '<rect x="2.5" y="6" width="19" height="12" rx="2"/><circle cx="12" cy="12" r="2.8"/><path d="M6 9.5v5M18 9.5v5"/>',
    "receipt": '<path d="M6 3h12v18l-2-1.5-2 1.5-2-1.5-2 1.5-2-1.5L6 21z"/><path d="M9 8h6M9 12h6M9 16h3"/>',
    "shield": '<path d="M12 3l8 3v6c0 4.5-3.4 8-8 9-4.6-1-8-4.5-8-9V6z"/><path d="M8.5 12l2.5 2.5 4.5-5"/>',
    "gap": '<path d="M12 3l8 3v6c0 4.5-3.4 8-8 9-4.6-1-8-4.5-8-9V6z"/><path d="M9 9l6 6M15 9l-6 6"/>',
    "pie": '<path d="M12 3a9 9 0 1 0 9 9h-9z"/><path d="M15 3.5A9 9 0 0 1 20.5 9H15z"/>',
    "steth": '<path d="M6 3v6a5 5 0 0 0 10 0V3"/><path d="M11 14v2a4 4 0 0 0 8 0v-2"/><circle cx="19" cy="12" r="2"/>',
}
SPEC = {"pages": []}


def kpi(l, v, s, icon, alert=False):
    SPEC["pages"][-1]["kpis"].append(dict(label=l, value=v, sub=s, icon=icon, alert=alert))
    svg = (f'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" '
           f'stroke-linejoin="round">{ICONS[icon]}</svg>')
    return (f'<div class="kpi{" alert" if alert else ""}"><div class="top"><div class="l">{l}</div><div class="ic">{svg}</div></div>'
            f'<div class="v">{v}</div><div class="s">{s}</div></div>')


def card(k, h3, story, img, sub, alert=False, tall=False):
    SPEC["pages"][-1]["cards"].append(dict(kicker=k, title=h3, sub=sub, img=img, story=story, alert=alert, tall=tall))
    cls = "card" + (" alert" if alert else "") + (" tall" if tall else "")
    return (f'<div class="{cls}"><div class="head"><div class="k">{k}</div><h3>{h3}</h3><div class="sub">{sub}</div></div>'
            f'<img src="../images/dashboard/{img}" alt="{k}"><div class="story">{story}</div></div>')


DATASET = "Massachusetts General Hospital"
DATES = "Patient records, January 2011 to February 2022"


def band(where, h1, lede, kpis=""):
    SPEC["pages"][-1].update(where=where, dataset=DATASET, dates=DATES, title=h1, lede=lede)
    return (f'<div class="band"><div class="meta"><div class="where"><span class="ds">{DATASET}</span>'
            f'<span class="dm">{DATES}<span class="sec">{where}</span></span></div>'
            f'<div class="who">Prepared by <b>Charity Umoh</b><br>Business Analyst, Business Intelligence</div></div>'
            f'<h1>{h1}</h1>{f"<p class=lede>{lede}</p>" if lede else ""}{kpis}</div>')


def strip(*k):
    return f'<div class="strip" style="grid-template-columns: repeat({len(k)}, 1fr)">' + "".join(k) + "</div>"


WHERE = "Massachusetts General Hospital, patient records, January 2011 to February 2022"

# ---------------------------------------------------------------- Page 1
SPEC["pages"].append({"kpis": [], "cards": [], "layout": "tall"})
p1 = band(
    "Inpatient activity",
    "Five patients accounted for about half of inpatient returns within 30 days",
    "Of 1,135 inpatient stays, 409 began within 30 days of a previous inpatient discharge. Those returns involved 29 "
    "patients, and five accounted for about half. With no reason recorded for 81% of returns, start with those five "
    "patients' admission histories to distinguish planned care from unplanned returns.",
    strip(kpi("Patients", "974", "", "people"),
          kpi("Encounters", "27,891", "All care settings", "visit"),
          kpi("Repeat care", "854", "Patients seen again", "return"),
          kpi("Inpatient stays", "1,135", "153 patients", "bed"),
          kpi("Returns in 30 days", "409", "29 patients", "readmit", True),
          kpi("Median stay", "24 hrs", "Inpatient", "clock")),
) + '<div class="content"><div class="grid">' + "".join([
    card("Annual activity", "Encounter volumes were steady from 2015 to 2020",
         "Annual encounters ranged from 2,228 to 2,519. The two spikes had different drivers. One procedure category "
         "accounted for 1,103 encounters in 2014, and vaccinations accounted for 1,001 in 2021.",
         "01_encounters_year.png", "Encounters per year, 2011 to 2021", tall=True),
    card("Care setting", "Ambulatory care accounted for 45% of encounters",
         "Inpatient care accounted for 4%, but the median stay was 24 hours. The median was 15 minutes for ambulatory, "
         "outpatient and urgent care encounters.",
         "02_class.png", "Encounters by care setting, with share of all encounters"),
    card("Inpatient returns", "29 patients accounted for all 409 returns",
         "The five patients with the most returns each recorded between 34 and 52.",
         "03_readmit_patients.png", "Ten patients with the most returns within 30 days", True),
    card("Patient profile", "Nearly four in ten patients were 80 or older",
         "At their last recorded encounter, 369 of the 974 patients were 80 or older. Among the 29 patients with an inpatient "
         "return within 30 days, 22 were 65 or older.",
         "04_age_gender.png", "Patients by age at last record and gender"),
    card("Reasons for care", "Heart failure was the most frequently recorded reason for care",
         "It accounted for 1,738 encounters. Pregnancy ranked third by encounter volume and had the highest claim cost of "
         "any recorded reason, at $20.9m.",
         "05_reasons.png", "Encounters by recorded reason, top six"),
]) + "</div></div>"

# ---------------------------------------------------------------- Page 2
SPEC["pages"].append({"kpis": [], "cards": [], "layout": "tall"})
p2 = band(
    "Claims and payer coverage",
    "Uninsured encounters accounted for nearly half of claim costs",
    "Of $101.5m in claim costs, payers covered $31.1m, leaving $70.4m without recorded payer coverage. Uninsured "
    "encounters accounted for $49.3m in claim costs, including $19.4m from urgent care alone. Separately, five commercial "
    "payers showed almost no recorded coverage across $14.1m in claims, making those claims a priority for payment "
    "reconciliation.",
    strip(kpi("Claim costs", "$101.5m", "", "money"),
          kpi("Cost per encounter", "$3,640", "Average", "receipt"),
          kpi("Payer coverage", "30.6%", "$31.1m covered", "shield"),
          kpi("Coverage gap", "$70.4m", "69.4% of claim costs", "gap", True),
          kpi("Uninsured share", "31.6%", "8,807 encounters", "steth", True),
          kpi("Top 10% by cost", "70.5%", "Share of claim costs", "pie")),
) + '<div class="content"><div class="grid">' + "".join([
    card("Cost by payer", "Uninsured encounters made up 32% of activity and 49% of claim costs",
         "Medicare accounted for 41% of encounters and covered 78% of its $24.6m in claim costs.",
         "06_payer_cost.png", "Claim cost by payer, split into covered and not covered", True, tall=True),
    card("Coverage by payer type", "Government payers covered 83% of claim costs",
         "Commercial payers covered 12%. Five commercial payers showed almost no recorded coverage. Blue Cross Blue "
         "Shield recorded 69.1%. Check the claims against payment records to establish what was paid.",
         "07_payer_type.png", "Share of claim cost and share covered, by payer type", True),
    card("Cost concentration", "The costliest 10% of patients accounted for 70.5% of claim costs",
         "The ten costliest patients alone accounted for 30.6%. Review their encounters to see which costs came from "
         "repeat care and which came from single episodes.",
         "08_concentration.png", "Share of claim cost by patient decile, costliest first"),
    card("Urgent care", "Urgent care accounted for 13% of encounters and 23% of claim costs",
         "It averaged $6,369 per encounter and had the lowest recorded coverage of any care setting, at 13.1%.",
         "09_class_cost.png", "Share of encounters and share of claim cost, by care setting", True),
    card("Procedures", "Electrical cardioversion accounted for 34% of procedure costs",
         "The 1,383 procedures totalled $35.8m, more than the next four procedures combined.",
         "10_procedures.png", "Procedure cost for the five costliest procedures, with count"),
]) + "</div></div>"

# ---------------------------------------------------------------- Page 3
SPEC["pages"].append({"kpis": [], "cards": [], "layout": "findings"})
pairs = [
    ("Five patients accounted for about half of recorded inpatient returns within 30 days.",
     "Review their admissions first. Classify planned and unplanned returns, then report the unplanned rate using a "
     "defined denominator.", True),
    ("81% of recorded returns had no admission reason.",
     "Review how admission reasons are captured and report the share of inpatient records with a completed reason field.", True),
    ("Uninsured urgent care accounted for $19.4m in claim costs.",
     "Start with urgent care when assessing whether eligible uninsured patients are being connected "
     "to coverage.", True),
    ("Five commercial payers showed almost no recorded coverage on $14.1m in claims.",
     "Reconcile a sample against billing and payment records to distinguish missing payment data from claims with no "
     "payment.", False),
    ("Claim costs were concentrated among a small group of patients.",
     "Review the main cost drivers and track recurring costly encounters separately from single episodes.", False),
]
HOW = ["I modelled 27,891 encounters and 47,701 procedures in DuckDB using two fact tables.",
       "I built 15 SQL views and nine data quality checks, including a window function view to identify inpatient "
       "returns within 30 days. I used Python to recalculate 86 reported figures from the source files. All 86 matched the SQL results.",
       "I exported the model for Power BI with DAX measures and a report theme."]
NOTE = ["143 inpatient stays start before the same patient's previous stay ends; I left these out of the return count.",
        "Five commercial payers record almost no coverage, and 2022 holds only five weeks of data. Repeat care means "
        "more than one encounter of any kind, which is different from an inpatient return within 30 days."]
p3 = band("Findings and proposed actions", "Start with repeat inpatient returns and the largest coverage gaps", "") + \
    '<div class="content"><div class="pairs"><div class="pair head"><div class="f">Finding</div><div class="a">Proposed action</div></div>' + \
    "".join(f'<div class="pair{" alert" if al else ""}"><div class="f">{f}</div><div class="a">{a}</div></div>' for f, a, al in pairs) + \
    '</div><div class="two"><div><div class="panel"><h2>How I built it</h2>' + "".join(f"<p>{h}</p>" for h in HOW) + \
    '</div><div class="panel note"><h2>Data note</h2>' + "".join(f"<p>{n}</p>" for n in NOTE) + '</div></div>' + \
    '<div class="panel"><h2>Data model</h2><div class="sub">Star schema as it appears in Power BI model view: two fact tables share the patient and date dimensions.</div>' \
    '<img src="../images/model_mgh.png" alt="Data model"></div></div></div>'

FOOT = ["Source: Maven Analytics Hospital Patient Records, January 2011 to February 2022.",
        "Source: Maven Analytics Hospital Patient Records, January 2011 to February 2022.",
        "Inpatient return: an inpatient stay that starts within 30 days of the same patient's previous inpatient discharge. Source: Maven Analytics Hospital Patient Records, January 2011 to February 2022."]
pages = [p1, p2, p3]
body = "".join(f'<section class="page">{p}<div class="foot"><span>{FOOT[i]}</span><span>Page {i + 1} of 3</span></div></section>\n'
               for i, p in enumerate(pages))
html = ('<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<title>Massachusetts General Hospital Analytics</title>\n'
        + CSS + '</head>\n<body>\n' + body + '</body>\n</html>\n')
(ROOT / "report").mkdir(exist_ok=True)
(ROOT / "report" / "executive_brief.html").write_text(html)

for pg in SPEC["pages"]:
    for c in pg["cards"]:
        w, h = Image.open(ROOT / "images" / "dashboard" / c["img"]).size
        c["aspect"] = h / w
SPEC["pages"][2].update(pairs=[dict(finding=f, action=a, alert=al) for f, a, al in pairs], how=HOW, note=NOTE)
mw, mh = Image.open(ROOT / "images" / "model_mgh.png").size
SPEC.update(model_aspect=mh / mw, icons=ICONS, footers=FOOT)
(ROOT / "report" / "brief_content.json").write_text(json.dumps(SPEC, indent=1))
print("brief written")
