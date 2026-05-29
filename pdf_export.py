"""
NR-01 — Exportação para PDF
Gera relatório profissional com identificação, tabelas e gráficos.
"""

import io
from datetime import date
import numpy as np
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    Image, HRFlowable, PageBreak
)
from reportlab.lib.enums import TA_CENTER, TA_LEFT

from logic import RISK_COLORS, GRAV_COLORS, RISK_ORDER

# Cores ReportLab
_RL_RISK = {
    "Baixo":   colors.HexColor("#2ecc71"),
    "Médio":   colors.HexColor("#f1c40f"),
    "Alto":    colors.HexColor("#e67e22"),
    "Crítico": colors.HexColor("#e74c3c"),
}
_RL_GRAV = {
    "Baixa": colors.HexColor("#2ecc71"),
    "Média": colors.HexColor("#f1c40f"),
    "Alta":  colors.HexColor("#e74c3c"),
}
_BLUE  = colors.HexColor("#1a3a5c")
_LGRAY = colors.HexColor("#f2f2f2")


def _hex_to_rl(hx: str):
    return colors.HexColor(hx)


def generate_pdf(
    result_df,
    sector_label: str,
    psychologist: str,
    crp: str,
    cnpj: str,
    elaboration_date,
    chart_risk_bytes: bytes,
    chart_dist_bytes: bytes,
    chart_radar_bytes: bytes = None,
) -> bytes:

    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf, pagesize=A4,
        leftMargin=2*cm, rightMargin=2*cm,
        topMargin=2*cm, bottomMargin=2*cm,
        title=f"DRPS NR-01 — {sector_label}",
    )
    styles = getSampleStyleSheet()
    story  = []

    # ── Estilos ──────────────────────────────────────────────────────────────
    title_style = ParagraphStyle("Title", parent=styles["Title"],
                                 fontSize=16, textColor=_BLUE,
                                 spaceAfter=6, alignment=TA_CENTER)
    sub_style   = ParagraphStyle("Sub", parent=styles["Normal"],
                                 fontSize=10, textColor=colors.grey,
                                 spaceAfter=4, alignment=TA_CENTER)
    h2_style    = ParagraphStyle("H2", parent=styles["Heading2"],
                                 fontSize=12, textColor=_BLUE, spaceAfter=4)
    body_style  = ParagraphStyle("Body", parent=styles["Normal"], fontSize=9, spaceAfter=3)

    # ── Cabeçalho ─────────────────────────────────────────────────────────────
    story.append(Paragraph("DRPS — Diagnóstico de Riscos Psicossociais", title_style))
    story.append(Paragraph("NR-01 | Saúde e Segurança no Trabalho", sub_style))
    story.append(HRFlowable(width="100%", thickness=2, color=_BLUE))
    story.append(Spacer(1, 0.3*cm))

    # ── Identificação ─────────────────────────────────────────────────────────
    story.append(Paragraph("Identificação", h2_style))
    id_data = [
        ["Responsável Técnico (Psicólogo/a):", psychologist, "CRP:", crp],
        ["CNPJ da Empresa:", cnpj, "Setor Avaliado:", sector_label],
        ["Data de Elaboração:", str(elaboration_date), "", ""],
    ]
    id_table = Table(id_data, colWidths=[5*cm, 5.5*cm, 3*cm, 3.5*cm])
    id_table.setStyle(TableStyle([
        ("FONTNAME",  (0, 0), (-1, -1), "Helvetica"),
        ("FONTSIZE",  (0, 0), (-1, -1), 9),
        ("FONTNAME",  (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTNAME",  (2, 0), (2, -1), "Helvetica-Bold"),
        ("BACKGROUND",(0, 0), (-1, -1), _LGRAY),
        ("ROWBACKGROUNDS", (0, 0), (-1, -1), [_LGRAY, colors.white]),
        ("GRID",      (0, 0), (-1, -1), 0.3, colors.lightgrey),
        ("TOPPADDING",(0, 0), (-1, -1), 4),
        ("BOTTOMPADDING",(0, 0), (-1, -1), 4),
    ]))
    story.append(id_table)
    story.append(Spacer(1, 0.5*cm))

    # ── Tabela de resultados ───────────────────────────────────────────────────
    story.append(Paragraph("Resumo da Análise de Risco por Tópico", h2_style))

    header = ["Tópico", "Méd. Gravidade", "Class. Gravidade", "Probabilidade", "Nível de Risco"]
    rows   = [header]
    for _, row in result_df.iterrows():
        rows.append([
            Paragraph(row["Tópico"], ParagraphStyle("tc", fontSize=7.5, leading=10)),
            f"{row['Média Gravidade']:.2f}",
            row["Classificação Gravidade"],
            row["Prob. Label"],
            row["Nível de Risco"],
        ])

    col_w = [7.5*cm, 2.2*cm, 2.8*cm, 2.4*cm, 2.4*cm]
    tbl   = Table(rows, colWidths=col_w, repeatRows=1)

    tbl_style = [
        ("FONTNAME",     (0, 0), (-1, 0),  "Helvetica-Bold"),
        ("FONTSIZE",     (0, 0), (-1, 0),  9),
        ("BACKGROUND",   (0, 0), (-1, 0),  _BLUE),
        ("TEXTCOLOR",    (0, 0), (-1, 0),  colors.white),
        ("ALIGN",        (1, 0), (-1, -1), "CENTER"),
        ("VALIGN",       (0, 0), (-1, -1), "MIDDLE"),
        ("FONTSIZE",     (0, 1), (-1, -1), 8),
        ("TOPPADDING",   (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING",(0, 0), (-1, -1), 4),
        ("GRID",         (0, 0), (-1, -1), 0.3, colors.lightgrey),
        ("ROWBACKGROUNDS",(0, 1), (-1, -1), [colors.white, _LGRAY]),
    ]

    # Colorir células de Nível de Risco
    for i, (_, row) in enumerate(result_df.iterrows(), start=1):
        risk  = row["Nível de Risco"]
        grav  = row["Classificação Gravidade"]
        rc    = _RL_RISK.get(risk, colors.grey)
        gc    = _RL_GRAV.get(grav, colors.grey)
        txt_c = colors.white if risk in ("Alto", "Crítico") else colors.black
        tbl_style += [
            ("BACKGROUND", (4, i), (4, i), rc),
            ("TEXTCOLOR",  (4, i), (4, i), txt_c),
            ("FONTNAME",   (4, i), (4, i), "Helvetica-Bold"),
            ("BACKGROUND", (2, i), (2, i), gc),
            ("TEXTCOLOR",  (2, i), (2, i), colors.black),
        ]

    tbl.setStyle(TableStyle(tbl_style))
    story.append(tbl)
    story.append(Spacer(1, 0.5*cm))

    # ── Legenda da Matriz ──────────────────────────────────────────────────────
    story.append(Paragraph("Legenda — Matriz de Risco NR-01", h2_style))
    matrix_legend = [
        ["", "Prob. Baixa", "Prob. Média", "Prob. Alta"],
        ["Grav. Baixa", "Baixo", "Baixo", "Médio"],
        ["Grav. Média", "Baixo", "Médio", "Alto"],
        ["Grav. Alta",  "Médio", "Alto",  "Crítico"],
    ]
    ml_tbl = Table(matrix_legend, colWidths=[3*cm, 3*cm, 3*cm, 3*cm])
    ml_style = [
        ("FONTNAME",     (0, 0), (-1, 0),  "Helvetica-Bold"),
        ("FONTNAME",     (0, 0), (0, -1),  "Helvetica-Bold"),
        ("ALIGN",        (0, 0), (-1, -1), "CENTER"),
        ("VALIGN",       (0, 0), (-1, -1), "MIDDLE"),
        ("FONTSIZE",     (0, 0), (-1, -1), 8),
        ("GRID",         (0, 0), (-1, -1), 0.5, colors.grey),
        ("TOPPADDING",   (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING",(0, 0), (-1, -1), 5),
    ]
    risk_cells = {
        (1,1):"Baixo",(1,2):"Baixo",(1,3):"Médio",
        (2,1):"Baixo",(2,2):"Médio",(2,3):"Alto",
        (3,1):"Médio",(3,2):"Alto", (3,3):"Crítico",
    }
    for (r, c), risk in risk_cells.items():
        rc = _RL_RISK.get(risk, colors.grey)
        tc = colors.white if risk in ("Alto","Crítico") else colors.black
        ml_style += [
            ("BACKGROUND",(c,r),(c,r),rc),
            ("TEXTCOLOR",(c,r),(c,r),tc),
            ("FONTNAME",(c,r),(c,r),"Helvetica-Bold"),
        ]
    ml_tbl.setStyle(TableStyle(ml_style))
    story.append(ml_tbl)
    story.append(PageBreak())

    # ── Gráficos ──────────────────────────────────────────────────────────────
    story.append(Paragraph("Gráficos e Visualizações", h2_style))

    def add_chart(img_bytes, caption):
        story.append(Image(io.BytesIO(img_bytes), width=16*cm, height=9*cm))
        story.append(Paragraph(caption, ParagraphStyle("cap", fontSize=8,
                                                        textColor=colors.grey,
                                                        alignment=TA_CENTER,
                                                        spaceAfter=10)))
        story.append(Spacer(1, 0.4*cm))

    add_chart(chart_risk_bytes,
              f"Figura 1 — Matriz de Risco por Tópico ({sector_label})")
    add_chart(chart_dist_bytes,
              f"Figura 2 — Distribuição dos Níveis de Risco ({sector_label})")
    if chart_radar_bytes:
        story.append(Image(io.BytesIO(chart_radar_bytes), width=13*cm, height=13*cm))
        story.append(Paragraph("Figura 3 — Gravidade Geral da Empresa (Radar)",
                               ParagraphStyle("cap", fontSize=8, textColor=colors.grey,
                                              alignment=TA_CENTER, spaceAfter=10)))

    # ── Rodapé de assinatura ───────────────────────────────────────────────────
    story.append(Spacer(1, 1*cm))
    story.append(HRFlowable(width="60%", thickness=1, color=_BLUE, hAlign="CENTER"))
    story.append(Paragraph(f"{psychologist} — CRP {crp}", sub_style))
    story.append(Paragraph("Responsável Técnico pelo Diagnóstico de Riscos Psicossociais", sub_style))

    doc.build(story)
    buf.seek(0)
    return buf.read()
