"""Tests for EDI 837 Parser Engine."""
import pytest
from app.services.edi_parser import EDI837Parser


@pytest.fixture
def parser():
    return EDI837Parser()


@pytest.fixture
def sample_edi_837p():
    return (
        "ISA*00*          *00*          *ZZ*SENDER         *ZZ*RECEIVER       *230101*1200*^*00501*000000001*0*P*:~"
        "GS*HC*SENDER*RECEIVER*20230101*1200*1*X*005010X222A1~"
        "ST*837*0001*005010X222A1~"
        "BHT*0019*00*BATCH001*20230101*1200*CH~"
        "HL*1**20*1~"
        "PRV*BI*PXC*207Q00000X~"
        "NM1*85*1*SMITH*JOHN****XX*1234567890~"
        "HL*2*1*22*0~"
        "SBR*P*18*GROUP001******CI~"
        "NM1*IL*1*DOE*JANE****MI*SUB123456~"
        "NM1*PR*2*AETNA*****PI*AETNA001~"
        "DMG*D8*19800115*F~"
        "CLM*CLM001*15000***11:B:1*Y*A*Y*Y~"
        "HI*ABK:M7910~"
        "SV1*HC:99213:25*150*UN*1*11~"
        "DTP*472*D8*20230101~"
        "SE*16*0001~"
        "GE*1*1~"
        "IEA*1*000000001~"
    )


class TestEDI837Parser:
    def test_parse_basic_claim(self, parser, sample_edi_837p):
        claims = parser.parse(sample_edi_837p)
        assert len(claims) == 1

        claim = claims[0]
        assert claim.claim_id == "CLM001"
        assert claim.billed_amount == 15000.0
        assert claim.primary_icd10 == "M7910"
        assert claim.cpt_code == "99213"
        assert claim.modifier_1 == "25"
        assert claim.provider_npi == "1234567890"
        assert claim.payer_id == "AETNA001"
        assert claim.payer_name == "AETNA"
        assert claim.service_date == "2023-01-01"
        assert claim.patient_gender == "Female"

    def test_parse_empty_input(self, parser):
        with pytest.raises(ValueError, match="Empty EDI input"):
            parser.parse("")

    def test_parse_malformed_edi(self, parser):
        claims = parser.parse("INVALID*DATA*HERE~")
        # Should not crash, returns empty or claims with warnings
        assert isinstance(claims, list)

    def test_parse_missing_fields(self, parser):
        minimal = (
            "ST*837*0001~"
            "CLM*CLM002*500***11:B:1~"
            "SE*3*0001~"
        )
        claims = parser.parse(minimal)
        assert len(claims) == 1
        assert claims[0].claim_id == "CLM002"
        assert len(claims[0].parse_warnings) > 0

    def test_parse_batch(self, parser, sample_edi_837p):
        claims = parser.parse_batch([sample_edi_837p, sample_edi_837p])
        assert len(claims) == 2

    def test_npi_validation(self, parser):
        claim_data = "ST*837*0001~CLM*CLM003*100***11:B:1~SE*3*0001~"
        claims = parser.parse(claim_data)
        # NPI missing should generate warning
        warnings = [w for w in claims[0].parse_warnings if "NPI" in w]
        assert len(warnings) > 0

    def test_multiple_diagnoses(self, parser):
        edi = (
            "ST*837*0001~"
            "CLM*CLM004*1000***11:B:1~"
            "HI*ABK:J0601*ABF:R0902*ABF:Z87891~"
            "SE*4*0001~"
        )
        claims = parser.parse(edi)
        assert claims[0].primary_icd10 == "J0601"
        assert "R0902" in claims[0].secondary_icd10
        assert "Z87891" in claims[0].secondary_icd10
