from memory import recall_incidents, close_client

TEST_CASES = [
    {
        "name": "Database connection pool exhaustion",
        "query": (
            "Payment API production database connection pool exhausted. "
            "Connections continuously increasing. "
            "Find previous verified findings and failed fixes."
        ),
        "expected_terms": [
            "connection",
            "database",
            "timeout"
        ]
    },
    {
        "name": "Previously failed timeout remediation",
        "query": (
            "Find historical engineer feedback about increasing "
            "database connection timeouts and whether it worked."
        ),
        "expected_terms": [
            "timeout",
            "failed",
            "ineffective"
        ]
    }
]


def run_evaluation():
    print("\n========== SENTINEL MEMORY EVALUATION ==========\n")

    results = []

    try:
        for case in TEST_CASES:
            print("TEST:", case["name"])

            memories = recall_incidents(
                case["query"],
                max_tokens=2500
            )

            combined = " ".join(memories).lower()

            matched = [
                term for term in case["expected_terms"]
                if term in combined
            ]

            score = (
                len(matched) / len(case["expected_terms"]) * 100
            )

            result = {
                "test": case["name"],
                "memory_count": len(memories),
                "matched_terms": matched,
                "score": round(score, 1)
            }

            results.append(result)

            print("Memories retrieved:", len(memories))
            print("Matched terms:", matched)
            print("Retrieval coverage:", result["score"], "%")
            print("-" * 45)

    finally:
        close_client()

    average = (
        sum(item["score"] for item in results) / len(results)
        if results else 0
    )

    print("\nAVERAGE KEYWORD COVERAGE:", round(average, 1), "%")
    print("\nNote: This is a keyword-coverage test, not an accuracy score.")
    return results


if __name__ == "__main__":
    run_evaluation()
