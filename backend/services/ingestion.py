
from pathlib import Path

import pandas as pd

from backend.database import engine

PROJECT_ROOT = Path(__file__).resolve().parents[2]
CSV_PATH = PROJECT_ROOT / "data" / "support_tickets.csv"

REQUIRED_COLUMNS = [
    "ticket_id",
    "created_at",
    "category",
    "priority",
    "status",
    "response_time_hrs",
    "resolution_time_hrs",
    "agent_id",
    "customer_rating",
    "issue_summary",
]


def ingest_data():
    if not CSV_PATH.exists():
        raise FileNotFoundError(
            f"Dataset not found: {CSV_PATH}"
        )

    df = pd.read_csv(CSV_PATH)

    missing_columns = set(REQUIRED_COLUMNS) - set(df.columns)

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}"
        )

    df = df[REQUIRED_COLUMNS].copy()

    if df["ticket_id"].isnull().any():
        raise ValueError("Ticket IDs cannot be null.")

    if df["ticket_id"].duplicated().any():
        raise ValueError("Duplicate ticket IDs found.")

    df["created_at"] = pd.to_datetime(
        df["created_at"],
        errors="raise"
    )

    numeric_columns = [
        "response_time_hrs",
        "resolution_time_hrs",
        "customer_rating",
    ]

    for column in numeric_columns:
        df[column] = pd.to_numeric(
            df[column],
            errors="raise"
        )

    if (df["response_time_hrs"] < 0).any():
        raise ValueError("Negative response times found.")

    if (df["resolution_time_hrs"].dropna() < 0).any():
        raise ValueError("Negative resolution times found.")

    if not df["customer_rating"].dropna().between(1, 5).all():
        raise ValueError("Customer ratings must be between 1 and 5.")

    # Store dates in a consistent format for SQLite.
    df["created_at"] = df["created_at"].dt.strftime(
        "%Y-%m-%d %H:%M:%S"
    )

    # Replace the existing table on each fresh ingestion.
    df.to_sql(
        name="tickets",
        con=engine,
        if_exists="replace",
        index=False
    )

    return {
        "total_records": len(df),
        "inserted_records": len(df),
        "missing_resolution_times": int(
            df["resolution_time_hrs"].isnull().sum()
        ),
        "missing_customer_ratings": int(
            df["customer_rating"].isnull().sum()
        ),
        "database": str(engine.url.database),
    }
