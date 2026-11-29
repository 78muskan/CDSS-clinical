import streamlit as st

from services.api_client import (
    CDSSClient,
    APIError
)

from components.ui import apply_styles
from components.security import require_authentication, administration_page

from components.overview import overview_page
from components.documents import documents_page
from components.playground import playground_page
from components.evidence import evidence_page
from components.performance import performance_page
from components.history import history_page
from components.system import system_page
from components.system_performance import system_performance_page
from components.reports import reports_page
from components.advanced_analytics import advanced_analytics_page
from components.evaluation import evaluation_page


st.set_page_config(
    page_title="Clinical AI Research Lab",
    page_icon=":material/monitoring:",
    layout="wide",
    initial_sidebar_state="expanded"
)

apply_styles()

client, security_user = require_authentication()


PAGES = {
    "Research Overview": overview_page,
    "Document Analytics": documents_page,
    "RAG Playground": playground_page,
    "Evidence Inspector": evidence_page,
    "Performance Analytics": performance_page,
    "Query History": history_page,
    "RAG Evaluation": evaluation_page,
    "Advanced Analytics": advanced_analytics_page,
    "Research Reports": reports_page,
    "System Monitoring": system_page
}


if security_user["role"] == "administrator":
    PAGES["Security Administration"] = administration_page
    PAGES["System Performance"] = system_performance_page


with st.sidebar:

    st.markdown(
        """
        <div class="lab-brand">
            Clinical AI
            <span>RESEARCH LAB</span>
        </div>
        """,
        unsafe_allow_html=True
    )

    st.caption(
        "RESEARCH WORKSPACE"
    )

    selected = st.radio(
        "Navigation",
        options=list(PAGES.keys()),
        label_visibility="collapsed"
    )

    st.divider()

    try:

        health = client.health()

        if health.get("status") == "online":

            st.success("Backend online")

        else:

            st.warning(
                "Backend status unavailable"
            )

        if health.get("index_ready"):

            st.caption(
                "Vector index files present"
            )

        else:

            st.caption(
                "Vector index not ready"
            )

    except APIError:

        st.error("Backend unavailable")

    if st.button(
        "Refresh research data",
        use_container_width=True
    ):

        st.rerun()

    st.divider()

    st.markdown(
        "[Open React application]"
        "(http://127.0.0.1:5173/)"
    )

    st.caption(
        "Academic research prototype. "
        "Local development only."
    )


try:

    PAGES[selected](client)

except APIError as exc:

    st.error(str(exc))

    st.info(
        "Ensure FastAPI is running at "
        "http://127.0.0.1:8000 and refresh."
    )

except (ValueError, KeyError, TypeError) as exc:

    st.error(
        "Dashboard data could not be processed: "
        + str(exc)
    )

    st.caption(
        "Check the actual FastAPI response schema."
    )


st.divider()

st.caption(
    "Clinical AI CDSS | Research and Evaluation Workspace | "
    "Not clinically validated. No identifiable patient data."
)
