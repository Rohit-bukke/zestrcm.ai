"""Database schema context builder for Text-to-SQL prompts."""

from config import config


SQLITE_SCHEMA_CONTEXT = """
Database Dialect: SQLite
Table: synthetic_claims (1,000 synthetic healthcare claims rows)

Columns:
- claim_id (TEXT, PRIMARY KEY): Unique claim identifier (e.g., '0HO1FSN4AP')
- provider_id (TEXT): 10-digit healthcare provider identifier
- patient_id (TEXT): 10-digit synthetic patient identifier
- date_of_service (TEXT): ISO date 'YYYY-MM-DD' (range: '2024-05-01' to '2024-09-20')
- billed_amount (REAL): Total amount billed by the provider in USD
- procedure_code (TEXT): CPT/HCPCS procedure code (e.g., '99231', '99213')
- diagnosis_code (TEXT): ICD-10 diagnosis code (e.g., 'A02.1', 'A16.5')
- allowed_amount (REAL): Insurance allowed amount in USD
- paid_amount (REAL): Actual amount paid in USD
- insurance_type (TEXT): Payer category. Exact values: 'Commercial', 'Medicaid', 'Medicare', 'Self-Pay'
- claim_status (TEXT): Processing status. Exact values: 'Denied', 'Paid', 'Under Review'
- reason_code (TEXT): Denial or adjustment reason text (e.g., 'Incorrect billing information', 'Pre-existing condition')
- follow_up_required (TEXT): Exact values: 'Yes', 'No'
- ar_status (TEXT): Accounts receivable status. Exact values: 'Closed', 'Denied', 'On Hold', 'Open', 'Partially Paid', 'Pending'
- outcome (TEXT): Final claim outcome. Exact values: 'Denied', 'Paid', 'Partially Paid'
""".strip()


POSTGRES_SCHEMA_CONTEXT = """
Database Dialect: PostgreSQL
Tables (8 normalized healthcare RCM tables):
1. patients(patient_id PK, age, gender, state, zip_code)
2. providers(provider_id PK, provider_name, npi, specialty, state)
3. payers(payer_id PK, payer_name, payer_type)
4. claims(claim_id PK, patient_id FK->patients, provider_id FK->providers, payer_id FK->payers, claim_date, service_date, claim_amount, claim_status)
   - claim_status values: 'Paid', 'Partially Paid', 'Denied', 'Submitted'
5. claim_lines(line_id PK, claim_id FK->claims, cpt_code, diagnosis_code, billed_amount, units)
6. payments(payment_id PK, claim_id FK->claims, payment_date, paid_amount)
7. denials(denial_id PK, claim_id FK->claims, denial_code, denial_reason, denial_date)
8. adjustments(adjustment_id PK, claim_id FK->claims, adjustment_code, adjustment_amount)

IMPORTANT JOIN RULE: Avoid double-counting claims.claim_amount when joining one-to-many child tables (claim_lines, payments, denials, adjustments); aggregate child tables first or use COUNT(DISTINCT claims.claim_id).
""".strip()


def get_schema_context() -> str:
    """Return the active database schema description for the LLM."""
    if config.database.backend.lower() == "postgres":
        return POSTGRES_SCHEMA_CONTEXT
    return SQLITE_SCHEMA_CONTEXT
