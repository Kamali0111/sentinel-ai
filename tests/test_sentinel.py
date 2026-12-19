import pytest

import database
from learning_experiment import compare_results
from runbooks import recommend_runbooks


@pytest.fixture
def isolated_database(tmp_path, monkeypatch):
    """Use a temporary database; never modify the user's real database."""
    test_db = tmp_path / "test_sentinel.db"
    monkeypatch.setattr(database, "DB_PATH", test_db)
    database.initialize_database()
    return test_db


def test_incident_save_and_retrieve(isolated_database):
    incident_id = database.save_incident(
        service="Payment API",
        severity="High",
        environment="Staging",
        logs="Database connection pool exhausted",
        analysis="Possible connection leak",
        memories=["Previous connection leak incident"],
    )

    incident = database.get_incident(incident_id)

    assert incident is not None
    assert incident["service"] == "Payment API"
    assert incident["severity"] == "High"
    assert incident["memories"] == [
        "Previous connection leak incident"
    ]


def test_feedback_updates_incident_status(isolated_database):
    incident_id = database.save_incident(
        "Payment API",
        "High",
        "Staging",
        "Connection pool exhausted",
        "Investigate connection cleanup",
        [],
    )

    database.save_feedback(
        incident_id,
        "Successful",
        "Engineer reported the proposed remediation worked.",
    )

    incident = database.get_incident(incident_id)
    feedback = database.get_all_feedback()

    assert incident["status"] == "Resolved"
    assert len(feedback) == 1
    assert feedback[0]["incident_id"] == incident_id


def test_learning_event_persistence(isolated_database):
    incident_id = database.save_incident(
        "Payment API",
        "High",
        "Staging",
        "Connection pool exhausted",
        "Investigation required",
        [],
    )

    database.add_learning_event(
        incident_id,
        "Engineer feedback submitted",
        "A simulated finding was submitted.",
        evidence_status="Unverified",
    )

    events = database.get_learning_events()

    assert len(events) == 1
    assert events[0]["event_type"] == "Engineer feedback submitted"
    assert events[0]["evidence_status"] == "Unverified"


def test_experiment_result_persistence(isolated_database):
    database.save_experiment_result(
        experiment_id="SENTINEL-EXP-TEST123456",
        service="Payment API",
        before_count=10,
        after_count=13,
        new_memory_count=3,
        marker_found=True,
    )

    results = database.get_experiment_results()

    assert len(results) == 1
    assert results[0]["experiment_id"] == "SENTINEL-EXP-TEST123456"
    assert results[0]["before_count"] == 10
    assert results[0]["after_count"] == 13
    assert results[0]["new_memory_count"] == 3
    assert bool(results[0]["marker_found"]) is True


def test_database_runbook_matches_connection_pool():
    results = recommend_runbooks(
        "Database connection pool exhausted; connection leak detected",
        service="Payment API",
    )

    assert results
    assert results[0]["id"] == "RB-001"
    assert results[0]["checks"]
    assert results[0]["safety"]


def test_runbook_warns_about_failed_timeout_fix():
    results = recommend_runbooks(
        "Database connection pool exhausted",
        service="Payment API",
        memories=[
            "Increasing the connection timeout failed to resolve the issue."
        ],
    )

    assert results
    assert any(
        "timeout" in warning.lower()
        for warning in results[0]["failed_fix_warnings"]
    )


def test_learning_experiment_detects_exact_marker():
    experiment_id = "SENTINEL-EXP-TEST123456"

    baseline = {
        "count": 1,
        "memories": ["An older database incident."],
    }

    after = {
        "count": 2,
        "memories": [
            "An older database incident.",
            f"Experiment reference: {experiment_id}. "
            "Engineer identified a connection cleanup failure.",
        ],
    }

    result = compare_results(baseline, after, experiment_id)

    assert result["before_count"] == 1
    assert result["after_count"] == 2
    assert result["new_memory_count"] == 1
    assert result["experiment_record_retrieved"] is True
    assert result["exact_marker_found_after"] is True
    assert result["semantic_evidence_found"] is True


def test_learning_experiment_does_not_claim_missing_marker():
    baseline = {
        "count": 0,
        "memories": [],
    }

    after = {
        "count": 1,
        "memories": ["Database connection cleanup was discussed."],
    }

    result = compare_results(
        baseline,
        after,
        "SENTINEL-EXP-NOTPRESENT",
    )

    assert result["semantic_evidence_found"] is True
    assert result["experiment_record_retrieved"] is False
    assert result["exact_marker_found_after"] is False
