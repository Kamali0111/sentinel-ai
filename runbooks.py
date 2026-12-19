"""
SENTINEL Runbook Recommendation Engine.

Provides diagnostic procedures based on incident symptoms.
Recommendations are advisory; no production actions are executed.
"""

RUNBOOKS = [
    {
        "id": "RB-001",
        "title": "Database Connection Pool Exhaustion",
        "keywords": [
            "connection pool", "database connection",
            "pool exhausted", "connection leak"
        ],
        "symptoms": [
            "Connection acquisition failures",
            "Increasing active connections",
            "Requests waiting for database connections"
        ],
        "checks": [
            "Inspect active, idle and maximum pool connections.",
            "Check connection acquisition wait times.",
            "Identify connections held beyond expected durations.",
            "Inspect transaction commit and rollback paths.",
            "Review recent deployments affecting database access.",
            "Check background jobs for unreleased connections."
        ],
        "possible_causes": [
            "Connections not released after use",
            "Long-running transactions",
            "Sudden increase in database traffic",
            "Pool configuration too restrictive"
        ],
        "failed_fix_warnings": [
            "Increasing connection timeout does not resolve a connection leak."
        ],
        "safety": "Do not increase pool limits without checking database capacity."
    },
    {
        "id": "RB-002",
        "title": "High API Latency",
        "keywords": [
            "high latency", "slow api", "request timeout",
            "response time", "slow requests"
        ],
        "symptoms": [
            "Increasing API response times",
            "Request timeouts",
            "Elevated p95 or p99 latency"
        ],
        "checks": [
            "Inspect p50, p95 and p99 latency.",
            "Identify slow endpoints.",
            "Check dependency response times.",
            "Inspect CPU and memory utilization.",
            "Correlate latency with recent deployments.",
            "Review database query execution times."
        ],
        "possible_causes": [
            "Slow database queries",
            "Dependency latency",
            "Resource saturation",
            "Inefficient application code"
        ],
        "failed_fix_warnings": [],
        "safety": "Avoid restarting services without assessing in-flight requests."
    },
    {
        "id": "RB-003",
        "title": "Memory Utilization Spike",
        "keywords": [
            "out of memory", "memory leak",
            "heap usage", "memory utilization"
        ],
        "symptoms": [
            "Continuously increasing memory usage",
            "Garbage collection pressure",
            "Out-of-memory errors"
        ],
        "checks": [
            "Inspect memory usage over time.",
            "Compare heap and non-heap utilization.",
            "Review garbage collection logs.",
            "Identify unusually large objects or caches.",
            "Compare memory behavior before and after deployment."
        ],
        "possible_causes": [
            "Memory leak",
            "Unbounded cache growth",
            "Large object allocation",
            "Unexpected traffic increase"
        ],
        "failed_fix_warnings": [],
        "safety": "Capture diagnostic evidence before restarting the affected service."
    },
    {
        "id": "RB-004",
        "title": "HTTP 5xx Error Spike",
        "keywords": [
            "500 error", "502 error", "503 error",
            "504 error", "http 5xx", "internal server error"
        ],
        "symptoms": [
            "Increasing server error rate",
            "Failed API requests",
            "Gateway errors"
        ],
        "checks": [
            "Break down errors by endpoint.",
            "Inspect application exception logs.",
            "Check upstream dependency health.",
            "Inspect load balancer and gateway metrics.",
            "Correlate failures with deployments.",
            "Check service availability and saturation."
        ],
        "possible_causes": [
            "Application exceptions",
            "Unavailable dependencies",
            "Gateway configuration problems",
            "Resource exhaustion"
        ],
        "failed_fix_warnings": [],
        "safety": "Avoid retry storms; verify retry policies and idempotency."
    }
]


def recommend_runbooks(logs, service="", memories=None):
    """Return relevant runbooks based on current incident evidence."""

    text = f"{service} {logs}".lower()
    memories = memories or []

    results = []

    for book in RUNBOOKS:
        matches = [
            keyword for keyword in book["keywords"]
            if keyword in text
        ]

        if not matches:
            continue

        historical_warnings = []

        for memory in memories:
            memory_lower = memory.lower()

            for warning in book["failed_fix_warnings"]:
                if any(
                    term in memory_lower
                    for term in ["timeout", "failed", "unsuccessful"]
                ):
                    historical_warnings.append(warning)

        results.append({
            "id": book["id"],
            "title": book["title"],
            "matched_keywords": matches,
            "symptoms": book["symptoms"],
            "checks": book["checks"],
            "possible_causes": book["possible_causes"],
            "failed_fix_warnings": list(set(
                book["failed_fix_warnings"] + historical_warnings
            )),
            "safety": book["safety"]
        })

    return results


if __name__ == "__main__":
    recommendations = recommend_runbooks(
        "Database connection pool exhausted and connections increasing",
        service="Payment API"
    )

    for book in recommendations:
        print("\n", book["id"], book["title"])
        for check in book["checks"]:
            print("-", check)
