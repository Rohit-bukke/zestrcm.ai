-- ZestRCM AI - Fast-Track SQLite Schema
-- Table: synthetic_claims (loaded from Kaggle synthetic-healthcare-claims-dataset)

CREATE TABLE IF NOT EXISTS synthetic_claims (
    claim_id TEXT PRIMARY KEY,
    provider_id TEXT NOT NULL,
    patient_id TEXT NOT NULL,
    date_of_service TEXT NOT NULL,
    billed_amount REAL NOT NULL,
    procedure_code TEXT NOT NULL,
    diagnosis_code TEXT NOT NULL,
    allowed_amount REAL NOT NULL,
    paid_amount REAL NOT NULL,
    insurance_type TEXT NOT NULL,
    claim_status TEXT NOT NULL,
    reason_code TEXT NOT NULL,
    follow_up_required TEXT NOT NULL,
    ar_status TEXT NOT NULL,
    outcome TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_synthetic_claims_provider ON synthetic_claims(provider_id);
CREATE INDEX IF NOT EXISTS idx_synthetic_claims_patient ON synthetic_claims(patient_id);
CREATE INDEX IF NOT EXISTS idx_synthetic_claims_dos ON synthetic_claims(date_of_service);
CREATE INDEX IF NOT EXISTS idx_synthetic_claims_insurance ON synthetic_claims(insurance_type);
CREATE INDEX IF NOT EXISTS idx_synthetic_claims_status ON synthetic_claims(claim_status);
CREATE INDEX IF NOT EXISTS idx_synthetic_claims_outcome ON synthetic_claims(outcome);
