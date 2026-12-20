def classify(text: str) -> tuple[str, str]:
    text = text.lower()
    if any(w in text for w in ("refund", "charged", "invoice", "payment")):
        category = "billing"
    elif any(w in text for w in ("error", "crash", "bug", "not working")):
        category = "technical"
    else:
        category = "general"

    urgent = any(w in text for w in ("urgent", "asap", "immediately"))
    return category, "high" if urgent else "medium"