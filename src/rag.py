# src/rag.py

import os

FAQ_PATH = os.path.join("knowledge", "faq.txt")

def load_faq():
    """Load FAQ text as a single string."""
    with open(FAQ_PATH, "r", encoding="utf-8") as f:
        return f.read()

FAQ_TEXT = load_faq()


def retrieve_relevant_faq(user_message: str) -> str:
    """
    Very simple RAG retrieval:
    - Check user message for keywords
    - Return the matching paragraph from FAQ
    """
    msg = user_message.lower()

    # Return Policy
    if "return" in msg or "refund" in msg:
        return _extract_section("Return Policy")

    # Payment Methods
    if "payment" in msg or "upi" in msg or "credit" in msg or "cash" in msg:
        return _extract_section("Payment Methods")

    # Delivery
    if "delivery" in msg or "deliver" in msg or "time" in msg:
        return _extract_section("Delivery")

    # Loyalty
    if "loyalty" in msg or "points" in msg:
        return _extract_section("Loyalty Program")

    # Store Rules
    if "smoking" in msg or "pets" in msg or "allowed" in msg:
        return _extract_section("Store Rules")

    return ""  # no match


def _extract_section(header: str) -> str:
    """
    Extracts the paragraph for a given FAQ section header.
    Example header: "Payment Methods"
    """
    lines = FAQ_TEXT.split("\n")
    result = []
    capture = False

    for line in lines:
        if line.strip().startswith(header):
            capture = True
            continue

        if capture:
            if line.strip() == "":
                break
            result.append(line.strip())

    return "\n".join(result)
