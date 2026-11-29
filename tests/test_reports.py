import pymupdf

from backend.reports.pdf_engine import (
    research_report,
    evaluation_report,
    percentage
)


def extract_pdf_text(content):

    assert content.startswith(b"%PDF-")

    with pymupdf.open(
        stream=content,
        filetype="pdf"
    ) as document:

        assert len(document) >= 1

        return "\n".join(
            page.get_text()
            for page in document
        )


def test_clinical_report():

    record = {
        "id": 1,
        "question": "Synthetic software test question",
        "answer": "Synthetic test answer",
        "model": "software-test-model",
        "status": "generated",
        "latency": 1.0,
        "sources": [{
            "id": "S1",
            "source": "synthetic.pdf",
            "page": 2,
            "similarity": 0.5,
            "text": "Synthetic test evidence"
        }]
    }

    text = extract_pdf_text(
        research_report(record)
    )

    assert "Synthetic test answer" in text

    assert "synthetic.pdf" in text

    assert "PDF page: 2" in text


def test_evidence_report():

    record = {
        "id": 1,
        "question": "Synthetic question",
        "answer": "Answer not needed in evidence report",
        "sources": [{
            "source": "test.pdf",
            "page": 3,
            "text": "Evidence excerpt"
        }]
    }

    text = extract_pdf_text(
        research_report(
            record,
            evidence_only=True
        )
    )

    assert "Evidence excerpt" in text

    assert "Answer not needed in evidence report" not in text


def test_missing_sources():

    text = extract_pdf_text(
        research_report({
            "question": "Synthetic question",
            "answer": "No evidence",
            "sources": []
        })
    )

    assert "No stored source evidence" in text


def test_missing_measurement():

    assert percentage(None) == "Unavailable"


def test_invalid_measurement():

    assert percentage(float("nan")) == "Unavailable"


def test_special_characters():

    text = extract_pdf_text(
        research_report({
            "question": "A < B & C > D",
            "answer": "Synthetic test",
            "sources": []
        })
    )

    assert "A < B & C > D" in text


def test_evaluation_report():

    record = {
        "id": "synthetic-test",
        "kind": "retrieval",
        "created_at": "Software test timestamp",
        "data": {
            "approved_questions": 1,
            "summary": [{
                "k": 1,
                "questions": 1,
                "precision_at_k": 0.5,
                "recall_at_k": 0.5,
                "mrr_at_k": 1.0,
                "hit_rate_at_k": 1.0
            }],
            "latency": {
                "count": 1,
                "mean_ms": 15.0
            },
            "details": [],
            "annotation_snapshot": {}
        }
    }

    text = extract_pdf_text(
        evaluation_report(record)
    )

    assert "Measured Retrieval Quality" in text

    assert "50.00%" in text

    assert "15.0000 ms" in text


def test_long_evidence():

    record = {
        "question": "Long report test",
        "answer": "Synthetic answer",
        "sources": [{
            "source": "test.pdf",
            "page": 1,
            "text": "Long synthetic evidence. " * 2000
        }]
    }

    content = research_report(record)

    with pymupdf.open(
        stream=content,
        filetype="pdf"
    ) as document:

        assert len(document) > 1
