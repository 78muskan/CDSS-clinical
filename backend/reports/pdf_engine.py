from io import BytesIO
from datetime import datetime, timezone
from xml.sax.saxutils import escape
import math

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm

from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    LongTable,
    TableStyle
)

from reportlab.graphics.shapes import Drawing, String
from reportlab.graphics.charts.barcharts import VerticalBarChart


NAVY = colors.HexColor("#0B1728")
TEAL = colors.HexColor("#0D9488")
LIGHT = colors.HexColor("#F1F5F9")


def percentage(value):

    try:

        number = float(value)

        if not math.isfinite(number):
            return "Unavailable"

        return f"{number:.2%}"

    except (TypeError, ValueError):

        return "Unavailable"


def metric(value, suffix=""):

    try:

        number = float(value)

        if not math.isfinite(number):
            return "Unavailable"

        return f"{number:.4f}{suffix}"

    except (TypeError, ValueError):

        return "Unavailable"


def safe_text(value):

    if value is None:
        return "Unavailable"

    value = str(value)

    value = "".join(
        char for char in value
        if ord(char) >= 32 or char in "\n\t"
    )

    return escape(value).replace(
        "\n", "<br/>"
    )


def paragraph(value, style):

    return Paragraph(
        safe_text(value),
        style
    )


def footer(canvas, document):

    width, height = A4

    canvas.saveState()

    canvas.setFillColor(NAVY)

    canvas.rect(
        0, height - 25,
        width, 25,
        fill=1, stroke=0
    )

    canvas.setFillColor(colors.white)

    canvas.setFont("Helvetica-Bold", 9)

    canvas.drawString(
        45,
        height - 16,
        "CLINICAL AI | RESEARCH LAB"
    )

    canvas.setFillColor(colors.grey)

    canvas.setFont("Helvetica", 8)

    canvas.drawString(
        45,
        30,
        "Academic research prototype - not clinically validated"
    )

    canvas.drawRightString(
        width - 45,
        30,
        f"Page {document.page}"
    )

    canvas.restoreState()


class Report:

    def __init__(self, title, record_id):

        self.title = title

        self.styles = getSampleStyleSheet()

        self.styles["Title"].textColor = NAVY

        self.styles["Heading2"].textColor = TEAL

        self.styles["BodyText"].fontSize = 10
        self.styles["BodyText"].leading = 15

        self.story = [
            paragraph(
                title,
                self.styles["Title"]
            )
        ]

        self.text(f"Record ID: {record_id}")

        self.text(
            "Generated: "
            + datetime.now(
                timezone.utc
            ).isoformat()
        )

        self.text(
            "Research use only. This report is not "
            "a verified diagnosis, prescription or "
            "patient-specific treatment recommendation."
        )

    def heading(self, value):

        self.story.append(
            Spacer(1, 12)
        )

        self.story.append(
            paragraph(
                value,
                self.styles["Heading2"]
            )
        )

    def text(self, value):

        self.story.append(
            paragraph(
                value,
                self.styles["BodyText"]
            )
        )

        self.story.append(
            Spacer(1, 6)
        )

    def table(self, rows, widths):

        formatted = [
            [
                paragraph(
                    value,
                    self.styles["BodyText"]
                )
                for value in row
            ]
            for row in rows
        ]

        table = LongTable(
            formatted,
            colWidths=widths,
            repeatRows=1,
            hAlign="LEFT"
        )

        table.setStyle(TableStyle([

            (
                "BACKGROUND",
                (0, 0),
                (-1, 0),
                LIGHT
            ),

            (
                "GRID",
                (0, 0),
                (-1, -1),
                0.4,
                colors.lightgrey
            ),

            (
                "VALIGN",
                (0, 0),
                (-1, -1),
                "TOP"
            ),

            (
                "ROWBACKGROUNDS",
                (0, 1),
                (-1, -1),
                [colors.white, LIGHT]
            ),

            (
                "TOPPADDING",
                (0, 0),
                (-1, -1),
                7
            ),

            (
                "BOTTOMPADDING",
                (0, 0),
                (-1, -1),
                7
            )

        ]))

        self.story.append(table)

        self.story.append(
            Spacer(1, 10)
        )

    def sources(self, sources):

        self.heading(
            "Retrieved Medical Evidence"
        )

        if not sources:

            self.text(
                "No stored source evidence is available."
            )

            return

        for rank, source in enumerate(
            sources, 1
        ):

            self.heading(
                f"Evidence {rank} - "
                f"{source.get('id', 'Unavailable')}"
            )

            self.text(
                f"Document: "
                f"{source.get('source', 'Unavailable')}"
            )

            self.text(
                f"PDF page: "
                f"{source.get('page', 'Unavailable')}"
            )

            self.text(
                "Similarity: "
                + metric(
                    source.get("similarity")
                )
            )

            self.text(
                source.get("text")
                or "Evidence text unavailable."
            )

        self.text(
            "Similarity is a retrieval relevance score, "
            "not a clinical confidence measurement."
        )

    def build(self):

        output = BytesIO()

        document = SimpleDocTemplate(
            output,
            pagesize=A4,
            leftMargin=45,
            rightMargin=45,
            topMargin=45,
            bottomMargin=50,
            title=self.title,
            author="Clinical AI Research Lab"
        )

        document.build(
            self.story,
            onFirstPage=footer,
            onLaterPages=footer
        )

        content = output.getvalue()

        output.close()

        return content


def research_report(
    record,
    evidence_only=False
):

    title = (
        "Medical Evidence Report"
        if evidence_only
        else "Clinical Research Report"
    )

    report = Report(
        title,
        record.get(
            "id",
            record.get("query_id", "Unavailable")
        )
    )

    report.heading("Research Question")

    report.text(
        record.get("question")
    )

    report.heading("Response Metadata")

    report.table(
        [
            ["Measurement", "Recorded value"],
            ["Model", record.get("model")],
            ["Status", record.get("status")],
            ["Created at", record.get("created_at")],
            [
                "Response latency",
                metric(record.get("latency"), " s")
            ],
            [
                "Retrieval latency",
                metric(
                    record.get("retrieval_latency"),
                    " s"
                )
            ],
            [
                "Generation latency",
                metric(
                    record.get("generation_latency"),
                    " s"
                )
            ]
        ],
        [170, 320]
    )

    if not evidence_only:

        report.heading(
            "Generated Research Summary"
        )

        report.text(
            record.get("answer")
        )

    report.sources(
        record.get("sources") or []
    )

    return report.build()


def quality_chart(summary):

    if not summary:
        return None

    keys = [
        "precision_at_k",
        "recall_at_k",
        "mrr_at_k",
        "hit_rate_at_k"
    ]

    try:

        values = [
            [
                float(row[key])
                for row in summary
            ]
            for key in keys
        ]

        if not all(
            math.isfinite(value)
            and 0 <= value <= 1
            for group in values
            for value in group
        ):

            return None

    except (TypeError, KeyError, ValueError):

        return None

    drawing = Drawing(450, 220)

    chart = VerticalBarChart()

    chart.x = 45
    chart.y = 45
    chart.width = 375
    chart.height = 150

    chart.data = values

    chart.valueAxis.valueMin = 0
    chart.valueAxis.valueMax = 1
    chart.valueAxis.valueStep = 0.25

    chart.categoryAxis.categoryNames = [
        f"k={row['k']}"
        for row in summary
    ]

    palette = [
        TEAL,
        colors.HexColor("#6366F1"),
        colors.HexColor("#0284C7"),
        colors.HexColor("#D97706")
    ]

    for index, color in enumerate(palette):

        chart.bars[index].fillColor = color

    drawing.add(chart)

    labels = [
        "Precision",
        "Recall",
        "MRR",
        "Hit Rate"
    ]

    for index, label in enumerate(labels):

        drawing.add(
            String(
                35 + index * 105,
                15,
                label,
                fontSize=9,
                fillColor=palette[index]
            )
        )

    return drawing


def evaluation_report(record):

    data = record["data"]
    kind = record["kind"]

    report = Report(
        "RAG Research Evaluation Report",
        record["id"]
    )

    report.text(
        f"Experiment type: {kind}"
    )

    report.text(
        f"Recorded at: {record['created_at']}"
    )

    if kind == "retrieval":

        report.heading(
            "Evaluation Configuration"
        )

        for key in [
            "embedding_model",
            "dataset_hash",
            "index_hash",
            "metric_unit",
            "approved_questions",
            "repeats"
        ]:

            report.text(
                f"{key}: {data.get(key, 'Unavailable')}"
            )

        report.heading(
            "Measured Retrieval Quality"
        )

        summary = data.get(
            "summary", []
        )

        if summary:

            rows = [[
                "k",
                "Questions",
                "Precision",
                "Recall",
                "MRR",
                "Hit Rate"
            ]]

            for item in summary:

                rows.append([
                    item["k"],
                    item["questions"],
                    percentage(
                        item["precision_at_k"]
                    ),
                    percentage(
                        item["recall_at_k"]
                    ),
                    percentage(
                        item["mrr_at_k"]
                    ),
                    percentage(
                        item["hit_rate_at_k"]
                    )
                ])

            report.table(
                rows,
                [35, 85, 90, 90, 85, 105]
            )

            chart = quality_chart(
                summary
            )

            if chart is not None:

                report.story.append(chart)

        else:

            report.text(
                "No measured benchmark results available."
            )

        report.heading(
            "Measured Retrieval Latency"
        )

        latency = data.get(
            "latency", {}
        )

        report.table(
            [
                ["Measurement", "Recorded value"],
                [
                    "Timed top-k",
                    data.get("latency_requested_k")
                ],
                [
                    "Measured searches",
                    latency.get("count")
                ],
                [
                    "Mean",
                    metric(
                        latency.get("mean_ms"),
                        " ms"
                    )
                ],
                [
                    "Median",
                    metric(
                        latency.get("median_ms"),
                        " ms"
                    )
                ],
                [
                    "P95",
                    metric(
                        latency.get("p95_ms"),
                        " ms"
                    )
                ]
            ],
            [170, 320]
        )

        report.text(
            "Latency corresponds to the recorded "
            "maximum requested top-k."
        )

        report.heading(
            "Question-level Results"
        )

        for row in data.get(
            "details", []
        ):

            report.text(
                f"{row['question_id']} | "
                f"k={row['k']} | "
                f"Precision={percentage(row['precision'])} | "
                f"Recall={percentage(row['recall'])}"
            )

        report.heading(
            "Ground-truth Evidence"
        )

        for question_id, annotation in (
            data.get(
                "annotation_snapshot", {}
            ).items()
        ):

            report.text(question_id)

            for page in annotation.get(
                "relevant_pages", []
            ):

                report.text(
                    f"{page['source']} | "
                    f"PDF page {page['page']}"
                )

    elif kind == "answer_audit":

        report.heading(
            "Audited Question"
        )

        report.text(
            data.get("question")
        )

        result = data["result"]

        report.heading(
            "Generated Answer"
        )

        report.text(
            result.get("answer")
        )

        report.heading(
            "Citation Validation"
        )

        citation = data["citation"]

        report.text(
            "Citation ID validity: "
            + percentage(
                citation["citation_validity"]
            )
        )

        report.text(
            f"Recognized citations: "
            f"{citation['citation_occurrences']}"
        )

        report.text(
            "Invalid IDs: "
            + (
                ", ".join(
                    citation["invalid_ids"]
                )
                or "None"
            )
        )

        report.sources(
            result.get("sources") or []
        )

    elif kind == "grounding_review":

        report.heading(
            "Human Grounding Review"
        )

        for key, value in data[
            "metrics"
        ].items():

            report.text(
                f"{key}: {value}"
            )

        for claim in data.get(
            "claims", []
        ):

            report.heading(
                "Reviewed Factual Claim"
            )

            for key in [
                "claim",
                "label",
                "source_id",
                "evidence_quote"
            ]:

                report.text(
                    f"{key}: {claim.get(key)}"
                )

    else:

        raise ValueError(
            "Unsupported report type"
        )

    report.heading(
        "Research Limitations"
    )

    report.text(
        "Recorded retrieval metrics, citation validity "
        "and human grounding reviews do not establish "
        "clinical accuracy or safety."
    )

    return report.build()
