import streamlit as st

from datetime import datetime, timezone

from components.ui import hero

from services.api_client import APIError


def system_page(client):

    hero(
        "System Monitoring",
        "Inspect API availability, vector index files "
        "and document processing status."
    )

    health = client.health()

    columns = st.columns(3)

    columns[0].metric(
        "Backend status",
        health.get("status", "Unknown")
    )

    columns[1].metric(
        "Index files",
        "Present"
        if health.get("index_ready")
        else "Not ready"
    )

    columns[2].metric(
        "API connection",
        "Connected"
    )

    st.caption(
        "Checked at: "
        + datetime.now(
            timezone.utc
        ).isoformat()
    )

    st.subheader("Vector index file availability")

    files = health.get("index_files", {})

    if not files:

        st.info(
            "No individual index file status was returned."
        )

    for name, available in files.items():

        if available:

            st.success(f"{name}: Present")

        else:

            st.warning(f"{name}: Missing")

    st.subheader("Document indexing status")

    try:

        job = client.index_status()

        st.write(
            "State:",
            job.get("state", "Unknown")
        )

        st.write(
            "Stage:",
            job.get("stage", "Unknown")
        )

        st.write(
            job.get("message", "")
        )

        st.caption(
            job.get("updated_at", "")
        )

    except APIError as exc:

        st.warning(
            "Document management status unavailable: "
            + str(exc)
        )

    st.subheader("Registered API endpoints")

    schema = client.openapi()

    endpoints = []

    for path, methods in schema.get(
        "paths", {}
    ).items():

        for method in methods:

            endpoints.append({
                "method": method.upper(),
                "endpoint": path
            })

    st.dataframe(
        endpoints,
        hide_index=True,
        use_container_width=True
    )

    st.subheader("Application architecture")

    st.table([
        {
            "Component": "Clinical frontend",
            "Technology": "React + TypeScript"
        },
        {
            "Component": "Research dashboard",
            "Technology": "Streamlit + Plotly"
        },
        {
            "Component": "API backend",
            "Technology": "FastAPI"
        },
        {
            "Component": "Retrieval",
            "Technology": "Existing RAG engine"
        },
        {
            "Component": "Generation",
            "Technology": "Existing Groq integration"
        },
        {
            "Component": "Query persistence",
            "Technology": "SQLite"
        }
    ])

    st.caption(
        "File presence and HTTP availability are not "
        "proof of live model availability, clinical validity "
        "or successful retrieval."
    )
