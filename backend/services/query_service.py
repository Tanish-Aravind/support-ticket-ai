
import pandas as pd
from sqlalchemy import text

from backend.database import engine


def get_ticket_summary():
    with engine.connect() as connection:
        total = connection.execute(
            text("SELECT COUNT(*) FROM tickets")
        ).scalar()

        resolved = connection.execute(
            text("""
                SELECT COUNT(*) FROM tickets
                WHERE status = 'Resolved'
            """)
        ).scalar()

        unresolved = connection.execute(
            text("""
                SELECT COUNT(*) FROM tickets
                WHERE status IN ('Open', 'Escalated')
            """)
        ).scalar()

        average_rating = connection.execute(
            text("""
                SELECT ROUND(AVG(customer_rating), 2)
                FROM tickets
            """)
        ).scalar()

        categories = connection.execute(
            text("""
                SELECT category, COUNT(*) AS ticket_count
                FROM tickets
                GROUP BY category
                ORDER BY ticket_count DESC
            """)
        ).all()

    return {
        "total_tickets": total,
        "resolved_tickets": resolved,
        "unresolved_tickets": unresolved,
        "average_customer_rating": average_rating,
        "tickets_by_category": [
            {
                "category": row.category,
                "count": row.ticket_count
            }
            for row in categories
        ]
    }


def execute_query(classification):
    intent = classification["intent"]

    queries = {
        "count_by_status": """
            SELECT COUNT(*) FROM tickets
            WHERE status = :status
        """,

        "average_rating": """
            SELECT ROUND(AVG(customer_rating), 2)
            FROM tickets
        """,

        "tickets_by_category": """
            SELECT category, COUNT(*) AS count
            FROM tickets
            GROUP BY category
            ORDER BY count DESC
        """,

        "top_agent_resolved": """
            SELECT agent_id, COUNT(*) AS resolved_count
            FROM tickets
            WHERE status = 'Resolved'
            GROUP BY agent_id
            ORDER BY resolved_count DESC
            LIMIT 1
        """,

        "high_priority_unresolved": """
            SELECT ticket_id, priority, status, created_at
            FROM tickets
            WHERE priority IN ('High', 'Critical')
            AND status IN ('Open', 'Escalated')
            ORDER BY created_at
        """,

        "top_agent_resolved_this_month": """
            SELECT agent_id, COUNT(*) AS resolved_count
            FROM tickets
            WHERE status = 'Resolved'
            AND date(created_at) >= date(
                (SELECT MAX(created_at) FROM tickets),
                'start of month'
            )
            AND date(created_at) <= date(
                (SELECT MAX(created_at) FROM tickets)
            )
            GROUP BY agent_id
            ORDER BY resolved_count DESC
            LIMIT 1
        """,

        "critical_unresolved_over_12h": """
    SELECT ticket_id, priority, status, created_at
    FROM tickets
    WHERE priority = 'Critical'
    AND status IN ('Open', 'Escalated')
    AND datetime(created_at) <= datetime(
        (SELECT MAX(created_at) FROM tickets),
        '-12 hours'
    )
    ORDER BY created_at
        """,

        "critical_resolution_over_12h": """
    SELECT ticket_id, priority, status, created_at,
           resolution_time_hrs
    FROM tickets
    WHERE priority = 'Critical'
    AND status = 'Resolved'
    AND resolution_time_hrs > 12
    ORDER BY resolution_time_hrs DESC
        """,

        "technical_average_rating": """
            SELECT ROUND(AVG(customer_rating), 2)
            FROM tickets
            WHERE category = 'Technical'
        """
    }

    if intent == "unsupported":
        return {
            "answer": "Sorry, I cannot answer that question yet."
        }

    if intent == "resolution_anomalies_this_week":
        return get_weekly_resolution_anomalies()

    if intent not in queries:
        return {"answer": "Unsupported query."}

    with engine.connect() as connection:

        if intent == "count_by_status":
            status = classification.get("status")

            if status not in {"Open", "Resolved", "Escalated"}:
                return {"answer": "Invalid ticket status."}

            count = connection.execute(
                text(queries[intent]),
                {"status": status}
            ).scalar()

            return {
                "answer": f"There are {count} {status.lower()} tickets.",
                "count": count
            }

        result = connection.execute(text(queries[intent]))

        if intent == "average_rating":
            average = result.scalar()

            return {
                "answer": f"The average customer rating is {average} out of 5.",
                "average_rating": average
            }

        if intent == "technical_average_rating":
            average = result.scalar()

            return {
                "answer": (
                    f"The average customer rating for Technical tickets "
                    f"is {average} out of 5."
                ),
                "average_rating": average,
                "category": "Technical"
            }

        if intent == "tickets_by_category":
            rows = result.mappings().all()

            return {
                "answer": "Ticket counts by category.",
                "categories": [dict(row) for row in rows]
            }

        if intent in {
            "top_agent_resolved",
            "top_agent_resolved_this_month"
        }:
            row = result.mappings().first()

            if not row:
                return {"answer": "No resolved tickets found in this period."}

            period = (
                "in the latest dataset month"
                if intent == "top_agent_resolved_this_month"
                else "overall"
            )

            return {
                "answer": (
                    f"{row['agent_id']} resolved the most tickets "
                    f"{period}, with {row['resolved_count']} tickets."
                ),
                "agent": row["agent_id"],
                "resolved_count": row["resolved_count"],
                "period": period,
                "date_basis": (
                    "Ticket creation date, because resolved_at is unavailable."
                    if intent == "top_agent_resolved_this_month"
                    else "All available resolved tickets."
                )
            }

        if intent in {
            "high_priority_unresolved",
            "critical_unresolved_over_12h",
            "critical_resolution_over_12h"
        }:
            rows = result.mappings().all()

            if intent == "critical_unresolved_over_12h":
                message = (
                    f"Found {len(rows)} Critical tickets still unresolved "
                    f"after 12 hours."
                )
            elif intent == "critical_resolution_over_12h":
                message = (
                    f"Found {len(rows)} Critical tickets that took "
                    f"more than 12 hours to resolve."
                )
            else:
                message = (
                    f"Found {len(rows)} unresolved high-priority tickets."
                )

            return {
                "answer": message,
                "tickets": [dict(row) for row in rows],
                "count": len(rows)
            }


def get_weekly_resolution_anomalies():
    with engine.connect() as connection:
        df = pd.read_sql(
            text("""
                SELECT ticket_id, created_at, resolution_time_hrs,
                       category, priority
                FROM tickets
                WHERE status = 'Resolved'
                AND resolution_time_hrs IS NOT NULL
            """),
            connection
        )

    if df.empty:
        return {
            "answer": "No resolved tickets with resolution times found.",
            "count": 0,
            "tickets": []
        }

    df["created_at"] = pd.to_datetime(df["created_at"])
    with engine.connect() as connection:
        latest_date = pd.read_sql(
            text("SELECT MAX(created_at) AS latest_date FROM tickets"),
            connection
        ).iloc[0]["latest_date"]
    latest_date = pd.to_datetime(latest_date)
    week_start = latest_date - pd.Timedelta(days=7)

    q1 = df["resolution_time_hrs"].quantile(0.25)
    q3 = df["resolution_time_hrs"].quantile(0.75)
    threshold = q3 + 1.5 * (q3 - q1)

    anomalies = df[
        (df["resolution_time_hrs"] > threshold)
        & (df["created_at"] >= week_start)
        & (df["created_at"] <= latest_date)
    ].copy()

    anomalies["created_at"] = anomalies["created_at"].astype(str)
    tickets = anomalies.to_dict(orient="records")

    return {
        "answer": (
            f"Found {len(tickets)} resolution-time anomalies "
            f"in the latest 7 days of the dataset. "
            f"The anomaly threshold is {round(threshold, 2)} hours."
        ),
        "count": len(tickets),
        "threshold_hours": float(threshold),
        "reference_time": str(latest_date),
        "period_start": str(week_start),
        "tickets": tickets
    }
