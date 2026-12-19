import os
from dotenv import load_dotenv
from groq import Groq

from memory import recall_incidents, close_client
from runbooks import recommend_runbooks

load_dotenv()

groq_client = Groq(
    api_key=os.getenv("GROQ_API_KEY")
)

MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")


def analyze_incident(service, severity, environment, logs):
    """Analyze a production incident using historical Hindsight memories."""

    query = f"""
    Service: {service}
    Severity: {severity}
    Environment: {environment}
    Incident logs: {logs}

    Find similar historical incidents, their root causes,
    failed fixes, and successful resolutions.
    """

    try:
        memories = recall_incidents(query)

        runbooks = recommend_runbooks(
            logs=logs,
            service=service,
            memories=memories
        )

        historical_context = (
            "\n".join(f"- {item}" for item in memories)
            if memories
            else "No relevant historical incidents found."
        )

        runbook_context = "\\n".join(
            f"- {book['id']}: {book['title']}. "
            f"Checks: {', '.join(book['checks'])}"
            for book in runbooks
        ) or "No matching runbooks."

        prompt = f"""
You are SENTINEL, an evidence-grounded production incident
intelligence assistant.

Your highest priority is factual accuracy. Never turn a possibility
into a confirmed root cause.

CURRENT INCIDENT
Service: {service}
Severity: {severity}
Environment: {environment}

RAW INCIDENT LOGS:
{logs}

HINDSIGHT HISTORICAL MEMORIES:
{historical_context}

MATCHED RUNBOOKS:
{runbook_context}

Produce the following report:

1. INCIDENT SUMMARY
Summarize only what the current logs establish.

2. CURRENT EVIDENCE
List facts explicitly present in the current logs.
Do not add inferred metrics, events, or system details.

3. HISTORICAL EVIDENCE
Describe relevant retrieved memories.
Clearly identify them as historical records, not proof of the
current incident's root cause.
If multiple memories appear to describe the same incident,
treat them as potentially duplicated records.
Do not count repeated memories as independent confirmation.
Do not invent incident IDs, dates, or verification status.

4. UNVERIFIED ROOT-CAUSE HYPOTHESES
List plausible explanations and explain what evidence would
be needed to verify each one.
If the root cause is unknown, explicitly say so.

5. SIMILAR HISTORICAL INCIDENTS
Mention only relevant memories. Avoid presenting duplicate
records as separate incidents.

6. PREVIOUSLY FAILED FIXES
List only fixes explicitly recorded as unsuccessful.
Do not infer failure from missing information.

7. RECOMMENDED INVESTIGATION
Prioritize read-only diagnostic checks.
Explain what each check is intended to establish.

8. SAFE REMEDIATION OPTIONS
Give conditional suggestions for qualified engineers to review.
Do not claim that a fix has been applied or verified.
Do not invent application code, configuration values, or commands.
All production changes require explicit human approval.

9. EVIDENCE-BASED CONFIDENCE
Choose High, Medium, or Low.
Explain the reasons.
Do not use numerical percentages.
Confidence in a symptom pattern must not be presented as
confidence in a confirmed root cause.

STRICT RULES
- Current logs are the primary evidence for the current incident.
- Historical memories are contextual evidence only.
- A historical root cause does not automatically establish
  the current root cause.
- Never invent successful resolutions or engineer verification.
- Never claim that multiple duplicate memories independently
  corroborate a finding.
- Clearly distinguish facts, historical records, and hypotheses.
- If evidence is insufficient, say what information is missing.
- Never execute production actions.
"""

        response = groq_client.chat.completions.create(
            model=MODEL,
            messages=[
                {
                    "role": "system",
                    "content": "You are a careful and evidence-driven SRE incident analyst."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            temperature=0.2,
            max_completion_tokens=2000
        )

        return {
            "analysis": response.choices[0].message.content,
            "memories": memories,
            "runbooks": runbooks
        }

    finally:
        close_client()


if __name__ == "__main__":
    result = analyze_incident(
        service="Payment API",
        severity="High",
        environment="Production",
        logs="""
        ERROR: Database connection pool exhausted.
        New API requests are failing.
        Connection usage is continuously increasing.
        """
    )

    print("\n========== SENTINEL INCIDENT REPORT ==========\n")
    print(result["analysis"])

    print("\n========== HISTORICAL MEMORIES ==========\n")
    for item in result["memories"]:
        print("-", item)
