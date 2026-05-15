"""Mixpanel telemetry integration."""
import logging
from typing import Dict, Any, Optional

from app.core.config import settings

logger = logging.getLogger(__name__)

_mp = None


def _get_client():
    global _mp
    if _mp is None and settings.MIXPANEL_TOKEN:
        try:
            from mixpanel import Mixpanel
            _mp = Mixpanel(settings.MIXPANEL_TOKEN)
        except ImportError:
            logger.warning("Mixpanel package not installed")
    return _mp


def track_event(
    event_name: str,
    user_id: Optional[str] = None,
    properties: Optional[Dict[str, Any]] = None,
):
    """Track an analytics event."""
    client = _get_client()
    if client is None:
        return
    try:
        client.track(user_id or "system", event_name, properties or {})
    except Exception as e:
        logger.warning(f"Telemetry tracking failed: {e}")


def track_prediction(claim_id: str, outcome: str, confidence: float, latency_ms: int):
    track_event("prediction_made", properties={
        "claim_id": claim_id,
        "outcome": outcome,
        "confidence": confidence,
        "latency_ms": latency_ms,
    })


def track_edi_parse(total_claims: int, errors: int):
    track_event("edi_parsed", properties={
        "total_claims": total_claims,
        "errors": errors,
    })


def track_login(user_id: str, email: str):
    track_event("user_login", user_id=user_id, properties={"email": email})
