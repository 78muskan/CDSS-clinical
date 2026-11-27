import json

import pandas as pd
import plotly.express as px
import streamlit as st

from components.ui import (
    hero,
    render_chart,
    render_evidence,
    render_result
)

from utils.analytics import csv_bytes
from services.api_client import APIError


PREFIX = "/evaluation"


def version_fields(dataset):

    return {
        "dataset_hash": dataset["dataset_hash"],
        "index_hash": dataset["index_hash"]
    }


def percentage(value):

    if value is None:
        return "Unavailable"

    return f"{value * 100:.2f}%"


def choose_question(dataset, key):

    questions = {
        item["id"]: item
        for item in dataset["questions"]
    }

    selected = st.selectbox(
        "Evaluation question",
        options=list(questions),
        format_func=lambda item: (
            f"{item} - {questions[item]['question']}"
        ),
        key=key
    )

    return questions[selected]


# ============================================
# GROUND TRUTH ANNOTATION
# ============================================

def annotation_page(client, dataset):

    st.subheader("Ground-truth annotation")

    cols = st.columns(4)

    cols[0].metric(
        "Total questions",
        len(dataset["questions"])
    )

    cols[1].metric(
        "Approved",
        dataset["approved_questions"]
    )

    cols[2].metric(
        "Out of scope",
        dataset["out_of_scope_questions"]
    )

    cols[3].metric(
        "Pending",
        dataset["pending_questions"]
    )

    st.info(
        "Review actual indexed medical evidence "
        "before approving relevance labels."
    )

    records = []

    for item in dataset["questions"]:

        annotation = item.get("annotation") or {}

        records.append({
            "ID": item["id"],
            "Category": item["category"],
            "Question": item["question"],
            "Status": annotation.get(
                "decision", "unreviewed"
            ),
            "Relevant pages": len(
                annotation.get("relevant_pages", [])
            )
        })

    st.dataframe(
        records,
        hide_index=True,
        use_container_width=True
    )

    question = choose_question(
        dataset,
        "annotation_question"
    )

    annotation = question.get("annotation") or {}

    pages = client.request(
        "GET",
        f"{PREFIX}/pages"
    )

    if not pages:

        st.warning("No indexed pages available.")
        return

    page_map = {
        (item["source"], item["page"]): item
        for item in pages
    }

    all_pages = list(page_map)

    documents = sorted({
        item["source"]
        for item in pages
    })

    document = st.selectbox(
        "Inspect medical document",
        documents
    )

    document_pages = [
        item for item in all_pages
        if item[0] == document
    ]

    selected_page = st.selectbox(
        "Inspect PDF page",
        document_pages,
        format_func=lambda item: (
            f"Page {item[1]}"
        ),
        key=f"inspect_{document}"
    )

    inspected = client.request(
        "GET",
        f"{PREFIX}/page",
        params={
            "source": selected_page[0],
            "page": selected_page[1]
        }
    )

    for index, chunk in enumerate(
        inspected["chunks"], 1
    ):

        with st.expander(
            f"Evidence passage {index}",
            expanded=True
        ):

            st.text(chunk["text"])

    st.caption(
        "Verify the original PDF and review the "
        "complete indexed corpus before approval."
    )

    key = (
        f"{question['id']}_"
        f"{dataset['index_hash'][:12]}_"
        f"{dataset['dataset_hash'][:12]}"
    )

    selection_key = f"pages_{key}"

    if selection_key not in st.session_state:

        st.session_state[selection_key] = [
            (item["source"], item["page"])
            for item in annotation.get(
                "relevant_pages", []
            )
            if (
                item["source"], item["page"]
            ) in page_map
        ]

    if st.button(
        "Add inspected page to relevance labels",
        key=f"add_{key}"
    ):

        selected = list(
            st.session_state[selection_key]
        )

        if selected_page not in selected:

            selected.append(selected_page)

        st.session_state[selection_key] = selected

    relevant = st.multiselect(
        "Relevant document-pages",
        options=all_pages,
        format_func=lambda item: (
            f"{item[0]} | Page {item[1]}"
        ),
        key=selection_key
    )

    decisions = [
        "draft",
        "answerable",
        "out_of_scope"
    ]

    decision = st.selectbox(
        "Annotation decision",
        decisions,
        index=decisions.index(
            annotation.get("decision", "draft")
        ),
        key=f"decision_{key}"
    )

    notes = st.text_area(
        "Annotation reasoning",
        value=annotation.get("notes", ""),
        max_chars=2000,
        key=f"notes_{key}"
    )

    confirmed = st.checkbox(
        "I reviewed the complete indexed corpus "
        "for this question.",
        key=f"confirm_{key}"
    )

    if st.button(
        "Save annotation",
        type="primary",
        key=f"save_{key}"
    ):

        client.request(
            "PUT",
            f"{PREFIX}/annotation",
            json={
                **version_fields(dataset),
                "question_id": question["id"],
                "relevant_pages": [
                    {
                        "source": source,
                        "page": page
                    }
                    for source, page in relevant
                ],
                "decision": decision,
                "notes": notes,
                "review_complete": confirmed
            }
        )

        st.success("Annotation saved.")
        st.rerun()

    approved = [
        item
        for item in dataset["questions"]
        if item.get("annotation")
        and item["annotation"]["decision"] == "answerable"
        and item["annotation"]["review_complete"]
    ]

    st.download_button(
        "Export approved ground truth",
        data=json.dumps({
            **version_fields(dataset),
            "questions": approved
        }, indent=2, ensure_ascii=False),
        file_name="approved_ground_truth.json",
        mime="application/json"
    )


# ============================================
# RETRIEVAL LAB
# ============================================

def retrieval_page(client, dataset):

    st.subheader("Retrieval-only laboratory")

    st.caption(
        "Uses the existing embedding and retrieval engine. "
        "No Groq generation calls are required."
    )

    question = choose_question(
        dataset,
        "retrieval_question"
    )

    top_k = st.slider(
        "Retrieval top-k",
        1, 10, 5,
        key="retrieval_k"
    )

    if st.button(
        "Run retrieval test",
        type="primary"
    ):

        with st.spinner("Retrieving evidence..."):

            result = client.request(
                "POST",
                f"{PREFIX}/retrieve",
                timeout=180,
                json={
                    "question": question["question"],
                    "top_k": top_k,
                    "synthetic_or_deidentified": True
                }
            )

        st.session_state["retrieval_result"] = result

    result = st.session_state.get(
        "retrieval_result"
    )

    if not result:
        return

    st.text(result["question"])

    cols = st.columns(3)

    cols[0].metric(
        "Requested top-k",
        result["requested_k"]
    )

    cols[1].metric(
        "Returned passages",
        result["returned_chunks"]
    )

    cols[2].metric(
        "Retrieval latency",
        f"{result['latency_ms']:.2f} ms"
    )

    render_evidence(
        result["sources"],
        key="evaluation_retrieval"
    )

    st.caption(
        "Individual retrieval latency may include "
        "initial model-loading time."
    )


# ============================================
# BENCHMARK VISUALIZATION
# ============================================

def show_benchmark(record, key):

    data = record["data"]

    st.caption(
        f"Run ID: {record['id']} | "
        f"Created: {record['created_at']}"
    )

    st.write(
        "Embedding model:",
        data["embedding_model"]
    )

    st.write(
        "Metric definition:",
        data["metric_unit"]
    )

    cols = st.columns(4)

    cols[0].metric(
        "Approved questions",
        data["approved_questions"]
    )

    cols[1].metric(
        "Measured searches",
        data["latency"]["count"]
    )

    cols[2].metric(
        "Mean latency",
        f"{data['latency']['mean_ms']:.2f} ms"
    )

    cols[3].metric(
        "P95 latency",
        f"{data['latency']['p95_ms']:.2f} ms"
    )

    if data["approved_questions"] < 20:

        st.warning(
            "Results use a small or partial evaluation dataset."
        )

    if data.get("ranking_changes"):

        st.warning(
            "Repeated retrieval rankings differed. "
            "Quality metrics use the first ranking."
        )

    summary = pd.DataFrame(data["summary"])

    metrics = [
        "precision_at_k",
        "recall_at_k",
        "mrr_at_k",
        "hit_rate_at_k"
    ]

    st.subheader("Top-k quality comparison")

    chart_data = summary.melt(
        id_vars=["k"],
        value_vars=metrics,
        var_name="metric",
        value_name="score"
    )

    figure = px.bar(
        chart_data,
        x="k",
        y="score",
        color="metric",
        barmode="group",
        labels={
            "k": "Top-k",
            "score": "Evaluation score"
        }
    )

    figure.update_yaxes(range=[0, 1])
    figure.update_xaxes(type="category")

    render_chart(figure)

    st.dataframe(
        summary,
        hide_index=True,
        use_container_width=True
    )

    timings = pd.DataFrame(
        data["timing_records"]
    )

    st.subheader("Measured retrieval latency")

    render_chart(
        px.box(
            timings,
            x="question_id",
            y="latency_ms",
            points="all",
            color_discrete_sequence=["#0D9488"]
        )
    )

    st.caption(
        f"Latency measured at k={data['latency_requested_k']}. "
        "Model access and warm-up are excluded."
    )

    st.write(
        "Separate model/index access time:",
        f"{data['model_access_ms']:.2f} ms"
    )

    details = pd.DataFrame(
        data["details"]
    )

    st.subheader("Question-level results")

    selected_k = st.selectbox(
        "Inspect top-k",
        data["top_k_values"],
        key=f"{key}_k"
    )

    selected = details[
        details["k"] == selected_k
    ]

    st.dataframe(
        selected.drop(columns=["ranked_results"]),
        hide_index=True,
        use_container_width=True
    )

    selected_question = st.selectbox(
        "Inspect ranked evidence",
        selected["question_id"].tolist(),
        key=f"{key}_question"
    )

    detail = selected[
        selected["question_id"] == selected_question
    ].iloc[0]

    st.dataframe(
        detail["ranked_results"],
        hide_index=True,
        use_container_width=True
    )

    exports = [
        ("Aggregate metrics", summary),
        (
            "Question-level metrics",
            details.drop(columns=["ranked_results"])
        ),
        ("Latency measurements", timings)
    ]

    for index, (label, frame) in enumerate(exports):

        st.download_button(
            f"Export {label} CSV",
            data=csv_bytes(frame),
            file_name=f"evaluation_{index}_{record['id']}.csv",
            mime="text/csv",
            key=f"{key}_export_{index}"
        )

    st.download_button(
        "Export complete benchmark JSON",
        data=json.dumps(
            record,
            indent=2,
            ensure_ascii=False
        ),
        file_name=f"benchmark_{record['id']}.json",
        mime="application/json",
        key=f"{key}_json"
    )


def benchmark_page(client, dataset):

    st.subheader("Retrieval benchmark")

    if not dataset["approved_questions"]:

        st.warning(
            "Approve ground-truth questions before "
            "running the evaluation benchmark."
        )

        return

    ks = st.multiselect(
        "Top-k values",
        list(range(1, 11)),
        default=[1, 3, 5, 10]
    )

    repeats = st.slider(
        "Repetitions per question",
        1, 5, 3
    )

    if st.button(
        "Run evaluation benchmark",
        type="primary",
        disabled=not ks
    ):

        with st.spinner(
            "Measuring actual retrieval performance..."
        ):

            record = client.request(
                "POST",
                f"{PREFIX}/benchmark",
                timeout=600,
                json={
                    **version_fields(dataset),
                    "top_k_values": ks,
                    "repeats": repeats
                }
            )

        st.session_state["evaluation_benchmark"] = record

        st.success("Benchmark saved to SQLite.")

    record = st.session_state.get(
        "evaluation_benchmark"
    )

    if record:

        if (
            record["data"]["index_hash"]
            != dataset["index_hash"]
            or record["data"]["dataset_hash"]
            != dataset["dataset_hash"]
        ):

            st.warning(
                "These results belong to an older "
                "dataset or index version."
            )

        show_benchmark(
            record,
            "current_benchmark"
        )


# ============================================
# CITATION AND GROUNDING AUDIT
# ============================================

def grounding_page(client, dataset):

    st.subheader("Citation and evidence grounding audit")

    st.info(
        "Citation IDs are checked automatically. "
        "Claim support requires human review."
    )

    question = choose_question(
        dataset,
        "audit_question"
    )

    top_k = st.slider(
        "Audit top-k",
        1, 10, 5,
        key="audit_k"
    )

    confirmed = st.checkbox(
        "Generate an academic answer using Groq.",
        key="audit_confirmed"
    )

    if st.button(
        "Generate answer for audit",
        type="primary",
        disabled=not confirmed
    ):

        with st.spinner("Generating research answer..."):

            record = client.request(
                "POST",
                f"{PREFIX}/answer-audit",
                timeout=180,
                json={
                    **version_fields(dataset),
                    "question_id": question["id"],
                    "top_k": top_k,
                    "synthetic_confirmed": True
                }
            )

        st.session_state["answer_audit"] = record

    audits = [
        item
        for item in client.request(
            "GET",
            f"{PREFIX}/runs"
        )
        if item["kind"] == "answer_audit"
    ]

    options = ["Current session"] + [
        item["id"] for item in audits
    ]

    selected = st.selectbox(
        "Reopen saved answer audit",
        options
    )

    if selected == "Current session":

        record = st.session_state.get("answer_audit")

    else:

        record = client.request(
            "GET",
            f"{PREFIX}/runs/{selected}"
        )

    if not record:
        return

    data = record["data"]
    result = data["result"]
    citation = data["citation"]

    st.text(data["question"])

    cols = st.columns(3)

    cols[0].metric(
        "Citation occurrences",
        citation["citation_occurrences"]
    )

    cols[1].metric(
        "Citation validity",
        percentage(citation["citation_validity"])
    )

    cols[2].metric(
        "Invalid citation IDs",
        len(citation["invalid_ids"])
    )

    if citation["invalid_ids"]:

        st.warning(
            "Unknown references: "
            + ", ".join(citation["invalid_ids"])
        )

    render_result(
        result,
        key=f"audit_{record['id']}"
    )

    if result["status"] != "generated":

        st.info(
            "Claim review is not applicable to "
            "this non-generated response."
        )

        return

    st.subheader("Human claim review")

    st.caption(
        "Copy exact factual claims from the answer. "
        "Check whether the cited evidence supports them."
    )

    count = st.number_input(
        "Number of factual claims",
        min_value=1,
        max_value=30,
        value=1,
        key=f"count_{record['id']}"
    )

    source_ids = [""] + [
        source["id"]
        for source in result["sources"]
        if source.get("id")
    ]

    claims = []

    for index in range(int(count)):

        key = f"{record['id']}_{index}"

        with st.expander(
            f"Claim {index + 1}",
            expanded=True
        ):

            claim = st.text_area(
                "Exact factual claim",
                max_chars=2000,
                key=f"claim_{key}"
            )

            label = st.selectbox(
                "Review assessment",
                ["uncertain", "supported", "unsupported"],
                key=f"label_{key}"
            )

            source = st.selectbox(
                "Cited evidence source",
                source_ids,
                key=f"source_{key}"
            )

            quote = st.text_area(
                "Supporting evidence excerpt",
                max_chars=4000,
                key=f"quote_{key}"
            )

            claims.append({
                "claim": claim,
                "label": label,
                "source_id": source,
                "evidence_quote": quote
            })

    reviewed = st.checkbox(
        "I reviewed every factual claim and its cited evidence.",
        key=f"reviewed_{record['id']}"
    )

    if st.button(
        "Save grounding review",
        type="primary",
        disabled=not reviewed
    ):

        review = client.request(
            "POST",
            f"{PREFIX}/grounding-review",
            json={
                "audit_id": record["id"],
                "claims": claims,
                "reviewed_all_factual_claims": True
            }
        )

        st.session_state["grounding_review"] = review

        st.success("Grounding assessment saved.")

    review = st.session_state.get(
        "grounding_review"
    )

    if review and review["data"]["audit_id"] == record["id"]:

        metrics = review["data"]["metrics"]

        cols = st.columns(4)

        for column, name in zip(
            cols,
            [
                "reviewed_claims",
                "supported",
                "unsupported",
                "uncertain"
            ]
        ):

            column.metric(
                name.replace("_", " ").title(),
                metrics[name]
            )

        st.metric(
            "Reviewer-labelled support rate",
            percentage(
                metrics["reviewer_labelled_support_rate"]
            )
        )

        st.caption(
            "Human-labelled evidence support is not "
            "independently verified clinical accuracy."
        )

        st.download_button(
            "Export grounding review",
            data=json.dumps(
                review,
                indent=2,
                ensure_ascii=False
            ),
            file_name="grounding_review.json",
            mime="application/json"
        )


# ============================================
# SAVED EXPERIMENTS
# ============================================

def saved_runs_page(client):

    st.subheader("Saved evaluation experiments")

    runs = client.request(
        "GET",
        f"{PREFIX}/runs"
    )

    if not runs:

        st.info("No evaluation records saved.")
        return

    st.dataframe(
        runs,
        hide_index=True,
        use_container_width=True
    )

    run_map = {
        item["id"]: item
        for item in runs
    }

    selected = st.selectbox(
        "Select saved experiment",
        list(run_map),
        format_func=lambda item: (
            f"{run_map[item]['kind']} | "
            f"{run_map[item]['created_at']} | "
            f"{item[:8]}"
        )
    )

    record = client.request(
        "GET",
        f"{PREFIX}/runs/{selected}"
    )

    if record["kind"] == "retrieval":

        show_benchmark(
            record,
            f"saved_{selected}"
        )

    else:

        st.json(record["data"])

        st.download_button(
            "Export saved experiment",
            data=json.dumps(
                record,
                indent=2,
                ensure_ascii=False
            ),
            file_name=f"evaluation_{selected}.json",
            mime="application/json"
        )


# ============================================
# MAIN EVALUATION PAGE
# ============================================

def evaluation_page(client):

    hero(
        "RAG Evaluation Framework",
        "Measure retrieval quality, latency, "
        "citation validity and evidence grounding."
    )

    try:

        dataset = client.request(
            "GET",
            f"{PREFIX}/dataset"
        )

        with st.expander(
            "Dataset and index version"
        ):

            st.write(
                "Embedding model:",
                dataset["embedding_model"]
            )

            st.code(dataset["dataset_hash"])
            st.code(dataset["index_hash"])

        selected = st.radio(
            "Evaluation workspace",
            [
                "Ground Truth",
                "Retrieval Lab",
                "Benchmark",
                "Grounding Audit",
                "Saved Results"
            ],
            horizontal=True,
            key="evaluation_workspace"
        )

        if selected == "Ground Truth":

            annotation_page(client, dataset)

        elif selected == "Retrieval Lab":

            retrieval_page(client, dataset)

        elif selected == "Benchmark":

            benchmark_page(client, dataset)

        elif selected == "Grounding Audit":

            grounding_page(client, dataset)

        else:

            saved_runs_page(client)

    except APIError as exc:

        st.error(str(exc))

        st.info(
            "Verify the Phase 8 FastAPI endpoints "
            "and backend connection."
        )

    st.caption(
        "Academic research prototype. "
        "Metrics are calculated from actual retrieval "
        "experiments and reviewed annotations."
    )
