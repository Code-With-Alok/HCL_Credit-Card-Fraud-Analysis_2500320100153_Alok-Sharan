# Software Requirements Specification (SRS)
**Project:** Credit Card Transaction and Fraud Pattern Analysis  
**Version:** 1.0 | **Author:** Alok Sharan (Roll No. 2500320100153, Section 11)

---

## 1. Introduction
- **Purpose:** Specify functional, non-functional, data, and acceptance requirements for an end-to-end credit card transaction cleaning, fraud rule evaluation, Oracle SQL star-schema, and BI/Streamlit visualization system.
- **Scope:** Reproducible synthetic data generation, Python ETL & quarantine logging, Oracle SQL/PL-SQL analytical layer, SQLite parity validation, Power BI dashboard guide/DAX, Streamlit interactive web app, Jupyter Notebook, and PDF reporting.
- **Intended Audience:** HCL Training Evaluators, Fraud Operations Analysts, Data Engineering Reviewers, and Academic Faculty.

## 2. Overall Description
- **User Roles:**
  1. *Data Analyst / Engineer:* Runs reproducible generation, cleaning, verification, and SQL scripts.
  2. *Fraud Operations Decision-Maker:* Monitors fraud rate, precision/recall tradeoffs, prevented losses, and high-risk segments via Power BI and Streamlit.
  3. *Project Evaluator:* Audits code quality, test cases, cross-tool numeric reconciliation, and deliverable completeness.
- **System Environment:** Python 3.13+ (Pandas, NumPy, Matplotlib, Seaborn, Plotly, Streamlit, Scikit-learn, ReportLab), Oracle SQL (19c/21c compatible DDL/Views/PL-SQL), SQLite 3 (local parity check), Microsoft Power BI Desktop (Windows), Git/GitHub.
- **Assumptions & Constraints:** Synthetic data (`seed=42`) is used for privacy and reproducibility; zero division is explicitly guarded across all KPIs and SQL views (`NULLIF`).

## 3. Functional Requirements
| ID | Requirement Description | Priority |
|---|---|---|
| **FR1** | Generate interconnected synthetic star-schema CSVs (`data/raw/`) with configurable seed (`42`) and documented data-quality defects (`reports/injected_issues_manifest.csv`). | High |
| **FR2** | Ingest raw CSVs, deduplicate `txn_id`, standardize inconsistent channel/category/flag text, parse mixed date formats, and quarantine orphan/invalid rows without silent deletion (`reports/data_quality_log.csv`). | High |
| **FR3** | Implement 4 fraud detection rules (Velocity Burst with midnight handling, High-Amount Anomaly, Midnight High-Risk Online, Cross-Region Geo-Jump) and compute combined risk scores. | High |
| **FR4** | Evaluate flagged vs labeled fraud (`Precision`, `Recall`, `F1-Score`, `FPR`) and export KPI summary to `reports/kpis.json`. | High |
| **FR5** | Perform independent pure-Python (`csv.DictReader`) verification against Pandas aggregates and export `reports/manual_verification.csv` with `PASS/FAIL`. | High |
| **FR6** | Define Oracle SQL star-schema (`sql/oracle_schema.sql`), load script (`sql/oracle_load.sql`), analytical views (`sql/oracle_views.sql`), 12+ queries + PL/SQL procedure (`sql/oracle_queries.sql`), and verify SQLite parity. | High |
| **FR7** | Render publication-grade static charts + 3 Power BI preview visuals (`reports/charts/`) and provide click-by-click Power BI build documentation (`docs/PowerBI_Guide.md`). | Medium |
| **FR8** | Serve an interactive Streamlit Command Center (`app/streamlit_app.py`) with sidebar filters, dynamic KPIs, Plotly charts, computed insights, and CSV download. | High |

## 4. Non-Functional Requirements
| ID | Requirement | Measurement Method | Expected Standard |
|---|---|---|---|
| **NFR1** | **Performance** | Measure runtime of `clean_analyze.py` and `streamlit_app.py` filter updates | Full ETL < 15 seconds; UI filter response < 1 second |
| **NFR2** | **Data Accuracy & Parity** | Compare Pandas KPIs vs `csv.DictReader` & SQLite/SQL views | 100% exact match (`0.00%` discrepancy) |
| **NFR3** | **Reproducibility** | Re-run `generate_data.py` + `clean_analyze.py` on clean clone | Byte-identical row counts, KPIs, and manifest counts (`seed=42`) |
| **NFR4** | **Maintainability** | Modular scripts (`scripts/`), relative paths, clear docstrings | Zero hardcoded local paths; passes end-to-end execution |
| **NFR5** | **Usability** | Streamlit empty-filter guard + readable chart typography | Zero overlapping text; graceful warning when filter returns 0 rows |
| **NFR6** | **Privacy & Ethics** | Audit all fields for real PII/PAN/CVV | 100% synthetic masked IDs (`CH-XXXX`, `CARD-XXXX`) |

## 5. Acceptance Criteria
1. All 10+ injected data-quality anomalies in `reports/injected_issues_manifest.csv` are detected and logged in `reports/data_quality_log.csv`.
2. Imbalanced fraud rate (~2.0%–3.5%), duplicate transactions, and midnight rollover (`23:55 -> 00:04`) velocity bursts are handled accurately.
3. At least 3 (we implement 4) fraud rules are evaluated with `Precision`, `Recall`, and `F1-Score` reported in Python, SQL, Streamlit, and PDF.
4. `reports/manual_verification.csv` and SQLite parity verification pass 100% (`PASS` on all checks).
5. All charts, notebook cells, Streamlit app, PDF report, and demo video are verified free of errors or visual clipping.
