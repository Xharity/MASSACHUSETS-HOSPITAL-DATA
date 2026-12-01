-- =====================================================================
-- Massachusetts General Hospital: Patient Encounters and Cost
-- 01  Star schema. Engine: DuckDB (ANSI SQL)
-- Grain: fact_encounter = one row per encounter; fact_procedure = one row per procedure performed
-- =====================================================================
DROP TABLE IF EXISTS fact_procedure;
DROP TABLE IF EXISTS fact_encounter;
DROP TABLE IF EXISTS dim_patient;
DROP TABLE IF EXISTS dim_payer;
DROP TABLE IF EXISTS dim_date;

CREATE TABLE dim_patient (
    patient_key       INTEGER PRIMARY KEY,
    patient_id        VARCHAR(36) NOT NULL UNIQUE,
    gender            VARCHAR(6)  NOT NULL,
    race              VARCHAR(10) NOT NULL,
    ethnicity         VARCHAR(12) NOT NULL,
    county            VARCHAR(20) NOT NULL,
    birth_date        DATE NOT NULL,
    death_date        DATE,
    is_deceased       BOOLEAN NOT NULL,
    age_at_last_record SMALLINT NOT NULL,        -- age at death, or at the patient's last encounter
    age_band          VARCHAR(8) NOT NULL
);

CREATE TABLE dim_payer (
    payer_key         INTEGER PRIMARY KEY,
    payer_id          VARCHAR(36) NOT NULL UNIQUE,
    payer_name        VARCHAR(30) NOT NULL,
    payer_type        VARCHAR(12) NOT NULL        -- Government, Commercial, Uninsured
);

CREATE TABLE dim_date (
    date_key          INTEGER PRIMARY KEY,        -- yyyymmdd
    full_date         DATE NOT NULL,
    year_no           SMALLINT NOT NULL,
    quarter_no        SMALLINT NOT NULL,
    month_no          SMALLINT NOT NULL,
    month_name        VARCHAR(3) NOT NULL
);

CREATE TABLE fact_encounter (
    encounter_key     INTEGER PRIMARY KEY,
    encounter_id      VARCHAR(36) NOT NULL UNIQUE,
    patient_key       INTEGER NOT NULL REFERENCES dim_patient(patient_key),
    payer_key         INTEGER NOT NULL REFERENCES dim_payer(payer_key),
    date_key          INTEGER NOT NULL REFERENCES dim_date(date_key),
    encounter_class   VARCHAR(12) NOT NULL,       -- ambulatory, outpatient, urgentcare, emergency, wellness, inpatient
    encounter_type    VARCHAR(100) NOT NULL,
    reason            VARCHAR(100),               -- blank when the encounter did not target a condition
    start_ts          TIMESTAMP NOT NULL,
    stop_ts           TIMESTAMP NOT NULL,
    duration_hours    DECIMAL(10,2) NOT NULL,
    base_cost         DECIMAL(12,2) NOT NULL,
    total_claim_cost  DECIMAL(12,2) NOT NULL,
    payer_coverage    DECIMAL(12,2) NOT NULL
);

CREATE TABLE fact_procedure (
    procedure_key     INTEGER PRIMARY KEY,
    encounter_key     INTEGER NOT NULL REFERENCES fact_encounter(encounter_key),
    patient_key       INTEGER NOT NULL REFERENCES dim_patient(patient_key),
    date_key          INTEGER NOT NULL REFERENCES dim_date(date_key),
    procedure_code    BIGINT NOT NULL,
    procedure_name    VARCHAR(120) NOT NULL,
    base_cost         DECIMAL(12,2) NOT NULL
);
