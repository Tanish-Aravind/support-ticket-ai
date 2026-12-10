
import pytest

from backend.services.query_service import (
    get_ticket_summary,
    execute_query
)


def test_ticket_summary():
    summary = get_ticket_summary()

    assert summary["total_tickets"] == 500
    assert summary["resolved_tickets"] == 327
    assert summary["unresolved_tickets"] == 173


def test_open_ticket_count():
    result = execute_query({
        "intent": "count_by_status",
        "status": "Open"
    })

    assert result["count"] == 111


def test_critical_unresolved_over_12_hours():
    result = execute_query({
        "intent": "critical_unresolved_over_12h"
    })

    assert result["count"] == 31


def test_critical_resolution_over_12_hours():
    result = execute_query({
        "intent": "critical_resolution_over_12h"
    })

    assert result["count"] == 3


def test_technical_average_rating():
    result = execute_query({
        "intent": "technical_average_rating"
    })

    assert result["average_rating"] == 3.74


def test_resolution_anomalies():
    result = execute_query({
        "intent": "resolution_anomalies_this_week"
    })

    assert result["count"] == 6
    assert result["threshold_hours"] == pytest.approx(48.15)
