import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import datetime, timezone

from analyzer import analyze_incident
from database import save_experiment_result, get_experiment_results
from evaluation import run_evaluation

from learning_experiment import (
    create_experiment_id,
    build_experiment_query,
    capture_baseline,
    retain_experiment_feedback,
    capture_after,
    compare_results,
)

from memory import store_incident, recall_incidents, close_client
from database import (
    save_incident,
    get_all_incidents,
    get_incident,
    save_feedback,
    get_all_feedback,
    get_statistics,
    add_learning_event,
    get_learning_events
)

st.set_page_config(
    page_title="SENTINEL | Incident Intelligence",
    page_icon="🛡️",
    layout="wide"
)

st.markdown("""
<style>
.stApp {
    background: #0b1020;
    color: #e5e7eb;
}
[data-testid="stMetric"] {
    background: #151d32;
    padding: 18px;
    border-radius: 12px;
    border: 1px solid #273653;
}
section[data-testid="stSidebar"] {
    background: #111a2d;
}
div.stButton > button {
    background: #7047eb;
    color: white;
    border-radius: 9px;
    border: none;
    font-weight: 600;
}
</style>
""", unsafe_allow_html=True)


def display_incident_report(incident):
    st.markdown(incident["analysis"] or "No analysis available.")

    memories = incident.get("memories", [])
    with st.expander("Historical Hindsight Memories"):
        if memories:
            for memory in memories:
                st.write("•", memory)
        else:
            st.info("No matching historical memories were found.")


def display_runbooks(runbooks):
    st.subheader("📘 Recommended Troubleshooting Runbooks")

    if not runbooks:
        st.info("No predefined runbook matched this incident.")
        return

    for book in runbooks:
        with st.expander(
            f"{book['id']} — {book['title']}",
            expanded=True
        ):
            st.markdown("**Matched keywords**")
            st.write(", ".join(book["matched_keywords"]))

            st.markdown("**Symptoms**")
            for symptom in book["symptoms"]:
                st.write(f"- {symptom}")

            st.markdown("**Diagnostic checks**")
            for check in book["checks"]:
                st.write(f"- {check}")

            st.markdown("**Possible causes**")
            for cause in book["possible_causes"]:
                st.write(f"- {cause}")

            if book["failed_fix_warnings"]:
                st.warning(
                    "Historical warnings: "
                    + "; ".join(book["failed_fix_warnings"])
                )

            st.info(book["safety"])


st.sidebar.title("🛡️ SENTINEL")
st.sidebar.caption("Production Incident Intelligence")

page = st.sidebar.radio(
    "NAVIGATION",
    [
        "Overview",
        "New Incident",
        "Memory Explorer",
        "Incident History",
        "Learning Timeline",
        "Memory Evaluation",
        "Learning Experiment",
        "Experiment History",
        "Analytics"
    ]
)

st.sidebar.divider()
st.sidebar.success("Hindsight Memory Connected")
st.sidebar.success("Groq AI Connected")
st.sidebar.caption("Human approval required for remediation.")

# --------------------------------------------------
# OVERVIEW
# --------------------------------------------------

if page == "Overview":
    st.title("Incident Intelligence Dashboard")
    st.caption("Production incident analysis powered by persistent agent memory.")

    stats = get_statistics()
    incidents = get_all_incidents()

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Incidents", stats["total"])
    c2.metric("High / Critical", stats["critical"])
    c3.metric("Resolved", stats["resolved"])
    c4.metric("Engineer Feedback", stats["feedback"])

    st.divider()
    st.subheader("SENTINEL Architecture")

    st.markdown("""
    **Production Logs** → **Hindsight Recall** → **Groq Analysis**
    → **Incident Report** → **Engineer Feedback** → **Hindsight Retain**
    """)

    st.subheader("Recent Incidents")

    if incidents:
        df = pd.DataFrame(incidents[:10])
        st.dataframe(
            df[["id", "service", "severity", "environment", "status", "created_at"]],
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info("No incidents saved yet. Submit an incident to get started.")

    st.caption("Incident records are persisted in the local SQLite database.")

# --------------------------------------------------
# NEW INCIDENT
# --------------------------------------------------

elif page == "New Incident":
    st.title("Analyze a Production Incident")
    st.caption("Submit logs to retrieve historical context and generate an AI report.")

    with st.form("incident_form"):
        service = st.text_input("Service Name", "Payment API")

        col1, col2 = st.columns(2)

        with col1:
            severity = st.selectbox(
                "Severity",
                ["Low", "Medium", "High", "Critical"],
                index=2
            )

        with col2:
            environment = st.selectbox(
                "Environment",
                ["Development", "Staging", "Production"],
                index=2
            )

        logs = st.text_area(
            "Incident Logs",
            height=220,
            placeholder="Paste incident logs here..."
        )

        submitted = st.form_submit_button(
            "Analyze Incident",
            use_container_width=True
        )

    if submitted:
        if not service.strip() or not logs.strip():
            st.error("Please provide both a service name and incident logs.")
        else:
            try:
                with st.spinner("Recalling memories and analyzing incident..."):
                    result = analyze_incident(
                        service.strip(),
                        severity,
                        environment,
                        logs.strip()
                    )

                    incident_id = save_incident(
                        service=service.strip(),
                        severity=severity,
                        environment=environment,
                        logs=logs.strip(),
                        analysis=result["analysis"],
                        memories=result["memories"]
                    )

                st.session_state["selected_incident_id"] = incident_id

                add_learning_event(
                    incident_id,
                    "Incident analyzed",
                    f"AI analysis generated. "
                    f"{len(result['memories'])} historical memories retrieved; "
                    f"{len(result.get('runbooks', []))} runbooks matched.",
                    "Unverified"
                )

                st.session_state["selected_runbooks"] = result.get("runbooks", [])
                st.success(f"Incident #{incident_id} analyzed and saved.")

            except Exception as e:
                st.error(f"Incident analysis failed: {e}")

    selected_id = st.session_state.get("selected_incident_id")

    if selected_id:
        incident = get_incident(selected_id)

        if incident:
            st.divider()
            st.subheader(f"Incident #{incident['id']} — Analysis")
            display_incident_report(incident)
            display_runbooks(st.session_state.get("selected_runbooks", []))

            st.divider()
            st.subheader("Engineer Feedback")

            with st.form(f"feedback_form_{incident['id']}"):
                outcome = st.radio(
                    "Investigation outcome",
                    ["Needs investigation", "Successful", "Unsuccessful"],
                    horizontal=True
                )

                notes = st.text_area(
                    "Verified findings or investigation notes",
                    placeholder="Describe what was actually verified..."
                )

                feedback_submit = st.form_submit_button("Save Engineer Feedback")

            if feedback_submit:
                if not notes.strip():
                    st.warning("Please provide investigation notes.")
                else:
                    try:
                        # Persist feedback in SQLite first.
                        save_feedback(incident["id"], outcome, notes.strip())

                        add_learning_event(
                            incident["id"],
                            "Engineer feedback submitted",
                            f"Outcome: {outcome}. Notes: {notes.strip()}",
                            "Verified" if outcome == "Successful"
                            else "Unverified"
                        )


                        # Retain the feedback as historical knowledge.
                        feedback_memory = f"""
                        SENTINEL engineer feedback.
                        Incident ID: {incident['id']}
                        Service: {incident['service']}
                        Severity: {incident['severity']}
                        Environment: {incident['environment']}
                        Outcome: {outcome}
                        Engineer notes: {notes.strip()}
                        Original logs: {incident['logs']}
                        """

                        try:
                            store_incident(
                                feedback_memory,
                                metadata={
                                    "incident_id": str(incident["id"]),
                                    "service": incident["service"],
                                    "severity": incident["severity"],
                                    "outcome": outcome,
                                    "record_type": "engineer_feedback"
                                }
                            )
                            add_learning_event(
                                incident["id"],
                                "Hindsight memory retained",
                                "Engineer feedback was successfully submitted to Hindsight.",
                                "Recorded"
                            )

                            st.success(
                                "Feedback saved to SQLite and Hindsight memory."
                            )
                        except Exception as memory_error:
                            add_learning_event(
                                incident["id"],
                                "Hindsight retention failed",
                                str(memory_error),
                                "Failed"
                            )

                            st.warning(
                                "Feedback is saved in SQLite, but Hindsight "
                                f"retention failed: {memory_error}"
                            )
                    except Exception as e:
                        st.error(f"Could not save feedback: {e}")
                    finally:
                        close_client()

# --------------------------------------------------
# LEARNING TIMELINE
# --------------------------------------------------

elif page == "Learning Timeline":
    st.title("SENTINEL Learning Timeline")
    st.caption(
        "Track incident analysis, engineer feedback, "
        "and persistent Hindsight memory events."
    )

    events = get_learning_events()

    if events:
        st.metric("Total Learning Events", len(events))

        incident_ids = sorted(
            {event["incident_id"] for event in events},
            reverse=True
        )

        selected = st.selectbox(
            "Filter by incident",
            ["All incidents"] + incident_ids
        )

        if selected != "All incidents":
            events = [
                event for event in events
                if event["incident_id"] == selected
            ]

        for event in events:
            with st.container(border=True):
                st.markdown(
                    f"**Incident #{event['incident_id']} — "
                    f"{event['service']}**"
                )
                st.markdown(f"**{event['event_type']}**")
                st.write(event["description"])

                status = event["evidence_status"]
                if status == "Verified":
                    st.success(f"Evidence status: {status}")
                elif status == "Failed":
                    st.error(f"Status: {status}")
                elif status == "Recorded":
                    st.info("Hindsight status: Recorded")
                else:
                    st.warning(f"Evidence status: {status}")

                st.caption(event["created_at"])
    else:
        st.info(
            "No learning events yet. Analyze an incident and submit "
            "engineer feedback to start building the timeline."
        )

# --------------------------------------------------
# MEMORY EXPLORER
# --------------------------------------------------

elif page == "Memory Explorer":
    st.title("Hindsight Memory Explorer")
    st.caption("Search historical incident knowledge retained by SENTINEL.")

    query = st.text_input(
        "Search memories",
        "database connection pool exhaustion"
    )

    if st.button("Search Memories"):
        try:
            with st.spinner("Searching Hindsight..."):
                memories = recall_incidents(query)

            if memories:
                st.success(f"Retrieved {len(memories)} memory results.")

                for index, memory in enumerate(memories, 1):
                    with st.container(border=True):
                        st.markdown(f"**Memory {index}**")
                        st.write(memory)
            else:
                st.info("No matching memories found.")
        except Exception as e:
            st.error(f"Memory search failed: {e}")
        finally:
            close_client()

# --------------------------------------------------
# INCIDENT HISTORY
# --------------------------------------------------

elif page == "Incident History":
    st.title("Persistent Incident History")
    st.caption("All incidents saved in the SQLite database.")

    incidents = get_all_incidents()

    if incidents:
        search = st.text_input("Filter by service or incident logs")
        filtered = [
            item for item in incidents
            if search.lower() in (
                item["service"] + " " + item["logs"]
            ).lower()
        ]

        for incident in filtered:
            with st.expander(
                f"#{incident['id']} | {incident['service']} | "
                f"{incident['severity']} | {incident['status']}"
            ):
                st.write("Environment:", incident["environment"])
                st.write("Created:", incident["created_at"])
                st.markdown("**Incident Logs**")
                st.code(incident["logs"])
                st.markdown("**AI Analysis**")
                st.markdown(incident["analysis"] or "No analysis available.")

                with st.expander("Historical memories used"):
                    for memory in incident["memories"]:
                        st.write("•", memory)

    else:
        st.info("No incidents have been recorded yet.")

# --------------------------------------------------
# ANALYTICS
# --------------------------------------------------

elif page == "Memory Evaluation":
    st.title("SENTINEL Memory Evaluation")
    st.caption(
        "Evaluate whether Hindsight retrieves relevant historical "
        "incident knowledge."
    )

    st.info(
        "This initial evaluation measures keyword coverage. "
        "It does not measure factual accuracy or resolution success."
    )

    if st.button("Run Memory Evaluation", type="primary"):
        try:
            with st.spinner("Evaluating Hindsight memory retrieval..."):
                results = run_evaluation()
                st.session_state["evaluation_results"] = results

            st.success("Evaluation completed successfully.")

        except Exception as error:
            st.error(f"Evaluation failed: {error}")

    results = st.session_state.get("evaluation_results", [])

    if results:
        st.subheader("Evaluation Results")

        average = sum(item["score"] for item in results) / len(results)

        c1, c2 = st.columns(2)
        c1.metric("Average Keyword Coverage", f"{average:.1f}%")
        c2.metric(
            "Total Memories Retrieved",
            sum(item["memory_count"] for item in results)
        )

        st.dataframe(
            [
                {
                    "Test": item["test"],
                    "Memories Retrieved": item["memory_count"],
                    "Matched Keywords": ", ".join(item["matched_terms"]),
                    "Keyword Coverage": f"{item['score']:.1f}%"
                }
                for item in results
            ],
            use_container_width=True,
            hide_index=True
        )

        st.caption(
            "Interpretation: keyword coverage is a basic retrieval "
            "signal, not an AI accuracy score."
        )
    else:
        st.info("Click Run Memory Evaluation to begin.")

elif page == "Learning Experiment":
    st.title("SENTINEL Learning Experiment")
    st.caption(
        "Compare Hindsight retrieval before and after retaining "
        "new engineer-provided knowledge."
    )

    st.warning(
        "Use non-sensitive test data. This experiment measures "
        "memory retention and retrieval, not incident-resolution accuracy."
    )

    if "learning_experiment_id" not in st.session_state:
        st.session_state["learning_experiment_id"] = create_experiment_id()

    experiment_id = st.session_state["learning_experiment_id"]

    st.code(experiment_id)

    service = st.text_input(
        "Service",
        value="Payment API",
        key="experiment_service"
    )

    symptoms = st.text_area(
        "Incident symptoms",
        value=(
            "Database connection pool exhausted. "
            "Connections are continuously increasing. "
            "New API requests are failing."
        ),
        key="experiment_symptoms"
    )

    findings = st.text_area(
        "Engineer findings to retain",
        placeholder=(
            "Enter findings actually verified by an engineer, "
            "or clearly label them as a hypothesis."
        ),
        key="experiment_findings"
    )

    query = build_experiment_query(
        experiment_id,
        service,
        symptoms
    )

    st.divider()
    st.subheader("1. Capture baseline")

    if st.button("Capture Before-Learning Baseline", type="primary"):
        if not service.strip() or not symptoms.strip():
            st.error("Enter a service and incident symptoms.")
        else:
            try:
                with st.spinner("Capturing baseline from Hindsight..."):
                    baseline = capture_baseline(query)

                st.session_state["learning_baseline"] = baseline
                st.session_state.pop("learning_after", None)
                st.session_state.pop("learning_comparison", None)

                st.success(
                    f"Baseline captured: {baseline['count']} memories retrieved."
                )
            except Exception as error:
                st.error(f"Baseline retrieval failed: {error}")

    baseline = st.session_state.get("learning_baseline")

    if baseline:
        st.metric("Baseline memories retrieved", baseline["count"])

    st.divider()
    st.subheader("2. Retain engineer knowledge")

    if st.button("Retain Engineer Findings in Hindsight"):
        if not baseline:
            st.error("Capture the baseline before retaining new knowledge.")
        elif not findings.strip():
            st.error("Enter the engineer findings first.")
        else:
            try:
                with st.spinner("Retaining experiment feedback..."):
                    retain_experiment_feedback(
                        experiment_id,
                        service,
                        symptoms,
                        findings
                    )

                st.session_state["learning_feedback_retained"] = True
                st.success(
                    "Retention request completed. Run the after-learning "
                    "retrieval to check whether the record is available."
                )
            except Exception as error:
                st.error(f"Hindsight retention failed: {error}")

    st.divider()
    st.subheader("3. Repeat the same retrieval")

    if st.button("Run After-Learning Retrieval"):
        if not baseline:
            st.error("Capture a baseline first.")
        elif not st.session_state.get("learning_feedback_retained"):
            st.error("Retain engineer findings before running this step.")
        else:
            try:
                with st.spinner("Repeating the same Hindsight query..."):
                    after = capture_after(query)

                comparison = compare_results(
                    baseline,
                    after,
                    experiment_id
                )

                st.session_state["learning_after"] = after
                st.session_state["learning_comparison"] = comparison

                save_experiment_result(
                    experiment_id=experiment_id,
                    service=service,
                    before_count=comparison["before_count"],
                    after_count=comparison["after_count"],
                    new_memory_count=comparison["new_memory_count"],
                    marker_found=comparison["experiment_record_retrieved"]
                )

                st.success(
                    "Before-and-after retrieval completed and saved to SQLite."
                )
            except Exception as error:
                st.error(f"After-learning retrieval failed: {error}")

    comparison = st.session_state.get("learning_comparison")
    after = st.session_state.get("learning_after")

    if comparison and after:
        st.divider()
        st.subheader("4. Before-and-after comparison")

        col1, col2, col3 = st.columns(3)
        col1.metric("Before", comparison["before_count"])
        col2.metric("After", comparison["after_count"])
        col3.metric("New memory records", comparison["new_memory_count"])

        if comparison["experiment_record_retrieved"]:
            st.success("The experiment feedback marker was found in retrieved memory.")
        else:
            st.warning(
                "The experiment marker was not found in retrieved results. "
                "Retention may need more time or a more targeted retrieval query."
            )

        st.markdown("**Newly retrieved memory records**")
        if comparison["new_memories"]:
            for item in comparison["new_memories"]:
                st.write(item)
        else:
            st.info("No new memory records were distinguishable from baseline.")

        st.markdown("**After-learning retrieved memories**")
        for index, item in enumerate(after["memories"], 1):
            with st.expander(f"Retrieved memory {index}"):
                st.write(item)

        st.caption(
            "Interpretation: this experiment checks whether newly retained "
            "feedback can be retrieved. It does not prove that the AI's "
            "diagnosis or remediation quality improved."
        )

elif page == "Experiment History":
    st.title("SENTINEL Experiment History")
    st.caption("Previously completed Hindsight learning experiments.")

    experiments = get_experiment_results()

    if experiments:
        st.metric("Saved Experiments", len(experiments))

        st.dataframe(
            [
                {
                    "Experiment": item["experiment_id"],
                    "Service": item["service"],
                    "Before": item["before_count"],
                    "After": item["after_count"],
                    "New records": item["new_memory_count"],
                    "Marker retrieved": (
                        "Yes" if item["marker_found"] else "No"
                    ),
                    "Created": item["created_at"]
                }
                for item in experiments
            ],
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info("No experiment results have been saved yet.")

elif page == "Analytics":
    st.title("Incident Analytics")
    st.caption("Understand incident trends and engineer feedback.")

    incidents = get_all_incidents()
    feedback = get_all_feedback()

    if not incidents:
        st.info("Analyze incidents to generate analytics.")
    else:
        df = pd.DataFrame(incidents)

        left, right = st.columns(2)

        with left:
            severity_counts = (
                df["severity"].value_counts()
                .rename_axis("Severity")
                .reset_index(name="Incidents")
            )

            fig = px.pie(
                severity_counts,
                names="Severity",
                values="Incidents",
                title="Incident Severity Distribution",
                hole=0.45
            )
            st.plotly_chart(fig, use_container_width=True)

        with right:
            status_counts = (
                df["status"].value_counts()
                .rename_axis("Status")
                .reset_index(name="Incidents")
            )

            fig = px.bar(
                status_counts,
                x="Status",
                y="Incidents",
                title="Incident Status Overview"
            )
            st.plotly_chart(fig, use_container_width=True)

        st.subheader("Service-wise Incidents")
        service_counts = (
            df["service"].value_counts()
            .rename_axis("Service")
            .reset_index(name="Incidents")
        )

        fig = px.bar(
            service_counts,
            x="Service",
            y="Incidents",
            title="Incidents by Service"
        )
        st.plotly_chart(fig, use_container_width=True)

        st.subheader("Engineer Feedback")
        if feedback:
            st.dataframe(
                pd.DataFrame(feedback),
                use_container_width=True,
                hide_index=True
            )
        else:
            st.info("No engineer feedback recorded yet.")
