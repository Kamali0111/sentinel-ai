from uuid import uuid4

from memory import store_incident, recall_incidents, close_client


def create_experiment_id():
    return "SENTINEL-EXP-" + uuid4().hex[:10].upper()


def build_experiment_query(experiment_id, service, symptoms):
    """Create a targeted query for this experiment's retained findings."""
    return (
        f"Retrieve the engineer findings for {service}. "
        f"Experiment reference: {experiment_id}. "
        f"Symptoms: {symptoms}. "
        "Find the engineer's findings and previously ineffective fixes."
    )


def capture_baseline(query):
    """Capture Hindsight results before new experiment feedback."""
    try:
        memories = recall_incidents(query, max_tokens=4000)
        return {
            "query": query,
            "memories": memories,
            "count": len(memories),
        }
    finally:
        close_client()


def retain_experiment_feedback(experiment_id, service, symptoms, findings):
    """Retain explicitly supplied engineer findings in Hindsight."""

    marker = f"Experiment reference: {experiment_id}"

    content = f"""
{marker}

SENTINEL CONTROLLED LEARNING EXPERIMENT

This record belongs to controlled experiment {experiment_id}.
Record type: experiment_engineer_feedback
Service: {service}

Incident symptoms:
{symptoms}

Engineer-provided findings:
{findings}

Evidence status:
These findings were supplied by an engineer for this experiment.
They are not independently verified unless the engineer explicitly
states that they were verified.

{marker}
"""

    try:
        return store_incident(
            content,
            metadata={
                "experiment_id": experiment_id,
                "record_type": "experiment_engineer_feedback",
                "service": service,
                "source": "controlled_learning_experiment",
            },
        )
    finally:
        close_client()


def capture_after(query):
    """Repeat the retrieval query after retaining the experiment feedback."""
    try:
        memories = recall_incidents(query, max_tokens=4000)
        return {
            "query": query,
            "memories": memories,
            "count": len(memories),
        }
    finally:
        close_client()


def compare_results(baseline, after, experiment_id):
    """Compare exact marker retrieval and semantic retrieval separately."""

    baseline_memories = baseline.get("memories", [])
    after_memories = after.get("memories", [])

    baseline_text = "\n".join(baseline_memories).lower()
    after_text = "\n".join(after_memories).lower()

    new_memories = [
        memory for memory in after_memories
        if memory not in baseline_memories
    ]

    marker = experiment_id.lower()

    exact_marker_before = marker in baseline_text
    exact_marker_after = marker in after_text

    # These are evidence terms, not a diagnosis-accuracy measurement.
    evidence_terms = [
        "connection",
        "database",
        "timeout",
        "cleanup",
        "release",
    ]

    matched_evidence_terms = [
        term for term in evidence_terms if term in after_text
    ]

    return {
        "before_count": len(baseline_memories),
        "after_count": len(after_memories),
        "new_memory_count": len(new_memories),

        # Keep the original field for compatibility with the dashboard.
        "experiment_record_retrieved": exact_marker_after,

        "exact_marker_found_before": exact_marker_before,
        "exact_marker_found_after": exact_marker_after,
        "semantic_evidence_found": bool(matched_evidence_terms),
        "matched_evidence_terms": matched_evidence_terms,
        "new_memories": new_memories,
    }
