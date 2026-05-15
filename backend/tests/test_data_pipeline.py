"""Tests for Data Pipeline."""
import pytest
import pandas as pd
from app.services.data_pipeline import DataCleaner, FeatureEngineer, RuleValidationEngine


@pytest.fixture
def cleaner():
    return DataCleaner()


@pytest.fixture
def engineer():
    return FeatureEngineer()


@pytest.fixture
def sample_claims():
    return [
        {
            "claim_id": "CLM001",
            "patient_id": "PAT001",
            "provider_npi": "1234567890",
            "payer_id": "AETNA001",
            "primary_icd10": "M7910",
            "cpt_code": "99213",
            "billed_amount": 150.0,
            "service_date": "2023-01-15",
            "modifier_1": "25",
            "modifier_2": "",
            "modifier_3": "",
            "modifier_4": "",
            "place_of_service": "11",
            "units": 1,
            "authorization_number": "",
            "patient_dob": "1980-01-15",
        },
    ]


class TestDataCleaner:
    def test_clean_basic(self, cleaner, sample_claims):
        df = cleaner.clean(sample_claims)
        assert len(df) == 1
        assert df.iloc[0]["claim_id"] == "CLM001"

    def test_missing_value_handling(self, cleaner):
        claims = [{"claim_id": "CLM", "modifier_1": None, "place_of_service": ""}]
        df = cleaner.clean(claims)
        assert df.iloc[0]["modifier_1"] == "NONE"
        assert df.iloc[0]["place_of_service"] == "11"

    def test_code_validation(self, cleaner, sample_claims):
        df = cleaner.clean(sample_claims)
        assert df.iloc[0]["cpt_valid"] == True
        assert df.iloc[0]["npi_valid"] == True


class TestFeatureEngineer:
    def test_transform(self, engineer, cleaner, sample_claims):
        df = cleaner.clean(sample_claims)
        df = engineer.transform(df)
        assert "service_month" in df.columns
        assert "is_high_risk_cpt" in df.columns
        assert "has_modifier" in df.columns

    def test_feature_vector(self, engineer, cleaner, sample_claims):
        df = cleaner.clean(sample_claims)
        df = engineer.transform(df)
        features = engineer.get_feature_vector(df)
        assert features.shape[0] == 1
        assert features.shape[1] == len(engineer.FEATURE_COLUMNS)


class TestRuleValidation:
    def test_high_value_no_auth(self):
        engine = RuleValidationEngine()
        df = pd.DataFrame([{
            "billed_amount": 10000,
            "has_authorization": 0,
            "icd10_valid": True,
            "cpt_valid": True,
            "npi_valid": True,
            "is_high_risk_cpt": 0,
            "has_modifier": 0,
            "is_emergency": 0,
            "days_since_last_claim": 30,
            "place_of_service": "11",
        }])
        df = engine.validate(df)
        assert "HIGH_VALUE_NO_AUTH" in df.iloc[0]["rule_flags"]
