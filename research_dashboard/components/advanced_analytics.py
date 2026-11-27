import json

import pandas as pd
import plotly.express as px
import streamlit as st

from components.ui import (
    hero,
    render_chart,
    PALETTE
)

from utils.analytics import csv_bytes

from services.api_client import APIError

from utils.research_analytics import (
    METRICS,
    load_saved_experiments,
    partition_experiments,
    benchmark_catalog,
    quality_frame,
    optimize_top_k,
    category_metrics,
    latency_quality_frame,
    timing_frame,
    citation_frame,
    grounding_frame,
    grounding_summary,
    evidence_coverage
)


METRIC_NAMES = {
    "precision_at_k": "Precision@k",
    "recall_at_k": "Recall@k",
    "mrr_at_k": "MRR@k",
    "hit_rate_at_k": "Hit Rate@k",
    "balanced_score": "Balanced precision-recall score"
}


def percent(value):

    if value is None or pd.isna(value):
        return "Unavailable"

    return f"{float(value):.2%}"


def milliseconds(value):

    if value is None or pd.isna(value):
        return "Unavailable"

    return f"{float(value):.2f} ms"


def export_csv(frame, filename, key):

    st.download_button(
        "Export " + filename.replace(
            "_", " "
        ).replace(".csv", ""),
        data=csv_bytes(frame),
        file_name=filename,
        mime="text/csv",
        key=key
    )


def choose_run(records, key):

    mapping = {
        item["id"]: item
        for item in records
    }

    selected = st.selectbox(
        "Select saved retrieval benchmark",
        options=list(mapping),
        format_func=lambda run_id: (
            f"{mapping[run_id]['created_at']} | "
            f"{mapping[run_id]['data']['approved_questions']} questions | "
            f"{run_id[:8]}"
        ),
        key=key
    )

    return mapping[selected]


def group_selector(records, key):

    catalog = benchmark_catalog(records)

    groups = catalog[
        "comparison_group"
    ].drop_duplicates().tolist()

    def group_label(group):

        selected = catalog[
            catalog["comparison_group"] == group
        ]

        count = selected.iloc[0]["approved_questions"]

        return (
            f"{group[:12]} | "
            f"{count} questions | "
            f"{len(selected)} runs"
        )

    group = st.selectbox(
        "Comparable benchmark group",
        options=groups,
        format_func=group_label,
        key=key
    )

    ids = set(
        catalog.loc[
            catalog["comparison_group"] == group,
            "run_id"
        ]
    )

    selected_records = [
        record for record in records
        if record["id"] in ids
    ]

    st.caption(
        "Grouped by dataset, index, embedding model, "
        "question IDs, approved relevance labels and metric definition."
    )

    return selected_records


# =============================================
# HISTORICAL BENCHMARK COMPARISON
# =============================================

def history_page(records):

    st.subheader("Historical benchmark comparison")

    if not records:

        st.info(
            "No saved retrieval benchmarks. "
            "Approve ground truth and run Phase 8 evaluation."
        )

        return

    catalog = benchmark_catalog(records)

    cols = st.columns(3)

    cols[0].metric(
        "Available benchmarks",
        len(catalog)
    )

    cols[1].metric(
        "Comparable groups",
        catalog["comparison_group"].nunique()
    )

    cols[2].metric(
        "Total measured searches",
        int(catalog["measured_searches"].sum())
    )

    st.dataframe(
        catalog.drop(
            columns=["dataset_hash", "index_hash"]
        ),
        hide_index=True,
        use_container_width=True
    )

    grouped = group_selector(
        records,
        "historical_group"
    )

    frame = quality_frame(grouped)

    k_options = sorted(
        frame["k"].unique().tolist()
    )

    selected_k = st.selectbox(
        "Compare the same top-k across runs",
        k_options,
        key="historical_k"
    )

    metric = st.selectbox(
        "Historical quality metric",
        METRICS + ["balanced_score"],
        format_func=lambda item: METRIC_NAMES[item]
    )

    selected = frame[
        frame["k"] == selected_k
    ].sort_values("created_at")

    figure = px.line(
        selected,
        x="created_at",
        y=metric,
        markers=True,
        hover_data=[
            "run_id",
            "questions"
        ],
        labels={
            "created_at": "Experiment timestamp",
            metric: METRIC_NAMES[metric]
        }
    )

    figure.update_yaxes(
        range=[0, 1],
        tickformat=".0%"
    )

    render_chart(figure)

    if len(selected) < 2:

        st.caption(
            "Only one comparable observation is available. "
            "A historical trend cannot yet be established."
        )

    st.dataframe(
        selected,
        hide_index=True,
        use_container_width=True
    )

    st.caption(
        "Repeated runs on the same evaluation dataset "
        "are not independent clinical validation studies."
    )

    export_csv(
        catalog,
        "benchmark_catalog.csv",
        "catalog_export"
    )

    export_csv(
        selected,
        "historical_comparison.csv",
        "historical_export"
    )


# =============================================
# TOP-K OPTIMIZATION
# =============================================

def optimization_page(records):

    st.subheader("Top-k configuration analysis")

    if not records:

        st.info("No retrieval benchmarks available.")
        return

    record = choose_run(
        records,
        "optimization_run"
    )

    frame = quality_frame([record])

    objective = st.selectbox(
        "Optimization objective",
        ["balanced_score"] + METRICS,
        format_func=lambda item: METRIC_NAMES[item]
    )

    minimum_recall = st.slider(
        "Minimum required recall",
        min_value=0.0,
        max_value=1.0,
        value=0.0,
        step=0.05
    )

    best = optimize_top_k(
        frame,
        objective,
        minimum_recall
    )

    if best is None:

        st.warning(
            "None of the measured configurations "
            "satisfies the selected recall requirement."
        )

    else:

        cols = st.columns(4)

        cols[0].metric(
            "Selected top-k",
            int(best["k"])
        )

        cols[1].metric(
            "Precision",
            percent(best["precision_at_k"])
        )

        cols[2].metric(
            "Recall",
            percent(best["recall_at_k"])
        )

        cols[3].metric(
            METRIC_NAMES[objective],
            percent(best[objective])
        )

        st.success(
            f"k={int(best['k'])} maximizes the selected "
            "objective among the eligible measured configurations."
        )

    long = frame.melt(
        id_vars=["k"],
        value_vars=METRICS + ["balanced_score"],
        var_name="metric",
        value_name="score"
    )

    long["metric"] = long["metric"].map(
        METRIC_NAMES
    )

    figure = px.line(
        long,
        x="k",
        y="score",
        color="metric",
        markers=True,
        labels={
            "k": "Top-k chunk positions",
            "score": "Measured quality"
        }
    )

    figure.update_yaxes(
        range=[0, 1],
        tickformat=".0%"
    )

    figure.update_xaxes(
        tickmode="array",
        tickvals=sorted(frame["k"].tolist())
    )

    if best is not None:

        figure.add_vline(
            x=int(best["k"]),
            line_dash="dash"
        )

    render_chart(figure)

    st.dataframe(
        frame.drop(
            columns=[
                "comparison_group",
                "run_id",
                "created_at"
            ]
        ),
        hide_index=True,
        use_container_width=True
    )

    st.caption(
        "Balanced score is the harmonic mean of macro-average "
        "precision and recall. The selected k is a research "
        "configuration candidate, not a validated clinical setting. "
        "This page does not automatically change the RAG engine."
    )

    export_csv(
        frame,
        "top_k_optimization.csv",
        "optimization_export"
    )

    if best is not None:

        payload = {
            "run_id": record["id"],
            "objective": objective,
            "minimum_recall": minimum_recall,
            "selected_k": int(best["k"]),
            "objective_score": float(best[objective]),
            "dataset_hash": record["data"]["dataset_hash"],
            "index_hash": record["data"]["index_hash"]
        }

        st.download_button(
            "Export selected configuration JSON",
            data=json.dumps(payload, indent=2),
            file_name="selected_retrieval_configuration.json",
            mime="application/json"
        )


# =============================================
# CATEGORY-WISE ANALYTICS
# =============================================

def categories_page(records):

    st.subheader("Category-wise retrieval performance")

    if not records:

        st.info("No labelled benchmark results available.")
        return

    record = choose_run(
        records,
        "category_run"
    )

    frame = category_metrics(record)

    if frame.empty:

        st.info("No question-level results available.")
        return

    selected_k = st.selectbox(
        "Select top-k",
        sorted(frame["k"].unique()),
        key="category_k"
    )

    metric = st.selectbox(
        "Category metric",
        METRICS,
        format_func=lambda item: METRIC_NAMES[item],
        key="category_metric"
    )

    selected = frame[
        frame["k"] == selected_k
    ].copy()

    figure = px.bar(
        selected.sort_values(metric),
        x=metric,
        y="category",
        orientation="h",
        color="category",
        hover_data=["questions"],
        labels={
            metric: METRIC_NAMES[metric],
            "category": "Question category"
        }
    )

    figure.update_xaxes(
        range=[0, 1],
        tickformat=".0%"
    )

    figure.update_layout(
        showlegend=False
    )

    render_chart(figure)

    st.subheader("Category and top-k heatmap")

    matrix = frame.pivot(
        index="category",
        columns="k",
        values=metric
    )

    heatmap = px.imshow(
        matrix,
        aspect="auto",
        zmin=0,
        zmax=1,
        color_continuous_scale="Teal",
        text_auto=".2f",
        labels={
            "x": "Top-k",
            "y": "Category",
            "color": METRIC_NAMES[metric]
        }
    )

    render_chart(heatmap)

    st.dataframe(
        selected,
        hide_index=True,
        use_container_width=True
    )

    if (selected["questions"] < 5).any():

        st.warning(
            "Some categories contain fewer than five "
            "questions. Category rankings may be unstable."
        )

    st.caption(
        "Category averages describe the approved questions "
        "in this run. They do not represent all questions "
        "in the medical specialty."
    )

    export_csv(
        frame,
        "category_retrieval_metrics.csv",
        "category_export"
    )


# =============================================
# QUALITY AND LATENCY ANALYTICS
# =============================================

def latency_page(records):

    st.subheader("Retrieval quality versus measured latency")

    if not records:

        st.info("No saved timing experiments available.")
        return

    grouped = group_selector(
        records,
        "latency_group"
    )

    frame = latency_quality_frame(grouped)

    if frame.empty:

        st.info(
            "No matching quality and measured latency records."
        )

        return

    st.warning(
        "Phase 8 records retrieval latency only at "
        "the largest requested k of each run. "
        "The chart uses that measured k exclusively."
    )

    objective = st.selectbox(
        "Quality metric",
        METRICS,
        format_func=lambda item: METRIC_NAMES[item],
        key="latency_metric"
    )

    figure = px.scatter(
        frame,
        x="mean_latency_ms",
        y=objective,
        color="measured_k",
        hover_data=[
            "run_id",
            "questions",
            "repeats",
            "p95_latency_ms",
            "measured_searches"
        ],
        labels={
            "mean_latency_ms": "Measured mean retrieval (ms)",
            objective: METRIC_NAMES[objective],
            "measured_k": "Actually measured k"
        }
    )

    figure.update_yaxes(
        range=[0, 1],
        tickformat=".0%"
    )

    render_chart(figure)

    st.dataframe(
        frame,
        hide_index=True,
        use_container_width=True
    )

    if frame["measured_k"].nunique() < 2:

        st.info(
            "Only one measured k is available. "
            "Run Phase 8 benchmarks with different maximum "
            "top-k values to compare actual latency across k."
        )

    record = choose_run(
        grouped,
        "timing_detail_run"
    )

    data = record["data"]
    latency = data["latency"]

    cols = st.columns(4)

    cols[0].metric(
        "Measured k",
        data["latency_requested_k"]
    )

    cols[1].metric(
        "Mean latency",
        milliseconds(latency["mean_ms"])
    )

    cols[2].metric(
        "Median latency",
        milliseconds(latency["median_ms"])
    )

    cols[3].metric(
        "P95 latency",
        milliseconds(latency["p95_ms"])
    )

    timings = timing_frame(record)

    if not timings.empty:

        st.subheader("Measured latency distribution")

        render_chart(
            px.box(
                timings,
                x="question_id",
                y="latency_ms",
                points="all",
                color_discrete_sequence=PALETTE,
                labels={
                    "question_id": "Question",
                    "latency_ms": "Retrieval latency (ms)"
                }
            )
        )

        st.subheader("Latency by repetition")

        render_chart(
            px.line(
                timings.sort_values(
                    ["question_id", "repeat"]
                ),
                x="repeat",
                y="latency_ms",
                color="question_id",
                markers=True,
                labels={
                    "repeat": "Measured repetition",
                    "latency_ms": "Retrieval latency (ms)"
                }
            )
        )

        export_csv(
            timings,
            "raw_retrieval_timings.csv",
            "raw_timing_export"
        )

    st.caption(
        "Latency differences may reflect cache conditions, "
        "hardware workload and timing variability. "
        "The comparison is descriptive and does not establish causation."
    )

    export_csv(
        frame,
        "quality_latency_comparison.csv",
        "latency_comparison_export"
    )


# =============================================
# GROUNDING AND CITATION ANALYTICS
# =============================================

def filter_version(frame, key):

    if frame.empty:
        return frame

    choices = sorted({
        (
            str(row["dataset_hash"]),
            str(row["index_hash"])
        )
        for _, row in frame.iterrows()
    })

    selected = st.selectbox(
        "Dataset and index version",
        options=choices,
        format_func=lambda item: (
            f"Dataset {item[0][:10]} | "
            f"Index {item[1][:10]}"
        ),
        key=key
    )

    return frame[
        (frame["dataset_hash"] == selected[0])
        & (frame["index_hash"] == selected[1])
    ].copy()


def grounding_page(audits, reviews):

    st.subheader("Citation and grounding research")

    citations = citation_frame(audits)

    if citations.empty:

        st.info(
            "No saved answer audits. Generate an answer "
            "in Phase 8 Grounding Audit first."
        )

    else:

        citations = filter_version(
            citations,
            "citation_version"
        )

        model_values = sorted(
            citations["model"].dropna().unique()
        )

        selected_model = st.selectbox(
            "Generation model",
            options=["All recorded models"] + model_values
        )

        if selected_model != "All recorded models":

            citations = citations[
                citations["model"] == selected_model
            ]

        total = int(
            citations["citation_occurrences"].sum()
        )

        valid = int(
            citations["valid_occurrences"].sum()
        )

        validity = (
            valid / total
            if total else None
        )

        cols = st.columns(4)

        cols[0].metric(
            "Audited answers",
            len(citations)
        )

        cols[1].metric(
            "Citation occurrences",
            total
        )

        cols[2].metric(
            "Valid occurrences",
            valid
        )

        cols[3].metric(
            "Citation ID validity",
            percent(validity)
        )

        st.caption(
            f"Audits without recognized citations: "
            f"{int((citations['citation_occurrences'] == 0).sum())}. "
            "Citation validity checks reference IDs, not factual support."
        )

        plotted = citations.dropna(
            subset=["citation_validity"]
        ).sort_values("created_at")

        if not plotted.empty:

            figure = px.line(
                plotted,
                x="created_at",
                y="citation_validity",
                color="model",
                markers=True,
                hover_data=[
                    "question_id",
                    "top_k",
                    "citation_occurrences"
                ],
                labels={
                    "created_at": "Audit timestamp",
                    "citation_validity": "Citation ID validity"
                }
            )

            figure.update_yaxes(
                range=[0, 1],
                tickformat=".0%"
            )

            render_chart(figure)

        st.dataframe(
            citations,
            hide_index=True,
            use_container_width=True
        )

        export_csv(
            citations,
            "citation_audits.csv",
            "citation_export"
        )

    st.divider()

    st.subheader("Human-reviewed evidence grounding")

    frame = grounding_frame(reviews)

    if frame.empty:

        st.info(
            "No human grounding assessments saved yet."
        )

        return

    frame = filter_version(
        frame,
        "grounding_version"
    )

    summary = grounding_summary(frame)

    cols = st.columns(4)

    cols[0].metric(
        "Reviewed answers",
        summary["reviewed_answers"]
    )

    cols[1].metric(
        "Reviewed factual claims",
        summary["reviewed_claims"]
    )

    cols[2].metric(
        "Supported claims",
        summary["supported"]
    )

    cols[3].metric(
        "Claim-weighted support",
        percent(summary["support_rate"])
    )

    outcomes = pd.DataFrame([
        {
            "assessment": "Supported",
            "claims": summary["supported"]
        },
        {
            "assessment": "Unsupported",
            "claims": summary["unsupported"]
        },
        {
            "assessment": "Uncertain",
            "claims": summary["uncertain"]
        }
    ])

    left, right = st.columns(2)

    with left:

        render_chart(
            px.pie(
                outcomes,
                names="assessment",
                values="claims",
                hole=0.6,
                color="assessment",
                color_discrete_map={
                    "Supported": "#0D9488",
                    "Unsupported": "#DC2626",
                    "Uncertain": "#D97706"
                }
            )
        )

    with right:

        figure = px.line(
            frame.sort_values("created_at"),
            x="created_at",
            y="support_rate",
            markers=True,
            hover_data=[
                "reviewed_claims",
                "audit_id"
            ],
            labels={
                "created_at": "Review timestamp",
                "support_rate": "Reviewer-labelled support"
            }
        )

        figure.update_yaxes(
            range=[0, 1],
            tickformat=".0%"
        )

        render_chart(figure)

    st.dataframe(
        frame,
        hide_index=True,
        use_container_width=True
    )

    st.caption(
        "Only the latest review of each audited answer "
        "within the loaded records is counted. "
        "Support rates are claim-weighted human judgements, "
        "not validated clinical accuracy. Different questions "
        "and reviewers may explain differences over time."
    )

    export_csv(
        frame,
        "human_grounding_reviews.csv",
        "grounding_export"
    )


# =============================================
# DOCUMENT EVIDENCE COVERAGE
# =============================================

def coverage_page(records):

    st.subheader("Document evidence coverage")

    if not records:

        st.info(
            "Run a labelled retrieval benchmark "
            "before analysing document coverage."
        )

        return

    record = choose_run(
        records,
        "coverage_run"
    )

    k = st.selectbox(
        "Coverage at top-k",
        record["data"]["top_k_values"],
        key="coverage_k"
    )

    frame, missing, coverage = evidence_coverage(
        record,
        k
    )

    cols = st.columns(4)

    cols[0].metric(
        "Labelled page instances",
        coverage["relevant_instances"]
    )

    cols[1].metric(
        "Retrieved page instances",
        coverage["retrieved_instances"]
    )

    cols[2].metric(
        "Relevant pages retrieved",
        coverage["matched_instances"]
    )

    cols[3].metric(
        "Labelled evidence coverage",
        percent(coverage["coverage_rate"])
    )

    if not frame.empty:

        display = frame.melt(
            id_vars=["document"],
            value_vars=[
                "labelled_page_instances",
                "retrieved_page_instances",
                "matched_page_instances",
                "missed_page_instances"
            ],
            var_name="measurement",
            value_name="count"
        )

        render_chart(
            px.bar(
                display,
                x="count",
                y="document",
                color="measurement",
                barmode="group",
                orientation="h",
                labels={
                    "count": "Question-page instances",
                    "document": "Medical document",
                    "measurement": "Evidence measurement"
                }
            )
        )

        st.dataframe(
            frame,
            hide_index=True,
            use_container_width=True
        )

        export_csv(
            frame,
            "document_evidence_coverage.csv",
            "coverage_export"
        )

    st.subheader("Missed labelled evidence")

    if missing.empty:

        st.info(
            "No labelled question-page instances were "
            "missed in this selected benchmark configuration."
        )

    else:

        choices = ["All questions"] + sorted(
            missing["question_id"].unique()
        )

        selected = st.selectbox(
            "Inspect missed evidence by question",
            choices
        )

        filtered = missing

        if selected != "All questions":

            filtered = missing[
                missing["question_id"] == selected
            ]

        st.dataframe(
            filtered,
            hide_index=True,
            use_container_width=True
        )

        export_csv(
            filtered,
            "missed_labelled_evidence.csv",
            "missed_export"
        )

    st.caption(
        "Coverage is relative to the saved ground-truth "
        "annotation snapshot, not to all medical information "
        "in the original guidelines. Historical pages may "
        "no longer exist in the active knowledge base."
    )


# =============================================
# MAIN ADVANCED ANALYTICS PAGE
# =============================================

def advanced_analytics_page(client):

    hero(
        "Advanced Research Analytics",
        "Explore historical experiments, retrieval quality, "
        "measured latency and human-reviewed evidence grounding."
    )

    # Load once per session, rather than downloading every
    # saved experiment on every Streamlit widget interaction.

    cache_key = "phase9_saved_evaluation_records"

    refresh = st.button(
        "Refresh saved evaluation results",
        key="phase9_refresh"
    )

    try:

        if refresh or cache_key not in st.session_state:

            with st.spinner(
                "Loading persisted evaluation experiments..."
            ):

                records = load_saved_experiments(client)

            st.session_state[cache_key] = records

            st.session_state["phase9_loaded_at"] = (
                pd.Timestamp.now(tz="UTC").isoformat()
            )

    except APIError as exc:

        st.error(str(exc))

        if cache_key not in st.session_state:

            return

        st.warning(
            "Showing the previously loaded records. "
            "The latest refresh failed."
        )

    records = st.session_state[cache_key]

    groups = partition_experiments(records)

    retrieval = groups["retrieval"]
    audits = groups["answer_audit"]
    reviews = groups["grounding_review"]

    cols = st.columns(4)

    cols[0].metric(
        "Retrieval benchmarks",
        len(retrieval)
    )

    cols[1].metric(
        "Answer audits",
        len(audits)
    )

    cols[2].metric(
        "Grounding review records",
        len(reviews)
    )

    cols[3].metric(
        "Loaded records",
        len(records)
    )

    st.caption(
        "Last successful refresh: "
        + st.session_state.get(
            "phase9_loaded_at", "Unavailable"
        )
    )

    st.caption(
        "The existing Phase 8 API exposes up to its most "
        "recent 50 evaluation records. These analytics "
        "describe the loaded records, not necessarily "
        "the complete database history."
    )

    if not records:

        st.info(
            "No persisted evaluation records are available. "
            "Use RAG Evaluation to annotate questions, "
            "run benchmarks and save grounding reviews."
        )

    selected = st.radio(
        "Analytics workspace",
        options=[
            "Historical Benchmarks",
            "Top-k Optimization",
            "Category Analytics",
            "Quality and Latency",
            "Grounding Trends",
            "Evidence Coverage"
        ],
        horizontal=True,
        key="advanced_analytics_workspace"
    )

    if selected == "Historical Benchmarks":

        history_page(retrieval)

    elif selected == "Top-k Optimization":

        optimization_page(retrieval)

    elif selected == "Category Analytics":

        categories_page(retrieval)

    elif selected == "Quality and Latency":

        latency_page(retrieval)

    elif selected == "Grounding Trends":

        grounding_page(audits, reviews)

    else:

        coverage_page(retrieval)

    if records:

        st.divider()

        st.download_button(
            "Export complete loaded research records JSON",
            data=json.dumps(
                records,
                ensure_ascii=False,
                indent=2
            ),
            file_name="advanced_research_records.json",
            mime="application/json",
            key="phase9_complete_export"
        )

    st.caption(
        "Academic research prototype. "
        "Analytics describe retrieval relevance, recorded "
        "performance and human evidence review. "
        "They do not establish clinical safety or effectiveness."
    )
