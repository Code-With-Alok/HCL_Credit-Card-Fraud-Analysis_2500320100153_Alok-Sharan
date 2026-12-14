-- =============================================================================
-- oracle_queries.sql
-- Project #7: Credit Card Transaction and Fraud Pattern Analysis
-- 12 Analytical Business Queries + PL/SQL Fraud Alert Procedure
-- =============================================================================

-- Q1. Portfolio Reconciliation & Overall Fraud KPIs
-- Business Question: What are total clean transactions, fraud count, fraud rate, and rupee exposure?
SELECT * FROM V_FRAUD_SUMMARY_OVERALL;

-- Q2. Fraud Volume & Rate by Payment Channel
-- Business Question: Which payment channels contribute the highest fraud rate and gross exposure?
SELECT * FROM V_FRAUD_BY_CHANNEL ORDER BY fraud_rate_pct DESC;

-- Q3. Top & Bottom Merchant Categories Ranked by Fraud Rate (RANK)
-- Business Question: Which MCC categories rank highest and lowest in fraud concentration?
SELECT * FROM V_FRAUD_BY_MERCHANT_CAT ORDER BY risk_rank;

-- Q4. Monthly Fraud Trend & Month-over-Month Exposure Growth (LAG Window Function)
-- Business Question: How do transaction volume, fraud rate, and fraud exposure change month-over-month?
WITH monthly_agg AS (
    SELECT txn_month,
           COUNT(*) AS total_txns,
           SUM(is_fraud) AS fraud_txns,
           ROUND(100 * SUM(is_fraud) / NULLIF(COUNT(*), 0), 2) AS fraud_rate_pct,
           ROUND(SUM(CASE WHEN is_fraud = 1 THEN amount ELSE 0 END), 2) AS fraud_exposure_inr
    FROM FACT_TRANSACTIONS
    GROUP BY txn_month
)
SELECT txn_month,
       total_txns,
       fraud_txns,
       fraud_rate_pct,
       fraud_exposure_inr,
       LAG(fraud_exposure_inr) OVER (ORDER BY txn_month) AS prev_month_exposure_inr,
       ROUND(100 * (fraud_exposure_inr - LAG(fraud_exposure_inr) OVER (ORDER BY txn_month)) /
             NULLIF(LAG(fraud_exposure_inr) OVER (ORDER BY txn_month), 0), 2) AS mom_exposure_change_pct
FROM monthly_agg
ORDER BY txn_month;

-- Q5. Rule-by-Rule Precision, Recall & Prevented Exposure Benchmark
-- Business Question: How accurately does each fraud rule detect labeled fraud vs false positives?
SELECT rule_name,
       tp,
       fp,
       fn,
       precision_pct,
       recall_pct,
       ROUND(2 * precision_pct * recall_pct / NULLIF(precision_pct + recall_pct, 0), 2) AS f1_score_pct
FROM V_RULE_PERFORMANCE;

-- Q6. Midnight Window (00:00-04:59) vs Standard Hours Comparison (CASE WHEN)
-- Business Question: How concentrated is fraud during late-night hours compared to daytime?
SELECT CASE WHEN is_midnight_window = 1 THEN 'Midnight Window (00:00-04:59)'
            ELSE 'Day & Evening (05:00-23:59)' END AS time_window,
       COUNT(*) AS total_txns,
       SUM(is_fraud) AS fraud_txns,
       ROUND(100 * SUM(is_fraud) / NULLIF(COUNT(*), 0), 2) AS fraud_rate_pct,
       ROUND(SUM(CASE WHEN is_fraud = 1 THEN amount ELSE 0 END), 2) AS fraud_exposure_inr
FROM FACT_TRANSACTIONS
GROUP BY CASE WHEN is_midnight_window = 1 THEN 'Midnight Window (00:00-04:59)'
              ELSE 'Day & Evening (05:00-23:59)' END;

-- Q7. Cross-Midnight Velocity Burst Verification (23:50 -> 00:10 Rollovers)
-- Business Question: Detect cards firing rapid bursts across midnight boundaries using LAG().
WITH card_seq AS (
    SELECT txn_id,
           card_id,
           txn_timestamp,
           txn_hour,
           amount,
           is_fraud,
           flag_velocity,
           LAG(txn_timestamp) OVER (PARTITION BY card_id ORDER BY txn_timestamp, txn_id) AS prev_ts,
           ROUND((CAST(txn_timestamp AS DATE) -
                  CAST(LAG(txn_timestamp) OVER (PARTITION BY card_id ORDER BY txn_timestamp, txn_id) AS DATE)) * 1440, 2) AS gap_min
    FROM FACT_TRANSACTIONS
)
SELECT txn_id, card_id, txn_timestamp, gap_min, amount, is_fraud
FROM card_seq
WHERE flag_velocity = 1 AND gap_min <= 15
ORDER BY card_id, txn_timestamp
FETCH FIRST 25 ROWS ONLY;

-- Q8. Domestic vs International Risk Matrix by Card Tier
-- Business Question: Does cross-border activity amplify fraud risk across card product tiers?
SELECT c.card_tier,
       CASE WHEN f.is_international = 1 THEN 'International' ELSE 'Domestic' END AS geo_scope,
       COUNT(*) AS total_txns,
       SUM(f.is_fraud) AS fraud_txns,
       ROUND(100 * SUM(f.is_fraud) / NULLIF(COUNT(*), 0), 2) AS fraud_rate_pct,
       ROUND(AVG(f.amount), 2) AS avg_amount_inr
FROM FACT_TRANSACTIONS f
JOIN DIM_CARDS c ON c.card_id = f.card_id
GROUP BY c.card_tier, CASE WHEN f.is_international = 1 THEN 'International' ELSE 'Domestic' END
ORDER BY c.card_tier, geo_scope;

-- Q9. Top 10 Compromised Cards by Fraud Exposure (ROW_NUMBER + CTE)
-- Business Question: Which specific cards account for the highest confirmed fraud losses?
WITH card_losses AS (
    SELECT f.card_id,
           ch.home_city,
           c.card_tier,
           COUNT(*) AS fraud_txns,
           ROUND(SUM(f.amount), 2) AS fraud_loss_inr
    FROM FACT_TRANSACTIONS f
    JOIN DIM_CARDS c ON c.card_id = f.card_id
    JOIN DIM_CARDHOLDERS ch ON ch.cardholder_id = f.cardholder_id
    WHERE f.is_fraud = 1
    GROUP BY f.card_id, ch.home_city, c.card_tier
)
SELECT ROW_NUMBER() OVER (ORDER BY fraud_loss_inr DESC) AS loss_rank,
       card_id,
       home_city,
       card_tier,
       fraud_txns,
       fraud_loss_inr
FROM card_losses
ORDER BY loss_rank
FETCH FIRST 10 ROWS ONLY;

-- Q10. Above-Average Fraud Segments by Cardholder Region & Income Band (Subquery)
-- Business Question: Which regional/income segments exceed the portfolio average fraud rate?
SELECT ch.home_region,
       ch.income_band,
       COUNT(*) AS total_txns,
       SUM(f.is_fraud) AS fraud_txns,
       ROUND(100 * SUM(f.is_fraud) / NULLIF(COUNT(*), 0), 2) AS segment_fraud_rate_pct
FROM FACT_TRANSACTIONS f
JOIN DIM_CARDHOLDERS ch ON ch.cardholder_id = f.cardholder_id
GROUP BY ch.home_region, ch.income_band
HAVING (100 * SUM(f.is_fraud) / NULLIF(COUNT(*), 0)) >
       (SELECT 100 * SUM(is_fraud) / NULLIF(COUNT(*), 0) FROM FACT_TRANSACTIONS)
ORDER BY segment_fraud_rate_pct DESC;

-- Q11. Authorization Status Audit (Retained Pending / Reversed / Declined)
-- Business Question: How are non-approved statuses distributed and do any contain fraud alerts?
SELECT txn_status,
       COUNT(*) AS txn_count,
       SUM(is_fraud) AS fraud_count,
       SUM(is_flagged) AS flagged_count,
       ROUND(SUM(amount), 2) AS total_amount_inr
FROM FACT_TRANSACTIONS
GROUP BY txn_status
ORDER BY txn_count DESC;

-- Q12. Quarantine Data-Quality Summary
-- Business Question: How many raw records were quarantined and for which exact validation rules?
SELECT * FROM V_QUARANTINE_AUDIT ORDER BY quarantined_rows DESC;

-- =============================================================================
-- BONUS: Oracle PL/SQL Stored Procedure for Real-Time Card Risk Escalation
-- =============================================================================
CREATE OR REPLACE PROCEDURE SP_HIGH_RISK_CARD_AUDIT (
    p_min_rule_score IN NUMBER DEFAULT 2
) AS
    CURSOR c_alerts IS
        SELECT f.card_id,
               COUNT(*) AS critical_alerts,
               ROUND(SUM(f.amount), 2) AS flagged_exposure_inr
        FROM FACT_TRANSACTIONS f
        WHERE f.rule_score >= p_min_rule_score
        GROUP BY f.card_id
        HAVING COUNT(*) >= 2
        ORDER BY flagged_exposure_inr DESC;
    v_total_escalated NUMBER := 0;
BEGIN
    DBMS_OUTPUT.PUT_LINE('=== HIGH-RISK CARD ESCALATION AUDIT (Score >= ' || p_min_rule_score || ') ===');
    FOR rec IN c_alerts LOOP
        v_total_escalated := v_total_escalated + 1;
        DBMS_OUTPUT.PUT_LINE(
            'Card: ' || rec.card_id ||
            ' | Alerts: ' || rec.critical_alerts ||
            ' | Exposure: INR ' || TO_CHAR(rec.flagged_exposure_inr, '999,999,990.00')
        );
    END LOOP;
    DBMS_OUTPUT.PUT_LINE('Total Cards Escalated for Immediate Block Review: ' || v_total_escalated);
END SP_HIGH_RISK_CARD_AUDIT;
/
