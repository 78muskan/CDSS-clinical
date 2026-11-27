import streamlit as st

from components.ui import (
    hero,
    render_result
)

from utils.analytics import (
    history_dataframe,
    fetch_history_sample,
    csv_bytes
)


def history_page(client):

    hero(
        "Research Query History",
        "Inspect and export persisted research queries "
        "from the shared SQLite backend."
    )

    search = st.text_input(
        "Search saved questions and answers"
    )

    maximum = st.selectbox(
        "Maximum records to load",
        options=[50, 100, 200, 500],
        index=1
    )

    records = fetch_history_sample(
        client,
        maximum=maximum,
        search=search
    )

    frame = history_dataframe(records)

    if frame.empty:

        st.info(
            "No matching research records."
        )

        return

    statuses = sorted(
        frame["status"].dropna().unique().tolist()
    )

    selected_status = st.selectbox(
        "Response status",
        options=["All"] + statuses
    )

    if selected_status != "All":

        frame = frame[
            frame["status"] == selected_status
        ]

    st.write(
        f"Showing {len(frame)} matching records."
    )

    st.dataframe(
        frame[
            [
                "id",
                "question",
                "status",
                "model",
                "latency",
                "created_at"
            ]
        ],
        hide_index=True,
        use_container_width=True
    )

    st.download_button(
        "Export displayed research history",
        data=csv_bytes(frame),
        file_name="research_query_history.csv",
        mime="text/csv"
    )

    if frame.empty:

        return

    selected_id = st.selectbox(
        "Inspect research record",
        options=frame["id"].tolist()
    )

    result = client.history_record(
        int(selected_id)
    )

    st.subheader("Original research question")

    st.text(
        result.get("question", "")
    )

    render_result(
        result,
        key=f"history_{selected_id}"
    )
