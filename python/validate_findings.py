"""
Recompute every figure in the brief from the raw CSVs with pandas and check it
against the SQL views. Exits 1 if any figure differs.
"""
from __future__ import annotations

import sys
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
con = duckdb.connect(str(ROOT / "data" / "mgh.duckdb"), read_only=True)
q = lambda s: float(con.execute(s).fetchone()[0])  # noqa: E731

e = pd.read_csv(RAW / "encounters.csv")
p = pd.read_csv(RAW / "patients.csv")
pr = pd.read_csv(RAW / "procedures.csv")
py = pd.read_csv(RAW / "payers.csv")
e["start"] = pd.to_datetime(e.START).dt.tz_localize(None)
e["stop"] = pd.to_datetime(e.STOP).dt.tz_localize(None)
e["y"] = e.start.dt.year
e = e.merge(py[["Id", "NAME"]].rename(columns={"Id": "PAYER", "NAME": "payer"}), on="PAYER")
T = e.TOTAL_CLAIM_COST.sum()
rows = []


def check(name, a, b, fmt="{:,.1f}", tol=0.051):
    rows.append((name, fmt.format(a), fmt.format(b), "OK" if abs(a - b) < tol else "MISMATCH"))


# Headline
check("Patients", q("SELECT patients FROM vw_headline"), len(p), "{:,.0f}")
check("Encounters", q("SELECT encounters FROM vw_headline"), len(e), "{:,.0f}")
check("Procedures", q("SELECT procedures FROM vw_headline"), len(pr), "{:,.0f}")
check("Claim cost ($m)", q("SELECT claim_cost FROM vw_headline") / 1e6, T / 1e6, "{:,.2f}", 0.005)
check("Average cost per encounter", q("SELECT avg_cost_per_encounter FROM vw_headline"), round(e.TOTAL_CLAIM_COST.mean(), 2), "{:,.2f}")
check("Payer coverage rate %", 100 * q("SELECT coverage_rate FROM vw_headline"), 100 * e.PAYER_COVERAGE.sum() / T)
check("Uncovered cost ($m)", q("SELECT uncovered_cost FROM vw_headline") / 1e6, (T - e.PAYER_COVERAGE.sum()) / 1e6, "{:,.2f}", 0.005)
check("Returning patients (more than one encounter)", q("SELECT returning_patients FROM vw_headline"),
      (e.groupby("PATIENT").size() > 1).sum(), "{:,.0f}")
check("Returning patients % of all", 100 * q("SELECT returning_patients FROM vw_headline") / 974, 100 * (e.groupby("PATIENT").size() > 1).mean())
check("Deceased patients", q("SELECT deceased_patients FROM vw_headline"), p.DEATHDATE.notna().sum(), "{:,.0f}")

# Years
yr = e.groupby("y").size()
for y in (2014, 2021, 2022):
    check(f"Encounters {y}", q(f"SELECT encounters FROM vw_yearly WHERE year_no={y}"), yr.loc[y], "{:,.0f}")
check("2014 'patient encounter procedure' visits", q("SELECT patient_encounter_procedures FROM vw_yearly WHERE year_no=2014"),
      ((e.y == 2014) & e.DESCRIPTION.str.startswith("Patient encounter procedure")).sum(), "{:,.0f}")
check("2021 vaccination visits", q("SELECT vaccine_encounters FROM vw_yearly WHERE year_no=2021"),
      ((e.y == 2021) & e.DESCRIPTION.str.startswith("Administration of vaccine")).sum(), "{:,.0f}")
check("Typical year 'patient encounter procedure' (2015 to 2020 max)",
      q("SELECT MAX(patient_encounter_procedures) FROM vw_yearly WHERE year_no BETWEEN 2015 AND 2020"),
      ((e.y.between(2015, 2020)) & e.DESCRIPTION.str.startswith("Patient encounter procedure")).groupby(e.y).sum().max(), "{:,.0f}")
check("Last encounter date is 5 Feb 2022", 1, int(e.start.max().date() == pd.Timestamp("2022-02-05").date()), "{:.0f}")
check("Encounters 2015 to 2020, minimum", q("SELECT MIN(encounters) FROM vw_yearly WHERE year_no BETWEEN 2015 AND 2020"),
      yr.loc[2015:2020].min(), "{:,.0f}")
check("Encounters 2015 to 2020, maximum", q("SELECT MAX(encounters) FROM vw_yearly WHERE year_no BETWEEN 2015 AND 2020"),
      yr.loc[2015:2020].max(), "{:,.0f}")

# Classes
e["hrs"] = (e.stop - e.start).dt.total_seconds() / 3600
cl = e.groupby("ENCOUNTERCLASS").agg(n=("Id", "count"), cost=("TOTAL_CLAIM_COST", "sum"), avg=("TOTAL_CLAIM_COST", "mean"),
                                    cov=("PAYER_COVERAGE", "sum"), hrs=("hrs", "mean"), med=("hrs", "median"))
for c in ("ambulatory", "urgentcare", "inpatient"):
    check(f"{c} encounters", q(f"SELECT encounters FROM vw_class WHERE encounter_class='{c}'"), cl.loc[c, "n"], "{:,.0f}")
    check(f"{c} share of encounters %", 100 * q(f"SELECT share_of_encounters FROM vw_class WHERE encounter_class='{c}'"), 100 * cl.loc[c, "n"] / len(e))
    check(f"{c} share of cost %", 100 * q(f"SELECT share_of_cost FROM vw_class WHERE encounter_class='{c}'"), 100 * cl.loc[c, "cost"] / T)
    check(f"{c} average cost", q(f"SELECT avg_cost FROM vw_class WHERE encounter_class='{c}'"), round(cl.loc[c, "avg"], 2), "{:,.2f}")
check("Urgent care coverage rate %", 100 * q("SELECT coverage_rate FROM vw_class WHERE encounter_class='urgentcare'"),
      100 * cl.loc["urgentcare", "cov"] / cl.loc["urgentcare", "cost"])
check("Urgent care has the lowest coverage rate", 1, int((cl["cov"] / cl.cost).idxmin() == "urgentcare"), "{:.0f}")
check("Inpatient average hours", q("SELECT avg_hours FROM vw_class WHERE encounter_class='inpatient'"), round(cl.loc["inpatient", "hrs"], 1))
check("Inpatient median hours", q("SELECT median_hours FROM vw_class WHERE encounter_class='inpatient'"), cl.loc["inpatient", "med"])
u = e[e.ENCOUNTERCLASS == "urgentcare"]
check("Uninsured urgent care cost ($m)", q("SELECT SUM(total_claim_cost) FROM fact_encounter f JOIN dim_payer USING (payer_key) "
      "WHERE payer_type='Uninsured' AND encounter_class='urgentcare'") / 1e6, u[u.payer == "NO_INSURANCE"].TOTAL_CLAIM_COST.sum() / 1e6)

# Readmissions within 30 days of the previous inpatient discharge (overlapping stays excluded)
ip = e[e.ENCOUNTERCLASS == "inpatient"].sort_values(["PATIENT", "start"]).copy()
ip["gap"] = (ip.start - ip.groupby("PATIENT").stop.shift()).dt.total_seconds() / 86400
re = ip[ip.gap.between(0, 30)]
check("Inpatient stays", q("SELECT inpatient_stays FROM vw_readmission"), len(ip), "{:,.0f}")
check("Patients with an inpatient stay", q("SELECT inpatient_patients FROM vw_readmission"), ip.PATIENT.nunique(), "{:,.0f}")
check("30-day readmissions", q("SELECT readmissions_30d FROM vw_readmission"), len(re), "{:,.0f}")
check("30-day readmission rate %", 100 * q("SELECT readmission_rate FROM vw_readmission"), 100 * len(re) / len(ip))
check("Readmitted patients", q("SELECT readmitted_patients FROM vw_readmission"), re.PATIENT.nunique(), "{:,.0f}")
check("Overlapping inpatient stays", q("SELECT overlapping_stays FROM vw_readmission"), (ip.gap < 0).sum(), "{:,.0f}")
rp = re.groupby("PATIENT").size().sort_values(ascending=False)
check("Top five patients share of readmissions %", 100 * q("SELECT SUM(readmissions) FILTER (WHERE patient_rank<=5) * 1.0 / SUM(readmissions) FROM vw_readmission_patient"),
      100 * rp.head(5).sum() / len(re))
check("Top ten patients share of readmissions %", 100 * q("SELECT SUM(readmissions) FILTER (WHERE patient_rank<=10) * 1.0 / SUM(readmissions) FROM vw_readmission_patient"),
      100 * rp.head(10).sum() / len(re))
check("Most readmissions for one patient", q("SELECT MAX(readmissions) FROM vw_readmission_patient"), rp.max(), "{:.0f}")
check("Readmissions with no reason recorded %", 100 * q("SELECT share FROM vw_readmission_reason WHERE reason='No reason recorded'"),
      100 * re.REASONDESCRIPTION.isna().mean())
check("Readmissions for small cell lung cancer %", 100 * q("SELECT share FROM vw_readmission_reason WHERE reason LIKE 'Primary small cell%'"),
      100 * re.REASONDESCRIPTION.fillna("").str.startswith("Primary small cell").mean())
check("Uninsured readmissions", q("SELECT COUNT(*) FROM vw_inpatient_stay s JOIN fact_encounter f USING (encounter_key) JOIN dim_payer USING (payer_key) "
      "WHERE days_since_discharge BETWEEN 0 AND 30 AND payer_type='Uninsured'"), (re.payer == "NO_INSURANCE").sum(), "{:.0f}")
check("Median days to readmission", q("SELECT MEDIAN(days_since_discharge) FROM vw_inpatient_stay WHERE days_since_discharge BETWEEN 0 AND 30"),
      re.gap.median())

# Patients
p["bd"] = pd.to_datetime(p.BIRTHDATE)
p["ref"] = pd.to_datetime(p.DEATHDATE).fillna(p.Id.map(e.groupby("PATIENT").start.max().dt.normalize()))
p["age"] = ((p.ref - p.bd).dt.days / 365.25).astype(int)
check("Patients aged 80 plus", q("SELECT SUM(patients) FROM vw_age_gender WHERE age_band='80 plus'"), (p.age >= 80).sum(), "{:,.0f}")
check("Patients aged 65 plus %", 100 * q("SELECT COUNT(*) FILTER (WHERE age_at_last_record >= 65) * 1.0 / COUNT(*) FROM dim_patient"), 100 * (p.age >= 65).mean())
check("Readmitted patients aged 65 plus", q("SELECT COUNT(*) FROM vw_readmission_patient r JOIN dim_patient d USING (patient_key) WHERE d.age_at_last_record >= 65"),
      (p[p.Id.isin(rp.index)].age >= 65).sum(), "{:.0f}")
check("Patients in Suffolk County", q("SELECT COUNT(*) FROM dim_patient WHERE county='Suffolk County'"), (p.COUNTY == "Suffolk County").sum(), "{:,.0f}")
for r_, n in (("Chronic congestive heart failure (disorder)", "Heart failure"), ("Hyperlipidemia", "Hyperlipidemia"), ("Normal pregnancy", "Pregnancy")):
    check(f"{n} encounters", q(f"SELECT encounters FROM vw_reason WHERE reason='{r_}'"), (e.REASONDESCRIPTION == r_).sum(), "{:,.0f}")
check("Heart failure is the top recorded reason", 1, int(e.REASONDESCRIPTION.value_counts().index[0].startswith("Chronic congestive")), "{:.0f}")
check("Pregnancy encounters claim cost ($m)", q("SELECT claim_cost FROM vw_reason WHERE reason='Normal pregnancy'") / 1e6,
      e[e.REASONDESCRIPTION == "Normal pregnancy"].TOTAL_CLAIM_COST.sum() / 1e6)
check("Heart failure encounters claim cost ($m)", q("SELECT claim_cost FROM vw_reason WHERE reason LIKE 'Chronic congestive%'") / 1e6,
      e[e.REASONDESCRIPTION == "Chronic congestive heart failure (disorder)"].TOTAL_CLAIM_COST.sum() / 1e6, "{:,.2f}", 0.005)

# Payers
pg = e.groupby("payer").agg(n=("Id", "count"), cost=("TOTAL_CLAIM_COST", "sum"), cov=("PAYER_COVERAGE", "sum"), pts=("PATIENT", "nunique"))
check("Uninsured encounters", q("SELECT encounters FROM vw_payer WHERE payer_name='No insurance'"), pg.loc["NO_INSURANCE", "n"], "{:,.0f}")
check("Uninsured share of encounters %", 100 * q("SELECT share_of_encounters FROM vw_payer WHERE payer_name='No insurance'"), 100 * pg.loc["NO_INSURANCE", "n"] / len(e))
check("Uninsured share of claim cost %", 100 * q("SELECT share_of_cost FROM vw_payer WHERE payer_name='No insurance'"), 100 * pg.loc["NO_INSURANCE", "cost"] / T)
check("Uninsured claim cost ($m)", q("SELECT claim_cost FROM vw_payer WHERE payer_name='No insurance'") / 1e6, pg.loc["NO_INSURANCE", "cost"] / 1e6)
check("Uninsured patients", q("SELECT patients FROM vw_payer WHERE payer_name='No insurance'"), pg.loc["NO_INSURANCE", "pts"], "{:,.0f}")
check("Medicare encounters", q("SELECT encounters FROM vw_payer WHERE payer_name='Medicare'"), pg.loc["Medicare", "n"], "{:,.0f}")
check("Medicare share of encounters %", 100 * q("SELECT share_of_encounters FROM vw_payer WHERE payer_name='Medicare'"), 100 * pg.loc["Medicare", "n"] / len(e))
check("Medicare coverage rate %", 100 * q("SELECT coverage_rate FROM vw_payer WHERE payer_name='Medicare'"), 100 * pg.loc["Medicare", "cov"] / pg.loc["Medicare", "cost"])
check("Medicaid coverage rate %", 100 * q("SELECT coverage_rate FROM vw_payer WHERE payer_name='Medicaid'"), 100 * pg.loc["Medicaid", "cov"] / pg.loc["Medicaid", "cost"])
check("Blue Cross Blue Shield coverage rate %", 100 * q("SELECT coverage_rate FROM vw_payer WHERE payer_name='Blue Cross Blue Shield'"),
      100 * pg.loc["Blue Cross Blue Shield", "cov"] / pg.loc["Blue Cross Blue Shield", "cost"])
five = ["Humana", "Aetna", "UnitedHealthcare", "Cigna Health", "Anthem"]
check("Five commercial payers: highest coverage rate %", 100 * q("SELECT MAX(coverage_rate) FROM vw_payer WHERE payer_name IN ('Humana','Aetna','UnitedHealthcare','Cigna Health','Anthem')"),
      100 * (pg.loc[five, "cov"] / pg.loc[five, "cost"]).max(), "{:.2f}", 0.0051)
check("Five commercial payers: claim cost ($m)", q("SELECT SUM(claim_cost) FROM vw_payer WHERE payer_name IN ('Humana','Aetna','UnitedHealthcare','Cigna Health','Anthem')") / 1e6,
      pg.loc[five, "cost"].sum() / 1e6)
check("Five commercial payers: encounters", q("SELECT SUM(encounters) FROM vw_payer WHERE payer_name IN ('Humana','Aetna','UnitedHealthcare','Cigna Health','Anthem')"),
      pg.loc[five, "n"].sum(), "{:,.0f}")
gov = ["Medicare", "Medicaid", "Dual Eligible"]
check("Government coverage rate %", 100 * q("SELECT coverage_rate FROM vw_payer_type WHERE payer_type='Government'"), 100 * pg.loc[gov, "cov"].sum() / pg.loc[gov, "cost"].sum())
check("Government share of cost %", 100 * q("SELECT share_of_cost FROM vw_payer_type WHERE payer_type='Government'"), 100 * pg.loc[gov, "cost"].sum() / T)
com = five + ["Blue Cross Blue Shield"]
check("Commercial coverage rate %", 100 * q("SELECT coverage_rate FROM vw_payer_type WHERE payer_type='Commercial'"), 100 * pg.loc[com, "cov"].sum() / pg.loc[com, "cost"].sum())
check("Commercial share of cost %", 100 * q("SELECT share_of_cost FROM vw_payer_type WHERE payer_type='Commercial'"), 100 * pg.loc[com, "cost"].sum() / T)

# Concentration
pc = e.groupby("PATIENT").TOTAL_CLAIM_COST.sum().sort_values(ascending=False)
check("Top 10% of patients share of cost %", 100 * q("SELECT share_of_cost FROM vw_cost_decile WHERE cost_decile=1"), 100 * pc.head(98).sum() / T)
check("Second decile share of cost %", 100 * q("SELECT share_of_cost FROM vw_cost_decile WHERE cost_decile=2"), 100 * pc.iloc[98:196].sum() / T)
check("Ten costliest patients share of cost %", 100 * q("SELECT SUM(claim_cost) FROM vw_patient_cost WHERE cost_rank<=10") / T, 100 * pc.head(10).sum() / T)
check("Bottom half of patients share of cost %", 100 * q("SELECT SUM(share_of_cost) FROM vw_cost_decile WHERE cost_decile>=6"), 100 * pc.iloc[489:].sum() / T)   # NTILE gives deciles 1 to 4 98 patients and 5 to 10 97

# Encounter types and procedures
et = e.groupby("DESCRIPTION").agg(n=("Id", "count"), avg=("TOTAL_CLAIM_COST", "mean"), cost=("TOTAL_CLAIM_COST", "sum"))
check("Prenatal initial visit average cost", q("SELECT avg_cost FROM vw_encounter_type WHERE encounter_type='Prenatal initial visit'"),
      round(et.loc["Prenatal initial visit", "avg"], 2), "{:,.2f}")
check("Prenatal initial visits", q("SELECT encounters FROM vw_encounter_type WHERE encounter_type='Prenatal initial visit'"), et.loc["Prenatal initial visit", "n"], "{:,.0f}")
pp = pr.groupby("DESCRIPTION").agg(n=("CODE", "count"), cost=("BASE_COST", "sum"))
check("Electrical cardioversion cost ($m)", q("SELECT cost FROM vw_procedure WHERE procedure_name='Electrical cardioversion'") / 1e6, pp.loc["Electrical cardioversion", "cost"] / 1e6)
check("Electrical cardioversion share of procedure cost %", 100 * q("SELECT share_of_cost FROM vw_procedure WHERE procedure_name='Electrical cardioversion'"),
      100 * pp.loc["Electrical cardioversion", "cost"] / pr.BASE_COST.sum())
check("Electrical cardioversion count", q("SELECT procedures FROM vw_procedure WHERE procedure_name='Electrical cardioversion'"), pp.loc["Electrical cardioversion", "n"], "{:,.0f}")
check("Cardioversion is the costliest procedure", 1, int(pp.cost.idxmax() == "Electrical cardioversion"), "{:.0f}")

out = pd.DataFrame(rows, columns=["figure", "sql_view", "pandas_raw", "status"])
print(out.to_string(index=False))
bad = (out.status != "OK").sum()
print(f"\n{len(out) - bad} of {len(out)} figures match")
sys.exit(1 if bad else 0)
