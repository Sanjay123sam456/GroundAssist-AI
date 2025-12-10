import streamlit as st

from src.context_builder import build_context, check_inventory_for_message
from src.privacy import mask_context
from src.rules import detect_intent
from src.rag import retrieve_relevant_faq
from src.llm_client import generate_llm_reply  # 🆕


# ---- Page config ----
st.set_page_config(page_title="GroundTruth Support Bot", page_icon="🤖")

st.title("🤖 GroundTruth Hyper-Personalized Support Bot")
st.write(
    "Ask about store timings, product availability, your last order, company policies "
    "(returns, payments, delivery, pets), or say **'I am cold'** for a personalized suggestion."
)

# For demo: fixed customer & location
DEMO_CUSTOMER_ID = 1
DEMO_USER_LAT = 28.494
DEMO_USER_LON = 77.088

# ---- Session state for chat history ----
if "history" not in st.session_state:
    st.session_state.history = []  # list of (role, message)


def add_message(role: str, message: str):
    st.session_state.history.append((role, message))


# ---- Display chat history from previous turns ----
for role, msg in st.session_state.history:
    with st.chat_message(role):
        st.markdown(msg)


# ---- Chat input ----
user_message = st.chat_input("Type your message here...")


if user_message:
    # 1) Show the new user's message immediately
    with st.chat_message("user"):
        st.markdown(user_message)

    # 2) Save it to history
    add_message("user", user_message)

    # 3) Build full context from CSV data
    ctx = build_context(
        user_message,
        DEMO_CUSTOMER_ID,
        DEMO_USER_LAT,
        DEMO_USER_LON,
    )

    # 4) Detect intent
    intent = detect_intent(user_message)

    # 5) Prepare safe version of context (privacy masking)
    safe_ctx = mask_context(ctx)

    store = safe_ctx["nearest_store"]
    rule_reply = ""   # deterministic reply from our business logic
    faq_answer = ""   # optional FAQ snippet for RAG/LLM

    # 6) Rule-based responses (facts only, no LLM decisions)

    if intent == "store_hours":
        status = "open" if safe_ctx["store_open_now"] else "closed"
        rule_reply = (
            f"**{store['name']}** is currently **{status}**.\n\n"
            f"It opens at **{store['open_hour']}:00** and closes at **{store['close_hour']}:00**."
        )

    elif intent == "order_status":
        last_order = safe_ctx["last_order"]
        if last_order:
            rule_reply = (
                f"Your last order **#{last_order['order_id']}** from store ID "
                f"**{last_order['store_id']}** is currently **{last_order['status']}**."
            )
        else:
            rule_reply = "I couldn't find any recent orders linked to your profile."

    elif intent == "i_am_cold":
        distance_km = round(store.get("distance_km", 0.0), 2)
        rule_reply = (
            f"I see you're near **{store['name']}** (~**{distance_km} km** away).\n\n"
            "You mentioned you're cold — you can come inside and warm up. "
            "We have a **Hot Cocoa** available for you today. ☕"
        )

    elif intent == "inventory_check":
        store_id = int(store["store_id"])
        inv_result = check_inventory_for_message(store_id, user_message)

        prod = inv_result["product"]
        size = inv_result["size"]
        available = inv_result["available"]
        reason = inv_result["reason"]

        if prod is None:
            # no specific product detected
            if available:
                rule_reply = (
                    f"I couldn't detect a specific product in your message, "
                    f"but **{store['name']}** currently has some items in stock.\n\n"
                    "_(Demo mode: I would list them here in a real system.)_"
                )
            else:
                rule_reply = (
                    f"I couldn't detect a specific product in your message, "
                    f"and I couldn't find any in-stock items for **{store['name']}** right now."
                )
        else:
            # we did detect a product
            size_text = f" (size {size})" if size is not None else ""
            if available:
                rule_reply = (
                    f"Yes, **{prod}{size_text}** is currently **in stock** at **{store['name']}**. ✅\n\n"
                    f"(_Reason: {reason}_)"
                )
            else:
                rule_reply = (
                    f"Unfortunately, **{prod}{size_text}** is **not in stock** at **{store['name']}** right now. ❌\n\n"
                    f"(_Reason: {reason}_)"
                )

    else:  # chitchat OR FAQ / policy questions
        faq_answer = retrieve_relevant_faq(user_message)

        if faq_answer:
            rule_reply = (
                "Here's what I found in our company policy:\n\n"
                f"{faq_answer}"
            )
        else:
            rule_reply = (
                "I'm your GroundTruth support assistant.\n\n"
                "You can ask me about:\n"
                "- Store opening/closing times\n"
                "- Product availability (e.g., size 10 shoes, Hot Cocoa)\n"
                "- Your last order status\n"
                "- Company policies (returns, payments, delivery, pets)\n"
                "- Or say **'I am cold'** for a personalized suggestion."
            )
    # 7) First: display the safe rule-based reply immediately so user gets instant feedback
    add_message("assistant", rule_reply)
    with st.chat_message("assistant"):
        st.markdown(rule_reply)

    # 8) Now call the LLM to polish the reply in background-ish manner:
    #     we will show a temporary "thinking..." placeholder and then replace it with final text.
    # Create a placeholder container for the assistant message
    placeholder = st.empty()
    with placeholder.container():
        with st.chat_message("assistant"):
            st.markdown("_Thinking..._")  # lightweight indicator

    # Call LLM (this may take time). If it fails, we will keep the original rule_reply.
    final_reply = generate_llm_reply(
        masked_context=safe_ctx,
        intent=intent,
        rule_based_reply=rule_reply,
        faq_answer=faq_answer or None,
    )

    # Replace the placeholder with the final reply
    placeholder.empty()  # remove "Thinking..."
    add_message("assistant", final_reply)
    with st.chat_message("assistant"):
        st.markdown(final_reply)

