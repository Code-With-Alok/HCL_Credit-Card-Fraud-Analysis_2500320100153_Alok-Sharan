"""
build_report_pdf.py
-------------------
Builds a polished, publication-grade 8-page Executive Project Report PDF
(Project_Report.pdf) using ReportLab, embedding computed KPIs, data-quality
reconciliation, rule precision/recall tables, analytical charts, and all 3
Power BI dashboard previews.
"""

from __future__ import annotations

import json
from pathlib import Path
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch, mm
from reportlab.platypus import (
    Image,
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
    HRFlowable,
)

BASE_DIR = Path(__file__).resolve().parent.parent
REPORTS_DIR = BASE_DIR / "reports"
CHARTS_DIR = REPORTS_DIR / "charts"
DASH_DIR = CHARTS_DIR / "dashboards"
OUT_PDF = BASE_DIR / "Project_Report.pdf"

NAVY = colors.HexColor("#0F2942")
TEAL = colors.HexColor("#0D9488")
BLUE = colors.HexColor("#2563EB")
SLATE = colors.HexColor("#475569")
LIGHT_BG = colors.HexColor("#F1F5F9")
ALT_ROW = colors.HexColor("#F8FAFC")
BORDER = colors.HexColor("#CBD5E1")
CORAL = colors.HexColor("#DC2626")


def add_header_footer(canvas, doc):
    canvas.saveState()
    if doc.page > 1:
        canvas.setStrokeColor(BORDER)
        canvas.setLineWidth(0.5)
        canvas.line(36, 36, A4[0] - 36, 36)
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(SLATE)
        canvas.drawString(36, 24, "Credit Card Transaction & Fraud Pattern Analysis | Alok Sharan (Roll No. 2500320100153, Sec 11)")
        canvas.drawRightString(A4[0] - 36, 24, f"Page {doc.page}")
    canvas.restoreState()


def styled_table(data, col_widths, header_bg=NAVY, font_size=8.5):
    s_hdr = ParagraphStyle("TblHdr", fontName="Helvetica-Bold", fontSize=font_size, leading=font_size + 2.5, textColor=colors.white)
    s_cell = ParagraphStyle("TblCell", fontName="Helvetica", fontSize=font_size, leading=font_size + 2.5, textColor=colors.HexColor("#1E293B"))
    wrapped = []
    for r_idx, row in enumerate(data):
        style = s_hdr if r_idx == 0 else s_cell
        wrapped.append([Paragraph(str(cell).replace("&", "&amp;"), style) for cell in row])
    tbl = Table(wrapped, colWidths=col_widths, repeatRows=1)
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), header_bg),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, ALT_ROW]),
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
    ]))
    return tbl


def main() -> None:
    with open(REPORTS_DIR / "kpis.json", encoding="utf-8") as f:
        kpis = json.load(f)
    rule_df = pd.read_csv(REPORTS_DIR / "rule_performance.csv")
    dq_df = pd.read_csv(REPORTS_DIR / "data_quality_log.csv")
    ml_df = pd.read_csv(REPORTS_DIR / "ml_baseline.csv")

    styles = getSampleStyleSheet()
    s_cover_title = ParagraphStyle("CoverTitle", fontName="Helvetica-Bold", fontSize=23, leading=28, alignment=TA_CENTER, textColor=NAVY)
    s_cover_sub = ParagraphStyle("CoverSub", fontName="Helvetica-Bold", fontSize=12, leading=16, alignment=TA_CENTER, textColor=TEAL)
    s_cover_meta = ParagraphStyle("CoverMeta", fontName="Helvetica", fontSize=11, leading=16, alignment=TA_CENTER, textColor=SLATE)
    s_h1 = ParagraphStyle("H1", fontName="Helvetica-Bold", fontSize=14, leading=18, textColor=NAVY, spaceBefore=8, spaceAfter=6)
    s_h2 = ParagraphStyle("H2", fontName="Helvetica-Bold", fontSize=11, leading=14, textColor=TEAL, spaceBefore=6, spaceAfter=4)
    s_body = ParagraphStyle("Body", fontName="Helvetica", fontSize=9.5, leading=13.5, textColor=colors.HexColor("#1E293B"), spaceAfter=5)
    s_bullet = ParagraphStyle("Bullet", fontName="Helvetica", fontSize=9.3, leading=13, leftIndent=14, textColor=colors.HexColor("#1E293B"), spaceAfter=3)
    s_cap = ParagraphStyle("Caption", fontName="Helvetica-Oblique", fontSize=8.5, leading=11, alignment=TA_CENTER, textColor=SLATE, spaceAfter=6)

    doc = SimpleDocTemplate(
        str(OUT_PDF),
        pagesize=A4,
        leftMargin=36, rightMargin=36, topMargin=38, bottomMargin=46,
        title="Credit Card Transaction and Fraud Pattern Analysis",
        author="Alok Sharan",
    )
    story = []

    # =========================================================================
    # PAGE 1: COVER PAGE
    # =========================================================================
    story.append(Spacer(1, 1.15 * inch))
    story.append(Paragraph("CREDIT CARD TRANSACTION AND<br/>FRAUD PATTERN ANALYSIS", s_cover_title))
    story.append(Spacer(1, 10))
    story.append(Paragraph("FINAL PROJECT REPORT  |  HCL TRAINING DATA ANALYTICS SUBMISSION", s_cover_sub))
    story.append(Spacer(1, 16))
    story.append(HRFlowable(width="55%", thickness=2.5, color=TEAL, hAlign="CENTER"))
    story.append(Spacer(1, 24))
    story.append(Paragraph("Prepared by", ParagraphStyle("Prep", fontName="Helvetica", fontSize=10, alignment=TA_CENTER, textColor=SLATE)))
    story.append(Spacer(1, 4))
    story.append(Paragraph("<b>ALOK SHARAN</b>", ParagraphStyle("Author", fontName="Helvetica-Bold", fontSize=16, alignment=TA_CENTER, textColor=NAVY)))
    story.append(Spacer(1, 4))
    story.append(Paragraph("B.Tech (Data Analytics)  |  Roll No.: <b>2500320100153</b>  |  Section: <b>11</b>", s_cover_meta))
    story.append(Spacer(1, 30))

    cover_tbl = styled_table([
        ["Attribute", "Project Specification"],
        ["HCL Catalog Topic", "Project #7: Credit Card Transaction and Fraud Pattern Analysis (Banking & Finance)"],
        ["GitHub Repository", "https://github.com/Code-With-Alok/HCL_Credit-Card-Fraud-Analysis_2500320100153_Alok-Sharan"],
        ["Live Streamlit App", "https://credit-card-fraud-analysis-alok-sharan.streamlit.app/"],
        ["Dataset Design", "Synthetic FinGuard Star Schema (seed=42, 24 Months: 2024-2025, 25,285 raw rows)"],
        ["Technology Stack", "Python (Pandas, NumPy, Scikit-learn), Oracle SQL / PL-SQL, SQLite, Power BI, Streamlit"],
        ["Verification Status", "16/16 Pure-Python Manual Checks PASS  |  100% SQLite Star-Schema Parity"],
        ["Report Date", "15 December 2026"],
    ], [140, 380], font_size=9)
    story.append(cover_tbl)
    story.append(Spacer(1, 36))
    story.append(Paragraph(
        "An end-to-end banking analytics workflow spanning reproducible synthetic data generation, quarantine-first data cleaning, "
        "Oracle SQL star-schema modeling & window-function velocity checks, multi-rule precision/recall benchmarking, and interactive BI.",
        s_cap
    ))
    story.append(PageBreak())

    # =========================================================================
    # PAGE 2: EXECUTIVE SUMMARY, KPI GRID, PROBLEM STATEMENT & OBJECTIVES
    # =========================================================================
    story.append(Paragraph("Executive Summary", s_h1))
    story.append(Paragraph(
        f"This project builds an industry-oriented credit card fraud analytics pipeline processing <b>{kpis['raw_rows_loaded']:,}</b> raw authorization events "
        f"into a verified 5-table star schema (<b>{kpis['clean_transactions']:,}</b> clean transactions, <b>{kpis['duplicates_removed']:,}</b> exact duplicates removed, "
        f"and <b>{kpis['quarantined_rows']:,}</b> corrupted/orphan records isolated in quarantine). Confirmed fraud stands at <b>{kpis['fraud_rate_pct']}%</b> "
        f"(<b>{kpis['confirmed_fraud_count']:,}</b> events), yet concentrates <b>{kpis['fraud_value_share_pct']}%</b> of total transaction volume "
        f"(<b>Rs. {kpis['gross_fraud_exposure_inr']:,.2f}</b> out of <b>Rs. {kpis['total_volume_inr']:,.2f}</b>). "
        f"A 4-rule deterministic engine achieves <b>{kpis['ensemble_recall_pct']}% Recall</b> and <b>{kpis['ensemble_precision_pct']}% Precision</b>, "
        f"preventing <b>Rs. {kpis['prevented_fraud_inr']:,.2f}</b> in gross exposure.",
        s_body
    ))

    # 6-tile KPI grid
    kpi_grid = Table([
        [
            Paragraph(f"<b><font size='13' color='#0F2942'>{kpis['clean_transactions']:,}</font></b><br/><font size='8' color='#475569'>Clean Transactions</font>", s_cover_meta),
            Paragraph(f"<b><font size='13' color='#DC2626'>{kpis['confirmed_fraud_count']:,} ({kpis['fraud_rate_pct']}%)</font></b><br/><font size='8' color='#475569'>Confirmed Frauds</font>", s_cover_meta),
            Paragraph(f"<b><font size='13' color='#D97706'>Rs. {kpis['gross_fraud_exposure_inr']/1e5:.1f}L</font></b><br/><font size='8' color='#475569'>Gross Fraud Exposure</font>", s_cover_meta),
        ],
        [
            Paragraph(f"<b><font size='13' color='#0D9488'>{kpis['ensemble_recall_pct']}%</font></b><br/><font size='8' color='#475569'>Ensemble Recall</font>", s_cover_meta),
            Paragraph(f"<b><font size='13' color='#2563EB'>{kpis['ensemble_precision_pct']}%</font></b><br/><font size='8' color='#475569'>Ensemble Precision</font>", s_cover_meta),
            Paragraph(f"<b><font size='13' color='#0F2942'>{kpis['quarantined_rows']:,} ({kpis['quarantine_rate_pct']}%)</font></b><br/><font size='8' color='#475569'>Quarantined Defects</font>", s_cover_meta),
        ],
    ], colWidths=[173, 173, 173])
    kpi_grid.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), LIGHT_BG),
        ("BOX", (0, 0), (-1, -1), 0.7, BORDER),
        ("INNERGRID", (0, 0), (-1, -1), 0.7, BORDER),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
    ]))
    story.append(Spacer(1, 6))
    story.append(kpi_grid)
    story.append(Spacer(1, 10))

    story.append(Paragraph("1. Problem Statement", s_h1))
    story.append(Paragraph(
        "Digital card payment volumes are expanding rapidly across online, contactless, and cross-border channels, creating severe financial exposure when "
        "fraudulent bursts blend into legitimate high-volume retail activity. Raw transaction logs frequently arrive with duplicate authorizations, inconsistent "
        "status encodings, unparseable timestamps, negative or extreme outlier amounts, and orphan card references that distort risk metrics if analyzed uncleaned. "
        "Without a unified Python, Oracle SQL, and BI workflow that isolates corrupted records, evaluates velocity across midnight boundaries, and benchmarks rule "
        "precision against recall, fraud operations teams cannot minimize losses without blocking genuine customers.",
        s_body
    ))

    story.append(Paragraph("2. Project Objectives & Technology Stack", s_h1))
    for b in [
        "Generate a reproducible 24-month relational star-schema dataset (seed=42) with 10+ documented data-quality anomalies.",
        "Clean, standardize, and quarantine defective rows in Python without silent deletion, reconciling raw-to-clean counts 100%.",
        "Implement 4 fraud detection rules across Python and Oracle SQL (window functions, LAG, and PL/SQL escalation) and evaluate Precision, Recall & F1.",
        "Verify 100% cross-tool parity via independent pure-Python (csv.DictReader) checks and SQLite star-schema validation.",
        "Deliver an interactive Streamlit Command Center, Power BI 3-page dashboard specification, executed Jupyter Notebook, and HD demo video.",
    ]:
        story.append(Paragraph(f"• {b}", s_bullet))

    story.append(Spacer(1, 6))
    story.append(styled_table([
        ["Layer", "Tools / Technologies", "Role in Pipeline"],
        ["Data & ETL", "Python 3.13, Pandas, NumPy", "Synthetic generation (seed=42), quarantine cleaning, 4-rule detection, manual audit"],
        ["Database", "Oracle SQL (19c/21c), PL/SQL, SQLite 3", "Star-schema DDL, 7 views, 12 analytical queries, PL/SQL escalation, SQLite parity"],
        ["BI & Web", "Power BI Desktop (DAX), Streamlit, Plotly", "3-page Power BI model & interactive web Command Center with live rule simulator"],
        ["Analytics", "Matplotlib, Seaborn, Scikit-learn, Jupyter", "6 publication charts, balanced ML baseline benchmark, reproducible notebook"],
    ], [75, 165, 280], font_size=8.5))
    story.append(PageBreak())

    # =========================================================================
    # PAGE 3: STAR SCHEMA, DATA QUALITY & MANUAL VERIFICATION
    # =========================================================================
    story.append(Paragraph("3. Star-Schema Database Architecture", s_h1))
    story.append(Paragraph(
        "The analytical warehouse uses a normalized <b>Star Schema</b> centered on <b>FACT_TRANSACTIONS</b> (25,080 rows; grain: one unique authorization event) "
        "linked via enforced foreign keys to <b>DIM_DATE</b> (731 days), <b>DIM_CARDHOLDERS</b> (600 masked profiles), <b>DIM_CARDS</b> (750 cards), and "
        "<b>DIM_MERCHANTS</b> (120 merchants across 8 MCCs). An intentionally decoupled <b>QUARANTINE_TRANSACTIONS</b> table (140 rows) preserves rejected records for audit.",
        s_body
    ))

    story.append(Paragraph("4. Data Cleaning, Quarantine & Reconciliation Log", s_h1))
    dq_rows = [["Defect / Cleaning Rule", "Action Applied", "Rows Affected"]]
    for r in dq_df.itertuples(index=False):
        dq_rows.append([str(r.issue), str(r.rule_applied), f"{int(r.rows_affected):,}"])
    story.append(styled_table(dq_rows, [145, 305, 70], font_size=8.2))
    story.append(Spacer(1, 8))

    story.append(Paragraph("Cross-Tool Verification Summary", s_h2))
    story.append(Paragraph(
        "• <b>Row Balance Reconciliation:</b> 25,080 (clean) + 65 (duplicates) + 140 (quarantined) = <b>25,285 raw rows (100% Exact Match)</b>.<br/>"
        "• <b>Pure-Python Audit (csv.DictReader):</b> <b>16 / 16 checks PASS</b> across overall fraud rate, channel rates, category rates, midnight window count, and ensemble metrics.<br/>"
        "• <b>SQLite Star-Schema Parity:</b> SQL COUNT, SUM, GROUP BY, RANK, and LAG outputs match Python/Pandas 100% (0.01% IEEE vs half-up rounding note on 53.125%).",
        s_body
    ))
    story.append(PageBreak())

    # =========================================================================
    # PAGE 4: FRAUD RULE ENGINEERING & BENCHMARK
    # =========================================================================
    story.append(Paragraph("5. Fraud Rule Engineering & Precision-Recall Benchmark", s_h1))
    story.append(Paragraph(
        "Four domain-driven fraud rules were engineered consistently across Python and Oracle SQL (using sliding time windows and <i>LAG()</i> offsets "
        "so cross-midnight bursts like <i>23:54 -> 00:04</i> are never broken by date boundaries):",
        s_body
    ))
    for b in [
        "<b>Rule 1 — Rapid Velocity Burst (15m):</b> Flags >= 3 transactions on the same card within a rolling 15-minute epoch window.",
        "<b>Rule 2 — High-Amount Spend Spike:</b> Flags amount >= 3.5x cardholder personal mean (and >= Rs. 15,000) OR >= 60% of card credit limit.",
        "<b>Rule 3 — Midnight High-Risk Online:</b> Flags 00:00–04:59 Online E-Com or International purchases >= Rs. 8,000 at high-risk MCCs.",
        "<b>Rule 4 — Impossible Travel Geo-Jump:</b> Flags physical POS Chip swipes in different cities <= 60 min apart or different countries <= 120 min apart.",
    ]:
        story.append(Paragraph(f"• {b}", s_bullet))

    story.append(Spacer(1, 6))
    r_tbl_rows = [["Fraud Detection Rule", "TP", "FP", "FN", "Precision %", "Recall %", "F1 %", "Prevented (INR)"]]
    for r in rule_df.itertuples(index=False):
        r_tbl_rows.append([
            str(r.rule_name), str(r.true_positives), str(r.false_positives), str(r.false_negatives),
            f"{r.precision_pct:.2f}%", f"{r.recall_pct:.2f}%", f"{r.f1_score_pct:.2f}%", f"Rs. {r.prevented_fraud_inr:,.0f}"
        ])
    story.append(styled_table(r_tbl_rows, [155, 32, 32, 32, 62, 55, 50, 102], font_size=8.2))
    story.append(Spacer(1, 10))

    story.append(Paragraph("Optional Imbalanced ML Baseline (25% Stratified Holdout — Synthetic Data)", s_h2))
    ml_rows = [["Classifier", "Precision %", "Recall %", "F1-Score %", "ROC-AUC", "PR-AUC"]]
    for r in ml_df.itertuples(index=False):
        ml_rows.append([str(r.model_name), f"{r.precision_pct:.2f}%", f"{r.recall_pct:.2f}%", f"{r.f1_score_pct:.2f}%", f"{r.roc_auc:.4f}", f"{r.pr_auc:.4f}"])
    story.append(styled_table(ml_rows, [160, 75, 70, 75, 70, 70], header_bg=TEAL, font_size=8.5))
    story.append(Spacer(1, 6))
    story.append(Paragraph(
        "<i>Note: The ML models above use balanced class weights purely as an analytical benchmark on synthetic data and are not intended for autonomous credit decisions.</i>",
        s_cap
    ))
    story.append(PageBreak())

    # =========================================================================
    # PAGE 5: VISUAL ANALYTICS (PART 1)
    # =========================================================================
    story.append(Paragraph("6. Visual Analytics: Trends, Channels & Midnight Velocity", s_h1))
    story.append(Image(str(CHARTS_DIR / "01_monthly_fraud_trend.png"), width=510, height=215))
    story.append(Paragraph("Figure 1: Monthly gross fraud exposure (INR Lakhs) and fraud rate (%) across 2024–2025.", s_cap))
    story.append(Image(str(CHARTS_DIR / "02_channel_fraud_rate.png"), width=510, height=195))
    story.append(Paragraph("Figure 2: Fraud rate (%) and gross exposure by channel — Online E-Com leads at 4.25% (Rs. 82.5L).", s_cap))
    story.append(Image(str(CHARTS_DIR / "03_hourly_midnight_velocity.png"), width=510, height=195))
    story.append(Paragraph("Figure 3: 24-hour fraud rate curve highlighting the 00:00–04:59 midnight spike (26.2%–36.1%).", s_cap))
    story.append(PageBreak())

    # =========================================================================
    # PAGE 6: VISUAL ANALYTICS (PART 2)
    # =========================================================================
    story.append(Paragraph("6. Visual Analytics: Merchant Risk, Amount & Rule Benchmark", s_h1))
    story.append(Image(str(CHARTS_DIR / "04_merchant_category_risk.png"), width=510, height=215))
    story.append(Paragraph("Figure 4: Merchant Category (MCC) risk ranking comparing High-Risk MCCs vs Standard MCCs.", s_cap))
    story.append(Image(str(CHARTS_DIR / "05_amount_and_heatmap.png"), width=510, height=200))
    story.append(Paragraph("Figure 5: Transaction amount distribution (Fraud vs Legitimate) and Channel x Card Tier fraud heatmap.", s_cap))
    story.append(Image(str(CHARTS_DIR / "06_rule_precision_recall_benchmark.png"), width=510, height=205))
    story.append(Paragraph("Figure 6: Precision, Recall, and F1-Score comparison across all 4 fraud rules and the Combined Ensemble.", s_cap))
    story.append(PageBreak())

    # =========================================================================
    # PAGE 7: DASHBOARD PREVIEWS (POWER BI / STREAMLIT LAYOUT)
    # =========================================================================
    story.append(Paragraph("7. Dashboard & BI Previews (3-Page Architecture)", s_h1))
    story.append(Paragraph(
        "The cleaned star schema powers both a 3-page Microsoft Power BI dashboard (<i>docs/PowerBI_Guide.md</i>) and a live interactive "
        "Streamlit Command Center (<i>app/streamlit_app.py</i>). Below are the verified computed dashboard previews:",
        s_body
    ))
    story.append(KeepTogether([
        Image(str(DASH_DIR / "dashboard_01_overview.png"), width=485, height=192),
        Paragraph("Figure 7: Page 1 — Executive Overview (KPI strip, monthly trend, channel & MCC breakdown, slicers).", s_cap),
    ]))
    story.append(KeepTogether([
        Image(str(DASH_DIR / "dashboard_02_rules_drilldown.png"), width=485, height=192),
        Paragraph("Figure 8: Page 2 — Fraud Rules & Midnight Velocity Drill-Down (rule benchmark, 24h curve, tier severity).", s_cap),
    ]))
    story.append(KeepTogether([
        Image(str(DASH_DIR / "dashboard_03_data_quality.png"), width=485, height=192),
        Paragraph("Figure 9: Page 3 — Data Quality & Quarantine Audit (reconciliation metrics, defect counts, quarantined table).", s_cap),
    ]))
    story.append(PageBreak())

    # =========================================================================
    # PAGE 8: KEY FINDINGS, RECOMMENDATIONS, LIMITATIONS & REPOSITORY
    # =========================================================================
    story.append(Paragraph("8. Key Findings & Business Recommendations", s_h1))
    findings = [
        "<b>High Value Concentration:</b> Fraud is 2.39% of volume (600/25,080) but drives 18.25% of transaction value (Rs. 149.5L); average fraud ticket (Rs. 24,924) is ~7.6x the portfolio mean (Rs. 3,268).",
        "<b>Online & High-Risk MCC Hotspots:</b> Online E-Com (4.25% fraud rate, Rs. 82.5L) and Electronics (7.06%), Digital Goods (6.19%), Jewelry & Luxury (5.90%) dominate losses.",
        "<b>Midnight Attack Window:</b> 43.17% of all frauds (259 cases) occur between 00:00 and 04:59, peaking at 36.1% hourly fraud rate around 02:00 AM.",
        "<b>Actionable Tiered Controls:</b> Auto-hold Critical alerts (rule_score >= 2, 96.6% fraud accuracy), enforce OTP/3DS step-up for midnight online high-risk MCCs >= Rs. 8,000, and activate 15-min velocity throttling (100% precision).",
        "<b>Upgrade Spend-Spike Baseline:</b> Replace static 3.5x historical spend rules with seasonal/tier-adjusted thresholds to reduce the 399 festive false positives.",
    ]
    for f_txt in findings:
        story.append(Paragraph(f"• {f_txt}", s_bullet))

    story.append(Spacer(1, 8))
    story.append(Paragraph("9. Limitations & Responsible Analytics", s_h1))
    for lim in [
        "Dataset is 100% synthetic (seed=42) to protect privacy and follow HCL synthetic-data guidelines; insights reflect simulated fraud patterns rather than real customers.",
        "Geo-jump checks evaluate city/country changes within <= 60 / <= 120 min rather than geodesic airport-to-airport travel times.",
        "All rule scores and ML outputs are analytical decision-support indicators for human investigators, never autonomous credit or enforcement actions.",
    ]:
        story.append(Paragraph(f"• {lim}", s_bullet))

    story.append(Spacer(1, 10))
    story.append(Paragraph("10. Repository & Attribution", s_h1))
    story.append(Paragraph(
        "Complete source code, synthetic data generator, Oracle SQL DDL/Views/PL-SQL scripts, Jupyter Notebook, Streamlit web app, "
        "and Power BI build guide are maintained on GitHub:<br/>"
        "<b>GitHub Repository:</b> https://github.com/Code-With-Alok/HCL_Credit-Card-Fraud-Analysis_2500320100153_Alok-Sharan<br/>"
        "<b>Live Streamlit Dashboard:</b> https://credit-card-fraud-analysis-alok-sharan.streamlit.app/<br/><br/>"
        "<b>Prepared by:</b> Alok Sharan  |  <b>Roll No.:</b> 2500320100153  |  <b>Section:</b> 11",
        s_body
    ))

    doc.build(story, onFirstPage=add_header_footer, onLaterPages=add_header_footer)
    print(f"Generated polished PDF report: {OUT_PDF} ({OUT_PDF.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
