import streamlit as st
import plotly.express as px

from html import escape

from utils.analytics import (
    evidence_dataframe,
    format_seconds,
    csv_bytes
)


PALETTE = [
    "#0D9488",
    "#6366F1",
    "#0284C7",
    "#D97706",
    "#64748B"
]


def apply_styles():

    st.markdown(
        """
        <style>

        .block-container {
            max-width: 1500px;
            padding-top: 2rem;
            padding-bottom: 2rem;
        }

        [data-testid="stSidebar"] {
            background: #0B1728;
        }

        [data-testid="stSidebar"] label,
        [data-testid="stSidebar"] p,
        [data-testid="stSidebar"] h1,
        [data-testid="stSidebar"] h2,
        [data-testid="stSidebar"] h3,
        [data-testid="stSidebar"] [role="radiogroup"] {
            color: #E2E8F0;
        }

        .research-hero {
            padding: 30px;
            border-radius: 20px;
            background: linear-gradient(
                115deg,
                #0B2437,
                #123D4A,
                #0F766E
            );
            color: white;
            margin-bottom: 22px;
        }

        .research-hero h1 {
            color: white;
            font-size: 30px;
            line-height: 1.25;
            margin: 10px 0;
        }

        .research-hero p {
            color: #CBD5E1;
            font-size: 14px;
            margin: 0;
        }

        .hero-label {
            color: #5EEAD4;
            font-size: 11px;
            font-weight: 700;
            letter-spacing: 2px;
        }

        [data-testid="stMetric"] {
            border: 1px solid #E2E8F0;
            border-radius: 16px;
            padding: 18px;
            min-height: 110px;
        }

        [data-testid="stMetricValue"] {
            font-weight: 700;
            letter-spacing: -1px;
        }

        .lab-brand {
            padding: 14px 4px 20px;
            color: #F8FAFC;
            font-weight: 700;
            font-size: 25px;
        }

        .lab-brand span {
            display: block;
            font-size: 10px;
            color: #5EEAD4;
            letter-spacing: 2px;
        }

        </style>
        """,
        unsafe_allow_html=True
    )


def hero(title: str, description: str):

    st.markdown(
        f"""
        <div class="research-hero">
            <div class="hero-label">
                CLINICAL AI RESEARCH LAB
            </div>
            <h1>{escape(title)}</h1>
            <p>{escape(description)}</p>
        </div>
        """,
        unsafe_allow_html=True
    )


def render_chart(figure):

    figure.update_layout(
        font_family="Arial, sans-serif",
        margin=dict(
            l=15,
            r=15,
            t=35,
            b=20
        ),
        legend_title_text="",
        hoverlabel=dict(
            font_size=12
        )
    )

    st.plotly_chart(
        figure,
        use_container_width=True,
        theme="streamlit"
    )


def render_evidence(sources: list, key: str):

    if not sources:

        st.info("No retrieved evidence is available.")
        return

    frame = evidence_dataframe(sources)

    valid = frame[
        frame["similarity"].between(-1, 1)
    ].copy()

    if not valid.empty:

        valid["label"] = valid["rank"].map(
            lambda rank: f"Rank {rank}"
        )

        figure = px.bar(
            valid,
            x="similarity",
            y="label",
            orientation="h",
            color_discrete_sequence=["#0D9488"],
            hover_data=[
                "source",
                "page"
            ],
            labels={
                "similarity": "Cosine similarity",
                "label": "Retrieved passage"
            }
        )

        figure.update_yaxes(
            autorange="reversed"
        )

        figure.update_xaxes(
            range=[-1, 1]
        )

        render_chart(figure)

    st.caption(
        "Similarity represents textual relevance, "
        "not clinical confidence or medical accuracy."
    )

    for index, source in enumerate(sources, start=1):

        score = source.get("similarity")

        try:

            score_text = f"{float(score):.4f}"

        except (TypeError, ValueError):

            score_text = "Unavailable"

        with st.expander(
            f"Rank {index} | "
            f"{source.get('source', 'Unknown source')} | "
            f"Page {source.get('page', 'Unknown')}"
        ):

            st.write(
                "Source ID:",
                source.get("id") or "Unavailable"
            )

            st.write(
                "Cosine similarity:",
                score_text
            )

            st.text(
                source.get("text")
                or "Passage text unavailable."
            )

    st.download_button(
        "Export retrieved evidence CSV",
        data=csv_bytes(frame),
        file_name="retrieved_evidence.csv",
        mime="text/csv",
        key=f"{key}_evidence_export"
    )


def render_result(result: dict, key: str):

    columns = st.columns(3)

    columns[0].metric(
        "Response time",
        format_seconds(
            result.get("latency")
        )
    )

    columns[1].metric(
        "Retrieval time",
        format_seconds(
            result.get("retrieval_latency")
        )
    )

    columns[2].metric(
        "Generation time",
        format_seconds(
            result.get("generation_latency")
        )
    )

    st.write(
        "Response status:",
        result.get("status", "Unavailable")
    )

    st.write(
        "Model:",
        result.get("model", "Unavailable")
    )

    if result.get("status") == "insufficient_evidence":

        st.warning(
            "The backend reported insufficient evidence."
        )

    st.subheader("Research response")

    # Plain text prevents generated external images or
    # links from loading automatically.
    st.text(
        result.get("answer", "No answer returned.")
    )

    st.caption(
        result.get("disclaimer")
        or "Academic research output. Verify all claims "
           "against the original medical guidelines."
    )

    st.subheader("Retrieved medical evidence")

    render_evidence(
        result.get("sources", []),
        key=key
    )
