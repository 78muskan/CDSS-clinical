
import json

import streamlit as st
import pandas as pd
import plotly.express as px

from components.ui import hero, render_chart


def display_ms(value):

    if value is None:
        return "Not measured"

    return f"{float(value):.2f} ms"


def display_metric(value):

    if value is None:
        return "Not measured"

    return f"{float(value):.2%}"


def performance_page(client):

    hero(
        "RAG Performance Analytics",
        "Measured retrieval quality and benchmark latency."
    )

    dataset = client.request(
        "GET",
        "/evaluation/dataset"
    )

    approved = dataset["approved_questions"]
    pending = dataset["pending_questions"]

    columns = st.columns(3)

    columns[0].metric(
        "Dataset questions",
        len(dataset["questions"])
    )

    columns[1].metric(
        "Approved questions",
        approved
    )

    columns[2].metric(
        "Pending questions",
        pending
    )

    summaries = client.request(
        "GET",
        "/evaluation/runs"
    )

    benchmarks = [
        item for item in summaries
        if item["kind"] == "retrieval"
    ]

    if not benchmarks:

        if approved == 0:

            st.warning(
                "No approved ground-truth questions. "
                "An authorized reviewer must inspect "
                "medical evidence and save annotations."
            )

        else:

            st.info(
                "Ground-truth questions are available. "
                "Run a retrieval benchmark from "
                "the RAG Evaluation page."
            )

        return

    benchmarks.sort(
        key=lambda item: item["created_at"],
        reverse=True
    )

    selected = st.selectbox(
        "Select benchmark experiment",
        options=benchmarks,
        format_func=lambda item: (
            str(item["created_at"])
            + " | "
            + str(item["id"])
        )
    )

    record = client.request(
        "GET",
        f"/evaluation/runs/{selected['id']}"
    )

    data = record["data"]

    if (
        data["dataset_hash"] != dataset["dataset_hash"]
        or data["index_hash"] != dataset["index_hash"]
    ):

        st.warning(
            "This is a historical benchmark from a "
            "different dataset or index version."
        )

    frame = pd.DataFrame(
        data["summary"]
    ).sort_values("k")

    if frame.empty:

        st.warning(
            "Selected benchmark contains no metric rows."
        )

        return

    st.caption(
        "Embedding model: "
        + str(data["embedding_model"])
    )

    st.caption(
        "Evaluation unit: "
        + str(data["metric_unit"])
    )

    selected_k = st.selectbox(
        "Select retrieval Top-K",
        options=frame["k"].tolist()
    )

    row = frame[
        frame["k"] == selected_k
    ].iloc[0]

    st.subheader("Retrieval quality")

    quality = st.columns(4)

    quality[0].metric(
        "Precision@K",
        display_metric(row["precision_at_k"])
    )

    quality[1].metric(
        "Recall@K",
        display_metric(row["recall_at_k"])
    )

    quality[2].metric(
        "MRR",
        display_metric(row["mrr_at_k"])
    )

    quality[3].metric(
        "Hit Rate",
        display_metric(row["hit_rate_at_k"])
    )

    st.caption(
        f"Evaluated questions: "
        f"{data['approved_questions']}"
    )

    if data["approved_questions"] < 20:

        st.warning(
            "Small evaluation dataset. Results are "
            "preliminary and not clinical validation."
        )

    st.subheader("Top-K performance comparison")

    render_chart(

        px.line(
            frame,
            x="k",
            y=[
                "precision_at_k",
                "recall_at_k",
                "mrr_at_k",
                "hit_rate_at_k"
            ],
            markers=True,
            labels={
                "k": "Retrieved chunks",
                "value": "Metric score",
                "variable": "Metric"
            }
        ).update_yaxes(
            range=[0, 1.05],
            tickformat=".0%"
        )

    )

    st.subheader("Measured retrieval latency")

    latency = data["latency"]

    measured_k = data["latency_requested_k"]

    st.caption(
        f"Latency measured at Top-K = {measured_k}. "
        "Smaller Top-K quality scores use ranked "
        "prefixes, not separately timed searches."
    )

    timing = st.columns(4)

    timing[0].metric(
        "Measured searches",
        latency["count"]
    )

    timing[1].metric(
        "Mean latency",
        display_ms(latency["mean_ms"])
    )

    timing[2].metric(
        "Median latency",
        display_ms(latency["median_ms"])
    )

    timing[3].metric(
        "P95 latency",
        display_ms(latency["p95_ms"])
    )

    timing_frame = pd.DataFrame(
        data.get("timing_records", [])
    )

    if not timing_frame.empty:

        st.subheader("Latency distribution")

        render_chart(

            px.histogram(
                timing_frame,
                x="latency_ms",
                labels={
                    "latency_ms": "Retrieval latency (ms)"
                }
            )

        )

        st.subheader("Question-level latency")

        render_chart(

            px.box(
                timing_frame,
                x="question_id",
                y="latency_ms",
                points="all"
            )

        )

    st.subheader("Detailed benchmark results")

    st.dataframe(
        frame,
        hide_index=True,
        use_container_width=True
    )

    details = pd.DataFrame(
        data.get("details", [])
    )

    if not details.empty:

        st.subheader("Question-level evaluation")

        selected_details = details[
            details["k"] == selected_k
        ]

        st.dataframe(
            selected_details,
            hide_index=True,
            use_container_width=True
        )

    st.subheader("Export research measurements")

    st.download_button(
        "Download benchmark metrics CSV",
        data=frame.to_csv(index=False),
        file_name="rag_benchmark_metrics.csv",
        mime="text/csv"
    )

    if not timing_frame.empty:

        st.download_button(
            "Download retrieval timing CSV",
            data=timing_frame.to_csv(index=False),
            file_name="rag_retrieval_timing.csv",
            mime="text/csv"
        )

    st.download_button(
        "Download complete benchmark JSON",
        data=json.dumps(
            record,
            indent=2,
            default=str
        ),
        file_name="rag_benchmark_results.json",
        mime="application/json"
    )

    st.info(
        "Retrieval quality does not establish clinical "
        "accuracy or answer safety. Answer grounding "
        "requires a separate evidence review."
    )
