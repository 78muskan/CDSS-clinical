import streamlit as st
import plotly.express as px

from components.ui import (
    hero,
    render_chart,
    PALETTE
)

from utils.analytics import (
    document_dataframe,
    csv_bytes
)


def documents_page(client):

    hero(
        "Document Analytics",
        "Analyse the coverage and structure of the "
        "indexed medical knowledge base."
    )

    frame = document_dataframe(
        client.documents()
    )

    if frame.empty:

        st.info(
            "The backend returned no indexed documents."
        )

        return

    columns = st.columns(3)

    columns[0].metric(
        "Indexed documents",
        len(frame)
    )

    columns[1].metric(
        "Total indexed pages",
        int(frame["indexed_pages"].sum())
        if frame["indexed_pages"].notna().all()
        else "Unavailable"
    )

    columns[2].metric(
        "Total evidence chunks",
        int(frame["chunks"].sum())
        if frame["chunks"].notna().all()
        else "Unavailable"
    )

    frame["chunks_per_page"] = (
        frame["chunks"]
        / frame["indexed_pages"].where(
            frame["indexed_pages"] > 0
        )
    )

    left, right = st.columns(2)

    with left:

        st.subheader("Chunks by medical document")

        render_chart(
            px.bar(
                frame,
                x="chunks",
                y="source",
                orientation="h",
                color_discrete_sequence=PALETTE,
                labels={
                    "source": "Document",
                    "chunks": "Evidence chunks"
                }
            )
        )

    with right:

        st.subheader("Indexed page distribution")

        render_chart(
            px.bar(
                frame,
                x="indexed_pages",
                y="source",
                orientation="h",
                color_discrete_sequence=[
                    "#6366F1"
                ],
                labels={
                    "source": "Document",
                    "indexed_pages": "Indexed pages"
                }
            )
        )

    st.subheader("Document search")

    search = st.text_input(
        "Search by filename"
    )

    filtered = frame[
        frame["source"]
        .astype(str)
        .str.contains(
            search,
            case=False,
            regex=False
        )
    ]

    st.dataframe(
        filtered,
        hide_index=True,
        use_container_width=True
    )

    st.download_button(
        "Export document analytics",
        data=csv_bytes(filtered),
        file_name="document_analytics.csv",
        mime="text/csv"
    )

    st.caption(
        "Indexed page counts do not necessarily equal "
        "the total page counts of original PDFs. "
        "Chunk density does not measure document quality."
    )
