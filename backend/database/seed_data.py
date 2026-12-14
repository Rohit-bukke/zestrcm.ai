"""Synthetic healthcare claims data generator for PostgreSQL (zestrcm_ai).

Generates reproducible, realistic synthetic RCM data using Faker and a fixed
random seed. Never uses real patient data (PHI).
"""

import logging
import random
from datetime import date, timedelta
from typing import Dict, List

import pandas as pd
from faker import Faker
from sqlalchemy import text
from sqlalchemy.engine import Engine

from database.connection import get_admin_engine

logger = logging.getLogger(__name__)

RANDOM_SEED = 42

TARGET_COUNTS = {
    "patients": 5_000,
    "providers": 100,
    "payers": 15,
    "claims": 20_000,
    "claim_lines": 35_000,
    "payments": 15_000,
    "denials": 5_000,
    "adjustments": 8_000,
}

SPECIALTIES = [
    "Internal Medicine",
    "Family Medicine",
    "Cardiology",
    "Orthopedic Surgery",
    "Emergency Medicine",
    "Radiology",
    "Oncology",
    "Pediatrics",
    "Neurology",
    "General Surgery",
]

CPT_CATALOG = [
    ("99213", 120.00),
    ("99214", 185.00),
    ("99215", 265.00),
    ("99232", 145.00),
    ("99284", 420.00),
    ("93000", 85.00),
    ("71046", 160.00),
    ("80053", 65.00),
    ("36415", 30.00),
    ("27447", 1850.00),
]

ICD10_CODES = [
    "I10", "E11.9", "J06.9", "M54.5", "R10.9",
    "I25.10", "E78.5", "J18.9", "N39.0", "K21.9",
]

PAYER_CATALOG = [
    ("Medicare Part B", "Medicare"),
    ("Medicare Advantage", "Medicare"),
    ("Medicaid State Plan", "Medicaid"),
    ("Medicaid Managed Care", "Medicaid"),
    ("Blue Cross Blue Shield", "Commercial"),
    ("UnitedHealthcare", "Commercial"),
    ("Aetna Health", "Commercial"),
    ("Cigna Healthcare", "Commercial"),
    ("Humana Commercial", "Commercial"),
    ("Anthem Health", "Commercial"),
    ("Kaiser Permanente", "Commercial"),
    ("TRICARE Standard", "Government"),
    ("Centene Health", "Medicaid"),
    ("Molina Healthcare", "Medicaid"),
    ("Self-Pay", "Self-Pay"),
]

CARC_DENIALS = [
    ("CO-4", "Procedure code inconsistent with modifier or missing modifier"),
    ("CO-16", "Claim lacks information or has submission/billing error"),
    ("CO-18", "Exact duplicate claim/service"),
    ("CO-29", "The time limit for filing has expired"),
    ("CO-50", "Non-covered service; not deemed medically necessary"),
    ("CO-97", "Benefit for this service is included in payment for another service"),
    ("PR-1", "Deductible amount"),
    ("PR-2", "Coinsurance amount"),
    ("OA-23", "Impact of prior payer adjudication including payments/adjustments"),
]

ADJUSTMENT_CODES = ["CO-45", "CO-253", "PI-94", "OA-109", "PR-3"]


def seed_all(engine: Engine | None = None, seed: int = RANDOM_SEED) -> Dict[str, int]:
    """Generate and insert all 8 synthetic healthcare claims tables."""
    rng = random.Random(seed)
    fake = Faker("en_US")
    fake.seed_instance(seed)

    own_engine = engine is None
    if own_engine:
        engine = get_admin_engine()

    start_date = date(2024, 1, 1)
    date_span_days = 365

    # 1. Patients (5,000)
    patients = [
        {
            "patient_id": i,
            "age": rng.randint(1, 92),
            "gender": rng.choice(["Male", "Female", "Other"]),
            "state": fake.state_abbr(),
            "zip_code": fake.zipcode(),
        }
        for i in range(1, TARGET_COUNTS["patients"] + 1)
    ]

    # 2. Providers (100)
    providers = [
        {
            "provider_id": i,
            "provider_name": f"Dr. {fake.name()}",
            "npi": f"{1000000000 + i}",
            "specialty": rng.choice(SPECIALTIES),
            "state": fake.state_abbr(),
        }
        for i in range(1, TARGET_COUNTS["providers"] + 1)
    ]

    # 3. Payers (15)
    payers = [
        {
            "payer_id": i,
            "payer_name": name,
            "payer_type": ptype,
        }
        for i, (name, ptype) in enumerate(PAYER_CATALOG[: TARGET_COUNTS["payers"]], start=1)
    ]

    # 4 & 5. Claims (20,000) and Claim Lines (35,000)
    # Allocate 1-3 lines per claim summing to exactly 35,000 lines
    n_claims = TARGET_COUNTS["claims"]
    n_lines = TARGET_COUNTS["claim_lines"]
    line_counts = [1] * n_claims
    remaining_lines = n_lines - n_claims
    for idx in rng.choices(range(n_claims), k=remaining_lines):
        line_counts[idx] += 1

    claims: List[dict] = []
    claim_lines: List[dict] = []
    line_id = 1

    for claim_id in range(1, n_claims + 1):
        service_dt = start_date + timedelta(days=rng.randint(0, date_span_days - 15))
        claim_dt = service_dt + timedelta(days=rng.randint(0, 14))
        claim_total = 0.0

        for _ in range(line_counts[claim_id - 1]):
            cpt, base_amt = rng.choice(CPT_CATALOG)
            units = rng.randint(1, 3)
            billed = round(base_amt * units * rng.uniform(0.9, 1.2), 2)
            claim_total = round(claim_total + billed, 2)
            claim_lines.append(
                {
                    "line_id": line_id,
                    "claim_id": claim_id,
                    "cpt_code": cpt,
                    "diagnosis_code": rng.choice(ICD10_CODES),
                    "billed_amount": billed,
                    "units": units,
                }
            )
            line_id += 1

        claims.append(
            {
                "claim_id": claim_id,
                "patient_id": rng.randint(1, TARGET_COUNTS["patients"]),
                "provider_id": rng.randint(1, TARGET_COUNTS["providers"]),
                "payer_id": rng.randint(1, TARGET_COUNTS["payers"]),
                "claim_date": claim_dt,
                "service_date": service_dt,
                "claim_amount": claim_total,
                "claim_status": "Submitted",
            }
        )

    # Partition claims for denials (5,000) and payments (15,000)
    all_claim_ids = list(range(1, n_claims + 1))
    rng.shuffle(all_claim_ids)
    denied_ids = set(all_claim_ids[: TARGET_COUNTS["denials"]])
    paid_ids = all_claim_ids[TARGET_COUNTS["denials"] : TARGET_COUNTS["denials"] + TARGET_COUNTS["payments"]]

    for c in claims:
        if c["claim_id"] in denied_ids:
            c["claim_status"] = "Denied"
        else:
            c["claim_status"] = rng.choices(["Paid", "Partially Paid"], weights=[0.8, 0.2])[0]

    # 6. Payments (15,000)
    payments = []
    for pid, cid in enumerate(paid_ids, start=1):
        c = claims[cid - 1]
        ratio = rng.uniform(0.65, 0.98) if c["claim_status"] == "Paid" else rng.uniform(0.30, 0.64)
        payments.append(
            {
                "payment_id": pid,
                "claim_id": cid,
                "payment_date": c["claim_date"] + timedelta(days=rng.randint(5, 45)),
                "paid_amount": round(c["claim_amount"] * ratio, 2),
            }
        )

    # 7. Denials (5,000)
    denials = []
    for did, cid in enumerate(sorted(denied_ids), start=1):
        c = claims[cid - 1]
        code, reason = rng.choice(CARC_DENIALS)
        denials.append(
            {
                "denial_id": did,
                "claim_id": cid,
                "denial_code": code,
                "denial_reason": reason,
                "denial_date": c["claim_date"] + timedelta(days=rng.randint(3, 30)),
            }
        )

    # 8. Adjustments (8,000)
    adj_claim_ids = rng.sample(all_claim_ids, TARGET_COUNTS["adjustments"])
    adjustments = [
        {
            "adjustment_id": aid,
            "claim_id": cid,
            "adjustment_code": rng.choice(ADJUSTMENT_CODES),
            "adjustment_amount": round(claims[cid - 1]["claim_amount"] * rng.uniform(0.05, 0.25), 2),
        }
        for aid, cid in enumerate(adj_claim_ids, start=1)
    ]

    datasets = [
        ("patients", patients),
        ("providers", providers),
        ("payers", payers),
        ("claims", claims),
        ("claim_lines", claim_lines),
        ("payments", payments),
        ("denials", denials),
        ("adjustments", adjustments),
    ]

    with engine.begin() as conn:
        for table_name, _ in reversed(datasets):
            conn.execute(text(f"DELETE FROM {table_name}"))

        for table_name, rows in datasets:
            pd.DataFrame(rows).to_sql(
                table_name,
                conn,
                if_exists="append",
                index=False,
                method="multi",
                chunksize=1000,
            )
            logger.info("Inserted %d rows into %s", len(rows), table_name)

    return {name: len(rows) for name, rows in datasets}
