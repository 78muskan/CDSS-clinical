import streamlit as st
import pandas as pd
import plotly.express as px

from components.ui import (
    hero,
    render_result,
    render_chart
)

from utils.analytics import csv_bytes

from services.api_client import APIError


def playground_page(client):

    hero(
        "RAG Research Playground",
        "Experiment with retrieval parameters and "
        "inspect actual backend responses."
    )

    st.warning(
        "Use synthetic academic questions only. "
        "Requests are processed by the existing AI "
        "backend and saved in query history."
    )

    if "research_experiments" not in st.session_state:

        st.session_state.research_experiments = []

    if "latest_research_result" not in st.session_state:

        st.session_state.latest_research_result = None

    with st.form("rag_research_form"):

        question = st.text_area(
            "Clinical research question",
            placeholder=(
                "What do the indexed guidelines "
                "recommend for confirming hypertension?"
            ),
            height=130,
            max_chars=2000
        )

        top_k = st.slider(
            "Retrieval top-k",
            min_value=1,
            max_value=10,
            value=5
        )

        st.caption(
            "Top-k controls how many relevant "
            "evidence passages are requested."
        )

        confirmed = st.checkbox(
            "I confirm that this question contains "
            "no real patient or confidential information."
        )

        submitted = st.form_submit_button(
            "Run RAG experiment",
            type="primary",
            use_container_width=True
        )

    if submitted:

        try:

            health = client.health()

            if health.get("index_ready") is not True:

                raise APIError(
                    "The medical index is not ready."
                )

            with st.spinner(
                "Retrieving evidence and generating response..."
            ):

                result = client.ask(
                    question,
                    top_k,
                    confirmed
                )

            st.session_state.latest_research_result = result

            st.session_state.research_experiments.append({
                "experiment": len(
                    st.session_state.research_experiments
                ) + 1,
                "question": question.strip(),
                "top_k": top_k,
                "returned_passages": len(
                    result.get("sources", [])
                ),
                "status": result.get("status"),
                "latency": result.get("latency"),
                "retrieval_latency": result.get(
                    "retrieval_latency"
                ),
                "generation_latency": result.get(
                    "generation_latency"
                ),
                "query_id": result.get("query_id")
            })

            st.success(
                "Research experiment completed."
            )

        except (APIError, ValueError) as exc:

            st.error(str(exc))

    if st.session_state.latest_research_result:

        render_result(
            st.session_state.latest_research_result,
            key="playground"
        )

    experiments = pd.DataFrame(
        st.session_state.research_experiments
    )

    if not experiments.empty:

        st.divider()

        st.subheader(
            "Current-session experiment comparison"
        )

        st.dataframe(
            experiments,
            hide_index=True,
            use_container_width=True
        )

        measured = experiments.dropna(
            subset=["latency"]
        )

        if not measured.empty:

            figure = px.bar(
                measured,
                x="experiment",
                y="latency",
                color="top_k",
                hover_data=[
                    "returned_passages",
                    "status"
                ],
                labels={
                    "latency": "Recorded latency (s)",
                    "experiment": "Experiment",
                    "top_k": "Top-k"
                }
            )

            render_chart(figure)

        st.caption(
            "Experiments may have different questions, "
            "retrieved evidence and model conditions. "
            "Latency comparisons are descriptive, "
            "not controlled benchmark conclusions."
        )

        st.download_button(
            "Export experiment results",
            data=csv_bytes(experiments),
            file_name="rag_experiments.csv",
            mime="text/csv"
        )

        if st.button(
            "Clear current-session experiments"
        ):

            st.session_state.research_experiments = []
            st.session_state.latest_research_result = None

            st.rerun()
