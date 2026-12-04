from dataclasses import asdict
from datetime import datetime
import json
from pathlib import Path
from typing import Any
import pandas as pd

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from src.alerts import MarketingAlert


def export_marketing_report(
    overall_kpis: dict[str, float],
    alerts: list[MarketingAlert],
    campaign_df: pd.DataFrame | None = None,
    segment_summary: pd.DataFrame | None = None,
    output_dir: str | Path = "reports",
    client_name: str = "Client Account",
    currency: str = "₦",
) -> dict[str, Path]:
    """Export JSON, CSV, Markdown, and a styled Executive PDF Audit Report."""
    report_dir = Path(output_dir)
    report_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    saved_files: dict[str, Path] = {}

    # 1. Save JSON snapshot
    json_path = report_dir / f"kpi_summary_{timestamp}.json"
    payload: dict[str, Any] = {
        "client_name": client_name,
        "currency": currency,
        "generated_at": timestamp,
        "overall_kpis": overall_kpis,
        "alerts": [asdict(a) for a in alerts],
    }
    json_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    saved_files["json_summary"] = json_path

    # 2. Save CSV tables
    if campaign_df is not None and not campaign_df.empty:
        camp_path = report_dir / f"campaign_performance_{timestamp}.csv"
        campaign_df.to_csv(camp_path, index=False)
        saved_files["campaign_csv"] = camp_path

    if segment_summary is not None and not segment_summary.empty:
        seg_path = report_dir / f"customer_segments_{timestamp}.csv"
        segment_summary.to_csv(seg_path, index=False)
        saved_files["segments_csv"] = seg_path

    # 3. Save Markdown report
    md_path = report_dir / f"executive_report_{timestamp}.md"
    lines = [
        f"# Marketing & Ad Spend Profit Audit — {client_name} ({timestamp})",
        "",
        "## 1. Overall KPIs",
    ]
    for kpi, val in overall_kpis.items():
        lines.append(f"- **{kpi}**: {val}")

    lines.extend(["", "## 2. Active Performance Alerts"])
    if not alerts:
        lines.append("- No alerts triggered. All metrics within target thresholds.")
    else:
        for a in alerts:
            lines.append(f"- **[{a.severity}] {a.scope}**: {a.message}")

    if campaign_df is not None and not campaign_df.empty:
        lines.extend(["", "## 3. Top Campaigns", campaign_df.head(5).to_markdown(index=False)])

    if segment_summary is not None and not segment_summary.empty:
        lines.extend(["", "## 4. Customer Segments", segment_summary.to_markdown(index=False)])

    md_path.write_text("\n".join(lines), encoding="utf-8")
    saved_files["markdown_report"] = md_path

    # 4. Generate Client-Ready Executive PDF Report
    pdf_path = report_dir / f"executive_audit_report_{timestamp}.pdf"
    _build_executive_pdf(
        pdf_path=pdf_path,
        client_name=client_name,
        currency=currency,
        overall_kpis=overall_kpis,
        alerts=alerts,
        campaign_df=campaign_df,
        segment_summary=segment_summary,
    )
    saved_files["pdf_report"] = pdf_path

    return saved_files


def _build_executive_pdf(
    pdf_path: Path,
    client_name: str,
    currency: str,
    overall_kpis: dict[str, float],
    alerts: list[MarketingAlert],
    campaign_df: pd.DataFrame | None,
    segment_summary: pd.DataFrame | None,
) -> None:
    """Render a clean, branded A4 PDF audit report using ReportLab."""
    # Helvetica lacks the Unicode '₦' glyph; use 'NGN ' in PDF text so it never renders as a box
    pdf_currency = "NGN " if currency == "₦" else currency

    doc = SimpleDocTemplate(  # type: ignore
        str(pdf_path),
        pagesize=A4,
        rightMargin=0.6 * inch,
        leftMargin=0.6 * inch,
        topMargin=0.6 * inch,
        bottomMargin=0.6 * inch,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "AuditTitle",
        parent=styles["Heading1"],
        fontSize=18,
        textColor=colors.HexColor("#0F172A"),
        spaceAfter=4,
    )
    subtitle_style = ParagraphStyle(
        "AuditSubtitle",
        parent=styles["Normal"],
        fontSize=10,
        textColor=colors.HexColor("#475569"),
        spaceAfter=16,
    )
    section_style = ParagraphStyle(
        "SectionHeader",
        parent=styles["Heading2"],
        fontSize=13,
        textColor=colors.HexColor("#1E3A8A"),
        spaceBefore=14,
        spaceAfter=8,
    )

    story: list[Any] = []
    date_label = datetime.now().strftime("%B %d, %Y")

    # Header
    story.append(Paragraph(f"Marketing & Ad Spend Profit Audit: {client_name}", title_style))
    story.append(Paragraph(f"Generated on {date_label} | Currency: {pdf_currency.strip()}", subtitle_style))

    # Section 1: Overall KPI Summary Table
    story.append(Paragraph("1. Executive KPI Summary", section_style))
    kpi_rows = [
        ["Metric", "Performance", "Metric", "Performance"],
        [
            "Total Ad Spend",
            f"{pdf_currency}{overall_kpis.get('total_spend', 0):,.2f}",
            "Overall ROAS",
            f"{overall_kpis.get('overall_roas', 0):.2f}x",
        ],
        [
            "Total Revenue",
            f"{pdf_currency}{overall_kpis.get('total_revenue', 0):,.2f}",
            "Overall CTR",
            f"{overall_kpis.get('overall_ctr', 0):.2f}%",
        ],
        [
            "Net Profit",
            f"{pdf_currency}{overall_kpis.get('overall_net_profit', 0):,.2f}",
            "Overall CPA",
            f"{pdf_currency}{overall_kpis.get('overall_cpa', 0):,.2f}",
        ],
    ]
    kpi_table = Table(kpi_rows, colWidths=[1.6 * inch, 1.8 * inch, 1.6 * inch, 1.8 * inch])
    kpi_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E3A8A")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9.5),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                ("PADDING", (0, 0), (-1, -1), 7),
            ]
        )
    )
    story.append(kpi_table)
    story.append(Spacer(1, 10))

    # Section 2: Actionable Alerts & Profit Leaks
    story.append(Paragraph("2. Diagnostic Alerts & Budget Waste Flags", section_style))
    if not alerts:
        story.append(Paragraph("All tracked campaigns are operating within target thresholds.", styles["Normal"]))
    else:
        for alert in alerts:
            badge_color = "#DC2626" if alert.severity == "CRITICAL" else "#D97706"
            story.append(
                Paragraph(
                    f"<font color='{badge_color}'><b>[{alert.severity}] {alert.scope}:</b></font> {alert.message}",
                    styles["Normal"],
                )
            )
            story.append(Spacer(1, 4))

    # Section 3: Top Campaign Breakdown Table
    if campaign_df is not None and not campaign_df.empty:
        story.append(Paragraph("3. Campaign Performance Breakdown (Top 8)", section_style))
        display_cols = [c for c in ("campaign", "spend", "revenue", "roas", "ctr") if c in campaign_df.columns]
        if not display_cols:
            display_cols = list(campaign_df.columns[:5])

        top_camps = campaign_df[display_cols].head(8).copy()
        camp_data: list[list[Any]] = [[col.upper() for col in display_cols]]
        for _, r in top_camps.iterrows():
            row_vals: list[str] = []
            for col in display_cols:
                val = r[col]
                if col in ("spend", "revenue") and isinstance(val, (int, float)):
                    row_vals.append(f"{pdf_currency}{val:,.0f}")
                elif col == "roas" and isinstance(val, (int, float)):
                    row_vals.append(f"{val:.2f}x")
                elif col == "ctr" and isinstance(val, (int, float)):
                    row_vals.append(f"{val:.2f}%")
                else:
                    row_vals.append(str(val)[:28])
            camp_data.append(row_vals)

        col_widths = [2.2 * inch] + [(4.6 * inch) / max(1, len(display_cols) - 1)] * (len(display_cols) - 1)
        camp_table = Table(camp_data, colWidths=col_widths)
        camp_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F172A")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                    ("PADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        story.append(camp_table)

    # Section 4: ML Customer Segments
    if segment_summary is not None and not segment_summary.empty:
        story.append(Paragraph("4. Machine Learning Customer Segments (RFM & LTV)", section_style))
        seg_cols = [
            c
            for c in ("segment_label", "customer_count", "customer_share_pct", "avg_ltv", "total_segment_revenue")
            if c in segment_summary.columns
        ]
        header_map = {
            "segment_label": "SEGMENT",
            "customer_count": "CUSTOMERS",
            "customer_share_pct": "SHARE (%)",
            "avg_ltv": "AVG LTV",
            "total_segment_revenue": "TOTAL REVENUE",
        }
        seg_data: list[list[Any]] = [[header_map.get(c, c.upper()) for c in seg_cols]]
        for _, r in segment_summary[seg_cols].iterrows():
            row_vals = []
            for col in seg_cols:
                val = r[col]
                if col in ("avg_ltv", "total_segment_revenue") and isinstance(val, (int, float)):
                    row_vals.append(f"{pdf_currency}{val:,.0f}")
                elif col == "customer_share_pct" and isinstance(val, (int, float)):
                    row_vals.append(f"{val:.1f}%")
                else:
                    row_vals.append(str(val))
            seg_data.append(row_vals)

        seg_widths = [1.8 * inch, 1.0 * inch, 1.0 * inch, 1.4 * inch, 1.6 * inch][: len(seg_cols)]
        seg_table = Table(seg_data, colWidths=seg_widths)
        seg_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E3A8A")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                    ("PADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        story.append(seg_table)

    doc.build(story)  # type: ignore
