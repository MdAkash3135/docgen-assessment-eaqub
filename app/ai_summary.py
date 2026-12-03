"""Generate a short AI summary of an application using OpenAI."""

import os


def generate_summary(context: dict) -> str:
    """Generate a short summary paragraph from applicant data.

    Uses OpenAI if OPENAI_API_KEY is set, otherwise returns a fallback.
    """
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        return _fallback_summary(context)

    try:
        from openai import OpenAI
        client = OpenAI(api_key=api_key)

        items_text = ", ".join(
            f"{item['description']} ({item.get('amount_display', item.get('amount', ''))})"
            for item in context.get("items", [])
        )

        prompt = (
            f"Write a brief 2-3 sentence professional summary for an application document. "
            f"Applicant: {context.get('applicant_name', 'Unknown')}. "
            f"Date: {context.get('application_date', 'N/A')}. "
            f"Items: {items_text}. "
            f"Total: {context.get('total_display', 'N/A')}. "
            f"Priority: {'Yes' if context.get('is_priority') else 'No'}. "
            f"Keep it formal and concise."
        )

        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=150,
            temperature=0.7,
        )
        return response.choices[0].message.content.strip()

    except Exception:
        return _fallback_summary(context)


def _fallback_summary(context: dict) -> str:
    """Simple fallback when no AI API key is available."""
    name = context.get("applicant_name", "The applicant")
    date = context.get("application_date", "N/A")
    total = context.get("total_display", "N/A")
    count = context.get("item_count", 0)
    priority = "priority " if context.get("is_priority") else ""

    return (
        f"This {priority}application was submitted by {name} on {date}, "
        f"comprising {count} fee item(s) with a total amount of {total}."
    )
