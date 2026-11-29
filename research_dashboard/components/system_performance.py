import pandas as pd
import plotly.express as px
import streamlit as st


def value(number, suffix=""):

    if number is None:

        return "Unavailable"

    if isinstance(number, float):

        return f"{number:.2f}{suffix}"

    return f"{number}{suffix}"


def percent(number):

    if number is None:

        return "Unavailable"

    return f"{number * 100:.2f}%"


def system_performance_page(client):

    st.title("System Performance Centre")

    st.caption(
        "Measured API, resource and retrieval "
        "cache statistics."
    )

    if st.button(
        "Refresh performance metrics",
        type="primary"
    ):

        st.rerun()

    metrics = client.request(
        "GET",
        "/performance/metrics"
    )

    cache = client.request(
        "GET",
        "/performance/cache"
    )

    summary = metrics["request_summary"]

    resources = metrics["resources"]

    ranking = cache["retrieval_cache"]

    first = st.columns(4)

    first[0].metric(
        "Total API requests",
        metrics["total_requests"]
    )

    first[1].metric(
        "Mean API latency",
        value(
            summary["mean_ms"],
            " ms"
        )
    )

    first[2].metric(
        "P95 API latency",
        value(
            summary["p95_ms"],
            " ms"
        )
    )

    first[3].metric(
        "Cache hit rate",
        percent(
            cache["cache_hit_rate"]
        )
    )

    second = st.columns(4)

    second[0].metric(
        "Process memory",
        value(
            resources["process_memory_mb"],
            " MB"
        )
    )

    second[1].metric(
        "Process CPU",
        value(
            resources["process_cpu_percent"],
            "%"
        )
    )

    second[2].metric(
        "Cached rankings",
        ranking["currsize"]
    )

    second[3].metric(
        "Sampled throughput",
        value(
            metrics["sampled_requests_per_second"],
            " req/s"
        )
    )

    st.caption(
        "API timing includes security checks and "
        "application processing. CPU is measured "
        "between observations. Statistics reset "
        "when the backend restarts."
    )

    st.divider()

    st.subheader("Recent API request latency")

    recent = pd.DataFrame(
        metrics["recent_requests"]
    )

    if recent.empty:

        st.info(
            "No request timing samples yet."
        )

    else:

        recent["sample"] = range(
            1,
            len(recent) + 1
        )

        figure = px.line(
            recent,
            x="sample",
            y="latency_ms",
            markers=True,
            hover_data=[
                "route",
                "status",
                "method"
            ],
            labels={
                "sample": "Recent request",
                "latency_ms": "Latency (ms)"
            }
        )

        st.plotly_chart(
            figure,
            use_container_width=True
        )

    st.subheader("Performance by API category")

    routes = pd.DataFrame(
        metrics["route_metrics"]
    )

    if not routes.empty:

        st.dataframe(
            routes,
            hide_index=True,
            use_container_width=True
        )

        figure = px.bar(
            routes,
            x="route",
            y="p95_ms",
            labels={
                "route": "API category",
                "p95_ms": "P95 latency (ms)"
            }
        )

        st.plotly_chart(
            figure,
            use_container_width=True
        )

    st.subheader("HTTP response status distribution")

    statuses = pd.DataFrame([
        {
            "status": code,
            "requests": count
        }
        for code, count in
        metrics["status_counts"].items()
    ])

    if not statuses.empty:

        figure = px.bar(
            statuses,
            x="status",
            y="requests",
            labels={
                "status": "HTTP status",
                "requests": "Observed requests"
            }
        )

        st.plotly_chart(
            figure,
            use_container_width=True
        )

    st.divider()

    st.subheader("Retrieval cache statistics")

    rows = []

    for key, label in [
        ("model_cache", "Embedding model"),
        ("index_cache", "Vector index"),
        ("embedding_cache", "Query embeddings"),
        ("retrieval_cache", "Retrieval rankings")
    ]:

        information = cache[key]

        rows.append({
            "Cache": label,
            "Hits": information["hits"],
            "Misses": information["misses"],
            "Current entries": information["currsize"],
            "Capacity": information["maxsize"]
        })

    st.dataframe(
        rows,
        hide_index=True,
        use_container_width=True
    )

    st.write(
        "Retrieval calls:",
        cache["retrieval_calls"]
    )

    st.write(
        "Uncached retrieval calls:",
        cache["uncached_calls"]
    )

    st.write(
        "Index invalidations:",
        cache["index_invalidations"]
    )

    if cache["index_hash"]:

        st.caption(
            "Loaded index fingerprint:"
        )

        st.code(
            cache["index_hash"]
        )

    st.subheader("System resources")

    st.write(
        "Logical CPU cores:",
        resources["logical_cpu_count"]
    )

    st.write(
        "Available system RAM:",
        value(
            resources["system_memory_available_mb"],
            " MB"
        )
    )

    st.progress(
        min(
            1.0,
            max(
                0.0,
                resources["system_memory_percent"]
                / 100
            )
        )
    )

    st.caption(
        "System memory utilization: "
        + value(
            resources["system_memory_percent"],
            "%"
        )
    )

    st.divider()

    st.subheader("Cache administration")

    confirm = st.checkbox(
        "Confirm clearing cached queries and rankings."
    )

    if st.button(
        "Clear query caches",
        disabled=not confirm
    ):

        client.request(
            "POST",
            "/performance/cache/clear",
            json={
                "confirm": True
            }
        )

        st.success(
            "Query caches cleared. "
            "Medical documents and stored research "
            "records remain unchanged."
        )

    st.caption(
        "These measurements describe software "
        "performance, not clinical accuracy."
    )
