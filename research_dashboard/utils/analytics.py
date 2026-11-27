import pandas as pd


def history_dataframe(records: list) -> pd.DataFrame:

    columns = [
        "id",
        "question",
        "answer",
        "model",
        "status",
        "latency",
        "retrieval_latency",
        "generation_latency",
        "feedback",
        "created_at"
    ]

    frame = pd.DataFrame(records)

    for column in columns:

        if column not in frame.columns:

            frame[column] = pd.Series(
                dtype="object"
            )

    frame = frame[columns].copy()

    for column in [
        "latency",
        "retrieval_latency",
        "generation_latency"
    ]:

        frame[column] = pd.to_numeric(
            frame[column],
            errors="coerce"
        )

        frame.loc[
            frame[column] < 0,
            column
        ] = float("nan")

    frame["created_at"] = pd.to_datetime(
        frame["created_at"],
        errors="coerce",
        utc=True
    )

    return frame


def evidence_dataframe(sources: list) -> pd.DataFrame:

    rows = []

    for rank, source in enumerate(sources, start=1):

        rows.append({
            "rank": rank,
            "source_id": source.get("id"),
            "source": source.get("source"),
            "page": source.get("page"),
            "chunk_id": source.get("chunk_id"),
            "similarity": source.get("similarity"),
            "text": source.get("text", "")
        })

    columns = [
        "rank",
        "source_id",
        "source",
        "page",
        "chunk_id",
        "similarity",
        "text"
    ]

    frame = pd.DataFrame(
        rows,
        columns=columns
    )

    frame["similarity"] = pd.to_numeric(
        frame["similarity"],
        errors="coerce"
    )

    return frame


def document_dataframe(documents: list) -> pd.DataFrame:

    frame = pd.DataFrame(
        documents,
        columns=[
            "source",
            "chunks",
            "indexed_pages",
            "status"
        ]
    )

    for column in ["chunks", "indexed_pages"]:

        frame[column] = pd.to_numeric(
            frame[column],
            errors="coerce"
        )

    return frame


def latency_statistics(values: pd.Series) -> dict:

    valid = pd.to_numeric(
        values,
        errors="coerce"
    ).dropna()

    valid = valid[
        (valid >= 0)
        & (valid != float("inf"))
    ]

    if valid.empty:

        return {
            "count": 0,
            "mean": None,
            "median": None,
            "minimum": None,
            "maximum": None,
            "p95": None
        }

    return {
        "count": int(valid.count()),
        "mean": float(valid.mean()),
        "median": float(valid.median()),
        "minimum": float(valid.min()),
        "maximum": float(valid.max()),
        "p95": float(valid.quantile(0.95))
    }


def format_seconds(value) -> str:

    if value is None or pd.isna(value):

        return "Unavailable"

    return f"{float(value):.2f} s"


def csv_bytes(frame: pd.DataFrame) -> bytes:

    safe = frame.copy()

    def escape_cell(value):

        if isinstance(value, str):

            stripped = value.lstrip()

            if stripped.startswith(
                ("=", "+", "-", "@")
            ) or value.startswith(
                ("\t", "\r", "\n")
            ):

                return "'" + value

        return value

    for column in safe.columns:

        safe[column] = safe[column].map(
            escape_cell
        )

    return safe.to_csv(
        index=False
    ).encode("utf-8-sig")


def fetch_history_sample(
    client,
    maximum: int = 1000,
    page_size: int = 50,
    search: str = ""
) -> list:

    records = []
    seen_ids = set()
    offset = 0

    while offset < maximum:

        size = min(
            page_size,
            maximum - offset
        )

        page = client.history(
            search=search,
            limit=size,
            offset=offset
        )

        if not isinstance(page, list):

            raise ValueError(
                "Unexpected history API response."
            )

        if not page:

            break

        added = 0

        for record in page:

            record_id = record["id"]

            if record_id not in seen_ids:

                seen_ids.add(record_id)
                records.append(record)
                added += 1

        if added == 0:

            break

        offset += len(page)

        if len(page) < size:

            break

    return records[:maximum]
