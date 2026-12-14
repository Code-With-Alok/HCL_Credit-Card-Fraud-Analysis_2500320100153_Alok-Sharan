-- =============================================================================
-- oracle_views.sql
-- Project #7: Credit Card Transaction and Fraud Pattern Analysis
-- Reusable Analytical Views for Oracle SQL & Power BI DirectQuery
-- =============================================================================

-- 1. Overall Portfolio Fraud & Exposure Summary
CREATE OR REPLACE VIEW V_FRAUD_SUMMARY_OVERALL AS
SELECT COUNT(*) AS clean_transactions,
       SUM(is_fraud) AS confirmed_fraud_count,
       ROUND(100 * SUM(is_fraud) / NULLIF(COUNT(*), 0), 2) AS fraud_rate_pct,
       ROUND(SUM(amount), 2) AS total_volume_inr,
       ROUND(SUM(CASE WHEN is_fraud = 1 THEN amount ELSE 0 END), 2) AS gross_fraud_exposure_inr,
       ROUND(100 * SUM(CASE WHEN is_fraud = 1 THEN amount ELSE 0 END) / NULLIF(SUM(amount), 0), 2) AS fraud_value_share_pct,
       SUM(is_flagged) AS flagged_transactions,
       SUM(CASE WHEN is_fraud = 1 AND is_flagged = 1 THEN 1 ELSE 0 END) AS true_positives,
       SUM(CASE WHEN is_fraud = 0 AND is_flagged = 1 THEN 1 ELSE 0 END) AS false_positives,
       SUM(CASE WHEN is_fraud = 1 AND is_flagged = 0 THEN 1 ELSE 0 END) AS false_negatives
FROM FACT_TRANSACTIONS;

-- 2. Fraud Concentration by Payment Channel
CREATE OR REPLACE VIEW V_FRAUD_BY_CHANNEL AS
SELECT channel,
       COUNT(*) AS total_txns,
       SUM(is_fraud) AS fraud_txns,
       ROUND(100 * SUM(is_fraud) / NULLIF(COUNT(*), 0), 2) AS fraud_rate_pct,
       ROUND(SUM(amount), 2) AS total_volume_inr,
       ROUND(SUM(CASE WHEN is_fraud = 1 THEN amount ELSE 0 END), 2) AS fraud_exposure_inr,
       ROUND(AVG(amount), 2) AS avg_txn_amount_inr
FROM FACT_TRANSACTIONS
GROUP BY channel;

-- 3. Fraud Concentration by Merchant Category (MCC)
CREATE OR REPLACE VIEW V_FRAUD_BY_MERCHANT_CAT AS
SELECT m.merchant_category,
       m.is_high_risk_mcc,
       COUNT(*) AS total_txns,
       SUM(f.is_fraud) AS fraud_txns,
       ROUND(100 * SUM(f.is_fraud) / NULLIF(COUNT(*), 0), 2) AS fraud_rate_pct,
       ROUND(SUM(CASE WHEN f.is_fraud = 1 THEN f.amount ELSE 0 END), 2) AS fraud_exposure_inr,
       RANK() OVER (ORDER BY 100 * SUM(f.is_fraud) / NULLIF(COUNT(*), 0) DESC) AS risk_rank
FROM FACT_TRANSACTIONS f
JOIN DIM_MERCHANTS m ON m.merchant_id = f.merchant_id
GROUP BY m.merchant_category, m.is_high_risk_mcc;

-- 4. SQL Window-Function Velocity Check (15-min Sliding Window + LAG Inter-Txn Gap)
CREATE OR REPLACE VIEW V_VELOCITY_WINDOW_SQL AS
WITH seq_txns AS (
    SELECT txn_id,
           card_id,
           txn_timestamp,
           amount,
           is_fraud,
           flag_velocity,
           LAG(txn_timestamp) OVER (PARTITION BY card_id ORDER BY txn_timestamp, txn_id) AS prev_txn_ts,
           COUNT(*) OVER (
               PARTITION BY card_id
               ORDER BY txn_timestamp
               RANGE BETWEEN INTERVAL '15' MINUTE PRECEDING AND CURRENT ROW
           ) AS txns_in_15m_window
    FROM FACT_TRANSACTIONS
)
SELECT txn_id,
       card_id,
       txn_timestamp,
       amount,
       is_fraud,
       flag_velocity,
       txns_in_15m_window,
       ROUND((CAST(txn_timestamp AS DATE) - CAST(prev_txn_ts AS DATE)) * 1440, 2) AS mins_since_prev_txn
FROM seq_txns
WHERE txns_in_15m_window >= 3 OR flag_velocity = 1;

-- 5. Hourly & Midnight Risk Profile (00:00-23:59)
CREATE OR REPLACE VIEW V_HOURLY_MIDNIGHT_RISK AS
SELECT txn_hour,
       CASE WHEN txn_hour BETWEEN 0 AND 4 THEN 'Midnight Risk (00-04h)' ELSE 'Standard Hours' END AS time_band,
       COUNT(*) AS total_txns,
       SUM(is_fraud) AS fraud_txns,
       ROUND(100 * SUM(is_fraud) / NULLIF(COUNT(*), 0), 2) AS fraud_rate_pct,
       SUM(flag_midnight_risk) AS midnight_rule_triggers
FROM FACT_TRANSACTIONS
GROUP BY txn_hour,
         CASE WHEN txn_hour BETWEEN 0 AND 4 THEN 'Midnight Risk (00-04h)' ELSE 'Standard Hours' END;

-- 6. Rule-by-Rule Precision, Recall & F1 Evaluation
CREATE OR REPLACE VIEW V_RULE_PERFORMANCE AS
SELECT 'Rule 1: Rapid Velocity Burst (15m)' AS rule_name,
       SUM(CASE WHEN is_fraud = 1 AND flag_velocity = 1 THEN 1 ELSE 0 END) AS tp,
       SUM(CASE WHEN is_fraud = 0 AND flag_velocity = 1 THEN 1 ELSE 0 END) AS fp,
       SUM(CASE WHEN is_fraud = 1 AND flag_velocity = 0 THEN 1 ELSE 0 END) AS fn,
       ROUND(100 * SUM(CASE WHEN is_fraud = 1 AND flag_velocity = 1 THEN 1 ELSE 0 END) /
             NULLIF(SUM(flag_velocity), 0), 2) AS precision_pct,
       ROUND(100 * SUM(CASE WHEN is_fraud = 1 AND flag_velocity = 1 THEN 1 ELSE 0 END) /
             NULLIF(SUM(is_fraud), 0), 2) AS recall_pct
FROM FACT_TRANSACTIONS
UNION ALL
SELECT 'Rule 2: High-Amount Spend Spike',
       SUM(CASE WHEN is_fraud = 1 AND flag_high_amount = 1 THEN 1 ELSE 0 END),
       SUM(CASE WHEN is_fraud = 0 AND flag_high_amount = 1 THEN 1 ELSE 0 END),
       SUM(CASE WHEN is_fraud = 1 AND flag_high_amount = 0 THEN 1 ELSE 0 END),
       ROUND(100 * SUM(CASE WHEN is_fraud = 1 AND flag_high_amount = 1 THEN 1 ELSE 0 END) /
             NULLIF(SUM(flag_high_amount), 0), 2),
       ROUND(100 * SUM(CASE WHEN is_fraud = 1 AND flag_high_amount = 1 THEN 1 ELSE 0 END) /
             NULLIF(SUM(is_fraud), 0), 2)
FROM FACT_TRANSACTIONS
UNION ALL
SELECT 'Rule 3: Midnight High-Risk Online',
       SUM(CASE WHEN is_fraud = 1 AND flag_midnight_risk = 1 THEN 1 ELSE 0 END),
       SUM(CASE WHEN is_fraud = 0 AND flag_midnight_risk = 1 THEN 1 ELSE 0 END),
       SUM(CASE WHEN is_fraud = 1 AND flag_midnight_risk = 0 THEN 1 ELSE 0 END),
       ROUND(100 * SUM(CASE WHEN is_fraud = 1 AND flag_midnight_risk = 1 THEN 1 ELSE 0 END) /
             NULLIF(SUM(flag_midnight_risk), 0), 2),
       ROUND(100 * SUM(CASE WHEN is_fraud = 1 AND flag_midnight_risk = 1 THEN 1 ELSE 0 END) /
             NULLIF(SUM(is_fraud), 0), 2)
FROM FACT_TRANSACTIONS
UNION ALL
SELECT 'Rule 4: Impossible Travel Geo-Jump',
       SUM(CASE WHEN is_fraud = 1 AND flag_geo_jump = 1 THEN 1 ELSE 0 END),
       SUM(CASE WHEN is_fraud = 0 AND flag_geo_jump = 1 THEN 1 ELSE 0 END),
       SUM(CASE WHEN is_fraud = 1 AND flag_geo_jump = 0 THEN 1 ELSE 0 END),
       ROUND(100 * SUM(CASE WHEN is_fraud = 1 AND flag_geo_jump = 1 THEN 1 ELSE 0 END) /
             NULLIF(SUM(flag_geo_jump), 0), 2),
       ROUND(100 * SUM(CASE WHEN is_fraud = 1 AND flag_geo_jump = 1 THEN 1 ELSE 0 END) /
             NULLIF(SUM(is_fraud), 0), 2)
FROM FACT_TRANSACTIONS
UNION ALL
SELECT 'Combined Ensemble (>= 1 Rule)',
       SUM(CASE WHEN is_fraud = 1 AND is_flagged = 1 THEN 1 ELSE 0 END),
       SUM(CASE WHEN is_fraud = 0 AND is_flagged = 1 THEN 1 ELSE 0 END),
       SUM(CASE WHEN is_fraud = 1 AND is_flagged = 0 THEN 1 ELSE 0 END),
       ROUND(100 * SUM(CASE WHEN is_fraud = 1 AND is_flagged = 1 THEN 1 ELSE 0 END) /
             NULLIF(SUM(is_flagged), 0), 2),
       ROUND(100 * SUM(CASE WHEN is_fraud = 1 AND is_flagged = 1 THEN 1 ELSE 0 END) /
             NULLIF(SUM(is_fraud), 0), 2)
FROM FACT_TRANSACTIONS;

-- 7. Quarantine Data-Quality Audit Summary
CREATE OR REPLACE VIEW V_QUARANTINE_AUDIT AS
SELECT quarantine_reason,
       detected_stage,
       COUNT(*) AS quarantined_rows
FROM QUARANTINE_TRANSACTIONS
GROUP BY quarantine_reason, detected_stage;
