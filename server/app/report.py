"""Generación del informe PDF de un documento comentado."""

from __future__ import annotations

import os
from datetime import datetime, timezone

import markdown as md
from fpdf import FPDF
from fpdf.enums import XPos, YPos

from . import models

_FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
_FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

# Símbolos comunes mapeados a equivalentes latin-1/ASCII; el resto de caracteres
# fuera de latin-1 (emojis, etc.) se eliminan para que la fuente Courier de los
# bloques de código pueda renderizarlos.
_SYMBOL_MAP = {
    "—": "-",  # em dash
    "–": "-",  # en dash
    "‘": "'",
    "’": "'",
    "“": '"',
    "”": '"',
    "•": "*",  # bullet
    "…": "...",
    "←": "<-",
    "→": "->",
    "≤": "<=",
    "≥": ">=",
    " ": " ",
}


def _sanitize(text: str | None) -> str:
    if not text:
        return ""
    for src, dst in _SYMBOL_MAP.items():
        text = text.replace(src, dst)
    return text.encode("latin-1", "ignore").decode("latin-1")


class ReportPDF(FPDF):
    def __init__(self, title: str):
        super().__init__()
        self.report_title = _sanitize(title)
        self.set_auto_page_break(auto=True, margin=20)
        self._setup_fonts()

    def _setup_fonts(self) -> None:
        if os.path.exists(_FONT) and os.path.exists(_FONT_BOLD):
            self.add_font("DejaVu", "", _FONT)
            self.add_font("DejaVu", "B", _FONT_BOLD)
            self.family = "DejaVu"
        else:
            self.family = "Helvetica"

    def header(self) -> None:
        self.set_font(self.family, "B", 13)
        self.cell(0, 10, self.report_title, align="C", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.ln(2)

    def footer(self) -> None:
        self.set_y(-15)
        self.set_font(self.family, "", 8)
        self.cell(0, 10, f"Página {self.page_no()}", align="C")


def _section_title(pdf: FPDF, text: str) -> None:
    pdf.ln(3)
    pdf.set_font(pdf.family, "B", 12)
    pdf.cell(0, 8, text, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.ln(2)


def _line(pdf: FPDF, text: str, h: float = 6) -> None:
    pdf.cell(0, h, text, new_x=XPos.LMARGIN, new_y=YPos.NEXT)


def _para(pdf: FPDF, text: str, h: float = 6) -> None:
    pdf.multi_cell(0, h, text, new_x=XPos.LMARGIN, new_y=YPos.NEXT)


def generate_report(
    document: models.Document,
    comments: list[models.Comment],
    include_comments: bool = True,
) -> bytes:
    pdf = ReportPDF(document.title)
    pdf.add_page()
    family = pdf.family

    # Metadatos
    pdf.set_font(family, "", 9)
    _line(pdf, f"Generado: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}")
    if document.deadline:
        _line(pdf, f"Cierre del debate: {document.deadline.strftime('%Y-%m-%d')}")

    # Documento
    _section_title(pdf, "Documento")
    html = md.markdown(_sanitize(document.content), extensions=["tables", "fenced_code"])
    pdf.set_font(family, "", 10)
    pdf.write_html(html)

    if include_comments:
        # Participantes
        _section_title(pdf, "Participantes")
        authors = sorted(
            {_sanitize(c.author.username if c.author else f"#{c.author_id}") for c in comments},
            key=str.lower,
        )
        pdf.set_font(family, "", 10)
        if authors:
            for name in authors:
                _line(pdf, f"• {name}")
        else:
            _line(pdf, "Sin participantes.")

        # Comentarios
        _section_title(pdf, "Comentarios")
        if not comments:
            pdf.set_font(family, "", 10)
            _line(pdf, "Sin comentarios.")
        else:
            top_level = [c for c in comments if c.parent_id is None]
            for c in top_level:
                author = _sanitize(c.author.username if c.author else f"#{c.author_id}")
                anchor = f" - anclado a: «{_sanitize(c.anchor_text)}»" if c.anchor_text else ""
                pdf.set_font(family, "B", 10)
                _para(pdf, f"{author}{anchor}:")
                pdf.set_font(family, "", 10)
                _para(pdf, _sanitize(c.body))
                for r in [x for x in comments if x.parent_id == c.id]:
                    r_author = _sanitize(r.author.username if r.author else f"#{r.author_id}")
                    pdf.set_font(family, "B", 9)
                    _para(pdf, f"   {r_author}:")
                    pdf.set_font(family, "", 9)
                    _para(pdf, f"   {_sanitize(r.body)}")
                pdf.ln(2)

    return bytes(pdf.output())
