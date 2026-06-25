"""
Reference/lookup data for healthcare insurance domain.
Realistic ICD-10, CPT, NDC codes and domain constants.
"""

# ─── ICD-10 DIAGNOSIS CODES (Common in insurance analytics) ───
ICD10_CODES = [
    # Diabetes
    ("E11.9", "Type 2 diabetes mellitus without complications", "Endocrine"),
    ("E11.65", "Type 2 diabetes mellitus with hyperglycemia", "Endocrine"),
    ("E11.21", "Type 2 diabetes mellitus with diabetic nephropathy", "Endocrine"),
    ("E11.40", "Type 2 diabetes mellitus with diabetic neuropathy", "Endocrine"),
    ("E10.9", "Type 1 diabetes mellitus without complications", "Endocrine"),
    # Cardiovascular
    ("I10", "Essential (primary) hypertension", "Cardiovascular"),
    ("I25.10", "Atherosclerotic heart disease of native coronary artery", "Cardiovascular"),
    ("I48.91", "Unspecified atrial fibrillation", "Cardiovascular"),
    ("I50.9", "Heart failure, unspecified", "Cardiovascular"),
    ("I63.9", "Cerebral infarction, unspecified", "Cardiovascular"),
    ("I21.9", "Acute myocardial infarction, unspecified", "Cardiovascular"),
    ("I70.0", "Atherosclerosis of aorta", "Cardiovascular"),
    # Respiratory
    ("J06.9", "Acute upper respiratory infection, unspecified", "Respiratory"),
    ("J18.9", "Pneumonia, unspecified organism", "Respiratory"),
    ("J44.1", "Chronic obstructive pulmonary disease with acute exacerbation", "Respiratory"),
    ("J45.20", "Mild intermittent asthma, uncomplicated", "Respiratory"),
    ("J45.50", "Severe persistent asthma, uncomplicated", "Respiratory"),
    ("J96.00", "Acute respiratory failure, unspecified", "Respiratory"),
    # Mental Health
    ("F32.1", "Major depressive disorder, single episode, moderate", "Mental Health"),
    ("F41.1", "Generalized anxiety disorder", "Mental Health"),
    ("F33.0", "Major depressive disorder, recurrent, mild", "Mental Health"),
    ("F10.20", "Alcohol dependence, uncomplicated", "Mental Health"),
    ("F43.10", "Post-traumatic stress disorder, unspecified", "Mental Health"),
    ("F31.9", "Bipolar disorder, unspecified", "Mental Health"),
    # Musculoskeletal
    ("M54.5", "Low back pain", "Musculoskeletal"),
    ("M17.11", "Primary osteoarthritis, right knee", "Musculoskeletal"),
    ("M79.3", "Panniculitis, unspecified", "Musculoskeletal"),
    ("M25.561", "Pain in right knee", "Musculoskeletal"),
    ("M81.0", "Age-related osteoporosis without current pathological fracture", "Musculoskeletal"),
    # Neoplasms
    ("C50.919", "Malignant neoplasm of unspecified site of unspecified female breast", "Neoplasm"),
    ("C34.90", "Malignant neoplasm of unspecified part of unspecified bronchus or lung", "Neoplasm"),
    ("C61", "Malignant neoplasm of prostate", "Neoplasm"),
    ("C18.9", "Malignant neoplasm of colon, unspecified", "Neoplasm"),
    ("D64.9", "Anemia, unspecified", "Neoplasm"),
    # Renal
    ("N18.3", "Chronic kidney disease, stage 3", "Renal"),
    ("N18.4", "Chronic kidney disease, stage 4", "Renal"),
    ("N18.6", "End stage renal disease", "Renal"),
    ("N39.0", "Urinary tract infection, site not specified", "Renal"),
    # GI
    ("K21.0", "Gastro-esophageal reflux disease with esophagitis", "GI"),
    ("K58.9", "Irritable bowel syndrome without diarrhea", "GI"),
    ("K80.20", "Calculus of gallbladder without cholecystitis", "GI"),
    ("K92.1", "Melena", "GI"),
    # Injuries/External
    ("S72.001A", "Fracture of unspecified part of neck of right femur, initial", "Injury"),
    ("S82.001A", "Unspecified fracture of right patella, initial", "Injury"),
    ("T78.40XA", "Allergy, unspecified, initial encounter", "Injury"),
    # Pregnancy
    ("Z34.00", "Encounter for supervision of normal first pregnancy, unspecified trimester", "Pregnancy"),
    ("O24.410", "Gestational diabetes mellitus in pregnancy, diet controlled", "Pregnancy"),
    ("O99.810", "Abnormal glucose complicating pregnancy", "Pregnancy"),
    # Preventive
    ("Z00.00", "Encounter for general adult medical examination without abnormal findings", "Preventive"),
    ("Z12.31", "Encounter for screening mammogram for malignant neoplasm of breast", "Preventive"),
    ("Z23", "Encounter for immunization", "Preventive"),
    ("Z13.1", "Encounter for screening for diabetes mellitus", "Preventive"),
    # Obesity / Metabolic
    ("E66.01", "Morbid (severe) obesity due to excess calories", "Metabolic"),
    ("E78.5", "Hyperlipidemia, unspecified", "Metabolic"),
    ("E03.9", "Hypothyroidism, unspecified", "Metabolic"),
]

# ─── CPT/HCPCS PROCEDURE CODES ───
CPT_CODES = [
    # E&M Office Visits
    ("99213", "Office visit, established patient, low complexity", "E&M", 95.00, 150.00),
    ("99214", "Office visit, established patient, moderate complexity", "E&M", 130.00, 210.00),
    ("99215", "Office visit, established patient, high complexity", "E&M", 185.00, 290.00),
    ("99203", "Office visit, new patient, low complexity", "E&M", 110.00, 175.00),
    ("99204", "Office visit, new patient, moderate complexity", "E&M", 170.00, 265.00),
    ("99205", "Office visit, new patient, high complexity", "E&M", 220.00, 350.00),
    # Telehealth
    ("99441", "Telephone E&M, 5-10 minutes", "Telehealth", 40.00, 65.00),
    ("99442", "Telephone E&M, 11-20 minutes", "Telehealth", 70.00, 110.00),
    ("99443", "Telephone E&M, 21-30 minutes", "Telehealth", 100.00, 155.00),
    # Hospital
    ("99221", "Initial hospital care, low complexity", "Hospital", 150.00, 240.00),
    ("99222", "Initial hospital care, moderate complexity", "Hospital", 200.00, 320.00),
    ("99223", "Initial hospital care, high complexity", "Hospital", 265.00, 425.00),
    ("99231", "Subsequent hospital care, low complexity", "Hospital", 80.00, 125.00),
    ("99232", "Subsequent hospital care, moderate complexity", "Hospital", 110.00, 175.00),
    ("99238", "Hospital discharge day management, 30 min or less", "Hospital", 95.00, 150.00),
    # ER
    ("99281", "ED visit, self-limited problem", "Emergency", 55.00, 85.00),
    ("99282", "ED visit, low complexity", "Emergency", 85.00, 135.00),
    ("99283", "ED visit, moderate complexity", "Emergency", 130.00, 210.00),
    ("99284", "ED visit, high complexity", "Emergency", 210.00, 340.00),
    ("99285", "ED visit, high complexity with threat to life", "Emergency", 310.00, 500.00),
    # Surgery
    ("27447", "Total knee replacement", "Surgery", 1800.00, 3200.00),
    ("27130", "Total hip replacement", "Surgery", 2000.00, 3500.00),
    ("47562", "Laparoscopic cholecystectomy", "Surgery", 1200.00, 2100.00),
    ("49505", "Inguinal hernia repair", "Surgery", 900.00, 1600.00),
    ("44970", "Laparoscopic appendectomy", "Surgery", 1100.00, 1900.00),
    ("33533", "Coronary artery bypass, single graft", "Surgery", 4500.00, 8000.00),
    # Radiology
    ("71046", "Chest X-ray, 2 views", "Radiology", 45.00, 75.00),
    ("73721", "MRI lower extremity joint without contrast", "Radiology", 350.00, 600.00),
    ("74177", "CT abdomen and pelvis with contrast", "Radiology", 400.00, 680.00),
    ("77067", "Screening mammography, bilateral", "Radiology", 150.00, 250.00),
    ("70553", "MRI brain with and without contrast", "Radiology", 450.00, 750.00),
    # Lab
    ("80053", "Comprehensive metabolic panel", "Lab", 15.00, 45.00),
    ("85025", "Complete blood count (CBC) with differential", "Lab", 10.00, 30.00),
    ("83036", "Hemoglobin A1c", "Lab", 15.00, 40.00),
    ("80061", "Lipid panel", "Lab", 18.00, 50.00),
    ("81001", "Urinalysis, automated with microscopy", "Lab", 5.00, 15.00),
    ("87491", "Chlamydia detection, nucleic acid", "Lab", 35.00, 55.00),
    ("84443", "Thyroid stimulating hormone (TSH)", "Lab", 20.00, 50.00),
    # Physical Therapy
    ("97110", "Therapeutic exercises, 15 min", "PT", 40.00, 65.00),
    ("97140", "Manual therapy techniques, 15 min", "PT", 40.00, 65.00),
    ("97530", "Therapeutic activities, 15 min", "PT", 42.00, 68.00),
    # Preventive
    ("90471", "Immunization administration", "Preventive", 15.00, 25.00),
    ("90715", "Tdap vaccine", "Preventive", 40.00, 70.00),
    ("90686", "Influenza vaccine, quadrivalent", "Preventive", 20.00, 45.00),
    ("96372", "Therapeutic injection, subcutaneous or intramuscular", "Preventive", 25.00, 40.00),
    # Mental Health
    ("90834", "Psychotherapy, 45 minutes", "Mental Health", 100.00, 160.00),
    ("90837", "Psychotherapy, 60 minutes", "Mental Health", 135.00, 215.00),
    ("90847", "Family psychotherapy with patient present", "Mental Health", 120.00, 190.00),
    ("90832", "Psychotherapy, 30 minutes", "Mental Health", 70.00, 110.00),
]

# ─── NDC DRUG CODES (Synthetic but realistic) ───
NDC_CODES = [
    # Diabetes
    ("00002-7510-01", "Humalog (insulin lispro) 100u/ml", "Insulin", "Eli Lilly", 275.00, 30),
    ("00169-7849-11", "Ozempic (semaglutide) 1mg/dose", "GLP-1 Agonist", "Novo Nordisk", 850.00, 30),
    ("00087-6064-01", "Januvia (sitagliptin) 100mg", "DPP-4 Inhibitor", "Merck", 420.00, 30),
    ("00310-6120-30", "Metformin HCl 500mg", "Biguanide", "Bristol-Myers", 15.00, 30),
    ("00310-6130-30", "Metformin HCl 1000mg", "Biguanide", "Bristol-Myers", 20.00, 30),
    # Cardiovascular
    ("00071-0155-23", "Lipitor (atorvastatin) 20mg", "Statin", "Pfizer", 12.00, 30),
    ("00071-0156-23", "Lipitor (atorvastatin) 40mg", "Statin", "Pfizer", 15.00, 30),
    ("00378-1800-01", "Lisinopril 10mg", "ACE Inhibitor", "Mylan", 8.00, 30),
    ("00378-1810-01", "Lisinopril 20mg", "ACE Inhibitor", "Mylan", 10.00, 30),
    ("00093-7180-01", "Amlodipine 5mg", "Calcium Channel Blocker", "Teva", 9.00, 30),
    ("51991-0747-33", "Losartan 50mg", "ARB", "Breckenridge", 11.00, 30),
    ("68180-0512-01", "Metoprolol Succinate ER 50mg", "Beta Blocker", "Lupin", 14.00, 30),
    ("63304-0460-30", "Warfarin 5mg", "Anticoagulant", "Ranbaxy", 12.00, 30),
    ("65862-0678-30", "Eliquis (apixaban) 5mg", "Anticoagulant", "Aurobindo", 480.00, 30),
    ("50458-0580-30", "Xarelto (rivaroxaban) 20mg", "Anticoagulant", "Janssen", 460.00, 30),
    # Respiratory
    ("00173-0882-20", "Advair Diskus 250/50", "Inhaled Corticosteroid", "GSK", 380.00, 30),
    ("00085-1336-01", "Singulair (montelukast) 10mg", "Leukotriene Modifier", "Merck", 180.00, 30),
    ("59310-0579-22", "Albuterol HFA 90mcg inhaler", "Bronchodilator", "Perrigo", 35.00, 30),
    # Mental Health
    ("00049-4960-66", "Zoloft (sertraline) 50mg", "SSRI", "Pfizer", 12.00, 30),
    ("00049-4970-66", "Zoloft (sertraline) 100mg", "SSRI", "Pfizer", 15.00, 30),
    ("00002-4210-02", "Cymbalta (duloxetine) 60mg", "SNRI", "Eli Lilly", 220.00, 30),
    ("00093-5160-01", "Escitalopram 10mg", "SSRI", "Teva", 10.00, 30),
    ("00591-0405-01", "Alprazolam 0.5mg", "Benzodiazepine", "Watson", 8.00, 30),
    ("00228-2057-11", "Bupropion XL 150mg", "Antidepressant", "Actavis", 25.00, 30),
    # Pain
    ("00591-3529-01", "Gabapentin 300mg", "Anticonvulsant", "Watson", 10.00, 30),
    ("63481-0623-70", "Tramadol 50mg", "Opioid Analgesic", "Amneal", 15.00, 30),
    ("00904-6015-61", "Ibuprofen 800mg", "NSAID", "Major", 8.00, 30),
    ("00185-0272-01", "Naproxen 500mg", "NSAID", "Eon Labs", 9.00, 30),
    # GI
    ("00186-5042-31", "Nexium (esomeprazole) 40mg", "PPI", "AstraZeneca", 240.00, 30),
    ("62175-0450-37", "Omeprazole 20mg", "PPI", "Chartwell", 10.00, 30),
    # Thyroid
    ("00074-9295-13", "Synthroid (levothyroxine) 50mcg", "Thyroid Hormone", "AbbVie", 35.00, 30),
    ("00074-9310-13", "Synthroid (levothyroxine) 100mcg", "Thyroid Hormone", "AbbVie", 38.00, 30),
    # Specialty/High-cost
    ("57894-0150-01", "Humira (adalimumab) 40mg/0.8ml", "TNF Inhibitor", "AbbVie", 5800.00, 30),
    ("50242-0150-01", "Keytruda (pembrolizumab) 100mg/4ml", "PD-1 Inhibitor", "Merck", 9200.00, 21),
]

# ─── PLAN TYPES ───
PLAN_TYPES = [
    ("HMO Bronze", "HMO", "Bronze", 320.00, 6500.00, 40.00, 75.00),
    ("HMO Silver", "HMO", "Silver", 450.00, 4500.00, 30.00, 50.00),
    ("HMO Gold", "HMO", "Gold", 580.00, 2500.00, 20.00, 35.00),
    ("HMO Platinum", "HMO", "Platinum", 720.00, 1000.00, 10.00, 20.00),
    ("PPO Bronze", "PPO", "Bronze", 380.00, 7000.00, 45.00, 80.00),
    ("PPO Silver", "PPO", "Silver", 520.00, 5000.00, 35.00, 60.00),
    ("PPO Gold", "PPO", "Gold", 660.00, 3000.00, 25.00, 40.00),
    ("PPO Platinum", "PPO", "Platinum", 810.00, 1500.00, 15.00, 25.00),
    ("EPO Silver", "EPO", "Silver", 410.00, 4800.00, 30.00, 55.00),
    ("EPO Gold", "EPO", "Gold", 550.00, 2800.00, 20.00, 35.00),
    ("HDHP Bronze", "HDHP", "Bronze", 260.00, 8000.00, 0.00, 0.00),
    ("HDHP Silver", "HDHP", "Silver", 340.00, 6000.00, 0.00, 0.00),
    ("Medicare Advantage HMO", "MA-HMO", "MA", 0.00, 3500.00, 20.00, 40.00),
    ("Medicare Advantage PPO", "MA-PPO", "MA", 45.00, 4000.00, 25.00, 50.00),
    ("Medicaid Managed Care", "Medicaid", "Medicaid", 0.00, 0.00, 0.00, 0.00),
]

# plan_name, network_type, metal_tier, monthly_premium, annual_deductible, pcp_copay, specialist_copay

PROVIDER_SPECIALTIES = [
    "Family Medicine", "Internal Medicine", "Pediatrics", "Cardiology",
    "Orthopedic Surgery", "Dermatology", "Obstetrics & Gynecology",
    "Psychiatry", "Neurology", "Pulmonology", "Gastroenterology",
    "Endocrinology", "Oncology", "Urology", "Nephrology",
    "Ophthalmology", "Otolaryngology", "General Surgery",
    "Emergency Medicine", "Anesthesiology", "Radiology", "Pathology",
    "Physical Medicine & Rehabilitation", "Rheumatology",
    "Allergy & Immunology", "Infectious Disease",
]

FACILITY_TYPES = [
    "Acute Care Hospital", "Community Hospital", "Teaching Hospital",
    "Critical Access Hospital", "Ambulatory Surgery Center",
    "Urgent Care Center", "Skilled Nursing Facility",
    "Outpatient Clinic", "Diagnostic Imaging Center",
    "Clinical Laboratory", "Rehabilitation Center",
    "Psychiatric Hospital", "Dialysis Center",
    "Home Health Agency", "Hospice",
]

STATES = [
    "AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "FL", "GA",
    "HI", "ID", "IL", "IN", "IA", "KS", "KY", "LA", "ME", "MD",
    "MA", "MI", "MN", "MS", "MO", "MT", "NE", "NV", "NH", "NJ",
    "NM", "NY", "NC", "ND", "OH", "OK", "OR", "PA", "RI", "SC",
    "SD", "TN", "TX", "UT", "VT", "VA", "WA", "WV", "WI", "WY",
]

# Weighted state distribution (top population states get more)
STATE_WEIGHTS = {
    "CA": 12, "TX": 10, "FL": 8, "NY": 7, "PA": 5, "IL": 5,
    "OH": 4, "GA": 4, "NC": 4, "MI": 3, "NJ": 3, "VA": 3,
    "WA": 3, "AZ": 3, "MA": 3, "TN": 2, "IN": 2, "MO": 2,
    "MD": 2, "WI": 2, "CO": 2, "MN": 2, "SC": 2, "AL": 2,
    "LA": 2, "KY": 2, "OR": 2, "OK": 1, "CT": 1, "UT": 1,
    "IA": 1, "NV": 1, "AR": 1, "MS": 1, "KS": 1, "NM": 1,
    "NE": 1, "ID": 1, "WV": 1, "HI": 1, "NH": 1, "ME": 1,
    "RI": 1, "MT": 1, "DE": 1, "SD": 1, "ND": 1, "AK": 1,
    "VT": 1, "WY": 1,
}

DENIAL_REASONS = [
    "Not medically necessary",
    "Out of network provider",
    "Service not covered under plan",
    "Pre-authorization not obtained",
    "Duplicate claim submission",
    "Timely filing limit exceeded",
    "Insufficient clinical documentation",
    "Experimental or investigational",
    "Benefit maximum reached",
    "Coordination of benefits issue",
    "Member not eligible on date of service",
    "Invalid procedure/diagnosis code combination",
    "Referral not on file",
    "Non-covered service",
    "Exceeded visit limit",
]

GRIEVANCE_CATEGORIES = [
    "Claim Denial Dispute",
    "Provider Access/Availability",
    "Customer Service Quality",
    "Prior Authorization Delays",
    "Billing/Cost Dispute",
    "Prescription Coverage Issue",
    "Network Adequacy",
    "Quality of Care Concern",
    "Information/Communication Issue",
    "Benefit Interpretation Dispute",
]

AUTH_SERVICE_TYPES = [
    "Inpatient Admission", "Outpatient Surgery", "Advanced Imaging (MRI/CT)",
    "Specialty Referral", "Durable Medical Equipment", "Home Health Services",
    "Skilled Nursing Facility", "Physical Therapy", "Mental Health Services",
    "Substance Abuse Treatment", "Transplant Evaluation", "Oncology Treatment",
    "Cardiac Rehabilitation", "Pain Management", "Genetic Testing",
]
