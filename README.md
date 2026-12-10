# Support Ticket AI

An AI-powered customer support ticket analytics system built using Python, FastAPI, Streamlit, SQLite, Pandas, and Groq.

The application analyzes customer support tickets, answers natural-language questions using an LLM, and identifies unusual ticket patterns through rule-based anomaly detection.

## Features

- **Data ingestion:** Loads and validates customer support ticket data from CSV.
- **Analytics dashboard:** Displays ticket statistics, category distribution, and anomaly results.
- **Natural-language queries:** Converts user questions into predefined analytics intents using Groq.
- **Anomaly detection:** Identifies unusually long resolution times and overdue high-priority tickets.
- **REST API:** Provides endpoints for health checks, summaries, anomaly detection, and natural-language queries.
- **Automated testing:** Includes API and analytics tests using pytest.

## Technology Stack

| Component | Technology |
|---|---|
| Language | Python |
| API | FastAPI |
| Dashboard | Streamlit |
| Database | SQLite |
| Data processing | Pandas |
| ORM | SQLAlchemy |
| LLM | Groq API |
| Testing | Pytest |

## Project Structure

```text
support-ticket-ai/
├── backend/
│   ├── main.py
│   ├── config.py
│   ├── database.py
│   ├── routers/
│   ├── models/
│   └── services/
│       ├── ingestion.py
│       ├── query_service.py
│       ├── anomaly_service.py
│       ├── llm_service.py
│       └── natural_query_service.py
├── data/
│   ├── support_tickets.csv
│   └── support_tickets.db
├── tests/
│   ├── test_api.py
│   └── test_queries.py
├── frontend.py
├── requirements.txt
├── pytest.ini
├── .env.example
├── .gitignore
└── README.md
```

## Dataset

The application uses a customer support dataset containing 500 tickets.

The dataset includes:

- Ticket ID
- Creation timestamp
- Category
- Priority
- Status
- Response time
- Resolution time
- Agent ID
- Customer rating
- Issue summary

Missing resolution times and customer ratings are retained for unresolved tickets rather than being replaced with artificial values.

## Setup and Installation

### 1. Clone the repository

```bash
git clone <YOUR_GITHUB_REPOSITORY_URL>
cd support-ticket-ai
```

### 2. Create a virtual environment

```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root:

```env
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=openai/gpt-oss-20b
```

Never commit your actual API key to GitHub.

### 5. Start the backend

```bash
uvicorn backend.main:app --reload
```

The API will be available at:

`http://127.0.0.1:8000`

Interactive API documentation:

`http://127.0.0.1:8000/docs`

### 6. Start the dashboard

Open a second terminal, activate the virtual environment, and run:

```bash
streamlit run frontend.py
```

The dashboard will be available at the local URL displayed by Streamlit.

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Checks API health |
| GET | `/summary` | Returns ticket statistics |
| GET | `/anomalies` | Returns detected anomalies |
| POST | `/query` | Answers a natural-language question |

### Example: Natural-language query

Request:

```json
{
  "question": "How many tickets are currently open?"
}
```

Example response:

```json
{
  "question": "How many tickets are currently open?",
  "intent": {
    "intent": "count_by_status",
    "status": "Open"
  },
  "result": {
    "count": 111
  }
}
```

The exact response structure is determined by the query service.

## Natural-Language Query Processing

The LLM does not generate or execute SQL queries.

Instead, it classifies a user's question into a predefined analytics intent. The backend validates the returned intent and executes the corresponding query through the analytics service.

This approach keeps database operations controlled and predictable.

Supported question categories include:

- Ticket counts by status
- Average customer rating
- Ticket distribution by category
- Top-performing agents
- High-priority unresolved tickets
- Critical unresolved tickets older than 12 hours
- Critical resolved tickets taking more than 12 hours
- Technical ticket ratings
- Recent resolution-time anomalies

Unsupported questions are handled through an explicit unsupported intent.

## Anomaly Detection

The system uses rule-based anomaly detection.

### 1. Long resolution times

Uses the Interquartile Range (IQR) method.

The upper threshold is calculated as:

`Q3 + 1.5 × IQR`

Tickets with resolution times above this threshold are flagged.

### 2. Overdue high-priority tickets

Identifies unresolved High and Critical priority tickets that have exceeded the configured 24-hour threshold.

### Reference timestamp

Because the supplied dataset is historical, time-dependent calculations use the latest timestamp in the dataset rather than the current system time.

## Testing

Run the automated test suite:

```bash
pytest -v
```

The tests cover:

- Ticket summary calculations
- Status-based ticket counts
- Critical ticket queries
- Resolution-time anomaly calculations
- API health and summary endpoints
- Natural-language query endpoint
- Request validation
- AI service failure handling

## Current Test Results

The project currently passes all 12 automated tests.

## Assumptions and Limitations

- The application uses the supplied historical dataset.
- The dataset does not contain a separate resolution timestamp. Therefore, monthly resolved-ticket analysis uses ticket creation date as a proxy and should not be interpreted as actual resolution-date reporting.
- The LLM maps questions to predefined intents; it does not dynamically generate SQL.
- Anomaly detection uses configurable rule-based thresholds.
- The application uses SQLite for local development.
- Natural-language queries require a valid Groq API key and network access.

## Future Improvements

- Add authentication and role-based access.
- Support larger datasets and additional database systems.
- Add configurable anomaly thresholds.
- Introduce more analytics intents.
- Add historical trend visualizations.
- Improve LLM evaluation and query classification monitoring.

## Author

Developed as part of the AI Intern Assessment for DOTMappers IT Pvt. Ltd.