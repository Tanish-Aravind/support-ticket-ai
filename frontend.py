from pathlib import Path

import pandas as pd
import plotly.express as px
import requests
import streamlit as st


API_URL = "http://127.0.0.1:8000"
DATA_PATH = Path(__file__).resolve().parent / "data" / "support_tickets.csv"
NAV_ITEMS = ["Overview", "Tickets", "AI Assistant", "Anomalies"]
SUGGESTED_QUESTIONS = [
    "How many tickets are currently open?",
    "Which category has the most tickets?",
    "How many critical tickets are unresolved for more than 12 hours?",
    "Which agent resolved the most tickets?",
]

st.set_page_config(
    page_title="Support Ticket AI",
    page_icon="▣",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
    <style>
    .stApp {
        background: #0B0F14;
        color: #F1F5F9;
        font-family: "Trebuchet MS", "Segoe UI", sans-serif;
        font-weight: 500;
    }
    .block-container {
        max-width: 1500px;
        padding-top: 2.5rem;
        padding-bottom: 2rem;
    }
    h1, h2, h3 {
        color: #F1F5F9;
        letter-spacing: -0.02em;
        font-weight: 700;
    }
    p, label { color: #A8B5C8; font-weight: 500; }
    .stButton button, .stFormSubmitButton button {
        border-radius: 14px;
        min-height: 2.65rem;
        border: 1px solid #344258;
        background: #202A38;
        color: #E6EDF7;
        font-weight: 650;
    }
    .stButton button:hover, .stFormSubmitButton button:hover {
        border-color: #648CFF;
        color: #FFFFFF;
    }
    .stTextInput input, .stTextArea textarea, .stSelectbox div,
    .stMultiSelect div {
        background-color: #171F2B;
        color: #F1F5F9;
        border-radius: 13px;
        font-weight: 550;
    }
    input, textarea, button { font-family: inherit; }
    hr { border-color: #273244; }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data(show_spinner=False)
def load_tickets():
    """Load the existing dataset for ticket browsing and dataset freshness."""
    return pd.read_csv(DATA_PATH, parse_dates=["created_at"])


def get_json(path, *, timeout=10):
    response = requests.get(f"{API_URL}{path}", timeout=timeout)
    response.raise_for_status()
    return response.json()


def post_json(path, payload, *, timeout=60):
    response = requests.post(
        f"{API_URL}{path}", json=payload, timeout=timeout
    )
    response.raise_for_status()
    return response.json()


def render_header():
    brand, connection = st.columns([7, 2], vertical_alignment="center")
    with brand:
        st.markdown("### ▣ &nbsp; Support Ticket AI")
    with connection:
        if st.session_state.get("api_connected", False):
            st.markdown("🟢 &nbsp; **API connected**")
        else:
            st.markdown("🔴 &nbsp; **API unavailable**")
    st.divider()
    with st.sidebar:
        st.markdown("### Support Ticket AI")
        current_page = st.radio("Go to", NAV_ITEMS, key="active_page")
    return current_page


def render_kpis(summary, tickets):
    open_count = int((tickets["status"] == "Open").sum())
    metrics = st.columns(4)
    values = [
        ("Total Tickets", summary["total_tickets"]),
        ("Resolved", summary["resolved_tickets"]),
        ("Open", open_count),
        ("Average Rating", f'{summary["average_customer_rating"]} / 5'),
    ]
    for column, (label, value) in zip(metrics, values):
        with column:
            with st.container(border=True):
                st.metric(label, value)


def render_category_chart(summary):
    categories = pd.DataFrame(summary["tickets_by_category"])
    if categories.empty:
        st.info("No ticket category data is available.")
        return
    categories = categories.set_index("category").reindex(
        ["General", "Billing", "Technical"]
    ).dropna().reset_index()
    chart = px.bar(
        categories,
        x="count",
        y="category",
        orientation="h",
        text="count",
        color="category",
        color_discrete_map={
            "General": "#648CFF",
            "Billing": "#35C9B1",
            "Technical": "#8B9BB4",
        },
    )
    chart.update_traces(
        textposition="outside",
        cliponaxis=False,
        marker_line_width=0,
    )
    chart.update_layout(
        height=245,
        margin=dict(l=0, r=28, t=8, b=0),
        showlegend=False,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#CBD5E1", family="sans-serif"),
        xaxis=dict(showgrid=False, showticklabels=False, title=None, zeroline=False),
        yaxis=dict(title=None, autorange="reversed", tickfont=dict(size=13)),
    )
    st.plotly_chart(chart, width="stretch", config={"displayModeBar": False})


def query_assistant(question):
    if not question.strip():
        return
    st.session_state.chat_history.append({"role": "user", "content": question})
    try:
        with st.spinner("Checking your support data…"):
            payload = post_json("/query", {"question": question})
        result = payload.get("result", {})
        answer = result.get("answer", "I could not find an answer for that question.")
        st.session_state.chat_history.append(
            {"role": "assistant", "content": answer, "details": result}
        )
    except requests.RequestException as error:
        st.session_state.chat_history.append({
            "role": "assistant",
            "content": f"I couldn't reach the AI service. Please try again. ({error})",
        })


def render_chatbot(*, compact=False):
    st.subheader("✳ AI Support Assistant" if compact else "AI Support Assistant")
    st.caption("Ask questions about your support tickets.")

    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []

    with st.container(height=310 if compact else 460, border=False):
        if not st.session_state.chat_history:
            with st.chat_message("assistant"):
                st.write("Hi! Ask me about ticket volume, categories, priority, or team performance.")
        for index, message in enumerate(st.session_state.chat_history):
            with st.chat_message(message["role"]):
                st.write(message["content"])
                if message.get("details") and message["details"].get("tickets"):
                    with st.expander("View matching tickets"):
                        st.dataframe(
                            pd.DataFrame(message["details"]["tickets"]),
                            width="stretch",
                            hide_index=True,
                        )

    if not st.session_state.chat_history:
        st.caption("Suggested questions")
        for row in range(2):
            suggestion_cols = st.columns(2)
            for offset in range(2):
                question = SUGGESTED_QUESTIONS[row * 2 + offset]
                if suggestion_cols[offset].button(
                    question,
                    key=f"suggestion_{row}_{offset}_{'compact' if compact else 'full'}",
                    width="stretch",
                ):
                    query_assistant(question)
                    st.rerun()

    with st.form(f"assistant_form_{'compact' if compact else 'full'}", clear_on_submit=True):
        input_col, send_col = st.columns([5, 1])
        with input_col:
            question = st.text_input(
                "Ask a question",
                placeholder="Ask a question…",
                label_visibility="collapsed",
                key=f"assistant_input_{'compact' if compact else 'full'}",
            )
        with send_col:
            submitted = st.form_submit_button("Send", width="stretch")
        if submitted and question.strip():
            query_assistant(question)
            st.rerun()


def render_anomaly_results(anomalies):
    long_resolution = anomalies.get("long_resolution_tickets", [])
    overdue = anomalies.get("overdue_high_priority_tickets", [])
    metric_cols = st.columns(2)
    metric_cols[0].metric("Long Resolution Tickets", len(long_resolution))
    metric_cols[1].metric("Overdue High-Priority Tickets", len(overdue))
    st.caption(
        f'Reference time: {anomalies.get("reference_time") or "Unavailable"}  ·  '
        f'Threshold: {anomalies.get("long_resolution_threshold_hrs", "N/A")} hours'
    )

    table_left, table_right = st.columns(2)
    with table_left:
        st.markdown("**Unusually long resolutions**")
        st.dataframe(
            pd.DataFrame(long_resolution),
            width="stretch",
            hide_index=True,
        )
    with table_right:
        st.markdown("**Overdue high-priority tickets**")
        st.dataframe(
            pd.DataFrame(overdue),
            width="stretch",
            hide_index=True,
        )


def run_anomaly_detection():
    try:
        with st.spinner("Analyzing operational risk…"):
            st.session_state.anomaly_results = get_json("/anomalies", timeout=30)
        st.session_state.anomaly_error = None
    except requests.RequestException as error:
        st.session_state.anomaly_error = str(error)


def render_anomaly_section():
    st.subheader("Operational Risk & Anomaly Detection")
    st.caption("Identify unusually long resolution times and overdue tickets.")
    if st.button("Run Anomaly Detection", type="primary", width="stretch"):
        run_anomaly_detection()
    if st.session_state.get("anomaly_error"):
        st.error(f"Anomaly detection failed: {st.session_state.anomaly_error}")
    elif st.session_state.get("anomaly_results") is not None:
        render_anomaly_results(st.session_state.anomaly_results)


def render_overview(summary, tickets):
    st.title("Support Operations Overview")
    latest_timestamp = tickets["created_at"].max()
    st.caption(
        "Monitor ticket performance, customer satisfaction and operational risks.  "
        f"Latest dataset ticket: {latest_timestamp:%b %d, %Y at %H:%M}"
    )
    render_kpis(summary, tickets)
    st.write("")

    analytics_col, assistant_col = st.columns([2, 1], gap="large")
    with analytics_col:
        with st.container(border=True):
            st.subheader("Tickets by Category")
            render_category_chart(summary)
    with assistant_col:
        with st.container(border=True):
            render_chatbot(compact=True)

    st.write("")
    with st.container(border=True):
        render_anomaly_section()


def render_tickets(tickets):
    st.title("Tickets")
    st.caption("Search and filter the support ticket dataset.")

    category_options = sorted(tickets["category"].dropna().unique().tolist())
    priority_options = sorted(tickets["priority"].dropna().unique().tolist())
    status_options = sorted(tickets["status"].dropna().unique().tolist())
    search_col, category_col, priority_col, status_col = st.columns([2.2, 1, 1, 1])
    with search_col:
        search = st.text_input("Search", placeholder="Ticket ID or issue summary")
    with category_col:
        categories = st.multiselect("Category", category_options, default=category_options)
    with priority_col:
        priorities = st.multiselect("Priority", priority_options, default=priority_options)
    with status_col:
        statuses = st.multiselect("Status", status_options, default=status_options)

    filtered = tickets[
        tickets["category"].isin(categories)
        & tickets["priority"].isin(priorities)
        & tickets["status"].isin(statuses)
    ].copy()
    if search.strip():
        term = search.strip().casefold()
        matches = (
            filtered["ticket_id"].astype(str).str.casefold().str.contains(term, na=False)
            | filtered["issue_summary"].astype(str).str.casefold().str.contains(term, na=False)
        )
        filtered = filtered[matches]

    st.caption(f'{len(filtered):,} tickets')
    display_columns = [
        "ticket_id", "created_at", "category", "priority", "status",
        "resolution_time_hrs", "agent_id", "issue_summary",
    ]
    display_frame = filtered[display_columns].sort_values(
        "created_at", ascending=False
    )
    display_frame = display_frame.style.map(
        lambda value: (
            "color: #35C9B1" if value == "Resolved"
            else "color: #F5A65B" if value == "Escalated"
            else "color: #94A3B8"
        ),
        subset=["status"],
    ).map(
        lambda value: (
            "color: #F07868" if value == "Critical"
            else "color: #F5A65B" if value == "High"
            else "color: #CBD5E1"
        ),
        subset=["priority"],
    )
    st.dataframe(
        display_frame,
        width="stretch",
        hide_index=True,
        height=560,
        column_config={
            "ticket_id": st.column_config.TextColumn("Ticket", width="small"),
            "created_at": st.column_config.DatetimeColumn("Created", format="MMM D, YYYY HH:mm"),
            "category": st.column_config.TextColumn("Category", width="small"),
            "priority": st.column_config.TextColumn("Priority", width="small"),
            "status": st.column_config.TextColumn("Status", width="small"),
            "resolution_time_hrs": st.column_config.NumberColumn("Resolution (hrs)", format="%.1f", width="small"),
            "agent_id": st.column_config.TextColumn("Agent", width="small"),
            "issue_summary": st.column_config.TextColumn("Issue", width="large"),
        },
    )


try:
    api_health = get_json("/health", timeout=3)
    st.session_state.api_connected = api_health.get("status") == "healthy"
except requests.RequestException:
    st.session_state.api_connected = False

page = render_header()

try:
    tickets_df = load_tickets()
except (OSError, ValueError, pd.errors.ParserError) as error:
    tickets_df = pd.DataFrame()
    st.error(f"Could not load the ticket dataset: {error}")

summary_data = None
try:
    summary_data = get_json("/summary")
except requests.RequestException as error:
    st.error(f"Could not load analytics from the backend: {error}")

if page == "Overview":
    if summary_data is not None and not tickets_df.empty:
        render_overview(summary_data, tickets_df)
    else:
        st.title("Support Operations Overview")
        st.info("Start the backend and make sure the support ticket dataset is available to load the dashboard.")
elif page == "Tickets":
    if not tickets_df.empty:
        render_tickets(tickets_df)
    else:
        st.info("Ticket records are currently unavailable.")
elif page == "AI Assistant":
    st.title("AI Assistant")
    st.caption("Ask questions and get answers from your support ticket data.")
    with st.container(border=True):
        render_chatbot()
elif page == "Anomalies":
    st.title("Operational Risk")
    with st.container(border=True):
        render_anomaly_section()
