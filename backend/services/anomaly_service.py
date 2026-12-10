import pandas as pd
from sqlalchemy import text

from backend.database import engine


def detect_anomalies():
    with engine.connect() as connection:
        result = connection.execute(
            text("SELECT * FROM tickets")
        )

        df = pd.DataFrame(
            result.fetchall(),
            columns=result.keys()
        )

    if df.empty:
        return {
            "reference_time": None,
            "long_resolution_threshold_hrs": None,
            "long_resolution_tickets": [],
            "overdue_high_priority_tickets": [],
            "total_anomalies": 0
        }

    df["created_at"] = pd.to_datetime(df["created_at"])

    # Use the latest ticket timestamp as the reference time.
    reference_time = df["created_at"].max()

    # Rule 1: Detect unusually long resolution times using IQR.
    resolved_times = df["resolution_time_hrs"].dropna()

    if not resolved_times.empty:
        q1 = resolved_times.quantile(0.25)
        q3 = resolved_times.quantile(0.75)
        iqr = q3 - q1

        threshold = q3 + (1.5 * iqr)

        long_resolution = df[
            df["resolution_time_hrs"] > threshold
        ]

        long_resolution_tickets = [
            {
                "ticket_id": row["ticket_id"],
                "resolution_time_hrs": row["resolution_time_hrs"],
                "category": row["category"],
                "priority": row["priority"]
            }
            for _, row in long_resolution.iterrows()
        ]
    else:
        threshold = None
        long_resolution_tickets = []

    # Rule 2: Find unresolved High/Critical tickets older than 24 hours.
    overdue = df[
        (df["status"].isin(["Open", "Escalated"]))
        & (df["priority"].isin(["High", "Critical"]))
        & (
            (reference_time - df["created_at"])
            > pd.Timedelta(hours=24)
        )
    ]

    overdue_tickets = [
        {
            "ticket_id": row["ticket_id"],
            "created_at": row["created_at"].strftime(
                "%Y-%m-%d %H:%M:%S"
            ),
            "priority": row["priority"],
            "status": row["status"],
            "age_hours": round(
                (reference_time - row["created_at"]).total_seconds()
                / 3600,
                2
            )
        }
        for _, row in overdue.iterrows()
    ]

    return {
        "reference_time": reference_time.strftime(
            "%Y-%m-%d %H:%M:%S"
        ),
        "long_resolution_threshold_hrs": (
            round(float(threshold), 2)
            if threshold is not None else None
        ),
        "long_resolution_tickets": long_resolution_tickets,
        "overdue_high_priority_tickets": overdue_tickets,
        "total_anomalies": (
            len(long_resolution_tickets) + len(overdue_tickets)
        )
    }
