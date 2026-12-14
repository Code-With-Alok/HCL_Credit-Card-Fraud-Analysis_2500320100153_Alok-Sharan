# Problem Statement & Project Objectives

## 1. Problem Statement
Digital card payment volumes are expanding rapidly across online, contactless, and cross-border channels, creating severe financial exposure when fraudulent bursts blend into legitimate high-volume retail activity. Raw transaction logs frequently arrive with duplicate authorizations, inconsistent status encodings, unparseable timestamps, negative or extreme outlier amounts, and orphan card references that distort risk metrics if analyzed uncleaned. Without a unified Python, Oracle SQL, and BI workflow that isolates corrupted records, evaluates velocity across midnight boundaries, and benchmarks rule precision against recall, fraud operations teams cannot minimize losses without blocking genuine customers.

## 2. Measurable Project Objectives
1. **Build a Reproducible Data Engineering & Quarantine Pipeline:** Generate 25,200+ relational synthetic card transactions across 5 star-schema tables (`seed=42`) with 10+ deliberate data-quality defects, clean and standardize 100% of records in Python, quarantine invalid rows without silent loss, and reconcile raw-to-clean row counts (`reports/data_quality_log.csv`).
2. **Implement & Benchmark Multi-Rule Fraud Detection:** Engineer 4 explainable fraud detection rules (Rapid Velocity Burst across midnight boundaries, High-Amount Spend Anomaly, Midnight High-Risk Online, and Geo-Velocity Impossible Travel) in both Python and Oracle SQL, achieving **>= 65% Recall** and reporting exact **Precision, Recall, and F1-Score** against labeled fraud.
3. **Validate Cross-Tool Parity (Python, Pure-Python Manual Check & SQL):** Verify 100% numeric reconciliation across Pandas, an independent `csv.DictReader` pure-Python audit (`reports/manual_verification.csv`), and SQL star-schema analytical views (`COUNT`, `SUM`, fraud rates, and rule triggers).
4. **Deliver Executive BI & Live Interactive Dashboards:** Publish a 3-page Power BI design guide + DAX suite (`docs/PowerBI_Guide.md`), a live interactive Streamlit Fraud Command Center (`app/streamlit_app.py`), an executable Jupyter Notebook, and a submission-ready PDF report.

## 3. Five Key Business Questions
1. **Volume & Financial Exposure:** What is the overall fraud rate, gross fraud exposure (Rs.), and fraud value share across the 24-month transaction lifecycle?
2. **Channel & Merchant Segment Comparison:** Which payment channels (`Online E-Com`, `POS Chip`, `Contactless`, `Mobile Wallet`) and merchant categories (`Electronics`, `Jewelry & Luxury`, `Digital Goods`, etc.) exhibit the highest fraud concentration?
3. **Temporal & Midnight Trend Analysis:** How do transaction volume and fraud rates vary across months (seasonality) and across the 24-hour clock, specifically during the high-risk midnight window (`23:00–04:59`)?
4. **Rule Effectiveness & Precision-Recall Tradeoff:** Which of the 4 implemented fraud rules delivers the highest precision, recall, and prevented rupee exposure, and how do false positives impact legitimate customer friction?
5. **High-Risk Entities & Data Quality:** Which card tiers, cardholder income segments, and top flagged cards account for repeat alerts, and how many raw records were quarantined due to orphan keys, duplicates, or invalid amounts?

## 4. Scope & Limitations
- **Scope:** Covers 24 months (`2024-01-01` to `2025-12-31`) of synthetic card authorizations across 600 cardholders, 750 cards, and 120 merchants, spanning Python ETL, Oracle DDL/DML/Views/PL-SQL, SQLite parity testing, Power BI, Streamlit, and Jupyter documentation.
- **Limitations:**
  - The dataset is synthetic (`seed=42`) to comply with academic privacy and HCL synthetic-data guidelines; observed relationships reflect simulated fraud drivers rather than real bank cardholder behavior.
  - Geo-velocity checks compare consecutive transaction cities/countries using timestamp gaps (`<= 60` min) rather than geodesic Haversine distance coordinates.
  - Pending or reversed authorizations (`txn_status = 'Reversed'` / `'Declined'`) are retained for audit visibility and evaluated explicitly according to documented business rules.

## 5. Measurable KPI Definitions
| KPI | Formula | Numerator | Denominator | Period |
|---|---|---|---|---|
| **Clean Transaction Count** | `COUNT(txn_id)` | Valid rows in `FACT_TRANSACTIONS` | N/A (Count) | 24 Months |
| **Confirmed Fraud Count** | `SUM(is_fraud)` | Transactions with `is_fraud = 1` | N/A (Count) | 24 Months |
| **Fraud Rate %** | `(SUM(is_fraud) / COUNT(*)) * 100` | Confirmed fraud transactions | Total clean transactions | Overall / Monthly |
| **Gross Fraud Exposure (Rs.)** | `SUM(amount WHERE is_fraud = 1)` | Rupee value of fraudulent txns | N/A (Sum) | 24 Months |
| **Fraud Value Share %** | `(Fraud Exposure / Total Volume) * 100` | Fraudulent amount (Rs.) | Total clean amount (Rs.) | 24 Months |
| **Rule Precision %** | `(TP / NULLIF(TP + FP, 0)) * 100` | True Positive alerts | All flagged alerts (`TP + FP`) | Per Rule / Combined |
| **Rule Recall %** | `(TP / NULLIF(TP + FN, 0)) * 100` | True Positive alerts | All actual fraud (`TP + FN`) | Per Rule / Combined |
| **Rule F1-Score %** | `2*P*R / NULLIF(P + R, 0)` | `2 * Precision * Recall` | `Precision + Recall` | Per Rule / Combined |
| **Prevented Fraud Value (Rs.)** | `SUM(amount WHERE is_fraud=1 AND is_flagged=1)` | Caught fraud amount | N/A (Sum) | 24 Months |
| **Quarantine Rate %** | `(Quarantined / Raw Rows) * 100` | Rejected/anomalous raw rows | Total raw input rows | Ingestion Batch |
