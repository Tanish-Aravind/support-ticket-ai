
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from backend.services.query_service import get_ticket_summary
from backend.services.anomaly_service import detect_anomalies
from backend.services.natural_query_service import answer_question
from backend.services.llm_service import LLMServiceError

app = FastAPI(
    title="Support Ticket AI",
    description="AI-powered support ticket analysis API",
    version="1.0.0"
)


class QueryRequest(BaseModel):
    question: str = Field(min_length=3, max_length=500)


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "message": "Support Ticket AI API is running"
    }


@app.get("/summary")
def ticket_summary():
    return get_ticket_summary()


@app.get("/anomalies")
def ticket_anomalies():
    return detect_anomalies()


@app.post("/query")
def natural_language_query(request: QueryRequest):
    try:
        return answer_question(request.question)
    except LLMServiceError as exc:
        raise HTTPException(
            status_code=503,
            detail=str(exc)
        )
