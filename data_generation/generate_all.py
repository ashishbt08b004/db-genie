"""
Comprehensive healthcare insurance dummy data generator.
Generates 17 interrelated tables with realistic distributions.

Usage:
    python generate_all.py [--output-dir ./output] [--format csv] [--scale 1.0]

    --scale 0.1  = 10% of default row counts (for quick testing)
    --scale 1.0  = full dataset
    --format csv|parquet
"""

import os
import sys
import csv
import random
import argparse
from datetime import datetime, date, timedelta
from collections import defaultdict

from faker import Faker

# Add parent dir to path for reference_data import
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reference_data import (
    ICD10_CODES, CPT_CODES, NDC_CODES, PLAN_TYPES,
    PROVIDER_SPECIALTIES, FACILITY_TYPES, STATES, STATE_WEIGHTS,
    DENIAL_REASONS, GRIEVANCE_CATEGORIES, AUTH_SERVICE_TYPES,
)

fake = Faker()
Faker.seed(42)
random.seed(42)

# ─── Date ranges ───
DATE_START = date(2021, 1, 1)
DATE_END = date(2025, 12, 31)
MONTHS_RANGE = []
d = DATE_START
while d <= DATE_END:
    MONTHS_RANGE.append(d)
    if d.month == 12:
        d = date(d.year + 1, 1, 1)
    else:
        d = date(d.year, d.month + 1, 1)


def weighted_state():
    states = list(STATE_WEIGHTS.keys())
    weights = list(STATE_WEIGHTS.values())
    return random.choices(states, weights=weights, k=1)[0]


def random_date(start=DATE_START, end=DATE_END):
    delta = (end - start).days
    return start + timedelta(days=random.randint(0, max(delta, 0)))


def random_npi():
    return f"{random.randint(1000000000, 9999999999)}"


def write_csv(filepath, headers, rows):
    """Write rows to CSV with progress indicator."""
    with open(filepath, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        for i, row in enumerate(rows):
            writer.writerow(row)
            if (i + 1) % 100000 == 0:
                print(f"  ... {i+1:,} rows written")
    total = i + 1 if rows else 0
    print(f"  -> {filepath} ({total:,} rows)")


# ════════════════════════════════════════════
# TABLE GENERATORS
# ════════════════════════════════════════════

def generate_icd10_reference(output_dir):
    headers = ["icd10_code", "description", "category", "is_chronic", "hcc_flag"]
    chronic_categories = {"Endocrine", "Cardiovascular", "Respiratory", "Renal", "Mental Health", "Metabolic"}
    hcc_categories = {"Endocrine", "Cardiovascular", "Renal", "Neoplasm"}
    rows = []
    for code, desc, cat in ICD10_CODES:
        rows.append([code, desc, cat,
                      1 if cat in chronic_categories else 0,
                      1 if cat in hcc_categories else 0])
    write_csv(os.path.join(output_dir, "icd10_reference.csv"), headers, rows)
    return rows


def generate_cpt_reference(output_dir):
    headers = ["cpt_code", "description", "category", "avg_allowed_amount", "avg_billed_amount",
               "relative_value_units"]
    rows = []
    for code, desc, cat, allowed, billed in CPT_CODES:
        rvu = round(allowed / 35.0, 2)  # Simplified RVU approximation
        rows.append([code, desc, cat, allowed, billed, rvu])
    write_csv(os.path.join(output_dir, "cpt_reference.csv"), headers, rows)
    return rows


def generate_ndc_reference(output_dir):
    headers = ["ndc_code", "drug_name", "drug_class", "manufacturer",
               "avg_cost", "days_supply", "generic_available", "specialty_drug"]
    rows = []
    for ndc, name, dclass, mfr, cost, days in NDC_CODES:
        generic = 1 if cost < 50 else 0
        specialty = 1 if cost > 1000 else 0
        rows.append([ndc, name, dclass, mfr, cost, days, generic, specialty])
    write_csv(os.path.join(output_dir, "ndc_reference.csv"), headers, rows)
    return rows


def generate_plan_offerings(output_dir):
    headers = ["plan_id", "plan_name", "network_type", "metal_tier",
               "monthly_premium", "annual_deductible", "pcp_copay", "specialist_copay",
               "coinsurance_rate", "oop_max", "rx_deductible", "rx_copay_generic",
               "rx_copay_brand", "rx_copay_specialty", "includes_dental", "includes_vision"]
    rows = []
    for i, (name, net, tier, prem, ded, pcp_co, spec_co) in enumerate(PLAN_TYPES):
        plan_id = f"PLN-{i+1:04d}"
        coinsurance = {"Bronze": 0.40, "Silver": 0.30, "Gold": 0.20,
                       "Platinum": 0.10, "MA": 0.20, "Medicaid": 0.00}.get(tier, 0.30)
        oop_max = int(ded * 1.8) if ded > 0 else 0
        rx_ded = int(ded * 0.15) if tier not in ("Platinum", "Medicaid", "MA") else 0
        rows.append([plan_id, name, net, tier, prem, ded, pcp_co, spec_co,
                      coinsurance, oop_max, rx_ded,
                      10 if tier != "Medicaid" else 0,
                      35 if tier != "Medicaid" else 0,
                      150 if tier not in ("Medicaid", "MA") else 0,
                      1 if tier in ("Gold", "Platinum") else 0,
                      1 if tier == "Platinum" else 0])
    write_csv(os.path.join(output_dir, "plan_offerings.csv"), headers, rows)
    return rows


def generate_members(n, output_dir):
    headers = ["member_id", "first_name", "last_name", "date_of_birth", "gender",
               "ssn_last4", "address_line1", "city", "state", "zip_code",
               "phone", "email", "race_ethnicity", "primary_language",
               "marital_status", "employment_status", "created_date"]
    ethnicities = ["White", "Black or African American", "Hispanic or Latino",
                   "Asian", "Native Hawaiian or Pacific Islander",
                   "American Indian or Alaska Native", "Two or More Races"]
    eth_weights = [58, 13, 19, 6, 1, 1, 2]
    languages = ["English", "Spanish", "Mandarin", "Vietnamese", "Korean",
                 "Tagalog", "Arabic", "French", "Hindi", "Portuguese"]
    lang_weights = [75, 13, 3, 2, 1, 1, 1, 1, 2, 1]
    marital = ["Single", "Married", "Divorced", "Widowed", "Domestic Partner"]
    marital_weights = [30, 45, 15, 5, 5]
    employment = ["Employed Full-Time", "Employed Part-Time", "Self-Employed",
                  "Unemployed", "Retired", "Student", "Disabled"]
    emp_weights = [45, 10, 8, 7, 20, 5, 5]

    rows = []
    for i in range(n):
        gender = random.choices(["M", "F", "X"], weights=[48, 50, 2])[0]
        if gender == "M":
            fn = fake.first_name_male()
        elif gender == "F":
            fn = fake.first_name_female()
        else:
            fn = fake.first_name()
        state = weighted_state()
        age_bucket = random.choices(
            ["child", "young_adult", "adult", "senior"],
            weights=[15, 20, 40, 25]
        )[0]
        if age_bucket == "child":
            dob = fake.date_of_birth(minimum_age=0, maximum_age=17)
        elif age_bucket == "young_adult":
            dob = fake.date_of_birth(minimum_age=18, maximum_age=35)
        elif age_bucket == "adult":
            dob = fake.date_of_birth(minimum_age=36, maximum_age=64)
        else:
            dob = fake.date_of_birth(minimum_age=65, maximum_age=95)

        rows.append([
            f"MBR-{i+1:07d}",
            fn, fake.last_name(),
            dob.isoformat(),
            gender,
            f"{random.randint(1000, 9999)}",
            fake.street_address(), fake.city(), state, fake.zipcode(),
            fake.phone_number(),
            fake.email(),
            random.choices(ethnicities, weights=eth_weights)[0],
            random.choices(languages, weights=lang_weights)[0],
            random.choices(marital, weights=marital_weights)[0],
            random.choices(employment, weights=emp_weights)[0],
            random_date(date(2019, 1, 1), date(2024, 12, 31)).isoformat(),
        ])
    write_csv(os.path.join(output_dir, "members.csv"), headers, rows)
    return rows


def generate_providers(n, output_dir):
    headers = ["provider_id", "npi", "first_name", "last_name", "specialty",
               "credential", "practice_name", "address_line1", "city", "state",
               "zip_code", "phone", "accepting_new_patients", "gender",
               "years_in_practice", "board_certified", "telehealth_available"]
    credentials = ["MD", "DO", "NP", "PA", "PhD", "PsyD", "DPM", "DDS"]
    cred_weights = [50, 15, 15, 10, 3, 3, 2, 2]
    rows = []
    for i in range(n):
        spec = random.choice(PROVIDER_SPECIALTIES)
        gender = random.choice(["M", "F"])
        cred = random.choices(credentials, weights=cred_weights)[0]
        state = weighted_state()
        rows.append([
            f"PRV-{i+1:06d}",
            random_npi(),
            fake.first_name_male() if gender == "M" else fake.first_name_female(),
            fake.last_name(),
            spec, cred,
            fake.company() + " " + random.choice(["Medical Group", "Health", "Clinic", "Associates"]),
            fake.street_address(), fake.city(), state, fake.zipcode(),
            fake.phone_number(),
            random.choices([1, 0], weights=[80, 20])[0],
            gender,
            random.randint(1, 40),
            random.choices([1, 0], weights=[85, 15])[0],
            random.choices([1, 0], weights=[60, 40])[0],
        ])
    write_csv(os.path.join(output_dir, "providers.csv"), headers, rows)
    return rows


def generate_facilities(n, output_dir):
    headers = ["facility_id", "facility_name", "facility_type", "npi",
               "address_line1", "city", "state", "zip_code", "phone",
               "bed_count", "trauma_level", "teaching_hospital",
               "emergency_services", "icu_available"]
    rows = []
    for i in range(n):
        ftype = random.choice(FACILITY_TYPES)
        state = weighted_state()
        is_hospital = "Hospital" in ftype
        rows.append([
            f"FAC-{i+1:05d}",
            fake.company() + " " + random.choice(["Medical Center", "Hospital", "Health Center", "Clinic"]),
            ftype, random_npi(),
            fake.street_address(), fake.city(), state, fake.zipcode(),
            fake.phone_number(),
            random.randint(25, 800) if is_hospital else 0,
            random.choice(["I", "II", "III", "IV", "None"]) if is_hospital else "None",
            1 if "Teaching" in ftype else random.choices([1, 0], weights=[10, 90])[0],
            1 if is_hospital or "Urgent" in ftype else 0,
            1 if is_hospital else 0,
        ])
    write_csv(os.path.join(output_dir, "facilities.csv"), headers, rows)
    return rows


def generate_enrollments(members, plans, output_dir):
    headers = ["enrollment_id", "member_id", "plan_id", "plan_name",
               "effective_date", "termination_date", "enrollment_status",
               "enrollment_source", "subscriber_id", "relationship_to_subscriber",
               "group_id", "group_name"]
    sources = ["Open Enrollment", "Special Enrollment", "Employer", "Marketplace", "Medicare", "Medicaid"]
    relationships = ["Self", "Spouse", "Child", "Domestic Partner"]
    rel_weights = [55, 25, 18, 2]
    rows = []
    eid = 0
    for m in members:
        member_id = m[0]
        # 1-3 enrollment periods per member
        n_enrollments = random.choices([1, 2, 3], weights=[60, 30, 10])[0]
        plan_pool = random.sample(plans, min(n_enrollments, len(plans)))
        eff = random_date(date(2021, 1, 1), date(2024, 6, 1))
        for j in range(n_enrollments):
            eid += 1
            p = plan_pool[j % len(plan_pool)]
            plan_id, plan_name = p[0], p[1]
            term = eff + timedelta(days=random.choice([365, 730, 365*3]))
            if term > DATE_END:
                term_str = ""
                status = "Active"
            else:
                term_str = term.isoformat()
                status = random.choice(["Terminated", "Cancelled", "Lapsed"])
            group_id = f"GRP-{random.randint(1, 500):04d}" if "Employer" in sources else ""
            rows.append([
                f"ENR-{eid:08d}",
                member_id, plan_id, plan_name,
                eff.isoformat(), term_str, status,
                random.choice(sources),
                f"SUB-{random.randint(1, 40000):07d}",
                random.choices(relationships, weights=rel_weights)[0],
                group_id,
                fake.company() if group_id else "",
            ])
            eff = term + timedelta(days=random.randint(1, 60)) if term <= DATE_END else eff
    write_csv(os.path.join(output_dir, "enrollments.csv"), headers, rows)
    return rows


def generate_provider_network(providers, plans, output_dir):
    headers = ["network_id", "provider_id", "plan_id", "network_status",
               "contract_start_date", "contract_end_date", "fee_schedule_pct",
               "accepting_referrals", "tier"]
    rows = []
    nid = 0
    for p in providers:
        provider_id = p[0]
        # Each provider in 1-5 plan networks
        n_plans = random.randint(1, min(5, len(plans)))
        selected_plans = random.sample(plans, n_plans)
        for pl in selected_plans:
            nid += 1
            start = random_date(date(2021, 1, 1), date(2023, 12, 31))
            end = start + timedelta(days=random.choice([365, 730, 1095]))
            status = "In-Network" if random.random() < 0.85 else "Out-of-Network"
            rows.append([
                f"NET-{nid:07d}",
                provider_id, pl[0], status,
                start.isoformat(),
                end.isoformat() if end <= DATE_END else "",
                round(random.uniform(0.70, 1.20), 2),
                random.choices([1, 0], weights=[90, 10])[0],
                random.choice(["Tier 1", "Tier 2", "Tier 3"]),
            ])
    write_csv(os.path.join(output_dir, "provider_network.csv"), headers, rows)
    return rows


def generate_medical_claims(n, members, providers, facilities, output_dir):
    headers = ["claim_id", "member_id", "provider_id", "facility_id",
               "claim_type", "claim_status", "service_date", "admission_date",
               "discharge_date", "submission_date", "adjudication_date",
               "primary_diagnosis", "secondary_diagnosis", "diagnosis_category",
               "total_billed_amount", "total_allowed_amount", "total_paid_amount",
               "member_liability", "deductible_applied", "copay_applied",
               "coinsurance_applied", "place_of_service", "referring_provider_id",
               "denial_reason", "is_readmission", "drg_code"]

    claim_types = ["Professional", "Institutional", "Professional", "Professional"]  # 75% professional
    statuses = ["Paid", "Denied", "Pending", "Partially Paid", "Adjusted"]
    status_weights = [62, 15, 8, 10, 5]
    pos_codes = ["11-Office", "21-Inpatient Hospital", "22-Outpatient Hospital",
                 "23-Emergency Room", "02-Telehealth", "31-Skilled Nursing",
                 "12-Home", "24-Ambulatory Surgery Center"]
    pos_weights = [40, 10, 15, 10, 10, 3, 7, 5]

    member_ids = [m[0] for m in members]
    provider_ids = [p[0] for p in providers]
    facility_ids = [f[0] for f in facilities]

    rows = []
    for i in range(n):
        status = random.choices(statuses, weights=status_weights)[0]
        ctype = random.choice(claim_types)
        svc_date = random_date()
        dx = random.choice(ICD10_CODES)
        dx2_raw = random.choice(ICD10_CODES) if random.random() < 0.4 else None
        dx2 = dx2_raw[0] if dx2_raw else ""

        pos = random.choices(pos_codes, weights=pos_weights)[0]
        is_inpatient = "Inpatient" in pos or "Skilled Nursing" in pos

        admit = svc_date if is_inpatient else None
        discharge = (admit + timedelta(days=random.randint(1, 14))) if admit else None

        # Billed/allowed/paid amounts with realistic relationships
        num_lines = random.choices([1, 2, 3, 4, 5], weights=[40, 25, 20, 10, 5])[0]
        total_billed = round(sum(random.uniform(50, 2000) for _ in range(num_lines)), 2)
        if is_inpatient:
            total_billed = round(total_billed * random.uniform(3, 15), 2)

        allowed_pct = random.uniform(0.45, 0.85)
        total_allowed = round(total_billed * allowed_pct, 2)

        if status == "Denied":
            total_paid = 0.0
            member_liability = 0.0
            ded = 0.0
            copay = 0.0
            coins = 0.0
            denial = random.choice(DENIAL_REASONS)
        elif status == "Pending":
            total_paid = 0.0
            member_liability = 0.0
            ded = 0.0
            copay = 0.0
            coins = 0.0
            denial = ""
        else:
            ded = round(min(random.uniform(0, 500), total_allowed * 0.3), 2)
            copay = round(random.choice([0, 20, 30, 40, 50, 75]), 2)
            remaining = max(total_allowed - ded - copay, 0)
            coins_rate = random.uniform(0.10, 0.40)
            coins = round(remaining * coins_rate, 2)
            member_liability = round(ded + copay + coins, 2)
            total_paid = round(max(total_allowed - member_liability, 0), 2)
            if status == "Partially Paid":
                total_paid = round(total_paid * random.uniform(0.3, 0.8), 2)
            denial = ""

        sub_date = svc_date + timedelta(days=random.randint(1, 45))
        adj_date = sub_date + timedelta(days=random.randint(5, 90)) if status != "Pending" else None

        ref_provider = random.choice(provider_ids) if random.random() < 0.3 else ""
        is_readmit = 1 if is_inpatient and random.random() < 0.08 else 0
        drg = f"{random.randint(1, 999):03d}" if is_inpatient else ""

        rows.append([
            f"CLM-{i+1:09d}",
            random.choice(member_ids),
            random.choice(provider_ids),
            random.choice(facility_ids) if is_inpatient or random.random() < 0.3 else "",
            ctype, status,
            svc_date.isoformat(),
            admit.isoformat() if admit else "",
            discharge.isoformat() if discharge else "",
            sub_date.isoformat(),
            adj_date.isoformat() if adj_date else "",
            dx[0], dx2, dx[2],
            total_billed, total_allowed, total_paid,
            member_liability, ded, copay, coins,
            pos, ref_provider, denial, is_readmit, drg,
        ])
    write_csv(os.path.join(output_dir, "medical_claims.csv"), headers, rows)
    return rows


def generate_claim_lines(claims, output_dir):
    headers = ["claim_line_id", "claim_id", "line_number", "cpt_code",
               "cpt_description", "cpt_category", "modifier", "units",
               "billed_amount", "allowed_amount", "paid_amount",
               "diagnosis_pointer", "rendering_provider_id",
               "service_date_from", "service_date_to", "place_of_service",
               "line_status"]
    modifiers = ["", "25", "26", "59", "76", "77", "GT", "95"]
    mod_weights = [50, 10, 10, 10, 5, 5, 5, 5]
    rows = []
    lid = 0
    for claim in claims:
        claim_id = claim[0]
        svc_date = claim[6]  # service_date
        claim_status = claim[5]
        total_billed = float(claim[14])
        total_allowed = float(claim[15])
        total_paid = float(claim[16])

        n_lines = random.randint(1, 5)
        # Distribute claim totals across lines
        line_fracs = [random.random() for _ in range(n_lines)]
        frac_sum = sum(line_fracs)
        line_fracs = [f / frac_sum for f in line_fracs]

        for ln in range(n_lines):
            lid += 1
            cpt = random.choice(CPT_CODES)
            frac = line_fracs[ln]
            rows.append([
                f"CLL-{lid:010d}",
                claim_id, ln + 1,
                cpt[0], cpt[1], cpt[2],
                random.choices(modifiers, weights=mod_weights)[0],
                random.randint(1, 4),
                round(total_billed * frac, 2),
                round(total_allowed * frac, 2),
                round(total_paid * frac, 2),
                "1" if ln == 0 else str(random.randint(1, 2)),
                f"PRV-{random.randint(1, 8000):06d}",
                svc_date, svc_date,
                claim[21],  # place_of_service
                claim_status,
            ])
    write_csv(os.path.join(output_dir, "claim_lines.csv"), headers, rows)
    return rows


def generate_pharmacy_claims(n, members, output_dir):
    headers = ["rx_claim_id", "member_id", "prescriber_provider_id",
               "pharmacy_npi", "ndc_code", "drug_name", "drug_class",
               "fill_date", "days_supply", "quantity_dispensed",
               "refill_number", "daw_code", "ingredient_cost",
               "dispensing_fee", "total_cost", "plan_paid", "member_paid",
               "copay_amount", "deductible_applied", "is_generic",
               "is_specialty", "is_mail_order", "prior_auth_required",
               "claim_status", "rejection_code"]

    member_ids = [m[0] for m in members]
    daw_codes = ["0-No Product Selection", "1-Substitution Not Allowed",
                 "2-Substitution Allowed, Patient Requested Brand",
                 "4-Substitution Allowed, Generic Not in Stock"]
    rejection_codes = ["", "", "", "", "", "75-Prior Auth Required",
                       "76-Plan Limitations Exceeded", "79-Refill Too Soon"]

    rows = []
    for i in range(n):
        ndc = random.choice(NDC_CODES)
        fill = random_date()
        days = ndc[5]
        qty = random.randint(15, 90)
        ingredient = round(ndc[4] * random.uniform(0.8, 1.2), 2)
        disp_fee = round(random.uniform(1.50, 12.00), 2)
        total = round(ingredient + disp_fee, 2)

        generic = 1 if ndc[4] < 50 else 0
        specialty = 1 if ndc[4] > 1000 else 0

        if specialty:
            copay = round(random.uniform(100, 500), 2)
        elif generic:
            copay = round(random.choice([0, 5, 10, 15]), 2)
        else:
            copay = round(random.choice([25, 35, 50, 75]), 2)

        ded = round(random.uniform(0, 50), 2) if random.random() < 0.2 else 0.0
        member_paid = round(copay + ded, 2)
        plan_paid = round(max(total - member_paid, 0), 2)

        status = random.choices(["Paid", "Rejected", "Reversed", "Pending"],
                                weights=[80, 10, 5, 5])[0]
        rejection = random.choice(rejection_codes) if status == "Rejected" else ""

        rows.append([
            f"RX-{i+1:08d}",
            random.choice(member_ids),
            f"PRV-{random.randint(1, 8000):06d}",
            random_npi(),
            ndc[0], ndc[1], ndc[2],
            fill.isoformat(), days, qty,
            random.randint(0, 11),
            random.choice(daw_codes),
            ingredient, disp_fee, total, plan_paid, member_paid,
            copay, ded, generic, specialty,
            random.choices([0, 1], weights=[85, 15])[0],
            1 if specialty and random.random() < 0.7 else 0,
            status, rejection,
        ])
    write_csv(os.path.join(output_dir, "pharmacy_claims.csv"), headers, rows)
    return rows


def generate_prior_authorizations(n, members, providers, output_dir):
    headers = ["auth_id", "member_id", "requesting_provider_id", "servicing_provider_id",
               "service_type", "primary_diagnosis", "urgency",
               "requested_date", "decision_date", "expiration_date",
               "auth_status", "denial_reason", "requested_units",
               "approved_units", "review_type", "reviewer_notes",
               "appeal_filed"]

    member_ids = [m[0] for m in members]
    provider_ids = [p[0] for p in providers]
    urgencies = ["Routine", "Urgent", "Emergent"]
    urg_weights = [65, 25, 10]
    review_types = ["Clinical", "Administrative", "Peer-to-Peer", "Auto-Approved"]

    rows = []
    for i in range(n):
        svc = random.choice(AUTH_SERVICE_TYPES)
        dx = random.choice(ICD10_CODES)
        req_date = random_date()
        urgency = random.choices(urgencies, weights=urg_weights)[0]

        if urgency == "Emergent":
            dec_date = req_date + timedelta(days=random.randint(0, 1))
        elif urgency == "Urgent":
            dec_date = req_date + timedelta(days=random.randint(1, 3))
        else:
            dec_date = req_date + timedelta(days=random.randint(3, 21))

        status = random.choices(["Approved", "Denied", "Partially Approved", "Pending", "Withdrawn"],
                                weights=[55, 20, 10, 10, 5])[0]
        req_units = random.randint(1, 30)
        if status == "Approved":
            app_units = req_units
            denial = ""
        elif status == "Partially Approved":
            app_units = random.randint(1, req_units - 1) if req_units > 1 else 1
            denial = ""
        elif status == "Denied":
            app_units = 0
            denial = random.choice(DENIAL_REASONS)
        else:
            app_units = 0
            denial = ""

        exp_date = dec_date + timedelta(days=random.choice([30, 60, 90, 180]))
        appeal = 1 if status == "Denied" and random.random() < 0.35 else 0

        rows.append([
            f"AUTH-{i+1:08d}",
            random.choice(member_ids),
            random.choice(provider_ids),
            random.choice(provider_ids),
            svc, dx[0], urgency,
            req_date.isoformat(),
            dec_date.isoformat() if status != "Pending" else "",
            exp_date.isoformat() if status in ("Approved", "Partially Approved") else "",
            status, denial, req_units, app_units,
            random.choice(review_types),
            "" if status in ("Pending", "Withdrawn") else fake.sentence(nb_words=8),
            appeal,
        ])
    write_csv(os.path.join(output_dir, "prior_authorizations.csv"), headers, rows)
    return rows


def generate_appeals(n, members, claims, auths, output_dir):
    headers = ["appeal_id", "member_id", "original_claim_id", "original_auth_id",
               "appeal_type", "appeal_level", "appeal_reason",
               "filed_date", "acknowledgement_date", "decision_date",
               "appeal_status", "decision_outcome", "overturned_amount",
               "expedited", "external_review"]

    # Get denied claims and auths for realistic appeal references
    denied_claims = [c[0] for c in claims if c[5] == "Denied"]
    denied_auths = [a[0] for a in auths if a[10] == "Denied"]
    member_ids = [m[0] for m in members]

    appeal_types = ["Claim Denial", "Prior Auth Denial", "Benefit Dispute",
                    "Out-of-Network Balance", "Medical Necessity"]
    levels = ["First Level Internal", "Second Level Internal", "External Review"]
    level_weights = [60, 25, 15]

    rows = []
    for i in range(n):
        atype = random.choice(appeal_types)
        filed = random_date(date(2021, 6, 1), DATE_END)
        ack = filed + timedelta(days=random.randint(1, 5))
        level = random.choices(levels, weights=level_weights)[0]

        if "External" in level:
            dec_date = filed + timedelta(days=random.randint(30, 60))
        else:
            dec_date = filed + timedelta(days=random.randint(14, 45))

        status = random.choices(["Resolved", "In Review", "Closed"],
                                weights=[55, 20, 25])[0]
        outcome = random.choices(["Upheld", "Overturned", "Partially Overturned", ""],
                                 weights=[40, 30, 20, 10])[0]
        overturned_amt = round(random.uniform(100, 15000), 2) if "Overturned" in outcome else 0.0

        claim_ref = random.choice(denied_claims) if denied_claims and "Claim" in atype else ""
        auth_ref = random.choice(denied_auths) if denied_auths and "Auth" in atype else ""

        rows.append([
            f"APL-{i+1:07d}",
            random.choice(member_ids),
            claim_ref, auth_ref,
            atype, level,
            random.choice(DENIAL_REASONS),
            filed.isoformat(),
            ack.isoformat(),
            dec_date.isoformat() if status != "In Review" else "",
            status, outcome, overturned_amt,
            1 if random.random() < 0.15 else 0,
            1 if "External" in level else 0,
        ])
    write_csv(os.path.join(output_dir, "appeals.csv"), headers, rows)
    return rows


def generate_premium_payments(members, plans, output_dir):
    headers = ["payment_id", "member_id", "plan_id", "billing_month",
               "premium_amount", "subsidy_amount", "member_responsibility",
               "payment_amount", "payment_date", "payment_method",
               "payment_status", "grace_period_flag", "late_fee"]

    methods = ["ACH", "Credit Card", "Check", "Wire", "Payroll Deduction"]
    method_weights = [35, 25, 10, 5, 25]
    member_ids = [m[0] for m in members]

    rows = []
    pid = 0
    # Generate ~8 months of payments per member (avg)
    sample_size = min(len(member_ids), 50000)
    sampled_members = random.sample(member_ids, sample_size)

    for mid in sampled_members:
        plan = random.choice(plans)
        premium = float(plan[4])
        if premium == 0:
            continue
        subsidy = round(premium * random.uniform(0, 0.6), 2) if random.random() < 0.3 else 0.0
        member_resp = round(premium - subsidy, 2)

        n_months = random.randint(3, 24)
        start_month = random.choice(MONTHS_RANGE[:max(1, len(MONTHS_RANGE) - n_months)])

        for j in range(n_months):
            pid += 1
            m_idx = MONTHS_RANGE.index(start_month) + j if (MONTHS_RANGE.index(start_month) + j) < len(MONTHS_RANGE) else -1
            if m_idx < 0 or m_idx >= len(MONTHS_RANGE):
                break
            billing_month = MONTHS_RANGE[m_idx]

            # 92% on-time, 5% late, 3% missed
            payment_type = random.choices(["on_time", "late", "missed"], weights=[92, 5, 3])[0]

            if payment_type == "missed":
                status = "Unpaid"
                pay_date = ""
                pay_amount = 0.0
                late_fee = 0.0
                grace = 1
            elif payment_type == "late":
                status = "Paid Late"
                pay_date = (billing_month + timedelta(days=random.randint(16, 45))).isoformat()
                pay_amount = member_resp
                late_fee = round(member_resp * 0.02, 2)
                grace = 1
            else:
                status = "Paid"
                pay_date = (billing_month + timedelta(days=random.randint(0, 15))).isoformat()
                pay_amount = member_resp
                late_fee = 0.0
                grace = 0

            rows.append([
                f"PAY-{pid:09d}",
                mid, plan[0], billing_month.isoformat(),
                premium, subsidy, member_resp, pay_amount,
                pay_date,
                random.choices(methods, weights=method_weights)[0],
                status, grace, late_fee,
            ])

    write_csv(os.path.join(output_dir, "premium_payments.csv"), headers, rows)
    return rows


def generate_member_risk_scores(members, output_dir):
    headers = ["risk_score_id", "member_id", "score_month", "hcc_risk_score",
               "risk_category", "chronic_condition_count", "predicted_annual_cost",
               "er_utilization_flag", "high_cost_claimant_flag",
               "care_management_enrolled", "score_model_version"]

    member_ids = [m[0] for m in members]
    categories = ["Low", "Moderate", "High", "Very High"]

    rows = []
    rid = 0
    # ~4 monthly scores per member on average
    sample = random.sample(member_ids, min(len(member_ids), 50000))

    for mid in sample:
        base_score = random.uniform(0.3, 4.5)
        n_months = random.randint(1, 12)
        start_idx = random.randint(0, max(0, len(MONTHS_RANGE) - n_months))

        for j in range(n_months):
            rid += 1
            if start_idx + j >= len(MONTHS_RANGE):
                break
            month = MONTHS_RANGE[start_idx + j]
            score = round(base_score * random.uniform(0.85, 1.15), 3)
            chronic = random.randint(0, 6) if score > 1.5 else random.randint(0, 2)
            predicted = round(score * random.uniform(4000, 8000), 2)

            if score < 1.0:
                cat = "Low"
            elif score < 2.0:
                cat = "Moderate"
            elif score < 3.5:
                cat = "High"
            else:
                cat = "Very High"

            rows.append([
                f"RSK-{rid:09d}",
                mid, month.isoformat(), score, cat, chronic, predicted,
                1 if random.random() < (0.05 * score) else 0,
                1 if predicted > 50000 else 0,
                1 if cat in ("High", "Very High") and random.random() < 0.4 else 0,
                "HCC-V24",
            ])

    write_csv(os.path.join(output_dir, "member_risk_scores.csv"), headers, rows)
    return rows


def generate_grievances(n, members, output_dir):
    headers = ["grievance_id", "member_id", "category", "subcategory",
               "filed_date", "resolved_date", "status", "priority",
               "resolution_type", "satisfaction_score", "escalated",
               "department_responsible", "description"]

    member_ids = [m[0] for m in members]
    priorities = ["Low", "Medium", "High", "Critical"]
    pri_weights = [20, 45, 25, 10]
    resolutions = ["Resolved in Favor of Member", "Resolved in Favor of Plan",
                   "Mutually Resolved", "Withdrawn", "Pending"]
    departments = ["Claims", "Customer Service", "Provider Relations",
                   "Utilization Management", "Pharmacy", "Appeals & Grievances"]

    rows = []
    for i in range(n):
        cat = random.choice(GRIEVANCE_CATEGORIES)
        filed = random_date(date(2022, 1, 1), DATE_END)
        priority = random.choices(priorities, weights=pri_weights)[0]

        if priority == "Critical":
            resolve_days = random.randint(1, 7)
        elif priority == "High":
            resolve_days = random.randint(3, 21)
        else:
            resolve_days = random.randint(7, 45)

        resolved = filed + timedelta(days=resolve_days)
        status = random.choices(["Resolved", "Open", "Closed", "Escalated"],
                                weights=[55, 15, 20, 10])[0]

        rows.append([
            f"GRV-{i+1:07d}",
            random.choice(member_ids),
            cat,
            fake.bs()[:50],
            filed.isoformat(),
            resolved.isoformat() if status in ("Resolved", "Closed") else "",
            status, priority,
            random.choice(resolutions) if status in ("Resolved", "Closed") else "Pending",
            random.randint(1, 5) if status in ("Resolved", "Closed") else None,
            1 if status == "Escalated" or priority == "Critical" else 0,
            random.choice(departments),
            fake.paragraph(nb_sentences=2),
        ])
    write_csv(os.path.join(output_dir, "grievances.csv"), headers, rows)
    return rows


# ════════════════════════════════════════════
# MAIN ORCHESTRATOR
# ════════════════════════════════════════════

def main():
    parser = argparse.ArgumentParser(description="Generate healthcare insurance dummy data")
    parser.add_argument("--output-dir", default="output", help="Output directory for CSVs")
    parser.add_argument("--scale", type=float, default=1.0, help="Scale factor (0.1 = 10%% of rows)")
    args = parser.parse_args()

    output_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), args.output_dir)
    os.makedirs(output_dir, exist_ok=True)
    scale = args.scale

    print(f"═══ Healthcare Insurance Data Generator ═══")
    print(f"Output: {output_dir}")
    print(f"Scale:  {scale}x")
    print()

    # Reference tables (fixed size)
    print("[1/14] Generating ICD-10 reference...")
    generate_icd10_reference(output_dir)

    print("[2/14] Generating CPT reference...")
    generate_cpt_reference(output_dir)

    print("[3/14] Generating NDC reference...")
    generate_ndc_reference(output_dir)

    print("[4/14] Generating plan offerings...")
    plans = generate_plan_offerings(output_dir)

    # Dimension tables
    n_members = int(50000 * scale)
    n_providers = int(8000 * scale)
    n_facilities = int(2000 * scale)

    print(f"[5/14] Generating {n_members:,} members...")
    members = generate_members(n_members, output_dir)

    print(f"[6/14] Generating {n_providers:,} providers...")
    providers = generate_providers(n_providers, output_dir)

    print(f"[7/14] Generating {n_facilities:,} facilities...")
    facilities = generate_facilities(n_facilities, output_dir)

    # Relationship tables
    print(f"[8/14] Generating enrollments...")
    enrollments = generate_enrollments(members, plans, output_dir)

    print(f"[9/14] Generating provider network...")
    network = generate_provider_network(providers, plans, output_dir)

    # Fact tables
    n_claims = int(500000 * scale)
    n_rx = int(300000 * scale)
    n_auth = int(120000 * scale)
    n_appeals = int(25000 * scale)
    n_grievances = int(15000 * scale)

    print(f"[10/14] Generating {n_claims:,} medical claims...")
    claims = generate_medical_claims(n_claims, members, providers, facilities, output_dir)

    print(f"[11/14] Generating claim lines (from {n_claims:,} claims)...")
    claim_lines = generate_claim_lines(claims, output_dir)

    print(f"[12/14] Generating {n_rx:,} pharmacy claims...")
    rx = generate_pharmacy_claims(n_rx, members, output_dir)

    print(f"[13/14] Generating {n_auth:,} prior authorizations...")
    auths = generate_prior_authorizations(n_auth, members, providers, output_dir)

    print(f"[14/14] Generating {n_appeals:,} appeals...")
    appeals = generate_appeals(n_appeals, members, claims, auths, output_dir)

    # Additional tables
    print("[Bonus] Generating premium payments...")
    generate_premium_payments(members, plans, output_dir)

    print("[Bonus] Generating member risk scores...")
    generate_member_risk_scores(members, output_dir)

    print("[Bonus] Generating grievances...")
    generate_grievances(n_grievances, members, output_dir)

    print()
    print("═══ COMPLETE ═══")
    print(f"All CSV files written to: {output_dir}/")

    # Summary
    for f in sorted(os.listdir(output_dir)):
        if f.endswith(".csv"):
            path = os.path.join(output_dir, f)
            with open(path) as fh:
                lines = sum(1 for _ in fh) - 1  # subtract header
            size_mb = os.path.getsize(path) / (1024 * 1024)
            print(f"  {f:40s} {lines:>12,} rows  ({size_mb:.1f} MB)")


if __name__ == "__main__":
    main()
