import requests
import streamlit as st

from components.ui import hero

from utils.analytics import fetch_history_sample

from services.api_client import APIError


def fetch_pdf(client, endpoint):

    try:

        response = requests.get(
            client.base_url + endpoint,
            headers={
                "Authorization":
                    f"Bearer {client.access_token}"
            },
            timeout=120
        )

    except requests.RequestException as exc:

        raise APIError(
            "Could not connect to the report API."
        ) from exc

    if not response.ok:

        raise APIError(
            f"PDF generation failed: HTTP "
            f"{response.status_code}"
        )

    if not response.headers.get(
        "Content-Type", ""
    ).startswith("application/pdf"):

        raise APIError(
            "The backend did not return a PDF."
        )

    if not response.content.startswith(b"%PDF-"):

        raise APIError(
            "Invalid PDF response."
        )

    return response.content


def reports_page(client):

    hero(
        "Research Report Centre",
        "Generate professional PDF reports from "
        "actual saved research records."
    )

    st.warning(
        "Academic research reports only. "
        "Not clinically validated. "
        "Do not include identifiable patient information."
    )

    report_type = st.radio(
        "Report type",
        options=[
            "Clinical Research",
            "Medical Evidence",
            "RAG Evaluation"
        ],
        horizontal=True
    )

    endpoint = None
    filename = None

    if report_type in [
        "Clinical Research",
        "Medical Evidence"
    ]:

        records = fetch_history_sample(
            client,
            maximum=100
        )

        if not records:

            st.info(
                "No saved clinical research queries exist. "
                "Run a synthetic research query first."
            )

            return

        mapping = {
            record["id"]: record
            for record in records
        }

        selected = st.selectbox(
            "Select saved research query",
            options=list(mapping),
            format_func=lambda item: (
                f"#{item} | "
                f"{mapping[item].get('question', '')[:120]}"
            )
        )

        record = mapping[selected]

        st.subheader("Selected research question")

        st.text(record.get("question", ""))

        route = (
            "query"
            if report_type == "Clinical Research"
            else "evidence"
        )

        endpoint = f"/reports/{route}/{selected}"

        filename = f"{route}-{selected}.pdf"

    else:

        records = client.request(
            "GET",
            "/evaluation/runs"
        )

        if not records:

            st.info(
                "No evaluation experiments have been saved. "
                "Complete Phase 8 evidence annotation "
                "and run an actual benchmark or answer audit."
            )

            return

        mapping = {
            record["id"]: record
            for record in records
        }

        selected = st.selectbox(
            "Select saved evaluation experiment",
            options=list(mapping),
            format_func=lambda item: (
                f"{mapping[item]['kind']} | "
                f"{mapping[item]['created_at']} | "
                f"{item[:8]}"
            )
        )

        endpoint = f"/reports/evaluation/{selected}"

        filename = f"evaluation-{selected}.pdf"

        st.write(
            "Experiment type:",
            mapping[selected]["kind"]
        )

    st.caption(
        "The report uses stored data. "
        "It does not trigger another LLM generation."
    )

    if st.button(
        "Generate PDF Report",
        type="primary",
        use_container_width=True
    ):

        try:

            with st.spinner("Generating PDF..."):

                content = fetch_pdf(
                    client,
                    endpoint
                )

            st.session_state["generated_report"] = {
                "endpoint": endpoint,
                "filename": filename,
                "content": content
            }

            st.success(
                "PDF generated successfully."
            )

        except APIError as exc:

            st.error(str(exc))

    report = st.session_state.get(
        "generated_report"
    )

    if report and report["endpoint"] == endpoint:

        st.download_button(
            "Download PDF",
            data=report["content"],
            file_name=report["filename"],
            mime="application/pdf",
            use_container_width=True
        )


        st.caption(
            "The download contains a PDF from the "
            "selected saved record."
        )

        st.write(
            "Generated file size:",
            f"{len(report['content']) / 1024:.2f} KB"
        )

    st.divider()

    st.caption(
        "Reports preserve recorded results and "
        "original evidence references. Missing "
        "measurements are not replaced with fabricated values."
    )
