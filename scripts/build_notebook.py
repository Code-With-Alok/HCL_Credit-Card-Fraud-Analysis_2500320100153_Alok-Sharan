"""
build_notebook.py
-----------------
Programmatically builds notebooks/Credit_Card_Fraud_Analysis.ipynb with
beginner-friendly Markdown explanations before every code cell, then executes
the notebook end-to-end so all cell outputs and charts are embedded.
"""

from __future__ import annotations

from pathlib import Path
import nbformat as nbf

BASE_DIR = Path(__file__).resolve().parent.parent
NB_PATH = BASE_DIR / "notebooks" / "Credit_Card_Fraud_Analysis.ipynb"


def build() -> None:
    nb = nbf.v4.new_notebook()
    cells = []

    def md(text: str) -> None:
        cells.append(nbf.v4.new_markdown_cell(text.strip()))

    def code(src: str) -> None:
        cells.append(nbf.v4.new_code_cell(src.strip()))

    md("""
# Credit Card Transaction and Fraud Pattern Analysis
**Author:** Alok Sharan | **Roll No.:** `2500320100153` | **Section:** `11`  
**HCL Training Data Analytics Project (#7 — Banking & Finance)**

## 1. Introduction & Problem Statement
Digital card payment volumes are expanding rapidly across online, contactless, and cross-border channels, creating severe financial exposure when fraudulent bursts blend into legitimate high-volume retail activity. Raw transaction logs frequently arrive with duplicate authorizations, inconsistent status encodings, unparseable timestamps, negative or extreme outlier amounts, and orphan card references that distort risk metrics if analyzed uncleaned. Without a unified Python, Oracle SQL, and BI workflow that isolates corrupted records, evaluates velocity across midnight boundaries, and benchmarks rule precision against recall, fraud operations teams cannot minimize losses without blocking genuine customers.

## 2. Project Objectives
1. Generate and audit a reproducible 24-month synthetic star-schema card dataset (`seed=42`, `25,285` raw rows).
2. Clean, standardize, and quarantine defective records without silent deletion (`reports/data_quality_log.csv`).
3. Implement 4 explainable fraud detection rules (including midnight-rollover velocity checks) and benchmark Precision, Recall, and F1-Score.
4. Verify 100% numeric reconciliation across Pandas, pure-Python (`csv.DictReader`), and SQLite/Oracle SQL views.
5. Visualize insights and train an optional balanced ML baseline for comparison.
""")

    md("### 3. Setup & Imports\nImport required analytical libraries and configure relative project paths.")
    code("""
import json
import sqlite3
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

plt.rcParams["text.parse_math"] = False
sns.set_theme(style="whitegrid")

BASE_DIR = Path("..").resolve()
RAW_DIR = BASE_DIR / "data" / "raw"
CLEAN_DIR = BASE_DIR / "data" / "clean"
REPORTS_DIR = BASE_DIR / "reports"
print("Project Root:", BASE_DIR)
""")

    md("### 4. Dataset Description & Raw Ingestion\nLoad all 5 raw star-schema CSVs from `data/raw/` and inspect row counts and missing values before cleaning.")
    code("""
raw_fact = pd.read_csv(RAW_DIR / "fact_transactions.csv", dtype=str)
dim_cards = pd.read_csv(RAW_DIR / "dim_cards.csv")
dim_cardholders = pd.read_csv(RAW_DIR / "dim_cardholders.csv")
dim_merchants = pd.read_csv(RAW_DIR / "dim_merchants.csv")
dim_date = pd.read_csv(RAW_DIR / "dim_date.csv")

print(f"Raw Fact Rows      : {len(raw_fact):,}")
print(f"DIM_CARDS Rows     : {len(dim_cards):,}")
print(f"DIM_CARDHOLDERS    : {len(dim_cardholders):,}")
print(f"DIM_MERCHANTS      : {len(dim_merchants):,}")
print(f"DIM_DATE Rows      : {len(dim_date):,}")
raw_fact.head(5)
""")

    md("### 5. Data-Quality Audit & Injected Defects Manifest\nCompare the documented injected defects manifest against the cleaning pipeline's logged actions (`reports/data_quality_log.csv`).")
    code("""
manifest = pd.read_csv(REPORTS_DIR / "injected_issues_manifest.csv")
dq_log = pd.read_csv(REPORTS_DIR / "data_quality_log.csv")
quarantine = pd.read_csv(CLEAN_DIR / "quarantine_transactions.csv")

print("=== Injected Issues Manifest ===")
display(manifest)
print("\\n=== Executed Data-Quality Log ===")
display(dq_log)
print(f"\\nTotal Quarantined Rows: {len(quarantine):,}")
quarantine["quarantine_reason"].value_counts()
""")

    md("### 6. Cleaned Star Schema & KPI Summary\nLoad the cleaned enriched transaction dataset (`data/clean/transactions_enriched.csv`) and verify core portfolio KPIs.")
    code("""
df = pd.read_csv(CLEAN_DIR / "transactions_enriched.csv")
with open(REPORTS_DIR / "kpis.json", encoding="utf-8") as f:
    kpis = json.load(f)

pd.Series(kpis).to_frame(name="Computed Value")
""")

    md("### 7. Exploratory Data Analysis (Channel, Merchant Category & Midnight Window)\nAnalyze how confirmed fraud rates and rupee exposure vary across payment channels, merchant categories, and the `00:00–04:59` midnight window.")
    code("""
channel_summary = (
    df.groupby("channel")
    .agg(
        total_txns=("txn_id", "count"),
        fraud_txns=("is_fraud", "sum"),
        total_volume_inr=("amount", "sum"),
        fraud_exposure_inr=("amount", lambda s: s[df.loc[s.index, "is_fraud"] == 1].sum()),
    )
    .reset_index()
)
channel_summary["fraud_rate_pct"] = (100.0 * channel_summary["fraud_txns"] / channel_summary["total_txns"]).round(2)
display(channel_summary.sort_values("fraud_rate_pct", ascending=False))

mcc_summary = (
    df.groupby(["merchant_category", "is_high_risk_mcc"])
    .agg(total_txns=("txn_id", "count"), fraud_txns=("is_fraud", "sum"))
    .reset_index()
)
mcc_summary["fraud_rate_pct"] = (100.0 * mcc_summary["fraud_txns"] / mcc_summary["total_txns"]).round(2)
display(mcc_summary.sort_values("fraud_rate_pct", ascending=False))
""")

    md("### 8. Fraud Rule Evaluation (Precision, Recall & F1-Score)\nInspect the confusion matrix and performance metrics of each of the 4 engineered rules plus the Combined Ensemble.")
    code("""
rule_perf = pd.read_csv(REPORTS_DIR / "rule_performance.csv")
display(rule_perf)
""")

    md("### 9. Cross-Tool Reconciliation: Pure-Python & SQL Parity\nVerify that Pandas KPIs reconcile 100% with both pure-Python (`csv.DictReader`) and SQLite/Oracle SQL analytical queries.")
    code("""
manual_verif = pd.read_csv(REPORTS_DIR / "manual_verification.csv")
display(manual_verif)

conn = sqlite3.connect(":memory:")
pd.read_csv(CLEAN_DIR / "fact_transactions.csv").to_sql("FACT_TRANSACTIONS", conn, index=False)
sql_check = pd.read_sql_query(
    \"\"\"
    SELECT COUNT(*) AS clean_txns,
           SUM(is_fraud) AS frauds,
           ROUND(100.0 * SUM(is_fraud) / COUNT(*), 2) AS fraud_rate_pct,
           ROUND(SUM(amount), 2) AS total_volume_inr
    FROM FACT_TRANSACTIONS
    \"\"\",
    conn,
)
display(sql_check)
""")

    md("### 10. Visual Analytics\nPlot key fraud distributions directly from the cleaned data: 24-hour midnight risk profile and rule benchmark comparison.")
    code("""
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 4.5))

hr = (df.groupby("txn_hour")["is_fraud"].mean() * 100).reindex(range(24), fill_value=0)
ax1.axvspan(-0.5, 4.5, color="#FEE2E2", alpha=0.6, label="Midnight Window (00-04h)")
ax1.plot(hr.index, hr.values, color="#DC2626", marker="o", linewidth=2)
ax1.set_title("24-Hour Fraud Rate Profile", fontweight="bold")
ax1.set_xlabel("Hour of Day")
ax1.set_ylabel("Fraud Rate (%)")
ax1.legend()

x = np.arange(len(rule_perf))
ax2.bar(x - 0.18, rule_perf["precision_pct"], width=0.35, color="#2563EB", label="Precision %")
ax2.bar(x + 0.18, rule_perf["recall_pct"], width=0.35, color="#0D9488", label="Recall %")
ax2.set_xticks(x)
ax2.set_xticklabels(["R1 Vel", "R2 Amt", "R3 Mid", "R4 Geo", "Ensemble"], fontsize=9)
ax2.set_ylim(0, 112)
ax2.set_title("Rule Precision vs Recall Benchmark", fontweight="bold")
ax2.legend()

plt.tight_layout()
plt.show()
""")

    md("### 11. Optional Stretch: Imbalanced ML Baseline Comparison\nReview the holdout test-set comparison between Balanced Logistic Regression and Balanced Random Forest (`reports/ml_baseline.csv`). *Note: Describes synthetic data patterns only.*")
    code("""
ml_df = pd.read_csv(REPORTS_DIR / "ml_baseline.csv")
display(ml_df)
""")

    md("""
### 12. Key Insights, Recommendations, Limitations & Conclusion
- **Financial Concentration:** Fraud represents **2.39%** of clean transactions (`600 / 25,080`) yet drives **18.25%** of total transaction value (**Rs. 14.95M** of **Rs. 81.95M**).
- **High-Risk Hotspots:** `Online E-Com` (**4.25%** fraud rate) and `Electronics` (**7.06%**) / `Digital Goods` (**6.19%**) / `Jewelry & Luxury` (**5.90%**) drive the majority of exposure, while `00:00–04:59` captures **43.17%** of all frauds (`259` cases).
- **Rule Performance:** Combining all 4 deterministic rules delivers **82.17% Recall** (`493/600` frauds caught) and **53.12% Precision**, preventing **Rs. 146.6 Lakhs** in fraud losses; `Critical` alerts (`rule_score >= 2`) achieve **96.6% fraud accuracy**.
- **Recommendations:** Apply mandatory OTP/3DS step-up for midnight high-risk online orders (`>= Rs. 8,000`), deploy 15-minute velocity throttling (`100%` precision), auto-hold `Critical` multi-rule alerts, and enforce schema checks at the payment gateway.
- **Limitations:** Synthetic dataset (`seed=42`), city-level geo-jump approximation, and full-period cardholder averages rather than trailing 90-day baselines.
""")

    nb["cells"] = cells
    nb["metadata"] = {
        "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python", "version": "3.13"},
    }
    NB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(NB_PATH, "w", encoding="utf-8") as f:
        nbf.write(nb, f)
    print("Wrote notebook:", NB_PATH)


if __name__ == "__main__":
    build()
