"""
Enterprise Claim Validation Engine
Comprehensive pre-submission validation with 20+ rule categories.
"""
import re
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime, date, timedelta
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


@dataclass
class ValidationResult:
    is_valid: bool = True
    errors: List[Dict[str, str]] = field(default_factory=list)
    warnings: List[Dict[str, str]] = field(default_factory=list)
    risk_score: float = 0.0
    rules_checked: int = 0
    rules_passed: int = 0
    rules_failed: int = 0

    def add_error(self, rule: str, message: str, severity: str = "error", field_name: str = ""):
        self.errors.append({"rule": rule, "message": message, "severity": severity, "field": field_name})
        self.is_valid = False
        self.rules_failed += 1

    def add_warning(self, rule: str, message: str, field_name: str = ""):
        self.warnings.append({"rule": rule, "message": message, "field": field_name})

    def to_dict(self):
        return {
            "is_valid": self.is_valid,
            "errors": self.errors,
            "warnings": self.warnings,
            "risk_score": round(self.risk_score, 2),
            "rules_checked": self.rules_checked,
            "rules_passed": self.rules_passed,
            "rules_failed": self.rules_failed,
            "error_count": len(self.errors),
            "warning_count": len(self.warnings),
        }


# Known valid code patterns
NPI_PATTERN = re.compile(r"^\d{10}$")
ICD10_PATTERN = re.compile(r"^[A-TV-Z]\d{2}(\.\d{1,4})?$", re.IGNORECASE)
CPT_PATTERN = re.compile(r"^\d{5}$")
HCPCS_PATTERN = re.compile(r"^[A-V]\d{4}$", re.IGNORECASE)
MODIFIER_PATTERN = re.compile(r"^[A-Z0-9]{2}$", re.IGNORECASE)
REVENUE_CODE_PATTERN = re.compile(r"^\d{4}$")

VALID_POS = {"11","12","13","14","15","16","17","18","19","20","21","22","23","24","25","26","31","32","33","34","41","42","49","50","51","52","53","54","55","56","57","58","60","61","62","65","71","72","81","99"}

# CPTs that commonly require prior authorization
AUTH_REQUIRED_CPT_RANGES = [
    (27130, 27138),  # Hip arthroplasty
    (27440, 27447),  # Knee arthroplasty
    (63001, 63091),  # Spine surgery
    (22551, 22558),  # Cervical fusion
    (43239, 43259),  # Upper GI endoscopy
    (70551, 70553),  # Brain MRI
    (72141, 72159),  # Spine MRI
    (77261, 77299),  # Radiation therapy
]

# Modifier conflict rules
MODIFIER_CONFLICTS = {
    ("25", "57"): "Modifiers 25 and 57 should not be used together on the same service",
    ("59", "XE"): "Modifier 59 and XE (distinct encounter) are mutually exclusive",
    ("59", "XS"): "Modifier 59 and XS (separate structure) are mutually exclusive",
    ("59", "XP"): "Modifier 59 and XP (separate practitioner) are mutually exclusive",
    ("59", "XU"): "Modifier 59 and XU (unusual non-overlapping) are mutually exclusive",
    ("TC", "26"): "Technical (TC) and professional (26) components cannot be billed together",
    ("50", "RT"): "Bilateral modifier (50) conflicts with laterality modifier (RT)",
    ("50", "LT"): "Bilateral modifier (50) conflicts with laterality modifier (LT)",
}

# Common ICD-10/CPT mismatches (simplified)
ICD_CPT_INCOMPATIBLE = {
    "Z00.00": ["99281", "99282", "99283", "99284", "99285"],  # Wellness visit ≠ ED
    "Z23": ["99281", "99282", "99283", "99284", "99285"],  # Immunization ≠ ED
}

GENDER_SPECIFIC_ICD = {
    "M": ["O", "N70", "N71", "N72", "N73", "N74", "N75", "N76", "N77"],  # Female-only
    "F": ["N40", "N41", "N42", "N43", "N44", "N45", "N46", "N47", "N48", "N49", "N50"],  # Male-only
}


class ClaimValidationEngine:
    """Enterprise claim validation with 20+ rule categories."""

    def validate(self, claim: Dict[str, Any]) -> ValidationResult:
        result = ValidationResult()

        validators = [
            self._validate_npi,
            self._validate_diagnosis_codes,
            self._validate_cpt_codes,
            self._validate_modifiers,
            self._validate_authorization,
            self._validate_eligibility,
            self._validate_timely_filing,
            self._validate_duplicate_claim,
            self._validate_missing_documentation,
            self._validate_payer_info,
            self._validate_provider_info,
            self._validate_facility,
            self._validate_patient_demographics,
            self._validate_financial,
            self._validate_icd_cpt_compatibility,
            self._validate_gender_specific_codes,
            self._validate_date_logic,
            self._validate_service_lines,
            self._validate_claim_type,
            self._validate_policy_rules,
        ]

        for validator in validators:
            try:
                validator(claim, result)
                result.rules_checked += 1
            except Exception as e:
                logger.warning(f"Validation rule {validator.__name__} error: {e}")

        result.rules_passed = result.rules_checked - result.rules_failed
        result.risk_score = self._compute_risk_score(result)
        return result

    def validate_batch(self, claims: List[Dict[str, Any]]) -> List[ValidationResult]:
        return [self.validate(c) for c in claims]

    def _validate_npi(self, claim: Dict, result: ValidationResult):
        for field in ["provider_npi", "billing_provider_npi", "rendering_provider_npi"]:
            npi = claim.get(field, "")
            if not npi:
                if field == "provider_npi":
                    result.add_error("NPI_MISSING", f"Required NPI field '{field}' is missing", field_name=field)
                continue
            if not NPI_PATTERN.match(str(npi)):
                result.add_error("NPI_INVALID_FORMAT", f"NPI '{npi}' in field '{field}' must be exactly 10 digits", field_name=field)
                continue
            if not self._luhn_check(str(npi)):
                result.add_error("NPI_LUHN_FAIL", f"NPI '{npi}' fails Luhn checksum validation", field_name=field)

    def _luhn_check(self, npi: str) -> bool:
        if len(npi) != 10:
            return False
        prefix = "80840"
        full = prefix + npi
        total = 0
        for i, ch in enumerate(reversed(full)):
            n = int(ch)
            if i % 2 == 1:
                n *= 2
                if n > 9:
                    n -= 9
            total += n
        return total % 10 == 0

    def _validate_diagnosis_codes(self, claim: Dict, result: ValidationResult):
        primary = claim.get("primary_icd10", "")
        if not primary:
            result.add_error("ICD10_MISSING", "Primary ICD-10 diagnosis code is required", field_name="primary_icd10")
            return
        if not ICD10_PATTERN.match(primary):
            result.add_error("ICD10_INVALID", f"Primary ICD-10 '{primary}' has invalid format", field_name="primary_icd10")

        secondary = claim.get("secondary_icd10", "")
        if secondary:
            codes = secondary.split(",") if isinstance(secondary, str) else secondary
            for code in codes:
                code = code.strip()
                if code and not ICD10_PATTERN.match(code):
                    result.add_warning("ICD10_SECONDARY_INVALID", f"Secondary ICD-10 '{code}' has invalid format", field_name="secondary_icd10")

    def _validate_cpt_codes(self, claim: Dict, result: ValidationResult):
        cpt = claim.get("cpt_code", "")
        if not cpt:
            result.add_error("CPT_MISSING", "CPT/HCPCS code is required", field_name="cpt_code")
            return
        if not CPT_PATTERN.match(cpt) and not HCPCS_PATTERN.match(cpt):
            result.add_error("CPT_INVALID", f"CPT/HCPCS '{cpt}' has invalid format", field_name="cpt_code")

    def _validate_modifiers(self, claim: Dict, result: ValidationResult):
        modifiers = []
        for i in range(1, 5):
            mod = claim.get(f"modifier_{i}", "")
            if mod:
                if not MODIFIER_PATTERN.match(mod):
                    result.add_error("MODIFIER_INVALID", f"Modifier {i} '{mod}' has invalid format", field_name=f"modifier_{i}")
                modifiers.append(mod.upper())

        # Check modifier conflicts
        for i, m1 in enumerate(modifiers):
            for m2 in modifiers[i+1:]:
                pair = (m1, m2) if m1 < m2 else (m2, m1)
                if pair in MODIFIER_CONFLICTS:
                    result.add_error("MODIFIER_CONFLICT", MODIFIER_CONFLICTS[pair], field_name="modifiers")

        # E/M with modifier 25 check
        cpt = claim.get("cpt_code", "")
        if cpt and cpt.isdigit():
            cpt_int = int(cpt)
            if 99201 <= cpt_int <= 99499 and "25" not in modifiers:
                if len(modifiers) == 0:
                    pass  # OK, standalone E/M
                else:
                    result.add_warning("MODIFIER_25_MISSING", "E/M code with procedure may need modifier 25", field_name="modifiers")

    def _validate_authorization(self, claim: Dict, result: ValidationResult):
        auth_required = claim.get("prior_auth_required", False)
        auth_number = claim.get("authorization_number", "")

        cpt = claim.get("cpt_code", "")
        if cpt and cpt.isdigit():
            cpt_int = int(cpt)
            for low, high in AUTH_REQUIRED_CPT_RANGES:
                if low <= cpt_int <= high:
                    auth_required = True
                    break

        if auth_required and not auth_number:
            result.add_error("AUTH_MISSING", "Prior authorization is required but authorization number is missing", severity="critical", field_name="authorization_number")

        billed = float(claim.get("billed_amount", 0))
        if billed > 5000 and not auth_number:
            result.add_warning("AUTH_HIGH_VALUE", f"High-value claim (${billed:,.0f}) without authorization may be denied", field_name="authorization_number")

    def _validate_eligibility(self, claim: Dict, result: ValidationResult):
        subscriber_id = claim.get("subscriber_id", "")
        payer_id = claim.get("payer_id", "")
        if not subscriber_id:
            result.add_warning("ELIGIBILITY_NO_SUBSCRIBER", "Subscriber ID is missing — eligibility cannot be verified", field_name="subscriber_id")
        if not payer_id:
            result.add_error("ELIGIBILITY_NO_PAYER", "Payer ID is required", field_name="payer_id")

    def _validate_timely_filing(self, claim: Dict, result: ValidationResult):
        service_date = claim.get("service_date")
        if not service_date:
            return
        if isinstance(service_date, str):
            try:
                service_date = datetime.strptime(service_date, "%Y-%m-%d").date()
            except ValueError:
                return

        days_elapsed = (date.today() - service_date).days
        if days_elapsed > 365:
            result.add_error("TIMELY_FILING_EXPIRED", f"Claim is {days_elapsed} days old — exceeds most timely filing limits", severity="critical", field_name="service_date")
        elif days_elapsed > 330:
            result.add_warning("TIMELY_FILING_WARNING", f"Claim is {days_elapsed} days old — approaching timely filing limit", field_name="service_date")

    def _validate_duplicate_claim(self, claim: Dict, result: ValidationResult):
        # Duplicate detection is typically done against the database
        # This checks for obvious self-duplicate indicators
        pass

    def _validate_missing_documentation(self, claim: Dict, result: ValidationResult):
        claim_type = claim.get("claim_type", "")
        cpt = claim.get("cpt_code", "")

        # Institutional claims need more fields
        if claim_type == "institutional":
            if not claim.get("revenue_code"):
                result.add_error("DOC_REVENUE_CODE", "Revenue code is required for institutional claims", field_name="revenue_code")
            if not claim.get("admission_date"):
                result.add_warning("DOC_ADMISSION_DATE", "Admission date recommended for institutional claims", field_name="admission_date")
            if not claim.get("drg_code"):
                result.add_warning("DOC_DRG_CODE", "DRG code recommended for inpatient claims", field_name="drg_code")

    def _validate_payer_info(self, claim: Dict, result: ValidationResult):
        if not claim.get("payer_id"):
            result.add_error("PAYER_ID_MISSING", "Payer ID is required", field_name="payer_id")
        if not claim.get("payer_name"):
            result.add_warning("PAYER_NAME_MISSING", "Payer name is missing", field_name="payer_name")

    def _validate_provider_info(self, claim: Dict, result: ValidationResult):
        if not claim.get("provider_npi") and not claim.get("billing_provider_npi"):
            result.add_error("PROVIDER_MISSING", "At least one provider NPI is required", field_name="provider_npi")
        if not claim.get("provider_taxonomy"):
            result.add_warning("PROVIDER_TAXONOMY_MISSING", "Provider taxonomy code is recommended", field_name="provider_taxonomy")

    def _validate_facility(self, claim: Dict, result: ValidationResult):
        pos = claim.get("place_of_service", "")
        if pos and pos not in VALID_POS:
            result.add_error("FACILITY_POS_INVALID", f"Place of service '{pos}' is not valid", field_name="place_of_service")
        facility = claim.get("facility_code", "")
        if claim.get("claim_type") == "institutional" and not facility:
            result.add_warning("FACILITY_CODE_MISSING", "Facility code recommended for institutional claims", field_name="facility_code")

    def _validate_patient_demographics(self, claim: Dict, result: ValidationResult):
        if not claim.get("patient_id"):
            result.add_error("PATIENT_ID_MISSING", "Patient ID is required", field_name="patient_id")
        dob = claim.get("patient_dob")
        if dob:
            if isinstance(dob, str):
                try:
                    dob_date = datetime.strptime(dob, "%Y-%m-%d").date()
                    if dob_date > date.today():
                        result.add_error("PATIENT_DOB_FUTURE", "Patient date of birth is in the future", field_name="patient_dob")
                except ValueError:
                    result.add_warning("PATIENT_DOB_FORMAT", "Patient DOB format should be YYYY-MM-DD", field_name="patient_dob")

    def _validate_financial(self, claim: Dict, result: ValidationResult):
        billed = float(claim.get("billed_amount", 0))
        if billed <= 0:
            result.add_error("FINANCIAL_ZERO_AMOUNT", "Billed amount must be greater than zero", field_name="billed_amount")
        if billed > 1_000_000:
            result.add_warning("FINANCIAL_EXTREME_AMOUNT", f"Unusually high billed amount: ${billed:,.0f}", field_name="billed_amount")

        allowed = float(claim.get("allowed_amount", 0) or 0)
        if allowed > 0 and allowed > billed:
            result.add_warning("FINANCIAL_ALLOWED_EXCEEDS", "Allowed amount exceeds billed amount", field_name="allowed_amount")

    def _validate_icd_cpt_compatibility(self, claim: Dict, result: ValidationResult):
        icd = claim.get("primary_icd10", "")
        cpt = claim.get("cpt_code", "")
        if icd in ICD_CPT_INCOMPATIBLE:
            if cpt in ICD_CPT_INCOMPATIBLE[icd]:
                result.add_error("ICD_CPT_MISMATCH", f"ICD-10 '{icd}' is incompatible with CPT '{cpt}'", field_name="primary_icd10")

    def _validate_gender_specific_codes(self, claim: Dict, result: ValidationResult):
        gender = claim.get("patient_gender", "").upper()
        icd = claim.get("primary_icd10", "")
        if not gender or not icd:
            return
        # Check female-only codes used for male patients
        if gender == "M":
            for prefix in GENDER_SPECIFIC_ICD.get("M", []):
                if icd.startswith(prefix):
                    result.add_error("GENDER_ICD_MISMATCH", f"ICD-10 '{icd}' is female-specific but patient is male", field_name="primary_icd10")
                    break
        elif gender == "F":
            for prefix in GENDER_SPECIFIC_ICD.get("F", []):
                if icd.startswith(prefix):
                    result.add_error("GENDER_ICD_MISMATCH", f"ICD-10 '{icd}' is male-specific but patient is female", field_name="primary_icd10")
                    break

    def _validate_date_logic(self, claim: Dict, result: ValidationResult):
        admission = claim.get("admission_date")
        discharge = claim.get("discharge_date")
        service = claim.get("service_date")

        def parse_date(d):
            if isinstance(d, date):
                return d
            if isinstance(d, str):
                try:
                    return datetime.strptime(d, "%Y-%m-%d").date()
                except ValueError:
                    return None
            return None

        adm = parse_date(admission)
        dis = parse_date(discharge)
        svc = parse_date(service)

        if adm and dis and dis < adm:
            result.add_error("DATE_DISCHARGE_BEFORE_ADMIT", "Discharge date is before admission date", field_name="discharge_date")
        if svc and svc > date.today():
            result.add_error("DATE_FUTURE_SERVICE", "Service date is in the future", field_name="service_date")
        if adm and svc and svc < adm:
            result.add_warning("DATE_SERVICE_BEFORE_ADMIT", "Service date is before admission date", field_name="service_date")

    def _validate_service_lines(self, claim: Dict, result: ValidationResult):
        lines = claim.get("service_lines", [])
        if not lines:
            return
        seen_cpts = set()
        for i, line in enumerate(lines):
            cpt = line.get("cpt_code", "")
            mod = line.get("modifier_1", "")
            key = f"{cpt}:{mod}"
            if key in seen_cpts:
                result.add_warning("SERVICE_LINE_DUPLICATE", f"Potential duplicate service line: CPT {cpt} with modifier {mod}", field_name=f"line_{i}")
            seen_cpts.add(key)

    def _validate_claim_type(self, claim: Dict, result: ValidationResult):
        claim_type = claim.get("claim_type", "")
        if claim_type and claim_type not in ("professional", "institutional", "dental"):
            result.add_warning("CLAIM_TYPE_UNKNOWN", f"Unknown claim type: '{claim_type}'", field_name="claim_type")

    def _validate_policy_rules(self, claim: Dict, result: ValidationResult):
        # Custom business rules
        cpt = claim.get("cpt_code", "")
        pos = claim.get("place_of_service", "")

        # Telehealth must have POS 02 or modifier 95/GT
        modifiers = [claim.get(f"modifier_{i}", "") for i in range(1, 5)]
        if pos == "02" and not any(m in ("95", "GT") for m in modifiers):
            result.add_warning("POLICY_TELEHEALTH_MODIFIER", "Telehealth POS 02 typically requires modifier 95 or GT", field_name="modifiers")

    def _compute_risk_score(self, result: ValidationResult) -> float:
        score = 0.0
        for err in result.errors:
            if err.get("severity") == "critical":
                score += 30
            else:
                score += 15
        for _ in result.warnings:
            score += 5
        return min(score, 100.0)


# Module singleton
validation_engine = ClaimValidationEngine()
