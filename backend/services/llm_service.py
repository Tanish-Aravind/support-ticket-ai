
import json
import os

from groq import Groq
from backend.config import GROQ_API_KEY


class LLMServiceError(Exception):
    pass


MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")

client = Groq(api_key=GROQ_API_KEY)

SYSTEM_PROMPT = """
You are an intent classifier for a customer support ticket analytics system.

Classify the user's question into exactly one of these intents:

1. count_by_status
2. average_rating
3. tickets_by_category
4. top_agent_resolved
5. high_priority_unresolved
6. top_agent_resolved_this_month
7. critical_unresolved_over_12h
8. technical_average_rating
9. resolution_anomalies_this_week
10. unsupported
11. critical_resolution_over_12h

Return ONLY valid JSON in this format:

{
    "intent": "intent_name",
    "status": null
}

Rules:

- Questions asking how many Open, Resolved or Escalated
  tickets exist use count_by_status.
- Questions about average customer rating overall use average_rating.
- Questions about average rating specifically for Technical
  tickets use technical_average_rating.
- Questions about ticket categories use tickets_by_category.
- Questions about the agent who resolved the most tickets
  overall use top_agent_resolved.
- Questions about the agent who resolved the most tickets
  this month use top_agent_resolved_this_month.
- Questions about unresolved Critical tickets older than
  12 hours use critical_unresolved_over_12h.
- Questions asking for Critical tickets NOT resolved within
  12 hours use critical_unresolved_over_12h.
- Questions asking for Critical tickets that TOOK more than
  12 hours to resolve use critical_resolution_over_12h.
- Questions about high or critical unresolved tickets use
  high_priority_unresolved.
- Questions about resolution-time anomalies this week use
  resolution_anomalies_this_week.
- If the question does not match these intents, use unsupported.

For count_by_status, identify the status as Open, Resolved
or Escalated.

Never invent an intent.
"""

ALLOWED_INTENTS = {
    "count_by_status",
    "average_rating",
    "tickets_by_category",
    "top_agent_resolved",
    "high_priority_unresolved",
    "top_agent_resolved_this_month",
    "critical_unresolved_over_12h",
    "critical_resolution_over_12h",
    "technical_average_rating",
    "resolution_anomalies_this_week",
    "unsupported"
}


def classify_question(question: str):
    try:
        response = client.chat.completions.create(
            model=MODEL,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": question}
            ],
            response_format={"type": "json_object"},
            max_completion_tokens=200
        )
    except Exception as exc:
        raise LLMServiceError(
            "The AI service is temporarily unavailable. Please try again."
        ) from exc

    content = response.choices[0].message.content

    try:
        result = json.loads(content)
    except (json.JSONDecodeError, TypeError):
        raise ValueError("The AI returned an invalid response.")

    if result.get("intent") not in ALLOWED_INTENTS:
        raise ValueError("The AI returned an unknown intent.")

    if result["intent"] == "count_by_status":
        if result.get("status") not in {
            "Open", "Resolved", "Escalated"
        }:
            raise ValueError("The AI returned an invalid status.")

    return result
