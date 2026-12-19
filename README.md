# SENTINEL 🛡️

## AI-Powered Production Incident Intelligence & Response Agent

SENTINEL is an AI-powered incident intelligence assistant designed to help engineering and DevOps teams investigate production incidents using historical knowledge, persistent memory, and evidence-based recommendations.

Instead of treating every incident as a new problem, SENTINEL learns from previous incidents, recalls relevant engineering feedback, and helps teams make better-informed decisions.

## Key Features

- **AI Incident Analysis:** Analyzes incident logs and generates root-cause hypotheses.
- **Persistent Memory:** Uses Hindsight to retain and recall historical incident knowledge.
- **Historical Context:** Identifies similar incidents and previously ineffective fixes.
- **Runbook Recommendations:** Matches incidents with relevant troubleshooting runbooks.
- **Engineer Feedback:** Stores investigation findings and remediation outcomes.
- **Learning Experiments:** Evaluates whether newly retained knowledge can be retrieved.
- **Analytics Dashboard:** Tracks incidents, feedback, and learning activity.

## Architecture

```text
Engineer / Incident Logs
          |
          v
     Streamlit UI
          |
          v
   SENTINEL Analyzer
      /         \
     v           v
Hindsight       Groq AI
 Memory         Analysis
     \           /
      v         v
 Historical Context
          |
          v
 Evidence-Based Recommendations
          |
          v
 Engineer Feedback
          |
          v
 Hindsight + SQLite
```

## Technology Stack

| Component | Technology |
|---|---|
| Frontend | Streamlit |
| AI Analysis | Groq |
| Persistent Memory | Hindsight |
| Backend | Python |
| Local Database | SQLite |
| Visualization | Plotly |
| Testing | Pytest |

## Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/Kamali0111/sentinel-ai.git
cd sentinel-ai
```

### 2. Create a virtual environment

```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file using `.env.example` as a reference.

Configure your own credentials:

```env
HINDSIGHT_API_KEY=your_hindsight_api_key
HINDSIGHT_BASE_URL=https://api.hindsight.ai
HINDSIGHT_BANK_ID=your_bank_id
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=openai/gpt-oss-120b
```

Never commit your `.env` file or expose API keys.

### 5. Run SENTINEL

```bash
streamlit run app.py
```

## Hindsight Memory Integration

SENTINEL uses Hindsight to:

1. Retain incident information and engineer feedback.
2. Recall relevant historical incidents during new investigations.
3. Retrieve previously reported ineffective remediation attempts.
4. Support learning experiments that evaluate memory retrieval.

## Learning Experiments

SENTINEL includes an experiment workflow that compares memory retrieval before and after retaining new engineering feedback.

It tracks:
- Baseline memory count.
- Post-retention memory count.
- Newly retrieved memories.
- Exact experiment-marker retrieval.
- Semantic evidence retrieval.

Exact-marker retrieval demonstrates that experiment-specific information was retrieved; it does not independently establish diagnostic accuracy.

## Testing

Run the automated test suite:

```bash
python -m pytest -v
```

The current test suite covers database persistence, incident feedback, runbook matching, and learning experiment retrieval.

## Safety and Limitations

- SENTINEL provides recommendations, not autonomous production changes.
- Engineers remain responsible for reviewing and approving remediation.
- Historical evidence is contextual and does not prove the cause of a current incident.
- Results depend on the quality of incident logs and retained feedback.
- The application is a decision-support prototype, not a replacement for production monitoring or incident-management systems.

## Author

**Kamali Katta**

GitHub: [Kamali0111](https://github.com/Kamali0111)