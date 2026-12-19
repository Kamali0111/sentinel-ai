import sqlite3
import json
from pathlib import Path
from datetime import datetime, timezone

DB_DIR = Path("data")
DB_DIR.mkdir(exist_ok=True)

DB_PATH = DB_DIR / "sentinel.db"


def get_connection():
    conn = sqlite3.connect(DB_PATH, timeout=30)
    conn.row_factory = sqlite3.Row
    return conn


def initialize_database():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS incidents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                service TEXT NOT NULL,
                severity TEXT NOT NULL,
                environment TEXT NOT NULL,
                logs TEXT NOT NULL,
                analysis TEXT,
                memories TEXT,
                status TEXT DEFAULT 'Open',
                created_at TEXT NOT NULL
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS feedback (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                incident_id INTEGER NOT NULL,
                outcome TEXT NOT NULL,
                notes TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (incident_id) REFERENCES incidents(id)
            )
        """)


        conn.execute("""
            CREATE TABLE IF NOT EXISTS learning_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                incident_id INTEGER NOT NULL,
                event_type TEXT NOT NULL,
                description TEXT NOT NULL,
                evidence_status TEXT DEFAULT 'Unverified',
                created_at TEXT NOT NULL,
                FOREIGN KEY (incident_id) REFERENCES incidents(id)
            )
        """)



def save_incident(service, severity, environment, logs, analysis, memories):
    created_at = datetime.now(timezone.utc).isoformat()

    with get_connection() as conn:
        cursor = conn.execute("""
            INSERT INTO incidents
            (service, severity, environment, logs, analysis, memories, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            service,
            severity,
            environment,
            logs,
            analysis,
            json.dumps(memories),
            created_at
        ))

        return cursor.lastrowid


def get_all_incidents():
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT * FROM incidents ORDER BY id DESC
        """).fetchall()

        results = []
        for row in rows:
            item = dict(row)
            item["memories"] = json.loads(item["memories"] or "[]")
            results.append(item)

        return results


def get_incident(incident_id):
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM incidents WHERE id = ?",
            (incident_id,)
        ).fetchone()

        if row is None:
            return None

        item = dict(row)
        item["memories"] = json.loads(item["memories"] or "[]")
        return item


def save_feedback(incident_id, outcome, notes):
    created_at = datetime.now(timezone.utc).isoformat()

    with get_connection() as conn:
        cursor = conn.execute(
            "SELECT id FROM incidents WHERE id = ?",
            (incident_id,)
        )

        if cursor.fetchone() is None:
            raise ValueError("Incident does not exist.")

        conn.execute("""
            INSERT INTO feedback
            (incident_id, outcome, notes, created_at)
            VALUES (?, ?, ?, ?)
        """, (incident_id, outcome, notes, created_at))

        status = "Resolved" if outcome == "Successful" else (
            "Investigating" if outcome == "Needs investigation"
            else "Open"
        )

        conn.execute(
            "UPDATE incidents SET status = ? WHERE id = ?",
            (status, incident_id)
        )


def get_all_feedback():
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT feedback.*, incidents.service
            FROM feedback
            JOIN incidents ON feedback.incident_id = incidents.id
            ORDER BY feedback.id DESC
        """).fetchall()

        return [dict(row) for row in rows]


def get_statistics():
    with get_connection() as conn:
        total = conn.execute(
            "SELECT COUNT(*) FROM incidents"
        ).fetchone()[0]

        critical = conn.execute("""
            SELECT COUNT(*) FROM incidents
            WHERE severity IN ('Critical', 'High')
        """).fetchone()[0]

        resolved = conn.execute("""
            SELECT COUNT(*) FROM incidents WHERE status = 'Resolved'
        """).fetchone()[0]

        feedback_count = conn.execute(
            "SELECT COUNT(*) FROM feedback"
        ).fetchone()[0]

        return {
            "total": total,
            "critical": critical,
            "resolved": resolved,
            "feedback": feedback_count
        }


initialize_database()


if __name__ == "__main__":
    print("SENTINEL database initialized.")
    print("Database:", DB_PATH.resolve())
    print("Statistics:", get_statistics())


def add_learning_event(incident_id, event_type, description,
                       evidence_status="Unverified"):
    created_at = datetime.now(timezone.utc).isoformat()

    with get_connection() as conn:
        cursor = conn.execute(
            "SELECT id FROM incidents WHERE id = ?",
            (incident_id,)
        )
        if cursor.fetchone() is None:
            raise ValueError("Incident does not exist.")

        conn.execute("""
            INSERT INTO learning_events
            (incident_id, event_type, description, evidence_status, created_at)
            VALUES (?, ?, ?, ?, ?)
        """, (
            incident_id,
            event_type,
            description,
            evidence_status,
            created_at
        ))


def get_learning_events():
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT learning_events.*, incidents.service,
                   incidents.severity, incidents.environment
            FROM learning_events
            JOIN incidents ON learning_events.incident_id = incidents.id
            ORDER BY learning_events.id DESC
        """).fetchall()

        return [dict(row) for row in rows]



def save_experiment_result(
    experiment_id,
    service,
    before_count,
    after_count,
    new_memory_count,
    marker_found
):
    created_at = datetime.now(timezone.utc).isoformat()

    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS experiment_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                experiment_id TEXT NOT NULL UNIQUE,
                service TEXT NOT NULL,
                before_count INTEGER NOT NULL,
                after_count INTEGER NOT NULL,
                new_memory_count INTEGER NOT NULL,
                marker_found INTEGER NOT NULL,
                created_at TEXT NOT NULL
            )
        """)

        conn.execute("""
            INSERT INTO experiment_results (
                experiment_id, service, before_count,
                after_count, new_memory_count, marker_found, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(experiment_id) DO UPDATE SET
                before_count = excluded.before_count,
                after_count = excluded.after_count,
                new_memory_count = excluded.new_memory_count,
                marker_found = excluded.marker_found,
                created_at = excluded.created_at
        """, (
            experiment_id,
            service,
            before_count,
            after_count,
            new_memory_count,
            int(marker_found),
            created_at
        ))


def get_experiment_results():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS experiment_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                experiment_id TEXT NOT NULL UNIQUE,
                service TEXT NOT NULL,
                before_count INTEGER NOT NULL,
                after_count INTEGER NOT NULL,
                new_memory_count INTEGER NOT NULL,
                marker_found INTEGER NOT NULL,
                created_at TEXT NOT NULL
            )
        """)

        rows = conn.execute("""
            SELECT * FROM experiment_results
            ORDER BY id DESC
        """).fetchall()

        return [dict(row) for row in rows]
