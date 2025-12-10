# src/rules.py

import re
import difflib


def _normalize(message: str) -> str:
    """Lowercase + remove extra punctuation/whitespace."""
    msg = message.lower()
    # keep only letters, numbers, spaces
    msg = re.sub(r"[^a-z0-9\s]", " ", msg)
    msg = re.sub(r"\s+", " ", msg).strip()
    return msg


def _phrase_or_word_match(
    msg: str,
    tokens: set[str],
    phrases: list[str],
    words: set[str],
    fuzzy: bool = True,
    threshold: float = 0.82,
) -> bool:
    """
    Returns True if:
    - any phrase is a substring of msg, OR
    - any word appears in tokens, OR
    - (optionally) msg is fuzzily close to any phrase (for short typos)
    """
    # direct phrase match
    for ph in phrases:
        if ph in msg:
            return True

    # single word match
    if tokens & words:
        return True

    # fuzzy phrase match (helps with small spelling mistakes)
    if fuzzy:
        for ph in phrases:
            if difflib.SequenceMatcher(None, ph, msg).ratio() >= threshold:
                return True

    return False


def detect_intent(message: str) -> str:
    """
    More tolerant intent detection:
    - ignores case
    - accepts single words (order, coffee, shoes)
    - accepts short phrases (last order, open now)
    - has some fuzzy tolerance for small typos
    """
    if not message:
        return "unknown"

    msg = _normalize(message)
    tokens = set(msg.split())

    # 1) "I'm cold" personalization  (we want this BEFORE inventory/order)
    cold_phrases = [
        "i am cold",
        "im cold",
        "i m cold",
        "i'm cold",
        "feeling cold",
        "very cold",
        "so cold",
        "it is cold",
        "its cold",
        "it s cold",
        "feels cold",
        "feeling chilly",
    ]
    cold_words = {"chilly", "freezing", "shivering"}
    if _phrase_or_word_match(msg, tokens, cold_phrases, cold_words, fuzzy=True):
        return "i_am_cold"

    # 2) Store hours / open–close
    store_phrases = [
        "open now",
        "store open",
        "store closed",
        "closing time",
        "opening time",
        "store timing",
        "store timings",
        "what time do you open",
        "what time do you close",
        "when do you open",
        "when do you close",
        "open today",
        "close today",
        "opening hours",
        "closing hours",
    ]
    store_words = {
        "open",
        "closed",
        "closing",
        "opening",
        "timing",
        "timings",
        "hours",
        "hour",
        "time",
        "today",
    }
    if _phrase_or_word_match(msg, tokens, store_phrases, store_words, fuzzy=True):
        return "store_hours"

    # 3) Inventory / availability (coffee, hot cocoa, shoes, size, stock, etc.)
    inventory_phrases = [
        "in stock",
        "out of stock",
        "do you have",
        "have this",
        "is this available",
        "is it available",
        "any stock",
        "what do you have",
        "do you serve",
        "do you sell",
    ]
    inventory_words = {
        "stock",
        "available",
        "availability",
        "size",
        "sizes",
        "coffee",
        "latte",
        "espresso",
        "cappuccino",
        "mocha",
        "cocoa",
        "chocolate",
        "drink",
        "drinks",
        "beverage",
        "beverages",
        "hot",
        "cold",
        "shoe",
        "shoes",
        "sneaker",
        "sneakers",
    }
    if _phrase_or_word_match(msg, tokens, inventory_phrases, inventory_words, fuzzy=True):
        return "inventory_check"

    # 4) Order status / tracking (order, last order, delivery)
    order_phrases = [
        "where is my order",
        "track my order",
        "track order",
        "order status",
        "delivery status",
        "last order",
        "my last order",
        "your last order",
        "order update",
        "order delivery",
        "order details",
        "update my order",
    ]
    order_words = {
        "order",
        "orders",
        "delivery",
        "delivered",
        "tracking",
        "track",
        "status",
        "eta",
        "parcel",
        "package",
    }
    if _phrase_or_word_match(msg, tokens, order_phrases, order_words, fuzzy=True):
        return "order_status"

    # 5) Fallback: chitchat / FAQ (RAG will still try to answer policies)
    return "chitchat"
