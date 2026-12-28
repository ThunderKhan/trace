-- Private, immutable after publication. See docs/contract.md (schema version 1).
CREATE TABLE patients (
    patient_key VARCHAR PRIMARY KEY,
    birth_date DATE NOT NULL
);
CREATE TABLE conditions (
    patient_key VARCHAR NOT NULL REFERENCES patients(patient_key),
    code VARCHAR NOT NULL,
    start_date DATE NOT NULL,
    stop_date DATE,
    CHECK (stop_date IS NULL OR stop_date >= start_date)
);
CREATE TABLE medications (
    exposure_id BIGINT PRIMARY KEY CHECK (exposure_id > 0),
    patient_key VARCHAR NOT NULL REFERENCES patients(patient_key),
    product_code VARCHAR NOT NULL,
    start_date DATE NOT NULL,
    stop_date DATE,
    CHECK (stop_date IS NULL OR stop_date >= start_date)
);
CREATE TABLE medication_ingredients (
    exposure_id BIGINT NOT NULL REFERENCES medications(exposure_id),
    ingredient VARCHAR NOT NULL,
    PRIMARY KEY (exposure_id, ingredient)
);
CREATE TABLE observations (
    patient_key VARCHAR NOT NULL REFERENCES patients(patient_key),
    code VARCHAR NOT NULL,
    day DATE NOT NULL,
    kind VARCHAR NOT NULL CHECK (kind IN ('numeric','text')),
    numeric_value DECIMAL(38,18),
    text_value VARCHAR,
    unit VARCHAR,
    CHECK ((kind='numeric' AND numeric_value IS NOT NULL AND text_value IS NULL AND unit IS NOT NULL AND unit <> '')
        OR (kind='text' AND text_value IS NOT NULL AND text_value = '<redacted>' AND numeric_value IS NULL))
);
CREATE TABLE capabilities (
    kind VARCHAR NOT NULL CHECK (kind IN ('diagnosis','ingredient','lab')),
    target VARCHAR NOT NULL,
    unit VARCHAR NOT NULL,
    blocked BOOLEAN NOT NULL,
    PRIMARY KEY (kind,target),
    CHECK (kind='lab' OR unit='')
);
CREATE TABLE audit (
    source VARCHAR NOT NULL CHECK (source IN ('patients','conditions','medications','observations')),
    ordinal BIGINT NOT NULL CHECK (ordinal > 0),
    disposition VARCHAR NOT NULL CHECK (disposition IN ('rejected','duplicate')),
    reason VARCHAR NOT NULL CHECK (reason IN ('exact_duplicate','blank_row','bad_width','invalid_id',
        'conflicting_patient','orphan_patient','invalid_date','before_birth','invalid_code','missing_value',
        'invalid_numeric','unsupported_type','unsupported_unit','unknown_ingredient','drug_conflict',
        'partial_ingredient','invalid_interval')),
    PRIMARY KEY (source,ordinal),
    CHECK ((disposition='duplicate') = (reason='exact_duplicate'))
);
CREATE TABLE accounting (
    source VARCHAR PRIMARY KEY CHECK (source IN ('patients','conditions','medications','observations')),
    total BIGINT NOT NULL CHECK (total >= 0),
    accepted BIGINT NOT NULL CHECK (accepted >= 0),
    rejected BIGINT NOT NULL CHECK (rejected >= 0),
    duplicate BIGINT NOT NULL CHECK (duplicate >= 0),
    CHECK (total=accepted+rejected+duplicate)
);
CREATE TABLE rule_hits (
    source VARCHAR NOT NULL CHECK (source IN ('patients','conditions','medications','observations')),
    rule VARCHAR NOT NULL CHECK (rule IN ('stop_cleared','unit_converted','ingredient_normalized','case_normalized',
        'date_normalized','unit_normalized','missing_optional','value_normalized','text_value_redacted')),
    count BIGINT NOT NULL CHECK (count >= 0),
    PRIMARY KEY(source,rule)
);
CREATE TABLE metadata (name VARCHAR PRIMARY KEY, value VARCHAR NOT NULL);
