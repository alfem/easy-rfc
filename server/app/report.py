"""PDF report generation for a commented document."""

from __future__ import annotations

import os
from datetime import datetime, timezone

import markdown as md
from fpdf import FPDF
from fpdf.enums import XPos, YPos

from . import models

_FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
_FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

# Common symbols mapped to latin-1/ASCII equivalents; any other character
# outside latin-1 (emojis, etc.) is stripped so the Courier font used in code
# blocks can render them.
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
        self.cell(0, 10, f"Page {self.page_no()}", align="C")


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
    events: list[models.DocumentEvent] | None = None,
) -> bytes:
    pdf = ReportPDF(document.title)
    pdf.add_page()
    family = pdf.family

    # Metadata
    pdf.set_font(family, "", 9)
    _line(pdf, f"Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}")
    if document.deadline:
        _line(pdf, f"Debate deadline: {document.deadline.strftime('%Y-%m-%d')}")

    # Document
    _section_title(pdf, "Document")
    html = md.markdown(_sanitize(document.content), extensions=["tables", "fenced_code"])
    pdf.set_font(family, "", 10)
    pdf.write_html(html)

    # Activity (who viewed or commented, and when)
    _section_title(pdf, "Activity")
    if not events:
        pdf.set_font(family, "", 10)
        _line(pdf, "No activity recorded.")
    else:
        per_user: dict[int, dict[str, list]] = {}
        names: dict[int, str] = {}
        for e in events:
            per_user.setdefault(e.user_id, {"view": [], "comment": []})[e.action].append(
                e.created_at
            )
            names.setdefault(
                e.user_id, _sanitize(e.user.username if e.user else f"#{e.user_id}")
            )
        pdf.set_font(family, "", 10)
        for user_id, stamps in sorted(
            per_user.items(), key=lambda kv: names[kv[0]].lower()
        ):
            parts = []
            for action in ("view", "comment"):
                ts = sorted(stamps[action])
                if not ts:
                    continue
                label = f"{len(ts)} {action}" + ("s" if len(ts) != 1 else "")
                if len(ts) == 1:
                    label += f" ({ts[0].strftime('%Y-%m-%d %H:%M UTC')})"
                else:
                    label += (
                        f" (first {ts[0].strftime('%Y-%m-%d %H:%M')}, "
                        f"last {ts[-1].strftime('%Y-%m-%d %H:%M UTC')})"
                    )
                parts.append(label)
            _para(pdf, f"• {names[user_id]}: " + "; ".join(parts))

    if include_comments:
        # Participants
        _section_title(pdf, "Participants")
        authors = sorted(
            {_sanitize(c.author.username if c.author else f"#{c.author_id}") for c in comments},
            key=str.lower,
        )
        pdf.set_font(family, "", 10)
        if authors:
            for name in authors:
                _line(pdf, f"• {name}")
        else:
            _line(pdf, "No participants.")

        # Comments
        _section_title(pdf, "Comments")
        if not comments:
            pdf.set_font(family, "", 10)
            _line(pdf, "No comments.")
        else:
            top_level = [c for c in comments if c.parent_id is None]
            for c in top_level:
                author = _sanitize(c.author.username if c.author else f"#{c.author_id}")
                link = f" - linked to: «{_sanitize(c.link_text)}»" if c.link_text else ""
                pdf.set_font(family, "B", 10)
                _para(pdf, f"{author}{link}:")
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
