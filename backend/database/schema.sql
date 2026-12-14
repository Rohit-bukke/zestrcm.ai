-- ============================================================================
-- ZestRCM AI - Healthcare Claims Database Schema (PostgreSQL)
-- ============================================================================
-- All tables use synthetic data only. Financial amounts use NUMERIC(12, 2)
-- to avoid floating-point rounding errors.
-- ============================================================================

-- 1. Patients
CREATE TABLE IF NOT EXISTS patients (
    patient_id      INTEGER PRIMARY KEY,
    age             INTEGER NOT NULL CHECK (age >= 0 AND age <= 120),
    gender          VARCHAR(20) NOT NULL,
    state           CHAR(2) NOT NULL,
    zip_code        VARCHAR(10) NOT NULL
);

-- 2. Providers
CREATE TABLE IF NOT EXISTS providers (
    provider_id     INTEGER PRIMARY KEY,
    provider_name   VARCHAR(150) NOT NULL,
    npi             CHAR(10) NOT NULL UNIQUE,
    specialty       VARCHAR(100) NOT NULL,
    state           CHAR(2) NOT NULL
);

-- 3. Payers
CREATE TABLE IF NOT EXISTS payers (
    payer_id        INTEGER PRIMARY KEY,
    payer_name      VARCHAR(150) NOT NULL UNIQUE,
    payer_type      VARCHAR(50) NOT NULL
);

-- 4. Claims
CREATE TABLE IF NOT EXISTS claims (
    claim_id        INTEGER PRIMARY KEY,
    patient_id      INTEGER NOT NULL REFERENCES patients(patient_id) ON DELETE RESTRICT,
    provider_id     INTEGER NOT NULL REFERENCES providers(provider_id) ON DELETE RESTRICT,
    payer_id        INTEGER NOT NULL REFERENCES payers(payer_id) ON DELETE RESTRICT,
    claim_date      DATE NOT NULL,
    service_date    DATE NOT NULL,
    claim_amount    NUMERIC(12, 2) NOT NULL CHECK (claim_amount >= 0),
    claim_status    VARCHAR(30) NOT NULL,
    CHECK (service_date <= claim_date)
);

-- 5. Claim Lines
CREATE TABLE IF NOT EXISTS claim_lines (
    line_id         INTEGER PRIMARY KEY,
    claim_id        INTEGER NOT NULL REFERENCES claims(claim_id) ON DELETE RESTRICT,
    cpt_code        VARCHAR(10) NOT NULL,
    diagnosis_code  VARCHAR(15) NOT NULL,
    billed_amount   NUMERIC(12, 2) NOT NULL CHECK (billed_amount >= 0),
    units           INTEGER NOT NULL CHECK (units > 0)
);

-- 6. Payments
CREATE TABLE IF NOT EXISTS payments (
    payment_id      INTEGER PRIMARY KEY,
    claim_id        INTEGER NOT NULL REFERENCES claims(claim_id) ON DELETE RESTRICT,
    payment_date    DATE NOT NULL,
    paid_amount     NUMERIC(12, 2) NOT NULL CHECK (paid_amount >= 0)
);

-- 7. Denials
CREATE TABLE IF NOT EXISTS denials (
    denial_id       INTEGER PRIMARY KEY,
    claim_id        INTEGER NOT NULL REFERENCES claims(claim_id) ON DELETE RESTRICT,
    denial_code     VARCHAR(20) NOT NULL,
    denial_reason   VARCHAR(255) NOT NULL,
    denial_date     DATE NOT NULL
);

-- 8. Adjustments
CREATE TABLE IF NOT EXISTS adjustments (
    adjustment_id       INTEGER PRIMARY KEY,
    claim_id            INTEGER NOT NULL REFERENCES claims(claim_id) ON DELETE RESTRICT,
    adjustment_code     VARCHAR(20) NOT NULL,
    adjustment_amount   NUMERIC(12, 2) NOT NULL CHECK (adjustment_amount >= 0)
);

-- ============================================================================
-- Performance Indexes (Foreign Keys & Common RCM Analytical Filters)
-- ============================================================================

-- Claims indexes
CREATE INDEX IF NOT EXISTS idx_claims_patient_id ON claims(patient_id);
CREATE INDEX IF NOT EXISTS idx_claims_provider_id ON claims(provider_id);
CREATE INDEX IF NOT EXISTS idx_claims_payer_id ON claims(payer_id);
CREATE INDEX IF NOT EXISTS idx_claims_claim_date ON claims(claim_date);
CREATE INDEX IF NOT EXISTS idx_claims_service_date ON claims(service_date);
CREATE INDEX IF NOT EXISTS idx_claims_status ON claims(claim_status);

-- Claim lines indexes
CREATE INDEX IF NOT EXISTS idx_claim_lines_claim_id ON claim_lines(claim_id);
CREATE INDEX IF NOT EXISTS idx_claim_lines_cpt_code ON claim_lines(cpt_code);
CREATE INDEX IF NOT EXISTS idx_claim_lines_diagnosis_code ON claim_lines(diagnosis_code);

-- Payments indexes
CREATE INDEX IF NOT EXISTS idx_payments_claim_id ON payments(claim_id);
CREATE INDEX IF NOT EXISTS idx_payments_payment_date ON payments(payment_date);

-- Denials indexes
CREATE INDEX IF NOT EXISTS idx_denials_claim_id ON denials(claim_id);
CREATE INDEX IF NOT EXISTS idx_denials_denial_code ON denials(denial_code);
CREATE INDEX IF NOT EXISTS idx_denials_denial_date ON denials(denial_date);

-- Adjustments indexes
CREATE INDEX IF NOT EXISTS idx_adjustments_claim_id ON adjustments(claim_id);
CREATE INDEX IF NOT EXISTS idx_adjustments_code ON adjustments(adjustment_code);

-- Providers & Payers indexes
CREATE INDEX IF NOT EXISTS idx_providers_specialty ON providers(specialty);
CREATE INDEX IF NOT EXISTS idx_payers_type ON payers(payer_type);
