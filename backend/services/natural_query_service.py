from backend.services.llm_service import classify_question
from backend.services.query_service import execute_query


def answer_question(question: str):
    classification = classify_question(question)

    result = execute_query(classification)

    return {
        "question": question,
        "intent": classification["intent"],
        "result": result
    }
