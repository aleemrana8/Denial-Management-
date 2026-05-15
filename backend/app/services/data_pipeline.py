"""
Data Pipeline: Cleaning, Validation, Feature Engineering
Transforms parsed EDI claims into ML-ready feature vectors.
"""
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime, date

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)

# Known valid code sets
VALID_PLACE_OF_SERVICE = {
    "11", "12", "13", "14", "15", "16", "17", "18", "19", "20", "21", "22",
    "23", "24", "25", "26", "31", "32", "33", "34", "41", "42", "49", "50",
    "51", "52", "53", "54", "55", "56", "57", "58", "60", "61", "62", "65",
    "71", "72", "81", "99",
}

HIGH_RISK_CPT_RANGES = [
    (99281, 99285),  # ED visits
    (99221, 99223),  # Inpatient
    (27447, 27447),  # Knee replacement
    (27130, 27130),  # Hip replacement
]

DENIAL_CATEGORY_MAP = {
    "authorization": 0,
    "modifier": 1,
    "eligibility": 2,
    "documentation": 3,
    "medical_necessity": 4,
    "timely_filing": 5,
    "payer_issue": 6,
    "provider_issue": 7,
}

DENIAL_CODE_MAP = {
    "N290": 0,   # Missing prior auth
    "MA04": 1,   # Modifier mismatch
    "N294": 2,   # Eligibility/coverage
    "M76": 3,    # Documentation deficiency
    "N823": 4,   # Medical necessity
    "N259": 5,   # Timely filing
    "CO16": 6,   # Lack of information
    "CO50": 7,   # Non-covered service
    "CO97": 8,   # Bundled procedure
    "PR96": 9,   # Non-covered charge
    "OA18": 10,  # Duplicate claim
    "CO4": 11,   # Coding mismatch
    "CO109": 12, # Not covered by plan
    "N432": 13,  # Payer-specific requirement
    "N657": 14,  # Provider enrollment issue
    "N340": 15,  # Credential issue
}


class DataCleaner:
    """Clean and validate raw claim data."""

    def clean(self, claims: List[Dict]) -> pd.DataFrame:
        df = pd.DataFrame(claims)
        df = self._normalize_strings(df)
        df = self._handle_missing_values(df)
        df = self._validate_codes(df)
        df = self._normalize_amounts(df)
        df = self._parse_dates(df)
        logger.info(f"Cleaned {len(df)} claims, {df.isnull().sum().sum()} remaining nulls")
        return df

    def _normalize_strings(self, df: pd.DataFrame) -> pd.DataFrame:
        str_cols = df.select_dtypes(include=["object"]).columns
        for col in str_cols:
            df[col] = df[col].astype(str).str.strip().str.upper()
            df[col] = df[col].replace({"NAN": "", "NONE": "", "NULL": ""})
        return df

    def _handle_missing_values(self, df: pd.DataFrame) -> pd.DataFrame:
        defaults = {
            "modifier_1": "NONE",
            "modifier_2": "NONE",
            "modifier_3": "NONE",
            "modifier_4": "NONE",
            "place_of_service": "11",
            "units": 1,
            "billed_amount": 0.0,
            "plan_type": "UNKNOWN",
            "claim_type": "PROFESSIONAL",
            "facility_code": "UNKNOWN",
            "provider_taxonomy": "UNKNOWN",
            "revenue_code": "NONE",
            "drg_code": "NONE",
            "authorization_number": "NONE",
        }
        for col, default in defaults.items():
            if col in df.columns:
                df[col] = df[col].replace("", default).fillna(default)
        return df

    def _validate_codes(self, df: pd.DataFrame) -> pd.DataFrame:
        if "primary_icd10" in df.columns:
            df["icd10_valid"] = df["primary_icd10"].str.match(r"^[A-Z]\d{2,3}\.?\d{0,4}$", na=False)
        if "cpt_code" in df.columns:
            df["cpt_valid"] = df["cpt_code"].str.match(r"^\d{5}$", na=False)
        if "provider_npi" in df.columns:
            df["npi_valid"] = df["provider_npi"].str.match(r"^\d{10}$", na=False)
        return df

    def _normalize_amounts(self, df: pd.DataFrame) -> pd.DataFrame:
        amount_cols = ["billed_amount", "allowed_amount", "paid_amount", "copay", "deductible"]
        for col in amount_cols:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0).clip(lower=0)
        return df

    def _parse_dates(self, df: pd.DataFrame) -> pd.DataFrame:
        date_cols = ["service_date", "admission_date", "discharge_date", "patient_dob"]
        for col in date_cols:
            if col in df.columns:
                df[col] = pd.to_datetime(df[col], errors="coerce")
        return df


class FeatureEngineer:
    """Generate ML features from cleaned claim data."""

    # Features expected by models
    FEATURE_COLUMNS = [
        "cpt_encoded", "icd_encoded", "modifier_encoded", "payer_encoded",
        "provider_encoded", "pos_encoded", "plan_type_encoded",
        "billed_amount", "units", "billed_per_unit",
        "service_month", "service_dow", "service_quarter",
        "is_high_risk_cpt", "has_modifier", "modifier_count",
        "has_authorization", "has_referral",
        "icd10_valid", "cpt_valid", "npi_valid",
        "provider_denial_rate", "payer_denial_rate",
        "cpt_denial_rate", "icd_denial_rate",
        "historical_claim_count", "days_since_last_claim",
        "patient_age", "is_emergency",
        # V2 expanded features
        "specialty_risk_score", "ftpr_rate",
        "resubmission_count", "days_to_submission",
        "payer_avg_turnaround", "provider_avg_ar_days",
        "cpt_modifier_combo_risk", "diagnosis_complexity",
        "claim_type_encoded", "revenue_code_encoded",
    ]

    def __init__(self):
        self._encoders: Dict[str, Dict[str, int]] = {}

    def transform(self, df: pd.DataFrame, historical_stats: Optional[Dict] = None) -> pd.DataFrame:
        df = self._encode_categoricals(df)
        df = self._create_amount_features(df)
        df = self._create_date_features(df)
        df = self._create_clinical_features(df)
        df = self._create_authorization_features(df)
        df = self._apply_historical_rates(df, historical_stats or {})
        df = self._create_patient_features(df)
        df = self._create_v2_features(df, historical_stats or {})
        return df

    def get_feature_vector(self, df: pd.DataFrame) -> np.ndarray:
        """Extract final feature array for model inference."""
        available = [c for c in self.FEATURE_COLUMNS if c in df.columns]
        missing = [c for c in self.FEATURE_COLUMNS if c not in df.columns]
        if missing:
            for col in missing:
                df[col] = 0
        return df[self.FEATURE_COLUMNS].values.astype(np.float32)

    def _encode_categoricals(self, df: pd.DataFrame) -> pd.DataFrame:
        cat_cols = {
            "cpt_code": "cpt_encoded",
            "primary_icd10": "icd_encoded",
            "modifier_1": "modifier_encoded",
            "payer_id": "payer_encoded",
            "provider_npi": "provider_encoded",
            "place_of_service": "pos_encoded",
            "plan_type": "plan_type_encoded",
        }
        for src, dst in cat_cols.items():
            if src in df.columns:
                if src not in self._encoders:
                    unique = df[src].unique()
                    self._encoders[src] = {v: i for i, v in enumerate(unique)}
                df[dst] = df[src].map(self._encoders[src]).fillna(-1).astype(int)
        return df

    def _create_amount_features(self, df: pd.DataFrame) -> pd.DataFrame:
        if "billed_amount" in df.columns and "units" in df.columns:
            df["billed_per_unit"] = df["billed_amount"] / df["units"].clip(lower=1)
        return df

    def _create_date_features(self, df: pd.DataFrame) -> pd.DataFrame:
        if "service_date" in df.columns:
            sd = pd.to_datetime(df["service_date"], errors="coerce")
            df["service_month"] = sd.dt.month.fillna(0).astype(int)
            df["service_dow"] = sd.dt.dayofweek.fillna(0).astype(int)
            df["service_quarter"] = sd.dt.quarter.fillna(0).astype(int)
        return df

    def _create_clinical_features(self, df: pd.DataFrame) -> pd.DataFrame:
        if "cpt_code" in df.columns:
            df["is_high_risk_cpt"] = df["cpt_code"].apply(self._is_high_risk_cpt).astype(int)
        if "modifier_1" in df.columns:
            df["has_modifier"] = (df["modifier_1"] != "NONE").astype(int)
            modifier_cols = [c for c in ["modifier_1", "modifier_2", "modifier_3", "modifier_4"] if c in df.columns]
            df["modifier_count"] = df[modifier_cols].apply(
                lambda row: sum(1 for v in row if v != "NONE"), axis=1
            )
        return df

    def _create_authorization_features(self, df: pd.DataFrame) -> pd.DataFrame:
        if "authorization_number" in df.columns:
            df["has_authorization"] = (df["authorization_number"] != "NONE").astype(int)
        if "referral_number" in df.columns:
            df["has_referral"] = (df["referral_number"] != "NONE").astype(int)
        return df

    def _apply_historical_rates(self, df: pd.DataFrame, stats: Dict) -> pd.DataFrame:
        df["provider_denial_rate"] = df.get("provider_npi", pd.Series()).map(
            stats.get("provider_rates", {})
        ).fillna(0.15)
        df["payer_denial_rate"] = df.get("payer_id", pd.Series()).map(
            stats.get("payer_rates", {})
        ).fillna(0.10)
        df["cpt_denial_rate"] = df.get("cpt_code", pd.Series()).map(
            stats.get("cpt_rates", {})
        ).fillna(0.12)
        df["icd_denial_rate"] = df.get("primary_icd10", pd.Series()).map(
            stats.get("icd_rates", {})
        ).fillna(0.10)
        df["historical_claim_count"] = df.get("provider_npi", pd.Series()).map(
            stats.get("claim_counts", {})
        ).fillna(0).astype(int)
        df["days_since_last_claim"] = df.get("patient_id", pd.Series()).map(
            stats.get("days_since_last", {})
        ).fillna(365).astype(int)
        return df

    def _create_patient_features(self, df: pd.DataFrame) -> pd.DataFrame:
        if "patient_dob" in df.columns:
            dob = pd.to_datetime(df["patient_dob"], errors="coerce")
            today = pd.Timestamp(datetime.now().date())
            df["patient_age"] = ((today - dob).dt.days / 365.25).fillna(50).clip(0, 120).astype(int)
        else:
            df["patient_age"] = 50

        if "place_of_service" in df.columns:
            df["is_emergency"] = df["place_of_service"].isin(["23"]).astype(int)
        else:
            df["is_emergency"] = 0

        return df

    @staticmethod
    def _is_high_risk_cpt(cpt: str) -> bool:
        try:
            code = int(cpt)
            return any(low <= code <= high for low, high in HIGH_RISK_CPT_RANGES)
        except (ValueError, TypeError):
            return False

    def _create_v2_features(self, df: pd.DataFrame, stats: Dict) -> pd.DataFrame:
        """V2 expanded features for enterprise models."""
        # Specialty risk — mapped from provider taxonomy
        df["specialty_risk_score"] = df.get("provider_npi", pd.Series()).map(
            stats.get("specialty_risk", {})
        ).fillna(0.12)

        # First-pass through rate (FTPR)
        df["ftpr_rate"] = df.get("provider_npi", pd.Series()).map(
            stats.get("ftpr_rates", {})
        ).fillna(0.85)

        # Resubmission count for this claim
        df["resubmission_count"] = df.get("claim_id", pd.Series()).map(
            stats.get("resubmission_counts", {})
        ).fillna(0).astype(int)

        # Days from service to submission
        if "service_date" in df.columns:
            sd = pd.to_datetime(df["service_date"], errors="coerce")
            df["days_to_submission"] = (pd.Timestamp.now() - sd).dt.days.fillna(0).clip(lower=0).astype(int)
        else:
            df["days_to_submission"] = 0

        # Payer turnaround
        df["payer_avg_turnaround"] = df.get("payer_id", pd.Series()).map(
            stats.get("payer_turnaround", {})
        ).fillna(30).astype(int)

        # Provider AR days
        df["provider_avg_ar_days"] = df.get("provider_npi", pd.Series()).map(
            stats.get("provider_ar_days", {})
        ).fillna(45).astype(int)

        # CPT + modifier combo risk
        if "cpt_code" in df.columns and "modifier_1" in df.columns:
            combo = df["cpt_code"].astype(str) + ":" + df["modifier_1"].astype(str)
            df["cpt_modifier_combo_risk"] = combo.map(
                stats.get("cpt_modifier_risk", {})
            ).fillna(0.1)
        else:
            df["cpt_modifier_combo_risk"] = 0.1

        # Diagnosis complexity — number of diagnosis codes
        if "secondary_icd10" in df.columns:
            df["diagnosis_complexity"] = df["secondary_icd10"].apply(
                lambda x: len(x.split(",")) if isinstance(x, str) and x not in ("", "NONE") else 0
            ) + 1  # +1 for primary
        else:
            df["diagnosis_complexity"] = 1

        # Encode claim type and revenue code
        for src, dst in [("claim_type", "claim_type_encoded"), ("revenue_code", "revenue_code_encoded")]:
            if src in df.columns:
                if src not in self._encoders:
                    unique = df[src].unique()
                    self._encoders[src] = {v: i for i, v in enumerate(unique)}
                df[dst] = df[src].map(self._encoders[src]).fillna(-1).astype(int)
            else:
                df[dst] = 0

        return df


class RuleValidationEngine:
    """Pre-ML business rule validation."""

    def validate(self, df: pd.DataFrame) -> pd.DataFrame:
        df["rule_flags"] = df.apply(self._apply_rules, axis=1)
        df["rule_flag_count"] = df["rule_flags"].apply(len)
        return df

    def _apply_rules(self, row: pd.Series) -> List[str]:
        flags = []

        # Missing authorization for high-value claims
        if row.get("billed_amount", 0) > 5000 and row.get("has_authorization", 0) == 0:
            flags.append("HIGH_VALUE_NO_AUTH")

        # Invalid code combinations
        if row.get("icd10_valid", True) is False:
            flags.append("INVALID_ICD10")
        if row.get("cpt_valid", True) is False:
            flags.append("INVALID_CPT")
        if row.get("npi_valid", True) is False:
            flags.append("INVALID_NPI")

        # High-risk CPT without modifier
        if row.get("is_high_risk_cpt", 0) == 1 and row.get("has_modifier", 0) == 0:
            flags.append("HIGH_RISK_NO_MODIFIER")

        # Emergency without proper POS
        if row.get("is_emergency", 0) == 1 and row.get("place_of_service") != "23":
            flags.append("EMERGENCY_POS_MISMATCH")

        # Timely filing risk (>90 days from service)
        if row.get("days_since_last_claim", 0) > 90:
            flags.append("TIMELY_FILING_RISK")

        return flags


# Module singletons
data_cleaner = DataCleaner()
feature_engineer = FeatureEngineer()
rule_engine = RuleValidationEngine()
