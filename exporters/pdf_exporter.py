
from datetime import datetime
from html import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, LETTER
from reportlab.lib.styles import (
    getSampleStyleSheet,
    ParagraphStyle,
)
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    PageBreak,
    Image,
)

import config
from services.report_format import plain_report_line


def export_lesson_pdf(
    filename,
    segments,
    report="",
    edited_transcript=None,
    *,
    tutor_name="",
    tutee_name="",
):
    page_size = {
        "A4": A4,
        "LETTER": LETTER,
    }.get(config.PDF_PAGE_SIZE.upper(), A4)

    doc = SimpleDocTemplate(
        str(filename),
        pagesize=page_size,
        rightMargin=config.PDF_MARGIN_RIGHT * mm,
        leftMargin=config.PDF_MARGIN_LEFT * mm,
        topMargin=config.PDF_MARGIN_TOP * mm,
        bottomMargin=config.PDF_MARGIN_BOTTOM * mm,
        title=config.PDF_DOCUMENT_TITLE,
        author=config.PDF_AUTHOR,
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "BusinessTitle",
        parent=styles["Title"],
        textColor=colors.HexColor(
            config.PDF_TITLE_COLOUR
        ),
    )

    speaker_style = ParagraphStyle(
        "Speaker",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        textColor=colors.HexColor(
            config.PDF_HEADING_COLOUR
        ),
        spaceBefore=8,
        spaceAfter=4,
    )

    story = []

    if (
        config.PDF_INCLUDE_LOGO
        and config.BUSINESS_LOGO_PATH.is_file()
    ):
        logo = Image(
            str(config.BUSINESS_LOGO_PATH),
            width=config.PDF_LOGO_WIDTH * mm,
            height=config.PDF_LOGO_HEIGHT * mm,
            kind="proportional",
        )

        logo.hAlign = "LEFT"

        story.append(logo)
        story.append(Spacer(1, 12))

    story.append(
        Paragraph(
            escape(config.BUSINESS_NAME),
            title_style,
        )
    )

    if not report.strip():
        story.append(
            Paragraph(
                escape(config.PDF_DOCUMENT_TITLE),
                styles["Heading1"],
            )
        )

    if config.PDF_INCLUDE_GENERATION_DATE:

        story.append(
            Paragraph(
                datetime.now().strftime(config.DATE_FORMAT),
                styles["Normal"],
            )
        )

    for label, name in (("Tutor", tutor_name), ("Tutee", tutee_name)):
        if name:
            story.append(
                Paragraph(f"{label}: {escape(name)}", styles["Normal"])
            )

    story.append(Spacer(1, 15))

    if report.strip():

        for line in report.splitlines():
            line = plain_report_line(line)

            if not line.strip():
                story.append(Spacer(1, 5))
                continue

            if line.startswith("#") or line in config.REPORT_SECTION_HEADINGS:

                story.append(
                    Paragraph(
                        escape(line.lstrip("# ").strip()),
                        styles["Heading2"],
                    )
                )

            else:
                story.append(
                    Paragraph(
                        escape(line),
                        styles["BodyText"],
                    )
                )

    if config.PDF_INCLUDE_TRANSCRIPT:

        if report.strip():
            story.append(PageBreak())

        story.append(
            Paragraph(
                "Lesson Transcript",
                styles["Heading1"],
            )
        )

        if edited_transcript is not None:

            for line in edited_transcript.splitlines():

                if line.strip():
                    story.append(
                        Paragraph(
                            escape(line),
                            styles["BodyText"],
                        )
                    )
                else:
                    story.append(Spacer(1, 5))

        else:

            for segment in segments:

                heading = []

                if config.PDF_INCLUDE_SPEAKER_LABELS:
                    heading.append(
                        str(segment.get(
                            "speaker",
                            config.DEFAULT_SPEAKER_LABEL,
                        ))
                    )

                if config.PDF_INCLUDE_TIMESTAMPS:
                    heading.append(
                        f"{segment['start']:.2f}s - "
                        f"{segment['end']:.2f}s"
                    )

                if heading:
                    story.append(
                        Paragraph(
                            escape(" | ".join(heading)),
                            speaker_style,
                        )
                    )

                story.append(
                    Paragraph(
                        escape(segment["text"]),
                        styles["BodyText"],
                    )
                )

    def draw_footer(canvas, document):

        canvas.saveState()

        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.grey)

        canvas.drawString(
            config.PDF_MARGIN_LEFT * mm,
            10 * mm,
            config.PDF_FOOTER_TEXT,
        )

        if config.PDF_INCLUDE_PAGE_NUMBERS:
            canvas.drawRightString(
                page_size[0] - config.PDF_MARGIN_RIGHT * mm,
                10 * mm,
                str(document.page),
            )

        canvas.restoreState()

    doc.build(
        story,
        onFirstPage=draw_footer,
        onLaterPages=draw_footer,
    )
