# src/privacy.py

import re
from copy import deepcopy

# Simple regex patterns to detect phone numbers and emails
PHONE_REGEX = r"\b[6-9]\d{9}\b"
EMAIL_REGEX = r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}"

def mask_pii_text(text: str) -> str:
    """Mask phone numbers and emails inside a text string."""
    text = re.sub(PHONE_REGEX, "[PHONE_MASKED]", text)
    text = re.sub(EMAIL_REGEX, "[EMAIL_MASKED]", text)
    return text

def mask_context(context: dict) -> dict:
    """
    Return a copy of context where:
    - customer phone number is masked
    - raw user message is cleaned for PII
    """
    ctx = deepcopy(context)

    # mask customer phone if present
    if "customer" in ctx and "phone" in ctx["customer"]:
        ctx["customer"]["phone"] = "[PHONE_MASKED]"

    # mask PII in raw message
    if "raw_user_message" in ctx and isinstance(ctx["raw_user_message"], str):
        ctx["raw_user_message"] = mask_pii_text(ctx["raw_user_message"])

    return ctx
