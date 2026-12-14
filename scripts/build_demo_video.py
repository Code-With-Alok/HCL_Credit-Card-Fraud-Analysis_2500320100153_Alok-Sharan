"""
build_demo_video.py
-------------------
Creates a silent 1920x1080 H.264 (yuv420p, 24 fps) 8-slide (~80s) demo walkthrough
video (demo_video.mp4) using Pillow and FFmpeg. Uses clean ASCII bullets/tags so
no missing-glyph boxes appear.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

BASE_DIR = Path(__file__).resolve().parent.parent
REPORTS_DIR = BASE_DIR / "reports"
CHARTS_DIR = REPORTS_DIR / "charts"
DASH_DIR = CHARTS_DIR / "dashboards"
SLIDES_DIR = BASE_DIR / "reports" / "video_slides"
OUT_VIDEO = BASE_DIR / "demo_video.mp4"

W, H = 1920, 1080
NAVY = (15, 41, 66)
TEAL = (13, 148, 136)
SLATE = (71, 85, 105)
BG = (248, 250, 252)
WHITE = (255, 255, 255)
BORDER = (203, 213, 225)


def load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        "C:/Windows/Fonts/calibrib.ttf" if bold else "C:/Windows/Fonts/calibri.ttf",
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/segoeui.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def new_canvas(title: str, subtitle: str) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)
    # Top header bar
    draw.rectangle([0, 0, W, 125], fill=NAVY)
    draw.rectangle([0, 125, W, 133], fill=TEAL)
    f_title = load_font(44, bold=True)
    f_sub = load_font(24, bold=False)
    draw.text((70, 26), title, font=f_title, fill=WHITE)
    draw.text((70, 82), subtitle, font=f_sub, fill=(203, 213, 225))
    # Footer
    f_foot = load_font(20, bold=False)
    draw.text((70, H - 44), "HCL Data Analytics Project #7 | Alok Sharan (Roll No. 2500320100153, Section 11)", font=f_foot, fill=SLATE)
    return img, draw


def paste_centered(base: Image.Image, img_path: Path, box: tuple[int, int, int, int]) -> None:
    x0, y0, x1, y1 = box
    bw, bh = x1 - x0, y1 - y0
    with Image.open(img_path) as im:
        im = im.convert("RGB")
        im.thumbnail((bw, bh), Image.Resampling.LANCZOS)
        px = x0 + (bw - im.width) // 2
        py = y0 + (bh - im.height) // 2
        base.paste(im, (px, py))


def build_slides(kpis: dict) -> list[Path]:
    SLIDES_DIR.mkdir(parents=True, exist_ok=True)
    f_h1 = load_font(58, bold=True)
    f_h2 = load_font(34, bold=True)
    f_body = load_font(28, bold=False)
    f_mono = load_font(26, bold=False)
    slides: list[Path] = []

    # Slide 1: Title Slide
    img = Image.new("RGB", (W, H), NAVY)
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, H - 18, W, H], fill=TEAL)
    draw.rectangle([120, 250, 140, 610], fill=TEAL)
    draw.text((180, 260), "CREDIT CARD TRANSACTION AND", font=f_h1, fill=WHITE)
    draw.text((180, 335), "FRAUD PATTERN ANALYSIS", font=f_h1, fill=WHITE)
    draw.text((180, 435), "End-to-End Python, Oracle SQL, Power BI & Streamlit Analytics Pipeline", font=f_h2, fill=(148, 226, 213))
    draw.text((180, 520), "Author: Alok Sharan  |  Roll No.: 2500320100153  |  Section: 11", font=f_body, fill=(226, 232, 240))
    draw.text((180, 570), "GitHub: https://github.com/Code-With-Alok", font=f_body, fill=(226, 232, 240))
    draw.text((180, 740), "[SYNTHETIC STAR SCHEMA: 25,285 RAW ROWS -> 25,080 CLEAN | 4 FRAUD RULES | 16/16 VERIFIED]", font=f_mono, fill=(148, 163, 184))
    p1 = SLIDES_DIR / "slide_01.png"
    img.save(p1)
    slides.append(p1)

    # Slide 2: Problem Statement & End-to-End Architecture
    img, draw = new_canvas("1. Problem Statement & End-to-End Architecture", "Isolating defective payment feeds and detecting midnight velocity fraud bursts")
    draw.rounded_rectangle([70, 175, W - 70, 990], radius=14, fill=WHITE, outline=BORDER, width=2)
    lines = [
        "[PROBLEM] Raw card authorization feeds contain duplicate IDs, mixed timestamps, negative/extreme",
        "          amounts, and orphan keys while fraudsters exploit midnight velocity bursts.",
        "",
        "[PIPELINE WORKFLOW]",
        "  1. Generate (scripts/generate_data.py): 25,285 raw txns across 5 star-schema tables (seed=42).",
        "  2. Clean & Quarantine (scripts/clean_analyze.py): Remove 65 duplicates, quarantine 140 defects.",
        "  3. Engineer 4 Fraud Rules: Velocity (15m midnight rollover), High-Amount, Midnight Online, Geo-Jump.",
        "  4. Verify Parity: 16/16 pure-Python (csv.DictReader) PASS + 100% SQLite star-schema match.",
        "  5. Oracle SQL Layer: Star-schema DDL, 7 views, 12 analytical queries + PL/SQL escalation.",
        "  6. BI & Deployment: 3-page Power BI design + live interactive Streamlit Command Center.",
    ]
    y = 220
    for ln in lines:
        draw.text((115, y), ln, font=f_body, fill=NAVY if ln.startswith("[") else SLATE)
        y += 66
    p2 = SLIDES_DIR / "slide_02.png"
    img.save(p2)
    slides.append(p2)

    # Slide 3: Data Cleaning, Quarantine & Manual Verification
    img, draw = new_canvas("2. Data Cleaning, Quarantine & Cross-Tool Verification", "Zero silent row drops — exact reconciliation across Python, csv.DictReader, and SQL")
    draw.rounded_rectangle([70, 175, W - 70, 990], radius=14, fill=WHITE, outline=BORDER, width=2)
    lines3 = [
        f"[RAW TO CLEAN RECONCILIATION]",
        f"  * Raw Transactions Loaded     : {kpis['raw_rows_loaded']:,}",
        f"  * Exact Duplicates Removed    : {kpis['duplicates_removed']:,}",
        f"  * Quarantined Invalid Records : {kpis['quarantined_rows']:,} ({kpis['quarantine_rate_pct']}%) -> QUARANTINE_TRANSACTIONS",
        f"  * Clean Transactions Retained : {kpis['clean_transactions']:,}",
        f"  * Reconciliation Check        : 25,080 + 65 + 140 = 25,285 (100% EXACT MATCH)",
        "",
        "[CROSS-TOOL VERIFICATION RESULTS]",
        "  * Pure-Python Manual Check (csv.DictReader) : 16 / 16 Checks PASS",
        "  * SQLite Star-Schema Parity vs Pandas       : 100% EXACT MATCH",
        "  * Imbalanced ML Baseline (Random Forest)    : ROC-AUC 0.9897 | PR-AUC 0.8051",
    ]
    y = 220
    for ln in lines3:
        draw.text((115, y), ln, font=f_mono, fill=TEAL if ln.startswith("[") else NAVY)
        y += 64
    p3 = SLIDES_DIR / "slide_03.png"
    img.save(p3)
    slides.append(p3)

    # Slide 4: Oracle SQL Star Schema & Window-Function Velocity
    img, draw = new_canvas("3. Oracle SQL Star Schema, Views & PL/SQL Escalation", "Enforced PK/FK/CHECK constraints, LAG() & sliding-window queries")
    draw.rounded_rectangle([70, 175, W - 70, 990], radius=14, fill=WHITE, outline=BORDER, width=2)
    lines4 = [
        "[STAR SCHEMA TABLES (sql/oracle_schema.sql)]",
        "  * FACT_TRANSACTIONS (25,080 rows) -> PK txn_id, FKs to DIM_DATE, DIM_CARDS, DIM_CARDHOLDERS, DIM_MERCHANTS",
        "  * QUARANTINE_TRANSACTIONS (140 rows) -> Decoupled audit table preserving raw defects",
        "",
        "[KEY ORACLE ANALYTICAL VIEWS & PL/SQL]",
        "  * V_VELOCITY_WINDOW_SQL : RANGE BETWEEN INTERVAL '15' MINUTE PRECEDING + LAG() gap check",
        "  * V_RULE_PERFORMANCE    : Rule-by-rule TP, FP, FN, Precision % and Recall %",
        "  * V_FRAUD_BY_MERCHANT_CAT : RANK() OVER (ORDER BY fraud_rate_pct DESC)",
        "  * SP_HIGH_RISK_CARD_AUDIT : PL/SQL stored procedure escalating multi-rule critical cards",
    ]
    y = 220
    for ln in lines4:
        draw.text((115, y), ln, font=f_body, fill=TEAL if ln.startswith("[") else NAVY)
        y += 72
    p4 = SLIDES_DIR / "slide_04.png"
    img.save(p4)
    slides.append(p4)

    # Slide 5: Dashboard Page 1 - Overview
    img, draw = new_canvas("4. Dashboard Preview — Page 1: Executive Overview", "Portfolio KPIs, monthly trend, channel & merchant category risk")
    paste_centered(img, DASH_DIR / "dashboard_01_overview.png", (70, 155, W - 70, H - 70))
    p5 = SLIDES_DIR / "slide_05.png"
    img.save(p5)
    slides.append(p5)

    # Slide 6: Dashboard Page 2 - Rules & Midnight Drill-Down
    img, draw = new_canvas("5. Dashboard Preview — Page 2: Fraud Rules & Midnight Velocity", "Rule Precision/Recall benchmark, 24h midnight curve, Channel x Tier heatmap")
    paste_centered(img, DASH_DIR / "dashboard_02_rules_drilldown.png", (70, 155, W - 70, H - 70))
    p6 = SLIDES_DIR / "slide_06.png"
    img.save(p6)
    slides.append(p6)

    # Slide 7: Dashboard Page 3 - Data Quality Audit
    img, draw = new_canvas("6. Dashboard Preview — Page 3: Data Quality & Quarantine Audit", "Reconciliation metrics, defect categories, and excluded orphan/invalid records")
    paste_centered(img, DASH_DIR / "dashboard_03_data_quality.png", (70, 155, W - 70, H - 70))
    p7 = SLIDES_DIR / "slide_07.png"
    img.save(p7)
    slides.append(p7)

    # Slide 8: Key Insights & Closing Summary
    img, draw = new_canvas("7. Key Insights, Recommendations & Deliverables", "Actionable controls backed by verified metrics")
    draw.rounded_rectangle([70, 175, W - 70, 990], radius=14, fill=WHITE, outline=BORDER, width=2)
    lines8 = [
        "[KEY DATA-DRIVEN INSIGHTS]",
        f"  * Fraud is {kpis['fraud_rate_pct']}% of transactions ({kpis['confirmed_fraud_count']}/25,080) yet drives {kpis['fraud_value_share_pct']}% of volume (Rs. 149.5L).",
        "  * Online E-Com (4.25%, Rs. 82.5L) & Electronics (7.06%) / Digital Goods (6.19%) lead losses.",
        "  * 43.17% of all frauds (259 cases) occur during 00:00-04:59 (peaking at 36.1% around 02:00 AM).",
        f"  * Ensemble catches {kpis['ensemble_recall_pct']}% of fraud ({kpis['ensemble_precision_pct']}% precision), preventing Rs. 146.6L.",
        "",
        "[RECOMMENDATIONS & DELIVERABLES]",
        "  * Auto-hold Critical alerts (rule_score >= 2, 96.6% accuracy); OTP step-up for midnight online.",
        "  * Deploy 15-min sliding-window velocity throttling (100.0% precision, 0 false positives).",
        "  * Repo Ready: Python Pipeline | Oracle SQL | Jupyter Notebook | Power BI Guide | Streamlit App",
    ]
    y = 215
    for ln in lines8:
        draw.text((115, y), ln, font=f_body, fill=TEAL if ln.startswith("[") else NAVY)
        y += 68
    p8 = SLIDES_DIR / "slide_08.png"
    img.save(p8)
    slides.append(p8)

    return slides


def main() -> None:
    with open(REPORTS_DIR / "kpis.json", encoding="utf-8") as f:
        kpis = json.load(f)
    slides = build_slides(kpis)
    ffmpeg_bin = shutil.which("ffmpeg")
    if not ffmpeg_bin:
        raise RuntimeError("ffmpeg not found on PATH.")

    # Build silent 80s MP4 (10s per slide, 24 fps, H.264 yuv420p)
    concat_file = SLIDES_DIR / "concat.txt"
    with open(concat_file, "w", encoding="utf-8") as f:
        for s in slides:
            f.write(f"file '{s.as_posix()}'\n")
            f.write("duration 10\n")
        f.write(f"file '{slides[-1].as_posix()}'\n")

    cmd = [
        ffmpeg_bin, "-y",
        "-f", "concat", "-safe", "0", "-i", str(concat_file),
        "-vf", "fps=24,format=yuv420p",
        "-c:v", "libx264", "-pix_fmt", "yuv420p",
        "-movflags", "+faststart",
        str(OUT_VIDEO),
    ]
    subprocess.run(cmd, check=True)
    print(f"Generated silent HD demo video: {OUT_VIDEO} ({OUT_VIDEO.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
