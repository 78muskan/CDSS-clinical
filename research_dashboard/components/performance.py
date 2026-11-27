import streamlit as st
import pandas as pd
import plotly.express as px

from components.ui import (
    hero,
    render_chart,
    PALETTE
)

from utils.analytics import (
    history_dataframe,
    latency_statistics,
    format_seconds,
    fetch_history_sample,
    csv_bytes
)


def performance_page(client):

    hero(
        "RAG Performance Analytics",
        "Analyse measured response latency and "
        "historical processing behaviour."
    )

    maximum = st.selectbox(
        "Maximum history sample",
        options=[50, 100, 200, 500, 1000],
        index=2
    )

    records = fetch_history_sample(
        client,
        maximum=maximum
    )

    frame = history_dataframe(records)

    if frame.empty:

        st.info(
            "No historical queries are available."
        )

        return

    st.caption(
        f"Analysis is based on {len(frame)} unique "
        "persisted records retrieved from FastAPI. "
        "This is a live sample, not a fixed benchmark dataset."
    )

    summary = latency_statistics(
        frame["latency"]
    )

    columns = st.columns(4)

    columns[0].metric(
        "Measured queries",
        summary["count"]
    )

    columns[1].metric(
        "Mean latency",
        format_seconds(summary["mean"])
    )

    columns[2].metric(
        "Median latency",
        format_seconds(summary["median"])
    )

    columns[3].metric(
        "P95 latency",
        format_seconds(summary["p95"])
    )

    if summary["count"] < 20:

        st.warning(
            "The sample is small. Percentile and mean "
            "measurements are descriptive and may be unstable."
        )

    measured = frame.dropna(
        subset=["latency"]
    ).sort_values("created_at")

    if not measured.empty:

        st.subheader("Recorded response latency")

        render_chart(
            px.line(
                measured,
                x="created_at",
                y="latency",
                markers=True,
                hover_data=[
                    "id",
                    "model",
                    "status"
                ],
                labels={
                    "created_at": "Recorded time",
                    "latency": "Response latency (s)"
                }
            )
        )

        left, right = st.columns(2)

        with left:

            st.subheader("Latency distribution")

            render_chart(
                px.histogram(
                    measured,
                    x="latency",
                    nbins=min(
                        20,
                        max(1, len(measured))
                    ),
                    color_discrete_sequence=PALETTE,
                    labels={
                        "latency": "Latency (s)"
                    }
                )
            )

        with right:

            st.subheader("Latency by response status")

            render_chart(
                px.box(
                    measured,
                    x="status",
                    y="latency",
                    points="all",
                    labels={
                        "latency": "Latency (s)",
                        "status": "Response status"
                    }
                )
            )

    st.subheader(
        "Retrieval and generation timing"
    )

    timing = frame[
        [
            "id",
            "retrieval_latency",
            "generation_latency"
        ]
    ].melt(
        id_vars=["id"],
        var_name="stage",
        value_name="seconds"
    ).dropna(
        subset=["seconds"]
    )

    if timing.empty:

        st.info(
            "No stage-level timing measurements exist."
        )

    else:

        timing["query"] = timing["id"].map(
            lambda value: f"Query {value}"
        )

        render_chart(
            px.bar(
                timing,
                x="query",
                y="seconds",
                color="stage",
                barmode="group",
                color_discrete_sequence=PALETTE,
                labels={
                    "query": "Saved query",
                    "seconds": "Measured time (s)",
                    "stage": "Processing stage"
                }
            )
        )

    st.subheader("Detailed timing statistics")

    summaries = []

    for column in [
        "latency",
        "retrieval_latency",
        "generation_latency"
    ]:

        summaries.append({
            "measurement": column,
            **latency_statistics(frame[column])
        })

    summary_frame = pd.DataFrame(summaries)

    st.dataframe(
        summary_frame,
        hide_index=True,
        use_container_width=True
    )

    st.subheader("Recorded response outcomes")

    outcomes = (
        frame["status"]
        .fillna("Unknown")
        .value_counts()
        .rename_axis("status")
        .reset_index(name="count")
    )

    render_chart(
        px.bar(
            outcomes,
            x="status",
            y="count",
            color_discrete_sequence=PALETTE
        )
    )

    st.download_button(
        "Export performance measurements",
        data=csv_bytes(
            frame[
                [
                    "id",
                    "model",
                    "status",
                    "latency",
                    "retrieval_latency",
                    "generation_latency",
                    "created_at"
                ]
            ]
        ),
        file_name="rag_performance_measurements.csv",
        mime="text/csv"
    )

    st.download_button(
        "Export timing statistics",
        data=csv_bytes(summary_frame),
        file_name="rag_timing_statistics.csv",
        mime="text/csv"
    )

    st.info(
        "Latency and generated-response counts do not "
        "measure clinical accuracy. Precision@k, Recall@k, "
        "MRR and answer grounding require a labelled "
        "evaluation dataset."
    )
