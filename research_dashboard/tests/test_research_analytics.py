import pandas as pd
import pytest

from services.api_client import CDSSClient

from utils.analytics import (
    history_dataframe,
    evidence_dataframe,
    latency_statistics,
    document_dataframe,
    fetch_history_sample,
    csv_bytes
)


def test_empty_history():

    frame = history_dataframe([])

    assert frame.empty

    assert "latency" in frame.columns


def test_missing_latency():

    frame = history_dataframe([
        {
            "id": 1,
            "question": "Synthetic test"
        }
    ])

    assert pd.isna(
        frame.iloc[0]["latency"]
    )


def test_latency_statistics():

    result = latency_statistics(
        pd.Series([1.0, 2.0, 3.0])
    )

    assert result["count"] == 3
    assert result["mean"] == 2.0
    assert result["median"] == 2.0
    assert result["minimum"] == 1.0
    assert result["maximum"] == 3.0


def test_empty_latency_statistics():

    result = latency_statistics(
        pd.Series([], dtype=float)
    )

    assert result["count"] == 0
    assert result["mean"] is None


def test_invalid_latency_excluded():

    result = latency_statistics(
        pd.Series([
            -1.0,
            None,
            2.0
        ])
    )

    assert result["count"] == 1
    assert result["mean"] == 2.0


def test_evidence_rank():

    frame = evidence_dataframe([
        {
            "id": "S1",
            "source": "synthetic.pdf",
            "page": 1,
            "similarity": 0.5,
            "text": "Software test passage"
        }
    ])

    assert frame.iloc[0]["rank"] == 1

    assert frame.iloc[0]["source_id"] == "S1"


def test_empty_documents():

    frame = document_dataframe([])

    assert frame.empty

    assert "chunks" in frame.columns


def test_csv_formula_protection():

    frame = pd.DataFrame({
        "question": ["=1+1"]
    })

    content = csv_bytes(frame).decode(
        "utf-8-sig"
    )

    assert "'=1+1" in content


def test_privacy_validation():

    client = CDSSClient()

    with pytest.raises(ValueError):

        client.ask(
            "Synthetic research question",
            5,
            False
        )


def test_invalid_top_k():

    client = CDSSClient()

    with pytest.raises(ValueError):

        client.ask(
            "Synthetic research question",
            50,
            True
        )


def test_history_pagination():

    class IsolatedTestClient:

        records = [
            {"id": number}
            for number in range(1, 8)
        ]

        def history(
            self,
            search="",
            limit=50,
            offset=0
        ):

            return self.records[
                offset:offset + limit
            ]

    result = fetch_history_sample(
        IsolatedTestClient(),
        maximum=7,
        page_size=3
    )

    assert len(result) == 7

    assert len({
        record["id"]
        for record in result
    }) == 7
