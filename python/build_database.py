"""
Build the Massachusetts General Hospital analytics database in DuckDB.

Steps
    1. Stage the five source CSVs (timestamps parsed)
    2. Run sql/01 to sql/03: schema, load, analysis views
    3. Run sql/04: stop if a blocking check fails, log the flags
    4. Export model tables to data/model/*.csv for Power BI

Usage
    python build_database.py
"""
from __future__ import annotations

import logging
import sys
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
SQL = ROOT / "sql"
DB = ROOT / "data" / "mgh.duckdb"
EXPORT = ROOT / "data" / "model"
MODEL_TABLES = ["fact_encounter", "fact_procedure", "dim_patient", "dim_payer", "dim_date"]
log = logging.getLogger("build")


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    stg_encounters = pd.read_csv(RAW / "encounters.csv")
    stg_encounters["start_ts"] = pd.to_datetime(stg_encounters["START"]).dt.tz_localize(None)
    stg_encounters["stop_ts"] = pd.to_datetime(stg_encounters["STOP"]).dt.tz_localize(None)
    stg_patients = pd.read_csv(RAW / "patients.csv")
    stg_payers = pd.read_csv(RAW / "payers.csv")
    stg_procedures = pd.read_csv(RAW / "procedures.csv")
    stg_procedures["start_ts"] = pd.to_datetime(stg_procedures["START"]).dt.tz_localize(None)
    log.info("Staged %s encounters, %s patients, %s procedures", f"{len(stg_encounters):,}", len(stg_patients), f"{len(stg_procedures):,}")

    DB.unlink(missing_ok=True)
    con = duckdb.connect(str(DB))
    for t in ("stg_encounters", "stg_patients", "stg_payers", "stg_procedures"):
        con.execute(f"CREATE TABLE {t} AS SELECT * FROM {t}")
    for f in ("01_create_schema.sql", "02_load_from_staging.sql", "03_analysis_views.sql"):
        log.info("Running %s", f)
        con.execute((SQL / f).read_text())

    checks = con.execute((SQL / "04_data_quality_checks.sql").read_text()).df()
    for r in checks.itertuples():
        log.info("DQ %-8s %-45s %s", r.level, r.check_name, r.failures)
    if checks.query("level == 'Blocking'").failures.sum() > 0:
        log.error("Blocking data quality check failed. Model not exported.")
        return 1

    EXPORT.mkdir(parents=True, exist_ok=True)
    for t in MODEL_TABLES:
        con.execute(f"COPY {t} TO '{EXPORT / (t + '.csv')}' (HEADER, DELIMITER ',')")
        log.info("Exported %-16s %s rows", t, f"{con.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0]:,}")
    con.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
