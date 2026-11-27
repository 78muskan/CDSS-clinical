import streamlit as st

from components.ui import (
    hero,
    render_evidence
)

from utils.analytics import (
    evidence_dataframe,
    csv_bytes,
    fetch_history_sample
)


def evidence_page(client):

    hero(
        "Evidence Inspector",
        "Explore source passages, document references "
        "and recorded retrieval similarity."
    )

    records = fetch_history_sample(
        client,
        maximum=200
    )

    if not records:

        st.info(
            "Run a research query to populate the evidence inspector."
        )

        return

    record_map = {
        record["id"]: record
        for record in records
    }

    selected_id = st.selectbox(
        "Select a saved research query",
        options=list(record_map.keys()),
        format_func=lambda key: (
            f"#{key} - "
            f"{record_map[key].get('question', '')[:100]}"
        )
    )

    selected = record_map[selected_id]

    st.subheader("Research question")

    st.text(
        selected.get("question", "")
    )

    sources = selected.get("sources", [])

    if not sources:

        st.info(
            "This research record has no stored evidence."
        )

        return

    frame = evidence_dataframe(sources)

    document_options = sorted({
        str(source.get("source"))
        for source in sources
        if source.get("source")
    })

    left, right = st.columns(2)

    with left:

        documents = st.multiselect(
            "Filter source documents",
            options=document_options,
            default=document_options
        )

    with right:

        minimum_similarity = st.slider(
            "Minimum cosine similarity",
            min_value=-1.0,
            max_value=1.0,
            value=-1.0,
            step=0.05
        )

    search = st.text_input(
        "Search evidence passage text"
    )

    filtered = frame[
        frame["source"].isin(documents)
        & (
            frame["similarity"]
            >= minimum_similarity
        )
        & frame["text"].astype(str).str.contains(
            search,
            case=False,
            regex=False
        )
    ]

    columns = st.columns(3)

    columns[0].metric(
        "Retrieved passages",
        len(frame)
    )

    columns[1].metric(
        "Matching passages",
        len(filtered)
    )

    columns[2].metric(
        "Unique matching documents",
        filtered["source"].nunique()
    )

    st.dataframe(
        filtered.drop(
            columns=["text"],
            errors="ignore"
        ),
        hide_index=True,
        use_container_width=True
    )

    st.caption(
        "The table preserves original retrieval ranks. "
        "The chart below numbers the filtered passages."
    )

    original_ranks = set(
        filtered["rank"].tolist()
    )

    filtered_sources = [

        source

        for rank, source in enumerate(
            sources,
            start=1
        )

        if rank in original_ranks

    ]

    render_evidence(
        filtered_sources,
        key="inspector"
    )

    st.download_button(
        "Export filtered evidence with original ranks",
        data=csv_bytes(filtered),
        file_name=f"evidence_query_{selected_id}.csv",
        mime="text/csv"
    )

    st.caption(
        "This inspector uses evidence stored in up to "
        "200 recent research records. Historical evidence "
        "may reference documents removed from the current index."
    )
