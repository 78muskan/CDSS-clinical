import streamlit as st
import pandas as pd
import plotly.express as px

from components.ui import (
    hero,
    render_chart,
    PALETTE
)

from utils.analytics import (
    document_dataframe,
    format_seconds
)


def overview_page(client):

    hero(
        "Clinical Intelligence Research Lab",
        "Explore knowledge coverage, recorded query "
        "activity and RAG system performance."
    )

    stats = client.stats()

    queries = stats.get("queries", {})
    health = stats.get("health", {})

    columns = st.columns(4)

    columns[0].metric(
        "Indexed documents",
        stats.get("indexed_documents", "Unavailable")
    )

    columns[1].metric(
        "Evidence chunks",
        stats.get("indexed_chunks", "Unavailable")
    )

    columns[2].metric(
        "Indexed pages",
        stats.get("indexed_pages", "Unavailable")
    )

    columns[3].metric(
        "Recorded queries",
        queries.get("total_queries", "Unavailable")
    )

    st.subheader("Recorded system performance")

    columns = st.columns(3)

    columns[0].metric(
        "Mean response latency",
        format_seconds(
            queries.get("average_latency")
        )
    )

    columns[1].metric(
        "Mean retrieval latency",
        format_seconds(
            queries.get("average_retrieval_latency")
        )
    )

    columns[2].metric(
        "Mean generation latency",
        format_seconds(
            queries.get("average_generation_latency")
        )
    )

    st.caption(
        f"Total persisted queries: "
        f"{queries.get('total_queries', 'Unavailable')}. "
        "Timing measurements may not exist for every query."
    )

    left, right = st.columns(2)

    with left:

        st.subheader("Knowledge base distribution")

        documents = document_dataframe(
            client.documents()
        )

        if documents.empty:

            st.info("No indexed documents available.")

        else:

            figure = px.bar(
                documents,
                x="chunks",
                y="source",
                orientation="h",
                color_discrete_sequence=PALETTE,
                labels={
                    "source": "Document",
                    "chunks": "Evidence chunks"
                }
            )

            figure.update_yaxes(
                showticklabels=False
            )

            render_chart(figure)

            st.dataframe(
                documents[["source", "chunks"]],
                hide_index=True,
                use_container_width=True
            )

    with right:

        st.subheader("Recorded response outcomes")

        outcomes = pd.DataFrame([
            {
                "status": "Generated",
                "count": queries.get(
                    "generated_answers"
                )
            },
            {
                "status": "Insufficient evidence",
                "count": queries.get(
                    "insufficient_evidence"
                )
            }
        ]).dropna()

        if (
            outcomes.empty
            or outcomes["count"].sum() == 0
        ):

            st.info("No recorded outcomes available.")

        else:

            figure = px.pie(
                outcomes,
                names="status",
                values="count",
                hole=0.65,
                color_discrete_sequence=PALETTE
            )

            render_chart(figure)

        st.caption(
            "Generated status does not establish "
            "that an answer is correct."
        )

    st.subheader("Index availability")

    if health.get("index_ready") is True:

        st.success(
            "Required vector index files are present."
        )

    else:

        st.warning(
            "Index availability has not been established."
        )

    st.subheader("Recent research activity")

    recent = pd.DataFrame(
        stats.get("recent_activity", [])
    )

    if recent.empty:

        st.info("No recent research activity.")

    else:

        st.dataframe(
            recent,
            hide_index=True,
            use_container_width=True
        )
