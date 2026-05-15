"""EDI 837 parsing endpoints."""
import logging
from typing import List

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from pydantic import BaseModel

from app.db.models.user import User
from app.core.security import require_permission
from app.services.edi_parser import edi_parser

logger = logging.getLogger(__name__)
router = APIRouter()


class EDIParseRequest(BaseModel):
    raw_edi: str


class EDIParseResponse(BaseModel):
    claims: list
    total_parsed: int
    errors: list
    warnings: list


@router.post("/parse", response_model=EDIParseResponse)
async def parse_edi(
    req: EDIParseRequest,
    current_user: User = Depends(require_permission("write:claims")),
):
    """Parse raw EDI 837 string into structured claims."""
    try:
        claims = edi_parser.parse(req.raw_edi)
        all_errors = []
        all_warnings = []
        claim_dicts = []

        for c in claims:
            d = c.to_dict()
            all_errors.extend(d.pop("parse_errors", []))
            all_warnings.extend(d.pop("parse_warnings", []))
            claim_dicts.append(d)

        return EDIParseResponse(
            claims=claim_dicts,
            total_parsed=len(claims),
            errors=all_errors,
            warnings=all_warnings,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"EDI parsing failed: {e}")
        raise HTTPException(status_code=500, detail="EDI parsing failed")


@router.post("/parse/file", response_model=EDIParseResponse)
async def parse_edi_file(
    file: UploadFile = File(...),
    current_user: User = Depends(require_permission("write:claims")),
):
    """Parse an uploaded EDI 837 file."""
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")

    content = await file.read()
    try:
        raw_edi = content.decode("utf-8")
    except UnicodeDecodeError:
        raw_edi = content.decode("latin-1")

    try:
        claims = edi_parser.parse(raw_edi)
        all_errors = []
        all_warnings = []
        claim_dicts = []

        for c in claims:
            d = c.to_dict()
            all_errors.extend(d.pop("parse_errors", []))
            all_warnings.extend(d.pop("parse_warnings", []))
            claim_dicts.append(d)

        return EDIParseResponse(
            claims=claim_dicts,
            total_parsed=len(claims),
            errors=all_errors,
            warnings=all_warnings,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/parse/batch", response_model=EDIParseResponse)
async def parse_edi_batch(
    files: List[UploadFile] = File(...),
    current_user: User = Depends(require_permission("write:claims")),
):
    """Parse multiple EDI 837 files."""
    all_edi = []
    for file in files:
        content = await file.read()
        try:
            all_edi.append(content.decode("utf-8"))
        except UnicodeDecodeError:
            all_edi.append(content.decode("latin-1"))

    claims = edi_parser.parse_batch(all_edi)
    all_errors = []
    all_warnings = []
    claim_dicts = []

    for c in claims:
        d = c.to_dict()
        all_errors.extend(d.pop("parse_errors", []))
        all_warnings.extend(d.pop("parse_warnings", []))
        claim_dicts.append(d)

    return EDIParseResponse(
        claims=claim_dicts,
        total_parsed=len(claims),
        errors=all_errors,
        warnings=all_warnings,
    )
