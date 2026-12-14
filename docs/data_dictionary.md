# Data Dictionary (`docs/data_dictionary.md`)

A machine-readable Excel-ready copy is also saved at `docs/data_dictionary.csv`.

## 1. `FACT_TRANSACTIONS` (Clean Fact Table — 25,080 Rows)
| Column | Oracle Data Type | Key | Nullable | Description | Example | Validation Rule |
|---|---|---|---|---|---|---|
| `txn_id` | `VARCHAR2(20)` | PK | No | Unique transaction identifier | `TXN-100001` | Unique, non-null |
| `date_key` | `NUMBER(8)` | FK | No | Calendar join key (`YYYYMMDD`) | `20250615` | Exists in `DIM_DATE` |
| `card_id` | `VARCHAR2(20)` | FK | No | Payment card identifier | `CARD-2045` | Exists in `DIM_CARDS` |
| `cardholder_id` | `VARCHAR2(20)` | FK | No | Cardholder identifier | `CH-1045` | Exists in `DIM_CARDHOLDERS` |
| `merchant_id` | `VARCHAR2(20)` | FK | No | Merchant identifier | `MER-318` | Exists in `DIM_MERCHANTS` |
| `txn_timestamp` | `TIMESTAMP` | — | No | Standardized authorization timestamp | `2025-06-15 23:54:12` | Valid ISO datetime |
| `txn_hour` | `NUMBER(2)` | — | No | Hour of day (`0`–`23`) | `23` | `BETWEEN 0 AND 23` |
| `txn_month` | `VARCHAR2(7)` | — | No | Calendar month (`YYYY-MM`) | `2025-06` | `YYYY-MM` pattern |
| `is_midnight_window` | `NUMBER(1)` | — | No | `1` if `txn_hour` in `0..4` | `1` | `IN (0, 1)` |
| `channel` | `VARCHAR2(25)` | — | No | Standardized payment channel | `Online E-Com` | Canonical 4 channels |
| `txn_city` | `VARCHAR2(40)` | — | No | Authorization city (imputed if missing) | `Mumbai` | Non-empty string |
| `txn_country` | `VARCHAR2(40)` | — | No | Authorization country | `India` | Non-empty string |
| `amount` | `NUMBER(12,2)` | — | No | Transaction amount in INR | `14500.00` | `> 0 AND <= 5000000` |
| `txn_status` | `VARCHAR2(15)` | — | No | Gateway status | `Approved` | `Approved/Declined/Pending/Reversed` |
| `is_international` | `NUMBER(1)` | — | No | Cross-border indicator (`1`/`0`) | `0` | `IN (0, 1)` |
| `is_fraud` | `NUMBER(1)` | — | No | Confirmed fraud label (`1`/`0`) | `1` | `IN (0, 1)` |
| `flag_velocity` | `NUMBER(1)` | — | No | Rule 1: `>=3` txns within 15 min | `1` | `IN (0, 1)` |
| `flag_high_amount` | `NUMBER(1)` | — | No | Rule 2: `>=3.5x` avg & `>=15k` or `>=60%` limit | `0` | `IN (0, 1)` |
| `flag_midnight_risk` | `NUMBER(1)` | — | No | Rule 3: Midnight high-risk online `>=8k` | `1` | `IN (0, 1)` |
| `flag_geo_jump` | `NUMBER(1)` | — | No | Rule 4: Impossible travel city/country jump | `0` | `IN (0, 1)` |
| `rule_score` | `NUMBER(1)` | — | No | Sum of triggered rule flags (`0`–`4`) | `2` | `BETWEEN 0 AND 4` |
| `is_flagged` | `NUMBER(1)` | — | No | Ensemble alert flag (`rule_score >= 1`) | `1` | `IN (0, 1)` |
| `risk_tier` | `VARCHAR2(15)` | — | No | Derived alert severity (`Low`/`High`/`Critical`) | `Critical` | `IN ('Low','High','Critical')` |

## 2. Dimension & Quarantine Tables
| Table | Column | Oracle Type | Key | Description | Validation Rule |
|---|---|---|---|---|---|
| `DIM_CARDHOLDERS` | `cardholder_id` | `VARCHAR2(20)` | PK | Masked customer ID (`CH-1001`..) | Unique, non-null |
| `DIM_CARDHOLDERS` | `full_name_masked` | `VARCHAR2(50)` | — | Privacy-safe display label | Non-null |
| `DIM_CARDHOLDERS` | `age_band` | `VARCHAR2(10)` | — | Age bracket (`18-25`..`60+`) | Valid bracket |
| `DIM_CARDHOLDERS` | `income_band` | `VARCHAR2(15)` | — | Annual income tier (`<5L`..`25L+`) | Valid tier |
| `DIM_CARDHOLDERS` | `home_city` | `VARCHAR2(40)` | — | Primary residence city | Non-null |
| `DIM_CARDHOLDERS` | `home_region` | `VARCHAR2(15)` | — | Geographic zone (`North`/`South`/`East`/`West`) | Valid region |
| `DIM_CARDHOLDERS` | `tenure_months` | `NUMBER(4)` | — | Account relationship duration | `> 0` |
| `DIM_CARDHOLDERS` | `risk_segment` | `VARCHAR2(15)` | — | Baseline underwriting tier | `Low`/`Medium`/`High` |
| `DIM_CARDS` | `card_id` | `VARCHAR2(20)` | PK | Masked card ID (`CARD-2001`..) | Unique, non-null |
| `DIM_CARDS` | `cardholder_id` | `VARCHAR2(20)` | FK | Owning cardholder ID | Exists in `DIM_CARDHOLDERS` |
| `DIM_CARDS` | `card_tier` | `VARCHAR2(15)` | — | Product tier (`Classic`..`Signature`) | Valid tier |
| `DIM_CARDS` | `network` | `VARCHAR2(15)` | — | Card network (`Visa`/`Mastercard`/`RuPay`) | Valid network |
| `DIM_CARDS` | `credit_limit` | `NUMBER(12,2)` | — | Card limit in INR | `> 0` |
| `DIM_CARDS` | `issue_date` | `DATE` | — | Card issuance date | Valid past date |
| `DIM_CARDS` | `card_status` | `VARCHAR2(15)` | — | Account state (`Active`/`Blocked`/`Expired`) | Valid state |
| `DIM_MERCHANTS` | `merchant_id` | `VARCHAR2(20)` | PK | Merchant ID (`MER-301`..) | Unique, non-null |
| `DIM_MERCHANTS` | `merchant_name` | `VARCHAR2(60)` | — | Synthetic merchant label | Non-null |
| `DIM_MERCHANTS` | `merchant_category` | `VARCHAR2(30)` | — | 8 standard MCC groups | Valid MCC |
| `DIM_MERCHANTS` | `merchant_city` | `VARCHAR2(40)` | — | Merchant city | Non-null |
| `DIM_MERCHANTS` | `merchant_country` | `VARCHAR2(40)` | — | Merchant country | Non-null |
| `DIM_MERCHANTS` | `is_high_risk_mcc` | `NUMBER(1)` | — | High-risk MCC indicator (`1`/`0`) | `IN (0, 1)` |
| `DIM_DATE` | `date_key` | `NUMBER(8)` | PK | Surrogate integer key (`YYYYMMDD`) | Unique, 8 digits |
| `DIM_DATE` | `full_date` | `DATE` | — | Calendar date (`2024-01-01`..`2025-12-31`) | Unique date |
| `DIM_DATE` | `year`, `quarter`, `month_num`, `month_name`, `day_of_week`, `is_weekend` | `NUMBER`/`VARCHAR2` | — | Calendar slicing attributes | Valid calendar values |
| `QUARANTINE_TRANSACTIONS` | `quarantine_id` | `VARCHAR2(20)` | PK | Unique quarantine audit ID (`Q-1`..) | Unique, non-null |
| `QUARANTINE_TRANSACTIONS` | `raw_txn_id`, `raw_card_id`, `raw_merchant_id`, `raw_timestamp`, `raw_amount`, `raw_channel` | `VARCHAR2` | — | Preserved raw anomalous fields | Raw strings |
| `QUARANTINE_TRANSACTIONS` | `quarantine_reason`, `detected_stage` | `VARCHAR2` | — | Exact rejection cause & pipeline stage | Non-null |
