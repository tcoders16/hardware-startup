"""Alert composer: calls OpenAI to write Gujarati/Hindi/English message,
then sends it via WhatsApp Cloud API.

WhatsApp is skipped gracefully when WHATSAPP_TOKEN or WHATSAPP_PHONE_ID is not set.
"""
from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone

import httpx
from openai import OpenAI
from sqlmodel import Session, select

from app.config import settings
from app.db import get_engine
from app.models import Anomaly

log = logging.getLogger("alert_composer")

_SYSTEM = (
    "You are a factory floor maintenance assistant for a small Gujarat plastic injection "
    "molding shop. Write WhatsApp-style alerts in the language specified. "
    "Be concise (max 3 sentences). Lead with WHAT is wrong, then WHAT to do. "
    "No greetings, no fluff. Use simple words a 50-year-old factory owner would understand. "
    "Format numbers cleanly — no extra decimals."
)

_LANGUAGES = {
    "gujarati": "Gujarati (script: ગુજરાતી)",
    "hindi": "Hindi (script: हिंदी)",
    "english": "English",
}


def _should_suppress(machine_id: str, rule_triggered: str) -> bool:
    """Suppress if the same rule fired on this machine in the last 30 minutes."""
    cutoff = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(minutes=30)
    with Session(get_engine()) as s:
        existing = s.exec(
            select(Anomaly)
            .where(Anomaly.machine_id == machine_id)
            .where(Anomaly.rule_triggered == rule_triggered)
            .where(Anomaly.timestamp >= cutoff)
        ).first()
    return existing is not None


def compose_and_send(
    anomaly: Anomaly,
    machine_name: str,
    language: str = "gujarati",
) -> str | None:
    """Generate alert message and optionally send via WhatsApp. Returns message text."""
    if not settings.openai_api_key:
        log.warning("OPENAI_API_KEY not set — skipping alert composition")
        return None

    lang_label = _LANGUAGES.get(language, _LANGUAGES["gujarati"])

    client = OpenAI(api_key=settings.openai_api_key)

    eta_str = (
        "now (already failed)"
        if anomaly.time_to_failure_hours == 0
        else f"in approximately {anomaly.time_to_failure_hours} hours"
        if anomaly.time_to_failure_hours
        else "soon"
    )

    user_msg = (
        f"Machine: {machine_name}\n"
        f"Detected problem: {anomaly.reason}\n"
        f"Failure mode: {anomaly.failure_mode or 'unspecified'}\n"
        f"Estimated time to failure: {eta_str}\n"
        f"Estimated savings if owner acts now: ₹{anomaly.estimated_savings_inr:,}\n"
        f"Recommended action (canonical): {anomaly.recommended_action or 'inspect machine'}\n"
        f"Severity: {anomaly.severity}\n"
        f"Language to reply in: {lang_label}\n\n"
        "Write a WhatsApp alert that:\n"
        "1. States the problem in one short sentence\n"
        "2. Says when it will fail (the ETA)\n"
        "3. Tells the owner the specific action to take\n"
        "4. Optionally mentions the rupees saved if relevant\n"
        "Max 3 sentences. No greetings. Plain numbers (no decimals)."
    )

    try:
        response = client.chat.completions.create(
            model=settings.openai_model,
            max_tokens=200,
            messages=[
                {"role": "system", "content": _SYSTEM},
                {"role": "user", "content": user_msg},
            ],
        )
        message_text = (response.choices[0].message.content or "").strip()
    except Exception as e:
        log.error("OpenAI API error: %s", e)
        return None

    log.info("Alert composed [%s]: %s", language, message_text)

    _send_whatsapp(message_text)
    return message_text


def _send_whatsapp(text: str) -> None:
    if not settings.whatsapp_token or not settings.whatsapp_phone_id or not settings.owner_whatsapp_number:
        log.info("WhatsApp credentials not configured — alert logged only")
        return

    url = f"https://graph.facebook.com/v19.0/{settings.whatsapp_phone_id}/messages"
    payload = {
        "messaging_product": "whatsapp",
        "to": settings.owner_whatsapp_number,
        "type": "text",
        "text": {"body": text},
    }
    headers = {
        "Authorization": f"Bearer {settings.whatsapp_token}",
        "Content-Type": "application/json",
    }
    try:
        r = httpx.post(url, json=payload, headers=headers, timeout=10.0)
        r.raise_for_status()
        log.info("WhatsApp message sent to %s", settings.owner_whatsapp_number)
    except Exception as e:
        log.error("WhatsApp send failed: %s", e)
