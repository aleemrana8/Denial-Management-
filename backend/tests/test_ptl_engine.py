"""Tests for PTL Engine."""
import pytest
from app.services.ptl_engine import PTLEngine


@pytest.fixture
def engine():
    return PTLEngine()


class TestPTLEngine:
    def test_low_risk_claim(self, engine):
        claim = {
            "claim_id": "CLM001",
            "billed_amount": 150,
            "authorization_number": "AUTH123",
            "icd10_valid": True,
            "cpt_valid": True,
            "npi_valid": True,
            "provider_denial_rate": 0.05,
            "payer_denial_rate": 0.05,
            "days_since_last_claim": 10,
            "rule_flags": [],
        }
        prediction = {"denial_probability": 0.1, "denial_category": None}
        result = engine.analyze(claim, prediction)
        assert result.risk_level == "low"
        assert result.risk_score < 25

    def test_high_risk_claim(self, engine):
        claim = {
            "claim_id": "CLM002",
            "billed_amount": 50000,
            "authorization_number": "NONE",
            "icd10_valid": False,
            "cpt_valid": True,
            "npi_valid": True,
            "provider_denial_rate": 0.35,
            "payer_denial_rate": 0.25,
            "days_since_last_claim": 100,
            "rule_flags": ["HIGH_RISK_NO_MODIFIER"],
        }
        prediction = {"denial_probability": 0.85, "denial_category": "authorization"}
        result = engine.analyze(claim, prediction)
        assert result.risk_level in ("high", "critical")
        assert result.risk_score >= 50

    def test_batch_analysis(self, engine):
        claims = [
            {"claim_id": f"CLM{i}", "billed_amount": 100, "authorization_number": "AUTH",
             "icd10_valid": True, "cpt_valid": True, "npi_valid": True,
             "provider_denial_rate": 0.1, "payer_denial_rate": 0.1,
             "days_since_last_claim": 10, "rule_flags": []}
            for i in range(5)
        ]
        predictions = [{"denial_probability": 0.1 * i, "denial_category": None} for i in range(5)]
        results = engine.analyze_batch(claims, predictions)
        assert len(results) == 5

    def test_queue_generation(self, engine):
        claims = [
            {"claim_id": "C1", "billed_amount": 100, "authorization_number": "NONE",
             "icd10_valid": False, "cpt_valid": True, "npi_valid": True,
             "provider_denial_rate": 0.3, "payer_denial_rate": 0.3,
             "days_since_last_claim": 100, "rule_flags": []},
            {"claim_id": "C2", "billed_amount": 100, "authorization_number": "AUTH",
             "icd10_valid": True, "cpt_valid": True, "npi_valid": True,
             "provider_denial_rate": 0.05, "payer_denial_rate": 0.05,
             "days_since_last_claim": 5, "rule_flags": []},
        ]
        predictions = [
            {"denial_probability": 0.9, "denial_category": "eligibility"},
            {"denial_probability": 0.1, "denial_category": None},
        ]
        results = engine.analyze_batch(claims, predictions)
        queues = engine.generate_queue(results)
        assert isinstance(queues, dict)
        assert "critical" in queues
