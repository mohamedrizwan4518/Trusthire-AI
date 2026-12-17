import csv
import io
from typing import Any, Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Image as RLImage
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


REPORT_TYPES = {
    "candidate_analysis",
    "resume_extraction",
    "job_matching",
    "ctfs",
    "evidence_assessment",
    "fairness_evaluation",
    "skill_gap",
}


def _render_bar_chart_png(title: str, labels: List[str], values: List[float]) -> bytes:
    fig, ax = plt.subplots(figsize=(6.2, 2.8), dpi=140)
    palette = ["#2563EB", "#7C3AED", "#0EA5E9", "#10B981", "#6366F1"]
    bar_colors = [palette[i % len(palette)] for i in range(len(labels))]
    ax.bar(labels, values, color=bar_colors, width=0.55)
    ax.set_ylim(0, 105)
    ax.set_title(title, fontsize=10, fontweight="bold", color="#0F172A")
    ax.tick_params(axis="x", labelsize=8, rotation=15)
    ax.tick_params(axis="y", labelsize=8)
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    for idx, val in enumerate(values):
        ax.text(idx, min(val + 2.5, 101), f"{val:.1f}", ha="center", fontsize=8, color="#1E293B")
    plt.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png")
    plt.close(fig)
    buf.seek(0)
    return buf.getvalue()


def export_csv_bytes(headers: List[str], rows: List[List[Any]]) -> bytes:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(headers)
    for row in rows:
        writer.writerow(row)
    return buf.getvalue().encode("utf-8")


def export_xlsx_bytes(sheet_title: str, headers: List[str], rows: List[List[Any]], metadata: Dict[str, Any] | None = None) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = sheet_title[:31]

    header_fill = PatternFill(start_color="0F172A", end_color="0F172A", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True)

    start_row = 1
    if metadata:
        for k, v in metadata.items():
            ws.cell(row=start_row, column=1, value=str(k)).font = Font(bold=True)
            ws.cell(row=start_row, column=2, value=str(v))
            start_row += 1
        start_row += 1

    for col_idx, h in enumerate(headers, start=1):
        cell = ws.cell(row=start_row, column=col_idx, value=h)
        cell.fill = header_fill
        cell.font = header_font

    for r_offset, row in enumerate(rows, start=1):
        for c_idx, val in enumerate(row, start=1):
            ws.cell(row=start_row + r_offset, column=c_idx, value=str(val) if isinstance(val, (list, dict)) else val)

    for col in ws.columns:
        max_len = max((len(str(c.value or "")) for c in col), default=12)
        ws.column_dimensions[col[0].column_letter].width = min(max_len + 4, 48)

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def export_pdf_bytes(
    title: str,
    subtitle: str,
    sections: List[Tuple[str, str]],
    table_headers: List[str],
    table_rows: List[List[Any]],
    chart_spec: Tuple[str, List[str], List[float]] | None = None,
) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=letter, topMargin=36, bottomMargin=36, leftMargin=36, rightMargin=36)
    styles = getSampleStyleSheet()
    elements: List[Any] = []

    elements.append(Paragraph(f"<b>TrustHire AI — {title}</b>", styles["Title"]))
    elements.append(Paragraph(subtitle, styles["Normal"]))
    elements.append(Spacer(1, 10))

    for heading, body in sections:
        elements.append(Paragraph(f"<b>{heading}</b>", styles["Heading3"]))
        elements.append(Paragraph(body.replace("\n", "<br/>"), styles["Normal"]))
        elements.append(Spacer(1, 6))

    if chart_spec and chart_spec[1]:
        png_bytes = _render_bar_chart_png(chart_spec[0], chart_spec[1], chart_spec[2])
        elements.append(Spacer(1, 6))
        elements.append(RLImage(io.BytesIO(png_bytes), width=460, height=208))
        elements.append(Spacer(1, 10))

    if table_headers and table_rows:
        data = [table_headers] + [[str(cell)[:70] for cell in r] for r in table_rows]
        tbl = Table(data, repeatRows=1)
        tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F172A")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ]
            )
        )
        elements.append(tbl)

    elements.append(Spacer(1, 12))
    elements.append(
        Paragraph(
            "<i>Disclaimer: TrustHire AI is a recruitment decision-support platform. "
            "Skill checks reflect Resume-Based Evidence Assessment only and never substitute for human review.</i>",
            styles["Italic"],
        )
    )

    doc.build(elements)
    return buf.getvalue()
