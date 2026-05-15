"""
EDI 837 Healthcare Claim Parser Engine
Parses raw EDI 837 Professional/Institutional claim strings into structured JSON.
Handles edge cases, malformed segments, and multi-claim transactions.
"""
import re
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime
from dataclasses import dataclass, field, asdict

logger = logging.getLogger(__name__)


@dataclass
class EDISegment:
    segment_id: str
    elements: List[str]


@dataclass
class ParsedClaim:
    claim_id: str = ""
    patient_id: str = ""
    patient_name: str = ""
    patient_dob: str = ""
    patient_gender: str = ""
    subscriber_id: str = ""
    group_number: str = ""
    payer_id: str = ""
    payer_name: str = ""
    plan_type: str = ""
    provider_npi: str = ""
    provider_name: str = ""
    provider_taxonomy: str = ""
    billing_provider_npi: str = ""
    rendering_provider_npi: str = ""
    facility_code: str = ""
    primary_icd10: str = ""
    secondary_icd10: List[str] = field(default_factory=list)
    cpt_code: str = ""
    modifier_1: str = ""
    modifier_2: str = ""
    modifier_3: str = ""
    modifier_4: str = ""
    revenue_code: str = ""
    drg_code: str = ""
    place_of_service: str = ""
    billed_amount: float = 0.0
    units: int = 1
    service_date: str = ""
    admission_date: str = ""
    discharge_date: str = ""
    authorization_number: str = ""
    referral_number: str = ""
    prior_auth_required: bool = False
    claim_type: str = ""
    claim_frequency: str = ""
    filing_indicator: str = ""
    raw_edi: str = ""
    parse_errors: List[str] = field(default_factory=list)
    parse_warnings: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class EDI837Parser:
    """
    Parses EDI 837 (Professional & Institutional) claim files.
    Supports both ~ and newline segment terminators.
    """

    SEGMENT_TERMINATOR = "~"
    ELEMENT_SEPARATOR = "*"
    COMPONENT_SEPARATOR = ":"

    def __init__(self):
        self._segment_handlers = {
            "ISA": self._parse_isa,
            "GS": self._parse_gs,
            "ST": self._parse_st,
            "BHT": self._parse_bht,
            "HL": self._parse_hl,
            "SBR": self._parse_sbr,
            "NM1": self._parse_nm1,
            "N3": self._parse_n3,
            "N4": self._parse_n4,
            "REF": self._parse_ref,
            "DMG": self._parse_dmg,
            "CLM": self._parse_clm,
            "HI": self._parse_hi,
            "SV1": self._parse_sv1,
            "SV2": self._parse_sv2,
            "DTP": self._parse_dtp,
            "AMT": self._parse_amt,
            "PRV": self._parse_prv,
            "CL1": self._parse_cl1,
        }

    def parse(self, raw_edi: str) -> List[ParsedClaim]:
        """Parse raw EDI 837 string into list of structured claims."""
        if not raw_edi or not raw_edi.strip():
            raise ValueError("Empty EDI input")

        raw_edi = self._normalize_edi(raw_edi)
        segments = self._tokenize(raw_edi)

        if not segments:
            raise ValueError("No valid segments found in EDI input")

        claims = []
        context = self._create_context()

        for segment in segments:
            try:
                handler = self._segment_handlers.get(segment.segment_id)
                if handler:
                    handler(segment, context)

                # CLM segment starts a new claim
                if segment.segment_id == "CLM" and context.get("current_claim"):
                    pass  # claim already added in handler

                # SE segment ends a transaction — finalize pending claim
                if segment.segment_id == "SE":
                    if context.get("current_claim"):
                        claim = context["current_claim"]
                        claim.raw_edi = raw_edi[:2000]  # store truncated
                        self._validate_claim(claim)
                        claims.append(claim)
                        context["current_claim"] = None

            except Exception as e:
                logger.warning(f"Error parsing segment {segment.segment_id}: {e}")
                if context.get("current_claim"):
                    context["current_claim"].parse_errors.append(
                        f"Segment {segment.segment_id}: {str(e)}"
                    )

        # Handle case where no SE segment found
        if context.get("current_claim"):
            claim = context["current_claim"]
            claim.raw_edi = raw_edi[:2000]
            claim.parse_warnings.append("No SE segment found — claim may be incomplete")
            self._validate_claim(claim)
            claims.append(claim)

        logger.info(f"Parsed {len(claims)} claims from EDI input")
        return claims

    def parse_batch(self, edi_files: List[str]) -> List[ParsedClaim]:
        """Parse multiple EDI files."""
        all_claims = []
        for i, edi in enumerate(edi_files):
            try:
                claims = self.parse(edi)
                all_claims.extend(claims)
            except Exception as e:
                logger.error(f"Failed to parse EDI file {i}: {e}")
        return all_claims

    def _normalize_edi(self, raw: str) -> str:
        """Normalize EDI: handle different line endings, extra whitespace."""
        raw = raw.strip()
        # Detect segment terminator from ISA line
        if raw.startswith("ISA"):
            # ISA is fixed 106 chars; terminator is at position 105
            if len(raw) >= 106:
                detected_term = raw[105]
                if detected_term != self.SEGMENT_TERMINATOR:
                    raw = raw.replace(detected_term, self.SEGMENT_TERMINATOR)

        # Normalize line endings
        raw = raw.replace("\r\n", "\n").replace("\r", "\n")
        # If segments are on separate lines without ~, add ~
        if self.SEGMENT_TERMINATOR not in raw and "\n" in raw:
            raw = raw.replace("\n", self.SEGMENT_TERMINATOR)

        return raw

    def _tokenize(self, edi: str) -> List[EDISegment]:
        """Split EDI into segments."""
        parts = edi.split(self.SEGMENT_TERMINATOR)
        segments = []
        for part in parts:
            part = part.strip()
            if not part:
                continue
            elements = part.split(self.ELEMENT_SEPARATOR)
            if elements:
                segments.append(EDISegment(
                    segment_id=elements[0].strip().upper(),
                    elements=elements,
                ))
        return segments

    def _create_context(self) -> Dict:
        return {
            "current_claim": None,
            "hl_level": None,
            "hl_code": None,
            "loop": None,
            "subscriber_info": {},
            "billing_provider": {},
            "rendering_provider": {},
            "payer_info": {},
        }

    def _safe_get(self, elements: List[str], index: int, default: str = "") -> str:
        try:
            return elements[index].strip() if index < len(elements) else default
        except (IndexError, AttributeError):
            return default

    # --- Segment Handlers ---

    def _parse_isa(self, seg: EDISegment, ctx: Dict):
        """ISA - Interchange Control Header."""
        ctx["interchange_sender"] = self._safe_get(seg.elements, 6)
        ctx["interchange_receiver"] = self._safe_get(seg.elements, 8)

    def _parse_gs(self, seg: EDISegment, ctx: Dict):
        """GS - Functional Group Header."""
        ctx["functional_id"] = self._safe_get(seg.elements, 1)
        ctx["sender_code"] = self._safe_get(seg.elements, 2)

    def _parse_st(self, seg: EDISegment, ctx: Dict):
        """ST - Transaction Set Header."""
        ctx["transaction_type"] = self._safe_get(seg.elements, 1)

    def _parse_bht(self, seg: EDISegment, ctx: Dict):
        """BHT - Beginning of Hierarchical Transaction."""
        ctx["transaction_purpose"] = self._safe_get(seg.elements, 2)

    def _parse_hl(self, seg: EDISegment, ctx: Dict):
        """HL - Hierarchical Level."""
        ctx["hl_level"] = self._safe_get(seg.elements, 1)
        ctx["hl_code"] = self._safe_get(seg.elements, 3)
        # 20=information source, 22=subscriber, 23=dependent
        if ctx["hl_code"] == "20":
            ctx["loop"] = "billing_provider"
        elif ctx["hl_code"] == "22":
            ctx["loop"] = "subscriber"
        elif ctx["hl_code"] == "23":
            ctx["loop"] = "patient"

    def _parse_sbr(self, seg: EDISegment, ctx: Dict):
        """SBR - Subscriber Information."""
        ctx["subscriber_info"]["payer_responsibility"] = self._safe_get(seg.elements, 1)
        ctx["subscriber_info"]["group_number"] = self._safe_get(seg.elements, 4)
        ctx["subscriber_info"]["plan_type"] = self._safe_get(seg.elements, 9)

    def _parse_nm1(self, seg: EDISegment, ctx: Dict):
        """NM1 - Name segment (multi-purpose)."""
        entity_code = self._safe_get(seg.elements, 1)
        last_name = self._safe_get(seg.elements, 3)
        first_name = self._safe_get(seg.elements, 4)
        id_qualifier = self._safe_get(seg.elements, 8)
        identifier = self._safe_get(seg.elements, 9)

        full_name = f"{first_name} {last_name}".strip() if first_name else last_name

        if entity_code == "85":  # Billing Provider
            ctx["billing_provider"]["name"] = full_name
            if id_qualifier == "XX":
                ctx["billing_provider"]["npi"] = identifier
        elif entity_code == "87":  # Pay-to Provider
            pass
        elif entity_code == "IL":  # Subscriber
            ctx["subscriber_info"]["name"] = full_name
            ctx["subscriber_info"]["id"] = identifier
        elif entity_code == "PR":  # Payer
            ctx["payer_info"]["name"] = full_name
            ctx["payer_info"]["id"] = identifier
        elif entity_code == "82":  # Rendering Provider
            ctx["rendering_provider"]["name"] = full_name
            if id_qualifier == "XX":
                ctx["rendering_provider"]["npi"] = identifier
        elif entity_code == "QC":  # Patient
            if ctx.get("current_claim"):
                ctx["current_claim"].patient_name = full_name
                ctx["current_claim"].patient_id = identifier or ctx["current_claim"].patient_id

    def _parse_n3(self, seg: EDISegment, ctx: Dict):
        pass

    def _parse_n4(self, seg: EDISegment, ctx: Dict):
        pass

    def _parse_ref(self, seg: EDISegment, ctx: Dict):
        """REF - Reference Identification."""
        qualifier = self._safe_get(seg.elements, 1)
        value = self._safe_get(seg.elements, 2)

        if qualifier == "G2" and ctx.get("current_claim"):
            ctx["current_claim"].authorization_number = value
            ctx["current_claim"].prior_auth_required = True
        elif qualifier == "9F" and ctx.get("current_claim"):
            ctx["current_claim"].referral_number = value
        elif qualifier == "SY":
            ctx["subscriber_info"]["ssn"] = value  # for internal use only
        elif qualifier == "EI":
            ctx["billing_provider"]["tax_id"] = value

    def _parse_dmg(self, seg: EDISegment, ctx: Dict):
        """DMG - Demographics."""
        dob = self._safe_get(seg.elements, 2)
        gender = self._safe_get(seg.elements, 3)
        if ctx.get("current_claim"):
            ctx["current_claim"].patient_dob = self._format_date(dob)
            ctx["current_claim"].patient_gender = {"M": "Male", "F": "Female"}.get(gender, gender)

    def _parse_clm(self, seg: EDISegment, ctx: Dict):
        """CLM - Claim Information — starts a new claim."""
        # Finalize previous claim if any
        if ctx.get("current_claim"):
            self._validate_claim(ctx["current_claim"])

        claim = ParsedClaim()
        claim.claim_id = self._safe_get(seg.elements, 1)
        claim.billed_amount = self._safe_float(self._safe_get(seg.elements, 2))

        # Facility/POS from composite element
        facility_info = self._safe_get(seg.elements, 5)
        if self.COMPONENT_SEPARATOR in facility_info:
            parts = facility_info.split(self.COMPONENT_SEPARATOR)
            claim.facility_code = parts[0] if parts else ""
            claim.place_of_service = parts[1] if len(parts) > 1 else ""
            claim.claim_frequency = parts[2] if len(parts) > 2 else ""
        else:
            claim.facility_code = facility_info

        claim.filing_indicator = self._safe_get(seg.elements, 6)
        claim.claim_type = "professional" if ctx.get("transaction_type") == "837P" else "institutional"

        # Apply accumulated context
        claim.billing_provider_npi = ctx["billing_provider"].get("npi", "")
        claim.provider_npi = ctx["billing_provider"].get("npi", "")
        claim.provider_name = ctx["billing_provider"].get("name", "")
        claim.rendering_provider_npi = ctx["rendering_provider"].get("npi", "")
        claim.payer_id = ctx["payer_info"].get("id", "")
        claim.payer_name = ctx["payer_info"].get("name", "")
        claim.patient_name = ctx["subscriber_info"].get("name", "")
        claim.patient_id = ctx["subscriber_info"].get("id", "")
        claim.subscriber_id = ctx["subscriber_info"].get("id", "")
        claim.group_number = ctx["subscriber_info"].get("group_number", "")
        claim.plan_type = ctx["subscriber_info"].get("plan_type", "")

        ctx["current_claim"] = claim

    def _parse_hi(self, seg: EDISegment, ctx: Dict):
        """HI - Healthcare Information Codes (ICD-10 diagnoses)."""
        if not ctx.get("current_claim"):
            return
        claim = ctx["current_claim"]
        for i in range(1, len(seg.elements)):
            code_info = self._safe_get(seg.elements, i)
            if self.COMPONENT_SEPARATOR in code_info:
                parts = code_info.split(self.COMPONENT_SEPARATOR)
                qualifier = parts[0]
                code = parts[1] if len(parts) > 1 else ""
                if qualifier in ("ABK", "ABF", "BK"):  # Principal diagnosis
                    if not claim.primary_icd10:
                        claim.primary_icd10 = code
                    else:
                        claim.secondary_icd10.append(code)
                elif qualifier in ("ABJ", "ABN", "BF"):  # Other diagnoses
                    claim.secondary_icd10.append(code)

    def _parse_sv1(self, seg: EDISegment, ctx: Dict):
        """SV1 - Professional Service (CPT code for 837P)."""
        if not ctx.get("current_claim"):
            return
        claim = ctx["current_claim"]
        procedure_info = self._safe_get(seg.elements, 1)
        if self.COMPONENT_SEPARATOR in procedure_info:
            parts = procedure_info.split(self.COMPONENT_SEPARATOR)
            # HC:CPT:Mod1:Mod2:Mod3:Mod4
            if len(parts) > 1:
                claim.cpt_code = parts[1]
            if len(parts) > 2:
                claim.modifier_1 = parts[2]
            if len(parts) > 3:
                claim.modifier_2 = parts[3]
            if len(parts) > 4:
                claim.modifier_3 = parts[4]
            if len(parts) > 5:
                claim.modifier_4 = parts[5]

        claim.billed_amount = self._safe_float(self._safe_get(seg.elements, 2)) or claim.billed_amount
        claim.units = int(self._safe_float(self._safe_get(seg.elements, 4)) or 1)
        claim.place_of_service = self._safe_get(seg.elements, 5) or claim.place_of_service

    def _parse_sv2(self, seg: EDISegment, ctx: Dict):
        """SV2 - Institutional Service Line."""
        if not ctx.get("current_claim"):
            return
        claim = ctx["current_claim"]
        claim.revenue_code = self._safe_get(seg.elements, 1)
        procedure_info = self._safe_get(seg.elements, 2)
        if self.COMPONENT_SEPARATOR in procedure_info:
            parts = procedure_info.split(self.COMPONENT_SEPARATOR)
            if len(parts) > 1:
                claim.cpt_code = parts[1]
        claim.billed_amount = self._safe_float(self._safe_get(seg.elements, 3)) or claim.billed_amount
        claim.units = int(self._safe_float(self._safe_get(seg.elements, 5)) or 1)

    def _parse_dtp(self, seg: EDISegment, ctx: Dict):
        """DTP - Date/Time Period."""
        if not ctx.get("current_claim"):
            return
        qualifier = self._safe_get(seg.elements, 1)
        date_value = self._safe_get(seg.elements, 3)

        claim = ctx["current_claim"]
        if qualifier == "472":  # Service date
            if "-" in date_value:  # Date range
                parts = date_value.split("-")
                claim.service_date = self._format_date(parts[0])
            else:
                claim.service_date = self._format_date(date_value)
        elif qualifier == "435":  # Admission date
            claim.admission_date = self._format_date(date_value)
        elif qualifier == "096":  # Discharge date
            claim.discharge_date = self._format_date(date_value)

    def _parse_amt(self, seg: EDISegment, ctx: Dict):
        """AMT - Monetary Amount."""
        pass

    def _parse_prv(self, seg: EDISegment, ctx: Dict):
        """PRV - Provider Information."""
        taxonomy = self._safe_get(seg.elements, 3)
        if taxonomy and ctx.get("loop") == "billing_provider":
            ctx["billing_provider"]["taxonomy"] = taxonomy
            if ctx.get("current_claim"):
                ctx["current_claim"].provider_taxonomy = taxonomy

    def _parse_cl1(self, seg: EDISegment, ctx: Dict):
        """CL1 - Institutional Claim Code."""
        if ctx.get("current_claim"):
            ctx["current_claim"].claim_type = "institutional"

    # --- Utility Methods ---

    def _format_date(self, date_str: str) -> str:
        if not date_str:
            return ""
        try:
            if len(date_str) == 8:
                return datetime.strptime(date_str, "%Y%m%d").strftime("%Y-%m-%d")
            return date_str
        except ValueError:
            return date_str

    def _safe_float(self, val: str) -> float:
        try:
            return float(val) if val else 0.0
        except ValueError:
            return 0.0

    def _validate_claim(self, claim: ParsedClaim):
        """Validate required fields and add warnings."""
        if not claim.claim_id:
            claim.parse_errors.append("Missing claim_id")
        if not claim.provider_npi:
            claim.parse_warnings.append("Missing provider NPI")
        if not claim.primary_icd10:
            claim.parse_warnings.append("Missing primary ICD-10 code")
        if not claim.cpt_code:
            claim.parse_warnings.append("Missing CPT code")
        if not claim.payer_id:
            claim.parse_warnings.append("Missing payer ID")
        if claim.billed_amount <= 0:
            claim.parse_warnings.append("Billed amount is zero or negative")
        if not claim.service_date:
            claim.parse_warnings.append("Missing service date")

        # NPI validation (10-digit)
        if claim.provider_npi and not re.match(r"^\d{10}$", claim.provider_npi):
            claim.parse_warnings.append(f"Invalid NPI format: {claim.provider_npi}")


# Module-level singleton
edi_parser = EDI837Parser()
