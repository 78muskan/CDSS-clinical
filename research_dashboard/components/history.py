
import json
import streamlit as st
import pandas as pd

from components.ui import hero


def history_page(client):

    hero(
        "Research Experiment History",
        "Inspect and export saved evaluation experiments."
    )

    records = client.request(
        "GET", "/evaluation/runs"
    )

    if not records:

        st.info(
            "No research experiments saved yet. "
            "Open RAG Evaluation to run an experiment."
        )

        return

    frame = pd.DataFrame(records)

    search = st.text_input(
        "Search experiment ID or type"
    )

    if search:

        mask = (
            frame["id"].astype(str).str.contains(
                search, case=False, regex=False
            )
            |
            frame["kind"].astype(str).str.contains(
                search, case=False, regex=False
            )
        )

        frame = frame[mask]

    st.metric(
        "Saved experiments",
        len(frame)
    )

    st.dataframe(
        frame,
        hide_index=True,
        use_container_width=True
    )

    if frame.empty:
        return

    selected = st.selectbox(
        "Inspect experiment",
        frame["id"].tolist()
    )

    result = client.request(
        "GET",
        f"/evaluation/runs/{selected}"
    )

    st.json(result)

    st.download_button(
        "Download experiment",
        data=json.dumps(result, indent=2),
        file_name=f"experiment-{selected}.json",
        mime="application/json"
    )
