# src/llm_client.py

import os
import json
from typing import Dict, Any, Optional

import requests
from dotenv import load_dotenv

# Load variables from .env
load_dotenv()

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")

OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
OPENROUTER_MODEL = "meta-llama/llama-3.1-8b-instruct"


def llm_available() -> bool:
    """Check if OpenRouter key is available."""
    return OPENROUTER_API_KEY is not None and OPENROUTER_API_KEY.strip() != ""


def generate_llm_reply(
    masked_context: Dict[str, Any],
    intent: str,
    rule_based_reply: str,
    faq_answer: Optional[str] = None,
) -> str:
    """
    Uses OpenRouter ONLY to rewrite the rule-based reply.
    Never invents facts.
    Falls back to rule-based reply if anything fails.
    """

    if not llm_available():
        return rule_based_reply

    try:
        context_json = json.dumps(masked_context, ensure_ascii=False, indent=2)

        faq_block = ""
        if faq_answer:
            faq_block = f"\n\nFAQ CONTEXT:\n{faq_answer}"

        prompt = f"""
You are GroundTruth's customer support assistant.

RULES (follow strictly):
- Use ONLY the information provided below.
- Do NOT add new facts.
- Do NOT guess or hallucinate.
- If information is missing, keep the original reply unchanged.

INTENT:
{intent}

STRUCTURED CONTEXT (already privacy safe):
{context_json}
{faq_block}

DRAFT REPLY (from business logic):
\"\"\"{rule_based_reply}\"\"\"

Task:
Rewrite this reply in clear, friendly language.
Do not change facts.
""".strip()

        headers = {
            "Authorization": f"Bearer {OPENROUTER_API_KEY}",
            "Content-Type": "application/json",
        }

        payload = {
            "model": OPENROUTER_MODEL,
            "messages": [
                {"role": "user", "content": prompt}
            ],
        }

        response = requests.post(
            OPENROUTER_URL,
            headers=headers,
            json=payload,
            timeout=20,
        )
        response.raise_for_status()

        data = response.json()
        choices = data.get("choices", [])

        if not choices:
            return rule_based_reply

        content = choices[0]["message"].get("content")
        if not content:
            return rule_based_reply

        return content

    except Exception:
        # Safety fallback
        return rule_based_reply
