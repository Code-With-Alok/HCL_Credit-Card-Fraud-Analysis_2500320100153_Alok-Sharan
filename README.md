# Credit Card Transaction and Fraud Pattern Analysis

**HCL Training Data Analytics Project (#7 — Banking & Finance)**  
**Author:** Alok Sharan | **Roll No.:** `2500320100153` | **Section:** `11`  
**GitHub Repository:** [HCL_Credit-Card-Fraud-Analysis_2500320100153_Alok-Sharan](https://github.com/Code-With-Alok/HCL_Credit-Card-Fraud-Analysis_2500320100153_Alok-Sharan)  
**Live Interactive Dashboard:** [Launch Streamlit Command Center](https://credit-card-fraud-analysis-alok-sharan.streamlit.app/)  
**Technology Stack:** Python (Pandas, NumPy, Matplotlib, Seaborn, Scikit-learn), Oracle SQL & PL/SQL, SQLite, Power BI (DAX), Streamlit, Plotly, Jupyter

---

## 1. Problem Statement
Digital card payment volumes are expanding rapidly across online, contactless, and cross-border channels, creating severe financial exposure when fraudulent bursts blend into legitimate high-volume retail activity. Raw transaction logs frequently arrive with duplicate authorizations, inconsistent status encodings, unparseable timestamps, negative or extreme outlier amounts, and orphan card references that distort risk metrics if analyzed uncleaned. Without a unified Python, Oracle SQL, and BI workflow that isolates corrupted records, evaluates velocity across midnight boundaries, and benchmarks rule precision against recall, fraud operations teams cannot minimize losses without blocking genuine customers.

---

## 2. Measurable KPI Definitions & Verified Results
| KPI | Definition / Formula | Verified Result |
|---|---|---|
| **Raw Rows Loaded** | Total raw records ingested from `data/raw/fact_transactions.csv` | **25,285** |
| **Duplicates Removed** | Exact duplicate `txn_id` rows removed (`keep="first"`) | **65** |
| **Quarantined Rows** | Invalid/orphan records isolated in `QUARANTINE_TRANSACTIONS` (`140 / 25,285`) | **140 (0.55%)** |
| **Clean Transactions** | Validated records in `FACT_TRANSACTIONS` | **25,080** |
| **Confirmed Fraud Count** | Clean transactions with `is_fraud = 1` | **600** |
| **Overall Fraud Rate %** | `(SUM(is_fraud) / COUNT(*)) * 100` | **2.39%** |
| **Total Transaction Volume** | `SUM(amount)` across clean transactions | **Rs. 81,953,898.59** |
| **Gross Fraud Exposure** | `SUM(amount WHERE is_fraud = 1)` | **Rs. 14,954,259.14** |
| **Fraud Value Share %** | `(Gross Fraud Exposure / Total Volume) * 100` | **18.25%** |
| **Combined Rule Recall %** | `TP / (TP + FN) * 100` (`493 / 600`) | **82.17%** |
| **Combined Rule Precision %** | `TP / (TP + FP) * 100` (`493 / 928`) | **53.12%** (Py) / **53.13%** (SQL) |
| **Prevented Fraud Exposure** | `SUM(amount WHERE is_fraud = 1 AND is_flagged = 1)` | **Rs. 14,660,042.82** |

---

## 3. Star-Schema ER Diagram
```mermaid
erDiagram
    DIM_CARDHOLDERS ||--o{ DIM_CARDS : "owns"
    DIM_CARDHOLDERS ||--o{ FACT_TRANSACTIONS : "initiates"
    DIM_CARDS ||--o{ FACT_TRANSACTIONS : "used_in"
    DIM_MERCHANTS ||--o{ FACT_TRANSACTIONS : "receives"
    DIM_DATE ||--o{ FACT_TRANSACTIONS : "occurs_on"

    DIM_CARDHOLDERS {
        varchar2 cardholder_id PK
        varchar2 full_name_masked
        varchar2 age_band
        varchar2 income_band
        varchar2 home_city
        varchar2 home_region
        number tenure_months
        varchar2 risk_segment
    }
    DIM_CARDS {
        varchar2 card_id PK
        varchar2 cardholder_id FK
        varchar2 card_tier
        varchar2 network
        number credit_limit
        date issue_date
        varchar2 card_status
    }
    DIM_MERCHANTS {
        varchar2 merchant_id PK
        varchar2 merchant_name
        varchar2 merchant_category
        varchar2 merchant_city
        varchar2 merchant_country
        number is_high_risk_mcc
    }
    DIM_DATE {
        number date_key PK
        date full_date
        number year
        varchar2 quarter
        number month_num
        varchar2 month_name
        varchar2 day_of_week
        number is_weekend
    }
    FACT_TRANSACTIONS {
        varchar2 txn_id PK
        number date_key FK
        varchar2 card_id FK
        varchar2 cardholder_id FK
        varchar2 merchant_id FK
        timestamp txn_timestamp
        number txn_hour
        varchar2 txn_month
        number is_midnight_window
        varchar2 channel
        varchar2 txn_city
        varchar2 txn_country
        number amount
        varchar2 txn_status
        number is_international
        number is_fraud
        number flag_velocity
        number flag_high_amount
        number flag_midnight_risk
        number flag_geo_jump
        number rule_score
        number is_flagged
        varchar2 risk_tier
    }
    QUARANTINE_TRANSACTIONS {
        varchar2 quarantine_id PK
        varchar2 raw_txn_id
        varchar2 raw_card_id
        varchar2 raw_merchant_id
        varchar2 raw_timestamp
        varchar2 raw_amount
        varchar2 raw_channel
        varchar2 quarantine_reason
        varchar2 detected_stage
    }
```

---

## 4. Repository Structure
```text
├── .streamlit/config.toml            # FinTech light-slate Streamlit theme
├── app/streamlit_app.py              # Interactive Fraud Command Center web app
├── data/
│   ├── raw/                          # Reproducible synthetic CSVs (seed=42)
│   └── clean/                        # Validated star-schema CSVs + quarantine table
├── docs/
│   ├── topic_design.md               # Domain intake, star schema, drivers, KPIs
│   ├── problem_statement.md          # 3-sentence problem, objectives, business questions
│   ├── SRS.md                        # Functional & non-functional specifications
│   ├── generator_logic.md            # Driver weights, seasonality & anomaly design
│   ├── data_dictionary.md / .csv     # Column-level schema & validation rules
│   ├── er_diagram.mmd & star_schema.md
│   ├── PowerBI_Guide.md              # Step-by-step Power BI Desktop build guide
│   ├── powerbi_measures.dax          # Copy-paste DAX measures
│   └── insights.md                   # Data-driven findings, recommendations, limits
├── notebooks/
│   └── Credit_Card_Fraud_Analysis.ipynb
├── reports/
│   ├── charts/                       # 6 analytical plots + 3 dashboard previews
│   ├── sql_outputs/                  # Verified SQL parity CSV exports
│   ├── data_quality_log.csv
│   ├── data_quality_report.txt
│   ├── injected_issues_manifest.csv
│   ├── kpis.json
│   ├── manual_verification.csv       # 16/16 pure-Python vs Pandas PASS checks
│   ├── ml_baseline.csv               # Optional balanced LR & RF holdout benchmark
│   └── rule_performance.csv
├── scripts/
│   ├── generate_data.py
│   ├── clean_analyze.py
│   ├── verify_sqlite_parity.py
│   ├── analyze_data.py
│   ├── build_notebook.py
│   ├── build_report_pdf.py
│   └── build_demo_video.py
├── sql/
│   ├── oracle_schema.sql             # Star-schema DDL + PK/FK/CHECK + indexes
│   ├── oracle_load.sql               # Generated Oracle INSERT statements
│   ├── oracle_views.sql              # 7 reusable analytical views (LAG, RANGE, RANK)
│   └── oracle_queries.sql            # 12 analytical queries + PL/SQL procedure
├── Project_Report.pdf                # 8-page executive submission PDF
├── demo_video.mp4                    # 1920x1080 H.264 silent 8-slide walkthrough
├── requirements.txt
└── README.md
```

---

## 5. How to Run End-to-End
```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Generate reproducible raw star-schema data (seed=42)
python scripts/generate_data.py

# 3. Clean, quarantine, evaluate 4 fraud rules, verify via csv.DictReader, export Oracle SQL load
python scripts/clean_analyze.py

# 4. Run SQLite star-schema parity verification against Pandas
python scripts/verify_sqlite_parity.py

# 5. Render 6 analytical charts + 3 dashboard previews + balanced ML baseline
python scripts/analyze_data.py

# 6. Launch interactive Streamlit web dashboard locally
streamlit run app/streamlit_app.py
```

### Oracle SQL Execution Order
Run the scripts in Oracle SQL Developer / SQL*Plus in order:
1. `sql/oracle_schema.sql`
2. `sql/oracle_load.sql`
3. `sql/oracle_views.sql`
4. `sql/oracle_queries.sql` (includes 12 analytical queries + `SP_HIGH_RISK_CARD_AUDIT` PL/SQL procedure)

### Streamlit Community Cloud Deployment Architecture
- **Live App URL:** [https://credit-card-fraud-analysis-alok-sharan.streamlit.app/](https://credit-card-fraud-analysis-alok-sharan.streamlit.app/)
- Cleaned star-schema datasets (`data/clean/transactions_enriched.csv`, `data/clean/quarantine_transactions.csv`) and data-quality summaries (`reports/data_quality_log.csv`) are versioned inside the repository so the deployed Streamlit app runs standalone without external database credentials.
- **Entrypoint:** `app/streamlit_app.py` (with theme configuration in `.streamlit/config.toml` and dependencies in `requirements.txt`).

---

## 6. Cleaning Rules, Key Test Cases & Rule Benchmark
### Key Test Cases Handled
| HCL Test Case | Implementation & Handling | Verified Outcome |
|---|---|---|
| **Imbalanced classes** | Realistic `2.39%` fraud prevalence (`600 / 25,080`); evaluated with Precision, Recall, F1, PR-AUC | **53.12% Precision / 82.17% Recall / 64.53% F1** |
| **Duplicate transactions** | Deduplicated `txn_id` keeping first occurrence | **65** duplicate rows removed |
| **Midnight time edge cases** | Epoch-second sliding 15-min window & Oracle `INTERVAL '15' MINUTE` handle `23:54 -> 00:04` rollovers | **259** midnight frauds detected (`27.88%` rate at `00-04h`) |
| **Orphan FKs & invalid amounts** | Missing `card_id`/`merchant_id`, `amount <= 0`, corrupted outliers `> 5M`, bad timestamps quarantined | **140** rows isolated in `QUARANTINE_TRANSACTIONS` |
| **Heterogeneous text & flags** | Normalized channel casing/whitespace and `Y/Yes/True/1` vs `N/no/False/0` | **120** channel + **100** flag rows standardized |

### Fraud Rule Performance Benchmark
| Rule | TP | FP | FN | Precision % | Recall % | F1-Score % | Prevented Exposure |
|---|---|---|---|---:|---:|---:|---:|
| **Rule 1: Rapid Velocity Burst (15m)** | 178 | 0 | 422 | 100.00% | 29.67% | 45.76% | Rs. 2,977,304.48 |
| **Rule 2: High-Amount Spend Spike** | 378 | 399 | 222 | 48.65% | 63.00% | 54.90% | Rs. 13,375,930.45 |
| **Rule 3: Midnight High-Risk Online** | 208 | 25 | 392 | 89.27% | 34.67% | 49.94% | Rs. 4,854,424.12 |
| **Rule 4: Impossible Travel Geo-Jump** | 86 | 21 | 514 | 80.37% | 14.33% | 24.32% | Rs. 1,750,936.95 |
| **Combined Ensemble (>= 1 Rule)** | **493** | **435** | **107** | **53.12%** | **82.17%** | **64.53%** | **Rs. 14,660,042.82** |

---

## 7. Dashboard Previews & Visual Analytics
![Page 1 Executive Overview](reports/charts/dashboards/dashboard_01_overview.png)
![Page 2 Fraud Rules & Drill-Down](reports/charts/dashboards/dashboard_02_rules_drilldown.png)
![Page 3 Data Quality Audit](reports/charts/dashboards/dashboard_03_data_quality.png)

---

## 8. Key Insights & Recommendations
1. **Concentration of Losses:** Fraud is `2.39%` of transactions yet accounts for `18.25%` of volume (`Rs. 149.5L`); average fraud ticket (`Rs. 24,923.77`) is ~7.6x the portfolio average (`Rs. 3,267.70`).
2. **Channel & MCC Hotspots:** `Online E-Com` (`4.25%`, Rs. 82.5L) and high-risk MCCs—`Electronics` (`7.06%`), `Digital Goods` (`6.19%`), `Jewelry & Luxury` (`5.90%`), `Travel & Airlines` (`5.39%`)—require mandatory OTP/3DS step-up.
3. **Midnight Attack Spike:** `43.17%` of all frauds (`259/600`) happen during `00:00–04:59` (peaking at `36.1%` hourly fraud rate at 02:00 AM).
4. **Tiered Actioning:** Auto-hold `Critical` alerts (`rule_score >= 2`, `96.6%` confirmed fraud accuracy) and deploy 15-min sliding-window velocity throttling (`100%` precision, `0` false positives).

---

## 9. Acceptance Criteria & HCL Deliverables Checklist
| Requirement / Deliverable | Status | Location |
|---|---|---|
| Problem Statement, KPIs, SRS & Topic Design | Complete | `docs/problem_statement.md`, `docs/SRS.md`, `docs/topic_design.md` |
| ER / Star-Schema Diagram & Data Dictionary | Complete | `docs/er_diagram.mmd`, `docs/star_schema.md`, `docs/data_dictionary.csv` |
| Python Pipeline + Quarantine + 16/16 Manual Check | Complete | `scripts/generate_data.py`, `scripts/clean_analyze.py`, `reports/manual_verification.csv` |
| Oracle SQL Star-Schema DDL, Load, Views, Queries & PL/SQL | Complete | `sql/oracle_schema.sql`, `sql/oracle_load.sql`, `sql/oracle_views.sql`, `sql/oracle_queries.sql` |
| SQLite Parity Verification | Complete (100% Match) | `scripts/verify_sqlite_parity.py`, `reports/sql_outputs/` |
| Power BI Guide, DAX & 3 Dashboard Previews | Complete | `docs/PowerBI_Guide.md`, `docs/powerbi_measures.dax`, `reports/charts/dashboards/` |
| Interactive Streamlit Web Dashboard | Complete | `app/streamlit_app.py`, `.streamlit/config.toml` |
| Jupyter Notebook & Executive PDF Report | Complete | `notebooks/Credit_Card_Fraud_Analysis.ipynb`, `Project_Report.pdf` |
| Silent HD Demo Walkthrough Video | Complete | `demo_video.mp4` |
