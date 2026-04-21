"""Render drafted clauses into a clean, printable PDF."""

from __future__ import annotations

from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
)

from src.models import DraftedClause, Party


class PDFBuilder:
    """Builds a single-file PDF from a list of drafted clauses."""

    def build(
        self,
        output_path: str | Path,
        title: str,
        parties: list[Party],
        clauses: list[DraftedClause],
    ) -> Path:
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        doc = SimpleDocTemplate(
            str(output_path),
            pagesize=A4,
            leftMargin=2.5 * cm,
            rightMargin=2.5 * cm,
            topMargin=2.5 * cm,
            bottomMargin=2.5 * cm,
            title=title,
        )

        styles = getSampleStyleSheet()
        h1 = ParagraphStyle(
            "H1",
            parent=styles["Heading1"],
            fontSize=14,
            spaceAfter=12,
            alignment=1,
        )
        h2 = ParagraphStyle(
            "H2",
            parent=styles["Heading2"],
            fontSize=11,
            spaceBefore=10,
            spaceAfter=4,
        )
        body = ParagraphStyle(
            "Body",
            parent=styles["BodyText"],
            fontSize=10,
            leading=14,
            alignment=4,  # justify
        )
        meta = ParagraphStyle(
            "Meta",
            parent=styles["BodyText"],
            fontSize=9.5,
            leading=13,
            textColor="#444444",
        )

        story = [Paragraph(title, h1), Spacer(1, 6)]

        # Parties block
        story.append(Paragraph("<b>PARTES</b>", h2))
        for p in parties:
            line = f"<b>{p.role}</b>: {p.full_name} (ID: {p.id_number})"
            if p.address:
                line += f", domicilio en {p.address}"
            story.append(Paragraph(line, meta))
        story.append(Spacer(1, 10))

        # Clauses
        for idx, clause in enumerate(clauses, start=1):
            story.append(Paragraph(f"<b>{idx}. {clause.title}</b>", h2))
            story.append(Paragraph(clause.body, body))

        doc.build(story)
        return output_path
