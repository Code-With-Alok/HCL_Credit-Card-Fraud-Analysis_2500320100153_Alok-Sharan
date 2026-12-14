# Topic Design: Credit Card Transaction and Fraud Pattern Analysis

**HCL Project Catalog Reference:** Project #7 — Credit Card Transaction and Fraud Pattern Analysis  
**Domain:** Banking and Finance  
**Author:** Alok Sharan (Roll No. 2500320100153, Section 11)  

---

## 1. Organization & Analytical Context
**FinGuard Card Services (fictional retail bank card division)** processes domestic and cross-border credit card authorizations across POS chip/swipe, contactless tap, e-commerce online, and mobile wallet channels. Fraud operations analysts require an end-to-end, reproducible analytics pipeline that cleans raw transaction feeds, quarantines corrupted records, implements multi-rule velocity and behavioral fraud checks across Python and Oracle SQL, evaluates rule precision/recall against labeled fraud, and surfaces interactive dashboards in Power BI and Streamlit.

## 2. Primary Entity & Fact Grain
- **Fact Grain:** One row in `FACT_TRANSACTIONS` represents **one unique credit card authorization event** (`txn_id`), linked to a card, cardholder, merchant, and calendar date.
- **Quarantine Grain:** One row in `QUARANTINE_TRANSACTIONS` represents **one rejected or anomalous raw transaction record** flagged during ingestion due to missing/orphan foreign keys, invalid amounts (`<= 0` or extreme system errors), unparseable timestamps, or duplicate `txn_id` entries.

## 3. Outcomes Analyzed
1. **Primary Binary Outcome:** `is_fraud` (`1` = confirmed fraudulent transaction, `0` = legitimate transaction), exhibiting realistic class imbalance (~2.4% fraud rate).
2. **Rule-Based Fraud Flags (4 Independent Rules + Combined Alert):**
   - **Rule 1 — Rapid Velocity Burst (`flag_velocity`):** `>= 3` transactions on the same card within a **15-minute** sliding window (explicitly handles midnight `23:55 -> 00:04` date rollovers).
   - **Rule 2 — High-Amount Anomaly (`flag_high_amount`):** Transaction amount exceeds **`3.5x` the cardholder's personal historical mean** AND is `>= Rs. 15,000` (or exceeds `60%` of credit limit).
   - **Rule 3 — Midnight High-Risk Online (`flag_midnight_risk`):** Transaction occurs between **00:00 and 04:59** on `Online` or `Cross-Border` channel with amount `>= Rs. 8,000` at a high-risk merchant category (`Electronics`, `Jewelry & Luxury`, `Digital Goods`, `Travel & Airlines`).
   - **Rule 4 — Cross-Region Impossible Travel (`flag_geo_jump`):** Consecutive transactions on the same card occur in **different cities/countries within <= 60 minutes** across incompatible physical POS/ATM channels.
3. **Financial Exposure:** Gross Fraud Exposure (`SUM(amount)` where `is_fraud = 1`), Prevented Exposure (True Positives), Missed Exposure (False Negatives), and False Alert Friction (False Positives).

## 4. Relational Star Schema (6 Interconnected Tables)
1. `DIM_CARDHOLDERS` (`cardholder_id` PK, `full_name_masked`, `age_band`, `income_band`, `home_city`, `home_region`, `tenure_months`, `risk_segment`)
2. `DIM_CARDS` (`card_id` PK, `cardholder_id` FK, `card_tier`, `network`, `credit_limit`, `issue_date`, `card_status`)
3. `DIM_MERCHANTS` (`merchant_id` PK, `merchant_name`, `merchant_category`, `merchant_city`, `merchant_country`, `is_high_risk_mcc`)
4. `DIM_DATE` (`date_key` PK `YYYYMMDD`, `full_date`, `year`, `quarter`, `month_num`, `month_name`, `day_of_week`, `is_weekend`)
5. `FACT_TRANSACTIONS` (`txn_id` PK, `date_key` FK, `card_id` FK, `cardholder_id` FK, `merchant_id` FK, `txn_timestamp`, `txn_hour`, `channel`, `txn_city`, `txn_country`, `amount`, `txn_status`, `is_international`, `is_fraud`, `flag_velocity`, `flag_high_amount`, `flag_midnight_risk`, `flag_geo_jump`, `rule_score`, `is_flagged`)
6. `QUARANTINE_TRANSACTIONS` (`quarantine_id` PK, `raw_txn_id`, `raw_card_id`, `raw_merchant_id`, `raw_timestamp`, `raw_amount`, `raw_channel`, `quarantine_reason`, `detected_stage`)

## 5. Slicing Dimensions
- **Time:** Year, Quarter, Month (`YYYY-MM`), Day of Week, Weekend vs Weekday, Hour of Day (`0–23`, Midnight Window `00:00–04:59`).
- **Channel & Geography:** Channel (`POS Chip`, `Contactless`, `Online E-Com`, `Mobile Wallet`), Transaction City, Domestic vs International (`is_international`).
- **Merchant & Card:** Merchant Category (8 MCC groups), Merchant Risk Tier, Card Tier (`Classic`, `Gold`, `Platinum`, `Signature`), Card Network (`Visa`, `Mastercard`, `RuPay`).
- **Cardholder Segments:** Income Band, Age Band, Risk Segment.

## 6. Realistic Fraud Drivers, Noise & Seasonality
1. **Channel Risk:** `Online E-Com` and `Cross-Border` authorizations carry 4x–6x higher fraud probability than domestic `POS Chip`/`Contactless`.
2. **Time-of-Day & Midnight Velocity:** Fraudulent actors concentrate automated card-testing and high-value bursts during `00:00–04:59` (including cross-midnight `23:50–00:15` bursts) and peak shopping months (Oct–Dec festive season & Jun–Jul mid-year sales).
3. **Merchant Category (MCC):** `Digital Goods`, `Electronics`, `Jewelry & Luxury`, and `Travel & Airlines` show elevated fraud rates compared to `Groceries` and `Utilities`.
4. **Amount & Credit-Utilization Spike:** Fraudulent transactions skew toward higher multiples of the cardholder's normal spend (`2.5x–6x` baseline) while also including small-ticket card-testing probes followed by rapid large purchases.
5. **Geo-Velocity Conflicts:** Compromised card credentials trigger transactions in distant cities/countries within minutes of a legitimate local swipe.
6. **Stochastic Noise:** Baseline random noise ensures realistic false positives (legitimate travelers or festive bulk buyers) and false negatives (subtle low-value single-swipe fraud) so precision and recall are realistic rather than artificial 100%.

## 7. Core KPIs (10 Defined Metrics)
| # | KPI | Formula (Numerator / Denominator) | Time Period |
|---|---|---|---|
| 1 | **Total Clean Transactions** | `COUNT(txn_id)` in `FACT_TRANSACTIONS` | Full 24-month window |
| 2 | **Confirmed Fraud Count** | `SUM(is_fraud)` | Full period / Monthly |
| 3 | **Fraud Rate %** | `(SUM(is_fraud) / COUNT(txn_id)) * 100` | Full period / Segment |
| 4 | **Total Transaction Volume (Rs.)** | `SUM(amount)` | Full period / Monthly |
| 5 | **Gross Fraud Exposure (Rs.)** | `SUM(CASE WHEN is_fraud = 1 THEN amount ELSE 0 END)` | Full period / Monthly |
| 6 | **Fraud Value Share %** | `(Gross Fraud Exposure / Total Transaction Volume) * 100` | Full period |
| 7 | **Rule Alert Precision %** | `(TP / NULLIF(TP + FP, 0)) * 100` | Per rule & combined |
| 8 | **Rule Alert Recall %** | `(TP / NULLIF(TP + FN, 0)) * 100` | Per rule & combined |
| 9 | **Rule F1-Score %** | `2 * Precision * Recall / NULLIF(Precision + Recall, 0)` | Per rule & combined |
| 10 | **Quarantine Rate %** | `(Quarantined Rows / Raw Input Rows) * 100` | Ingestion batch |

## 8. HCL Catalog Required Techniques
- **Python:** Outlier and 4-rule fraud flagging, handling imbalanced classes, duplicate transaction removal, midnight timestamp velocity calculation, precision/recall evaluation, and pure-Python manual verification (`csv.DictReader`).
- **Oracle SQL:** Star-schema DDL with constraints, `LAG()` and sliding-window velocity queries, `RANK()`/`DENSE_RANK()`, `CASE WHEN` risk tiers, analytical views, and PL/SQL alert procedure.
- **BI & Web:** Power BI 3-page dashboard (`Overview`, `Fraud Rules & Risk Drill-Down`, `Data Quality Audit`) + interactive Streamlit Command Center.

## 9. Data Source Decision
Per HCL training submission guidelines requiring reproducible **synthetic relational data** rather than external Kaggle dumps, this project generates a **24-month (2024–2025), 25,200-row** synthetic transaction dataset (`seed=42`) across 5 star-schema tables with controlled, documented data-quality defects (`reports/injected_issues_manifest.csv`).

## 10. Ethics, Privacy & Responsible Analytics
- All cardholder names, card numbers, and merchant IDs are 100% synthetic and masked (`CH-XXXX`, `CARD-XXXX`); zero real PII or PCI-DSS sensitive PAN/CVV numbers exist.
- Demographic fields (`age_band`, `income_band`) are used solely for aggregate risk monitoring and fairness evaluation, never for automated credit denial or enforcement decisions.
- Rule scores and optional baseline ML probabilities represent analytical risk indicators designed to assist human fraud investigators, not autonomous financial enforcement.
