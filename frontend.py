import streamlit as st
import requests

API_URL = "http://127.0.0.1:8000"

st.set_page_config(
    page_title="Support Ticket AI",
    page_icon="🎫",
    layout="wide"
)

st.title("🎫 Support Ticket AI")
st.caption("AI-powered customer support analytics")

# Fetch summary
try:
    response = requests.get(f"{API_URL}/summary", timeout=10)
    response.raise_for_status()
    summary = response.json()

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total Tickets", summary["total_tickets"])
    col2.metric("Resolved", summary["resolved_tickets"])
    col3.metric("Unresolved", summary["unresolved_tickets"])
    col4.metric(
        "Average Rating",
        f'{summary["average_customer_rating"]}/5'
    )

    st.divider()

    st.subheader("Tickets by Category")
    st.bar_chart(
        {
            item["category"]: item["count"]
            for item in summary["tickets_by_category"]
        }
    )

except requests.RequestException as error:
    st.error(f"Could not connect to backend: {error}")

st.divider()

# Natural language query
st.subheader("🤖 Ask Your Support Data")

question = st.text_input(
    "Enter your question",
    placeholder="How many tickets are currently open?"
)

if st.button("Ask AI"):
    if question.strip():
        try:
            response = requests.post(
                f"{API_URL}/query",
                json={"question": question},
                timeout=60
            )

            response.raise_for_status()
            result = response.json()

            st.success(result["result"]["answer"])
            st.json(result["result"])

        except requests.RequestException as error:
            st.error(f"Query failed: {error}")

st.divider()

# Anomaly detection
st.subheader("🚨 Anomaly Detection")

if st.button("Detect Anomalies"):
    try:
        response = requests.get(
            f"{API_URL}/anomalies",
            timeout=30
        )

        response.raise_for_status()
        anomalies = response.json()

        st.write(
            "Reference time:",
            anomalies["reference_time"]
        )

        col1, col2 = st.columns(2)

        col1.metric(
            "Long Resolution Tickets",
            len(anomalies["long_resolution_tickets"])
        )

        col2.metric(
            "Overdue High-Priority Tickets",
            len(anomalies["overdue_high_priority_tickets"])
        )

        st.write("Long resolution tickets")
        st.dataframe(
            anomalies["long_resolution_tickets"],
            use_container_width=True
        )

        st.write("Overdue high-priority tickets")
        st.dataframe(
            anomalies["overdue_high_priority_tickets"],
            use_container_width=True
        )

    except requests.RequestException as error:
        st.error(f"Anomaly detection failed: {error}")
