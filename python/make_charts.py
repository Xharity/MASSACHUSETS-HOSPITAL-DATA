"""
Dashboard charts drawn from the SQL views. Output: images/dashboard/*.png
Palette from the original MGH dashboard: navy and teal, with tones of each; red for problems only.
All text in charts is bold so it reads at slide size.
"""
from __future__ import annotations

from pathlib import Path

import duckdb
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib import font_manager  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "images" / "dashboard"
OUT.mkdir(parents=True, exist_ok=True)
for f in (ROOT / "assets" / "fonts").glob("*.ttf"):
    font_manager.fontManager.addfont(str(f))
con = duckdb.connect(str(ROOT / "data" / "mgh.duckdb"), read_only=True)

NAVY, NAVY_L, TEAL, TEAL_L, GREY, RED, INK = "#1E2A8A", "#C9CEEE", "#2E9C93", "#BFE3DF", "#D7DAE3", "#C0392B", "#14182B"
FAMILY = font_manager.FontProperties(fname=str(ROOT / "assets" / "fonts" / "sourcesans-400.ttf")).get_name()
plt.rcParams.update({"font.family": [FAMILY, "DejaVu Sans"], "font.size": 12.5, "font.weight": "bold",
                     "axes.labelweight": "bold", "text.color": INK, "axes.labelcolor": INK, "xtick.color": INK,
                     "ytick.color": INK})
TALL, BOX = (6.4, 9.6), (6.0, 3.3)


def q(sql):
    return con.execute(sql).df()


def clean(ax):
    for s in ax.spines.values():
        s.set_visible(False)
    ax.tick_params(length=0)


def save(fig, name):
    fig.tight_layout()
    fig.savefig(OUT / name, dpi=180, facecolor="white")
    plt.close(fig)


def legend(ax, colors, labels, **kw):
    """Legend in one row above the plot, so it never sits on bars or labels."""
    ax.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=c) for c in colors], labels=labels, frameon=False,
              fontsize=12, loc="lower left", bbox_to_anchor=(0, 1.0), ncol=len(labels), borderaxespad=0.2,
              handlelength=1.4, columnspacing=1.6, **kw)


def money(v):
    return f"${v / 1e6:.1f}m" if v >= 1e6 else f"${v / 1e3:.0f}k"


# ============================ Page 1: patients and care ============================
# 1. Encounters by year (tall). 2022 holds only five weeks of data and is left out of the chart.
df = q("SELECT * FROM vw_yearly WHERE year_no < 2022 ORDER BY year_no")
fig, ax = plt.subplots(figsize=TALL)
df = df.sort_values("year_no", ascending=False).reset_index(drop=True)   # 2011 at the bottom, 2021 at the top
y = np.arange(len(df))[::-1]
spike = {2014: "1,103 procedure visits", 2021: "1,001 vaccination visits"}
ax.barh(y, df.encounters, color=[TEAL if yr in spike else NAVY for yr in df.year_no], height=0.66)
for yy, r in zip(y, df.itertuples()):
    ax.text(r.encounters + 50, yy, f"{r.encounters:,}", va="center", fontsize=13)
    if r.year_no in spike:
        ax.text(r.encounters + 50, yy - 0.42, spike[r.year_no], va="center", fontsize=11.5, color=TEAL)
ax.set_yticks(y)
ax.set_yticklabels(df.year_no, fontsize=13)
ax.set_ylim(-0.7, len(df) - 0.3)
ax.set_xlim(0, 5600)
ax.set_xticks([])
clean(ax)
save(fig, "01_encounters_year.png")

# 2. Encounters by class, with share of encounters
df = q("SELECT * FROM vw_class ORDER BY encounters")
names = {"ambulatory": "Ambulatory", "outpatient": "Outpatient", "urgentcare": "Urgent care", "emergency": "Emergency",
         "wellness": "Wellness", "inpatient": "Inpatient"}
fig, ax = plt.subplots(figsize=BOX)
y = np.arange(len(df))
ax.barh(y, df.encounters, color=[TEAL if c == "inpatient" else NAVY for c in df.encounter_class], height=0.66)
for yy, r in zip(y, df.itertuples()):
    ax.text(r.encounters + 150, yy, f"{r.encounters:,}  ({100 * r.share_of_encounters:.0f}%)", va="center", fontsize=12)
ax.set_yticks(y)
ax.set_yticklabels([names[c] for c in df.encounter_class], fontsize=12.5)
ax.set_xlim(0, 16500)
ax.set_xticks([])
clean(ax)
save(fig, "02_class.png")

# 3. Readmissions by patient: the ten patients with the most inpatient returns within 30 days
df = q("SELECT patient_rank, readmissions FROM vw_readmission_patient ORDER BY patient_rank LIMIT 10")
fig, ax = plt.subplots(figsize=BOX)
x = np.arange(len(df))
ax.bar(x, df.readmissions, color=[RED if r <= 5 else NAVY_L for r in df.patient_rank], width=0.66)
for i, v in enumerate(df.readmissions):
    ax.text(i, v + 1.2, f"{v}", ha="center", fontsize=12)
ax.set_xticks(x)
ax.set_xticklabels([f"P{r}" for r in df.patient_rank], fontsize=11.5)
ax.set_ylim(0, 57)
ax.set_yticks([])
clean(ax)
legend(ax, [RED, NAVY_L], ["Top five patients: 51% of returns", "Next five"])
save(fig, "03_readmit_patients.png")

# 4. Patients by age and gender (butterfly)
df = q("SELECT * FROM vw_age_gender").pivot(index="age_band", columns="gender", values="patients")
order = ["18 to 34", "35 to 49", "50 to 64", "65 to 79", "80 plus"]
df = df.loc[order]
fig, ax = plt.subplots(figsize=BOX)
y = np.arange(len(df))
ax.barh(y, -df.Female, color=TEAL, height=0.66)
ax.barh(y, df.Male, color=NAVY, height=0.66)
for yy, (f, m) in zip(y, zip(df.Female, df.Male)):
    ax.text(-f - 6, yy, f"{f}", va="center", ha="right", fontsize=12)
    ax.text(m + 6, yy, f"{m}", va="center", ha="left", fontsize=12)
ax.set_yticks(y)
ax.set_yticklabels(order, fontsize=12)
ax.set_xlim(-245, 245)
ax.set_xticks([])
ax.axvline(0, color="white", lw=2)
clean(ax)
ax.text(-8, len(df) - 0.35, "Female", ha="right", fontsize=13, color=TEAL)
ax.text(8, len(df) - 0.35, "Male", ha="left", fontsize=13, color=NAVY)
ax.set_ylim(-0.6, len(df) + 0.1)
save(fig, "04_age_gender.png")

# 5. Top recorded reasons for encounters
df = q("SELECT reason, encounters FROM vw_reason WHERE reason_rank <= 6 ORDER BY encounters")
short = {"Chronic congestive heart failure (disorder)": "Heart failure", "Hyperlipidemia": "High cholesterol",
         "Normal pregnancy": "Pregnancy", "Viral sinusitis (disorder)": "Viral sinusitis",
         "Malignant neoplasm of breast (disorder)": "Breast cancer", "Acute viral pharyngitis (disorder)": "Viral sore throat"}
fig, ax = plt.subplots(figsize=BOX)
y = np.arange(len(df))
ax.barh(y, df.encounters, color=[NAVY if r.startswith("Chronic") else TEAL for r in df.reason], height=0.66)
for yy, v in zip(y, df.encounters):
    ax.text(v + 20, yy, f"{v:,}", va="center", fontsize=12)
ax.set_yticks(y)
ax.set_yticklabels([short.get(r, r) for r in df.reason], fontsize=12.5)
ax.set_xlim(0, 2100)
ax.set_xticks([])
clean(ax)
save(fig, "05_reasons.png")

# ============================ Page 2: cost and coverage ============================
# 6. Claim cost by payer: covered and uncovered (tall)
df = q("SELECT * FROM vw_payer ORDER BY claim_cost")
fig, ax = plt.subplots(figsize=TALL)
y = np.arange(len(df))
ax.barh(y, df.covered / 1e6, color=TEAL, height=0.66)
ax.barh(y, df.uncovered / 1e6, left=df.covered / 1e6, color=[RED if n == "No insurance" else NAVY_L for n in df.payer_name],
        height=0.66)
for yy, r in zip(y, df.itertuples()):
    ax.text(r.claim_cost / 1e6 + 0.6, yy, f"{money(r.claim_cost)}   {100 * r.coverage_rate:.0f}% covered", va="center",
            fontsize=11.5)
ax.set_yticks(y)
ax.set_yticklabels(df.payer_name, fontsize=12.5)
ax.set_xlim(0, 80)
ax.set_xticks([])
clean(ax)
legend(ax, [TEAL, NAVY_L, RED], ["Covered", "Not covered", "No insurance"])
save(fig, "06_payer_cost.png")

# 7. Coverage rate by payer type
df = q("SELECT * FROM vw_payer_type ORDER BY coverage_rate DESC")
fig, ax = plt.subplots(figsize=BOX)
x = np.arange(len(df))
ax.bar(x - 0.19, 100 * df.share_of_cost, 0.36, color=NAVY_L)
ax.bar(x + 0.19, 100 * df.coverage_rate, 0.36, color=[TEAL if t == "Government" else RED for t in df.payer_type])
for i, r in df.iterrows():
    ax.text(i - 0.19, 100 * r.share_of_cost + 2, f"{100 * r.share_of_cost:.0f}%", ha="center", fontsize=12)
    ax.text(i + 0.19, 100 * r.coverage_rate + 2, f"{100 * r.coverage_rate:.0f}%", ha="center", fontsize=12)
ax.set_xticks(x)
ax.set_xticklabels(df.payer_type, fontsize=12.5)
ax.set_ylim(0, 100)
ax.set_yticks([])
clean(ax)
legend(ax, [NAVY_L, TEAL], ["Share of all claim cost", "Share covered"])
save(fig, "07_payer_type.png")

# 8. Cost concentration by patient decile
df = q("SELECT * FROM vw_cost_decile ORDER BY cost_decile")
fig, ax = plt.subplots(figsize=BOX)
ax.bar(df.cost_decile, 100 * df.share_of_cost, color=[RED if d == 1 else NAVY for d in df.cost_decile], width=0.7)
for r in df.itertuples():
    ax.text(r.cost_decile, 100 * r.share_of_cost + 1.5, f"{100 * r.share_of_cost:.1f}%", ha="center", fontsize=11.5 if r.cost_decile <= 2 else 10.5)
ax.set_xticks(df.cost_decile)
ax.set_xticklabels([str(d) for d in df.cost_decile], fontsize=12)
ax.set_xlabel("Patient decile (1 = costliest 10% of patients)", fontsize=12, labelpad=6)
ax.set_ylim(0, 82)
ax.set_yticks([])
clean(ax)
save(fig, "08_concentration.png")

# 9. Share of encounters against share of cost, by class
df = q("SELECT * FROM vw_class ORDER BY share_of_cost DESC")
fig, ax = plt.subplots(figsize=BOX)
x = np.arange(len(df))
ax.bar(x - 0.19, 100 * df.share_of_encounters, 0.36, color=NAVY_L)
ax.bar(x + 0.19, 100 * df.share_of_cost, 0.36, color=[RED if c == "urgentcare" else NAVY for c in df.encounter_class])
for i, r in df.iterrows():
    ax.text(i - 0.19, 100 * r.share_of_encounters + 1, f"{100 * r.share_of_encounters:.0f}%", ha="center", fontsize=11)
    ax.text(i + 0.19, 100 * r.share_of_cost + 1, f"{100 * r.share_of_cost:.0f}%", ha="center", fontsize=11)
ax.set_xticks(x)
ax.set_xticklabels([names[c].replace(" ", "\n") for c in df.encounter_class], fontsize=11.5)
ax.set_ylim(0, 52)
ax.set_yticks([])
clean(ax)
legend(ax, [NAVY_L, NAVY], ["Share of encounters", "Share of claim cost"])
save(fig, "09_class_cost.png")

# 10. Procedures by cost
df = q("SELECT procedure_name, cost, procedures FROM vw_procedure WHERE cost_rank <= 5 ORDER BY cost")
short = {"Combined chemotherapy and radiation therapy (procedure)": "Chemotherapy and radiation",
         "Auscultation of the fetal heart": "Fetal heart check", "Evaluation of uterine fundal height": "Fundal height check"}
fig, ax = plt.subplots(figsize=BOX)
y = np.arange(len(df))
ax.barh(y, df.cost / 1e6, color=[RED if n == "Electrical cardioversion" else NAVY for n in df.procedure_name], height=0.66)
for yy, r in zip(y, df.itertuples()):
    ax.text(r.cost / 1e6 + 0.4, yy, f"${r.cost / 1e6:.1f}m  ({r.procedures:,})", va="center", fontsize=12)
ax.set_yticks(y)
ax.set_yticklabels([short.get(n, n) for n in df.procedure_name], fontsize=12.5)
ax.set_xlim(0, 56)
ax.set_xticks([])
clean(ax)
save(fig, "10_procedures.png")
print("10 charts written")
