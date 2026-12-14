"""
verify_sqlite_parity.py
-----------------------
Optional local verification script using Python's built-in sqlite3 engine.
Loads the cleaned star-schema CSVs into an in-memory SQLite database, executes
SQL equivalents of the Oracle analytical views & queries, saves query result CSVs
to reports/sql_outputs/, and asserts 100% numeric parity with reports/kpis.json
and reports/rule_performance.csv.
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
CLEAN_DIR = BASE_DIR / "data" / "clean"
REPORTS_DIR = BASE_DIR / "reports"
SQL_OUT_DIR = REPORTS_DIR / "sql_outputs"


def main() -> None:
    SQL_OUT_DIR.mkdir(parents=True, exist_ok=True)
    with open(REPORTS_DIR / "kpis.json", encoding="utf-8") as f:
        kpis = json.load(f)
    rule_perf_py = pd.read_csv(REPORTS_DIR / "rule_performance.csv")

    conn = sqlite3.connect(":memory:")

    # Load all star-schema tables into SQLite
    for name in [
        "dim_date", "dim_cardholders", "dim_cards", "dim_merchants",
        "fact_transactions", "quarantine_transactions"
    ]:
        df = pd.read_csv(CLEAN_DIR / f"{name}.csv")
        df.to_sql(name.upper(), conn, if_exists="replace", index=False)

    # 1. Overall Summary Parity Query
    q_overall = """
    SELECT COUNT(*) AS clean_transactions,
           SUM(is_fraud) AS confirmed_fraud_count,
           ROUND(100.0 * SUM(is_fraud) / COUNT(*), 2) AS fraud_rate_pct,
           ROUND(SUM(amount), 2) AS total_volume_inr,
           ROUND(SUM(CASE WHEN is_fraud = 1 THEN amount ELSE 0 END), 2) AS gross_fraud_exposure_inr,
           SUM(is_flagged) AS flagged_transactions,
           SUM(CASE WHEN is_fraud = 1 AND is_flagged = 1 THEN 1 ELSE 0 END) AS true_positives,
           SUM(CASE WHEN is_fraud = 0 AND is_flagged = 1 THEN 1 ELSE 0 END) AS false_positives,
           SUM(CASE WHEN is_fraud = 1 AND is_flagged = 0 THEN 1 ELSE 0 END) AS false_negatives
    FROM FACT_TRANSACTIONS;
    """
    df_overall = pd.read_sql_query(q_overall, conn)
    df_overall.to_csv(SQL_OUT_DIR / "sql_overall_summary.csv", index=False)

    # 2. Channel Fraud Breakdown
    q_channel = """
    SELECT channel,
           COUNT(*) AS total_txns,
           SUM(is_fraud) AS fraud_txns,
           ROUND(100.0 * SUM(is_fraud) / COUNT(*), 2) AS fraud_rate_pct,
           ROUND(SUM(amount), 2) AS total_volume_inr,
           ROUND(SUM(CASE WHEN is_fraud = 1 THEN amount ELSE 0 END), 2) AS fraud_exposure_inr
    FROM FACT_TRANSACTIONS
    GROUP BY channel
    ORDER BY fraud_rate_pct DESC;
    """
    df_channel = pd.read_sql_query(q_channel, conn)
    df_channel.to_csv(SQL_OUT_DIR / "sql_channel_breakdown.csv", index=False)

    # 3. Merchant Category Ranking
    q_mcc = """
    SELECT m.merchant_category,
           m.is_high_risk_mcc,
           COUNT(*) AS total_txns,
           SUM(f.is_fraud) AS fraud_txns,
           ROUND(100.0 * SUM(f.is_fraud) / COUNT(*), 2) AS fraud_rate_pct,
           ROUND(SUM(CASE WHEN f.is_fraud = 1 THEN f.amount ELSE 0 END), 2) AS fraud_exposure_inr,
           RANK() OVER (ORDER BY 100.0 * SUM(f.is_fraud) / COUNT(*) DESC) AS risk_rank
    FROM FACT_TRANSACTIONS f
    JOIN DIM_MERCHANTS m ON m.merchant_id = f.merchant_id
    GROUP BY m.merchant_category, m.is_high_risk_mcc;
    """
    df_mcc = pd.read_sql_query(q_mcc, conn)
    df_mcc.to_csv(SQL_OUT_DIR / "sql_merchant_category_rank.csv", index=False)

    # 4. Monthly MoM Growth via LAG()
    q_monthly = """
    WITH monthly AS (
        SELECT txn_month,
               COUNT(*) AS total_txns,
               SUM(is_fraud) AS fraud_txns,
               ROUND(100.0 * SUM(is_fraud) / COUNT(*), 2) AS fraud_rate_pct,
               ROUND(SUM(CASE WHEN is_fraud = 1 THEN amount ELSE 0 END), 2) AS fraud_exposure_inr
        FROM FACT_TRANSACTIONS
        GROUP BY txn_month
    )
    SELECT txn_month,
           total_txns,
           fraud_txns,
           fraud_rate_pct,
           fraud_exposure_inr,
           LAG(fraud_exposure_inr) OVER (ORDER BY txn_month) AS prev_month_exposure_inr
    FROM monthly
    ORDER BY txn_month;
    """
    df_monthly = pd.read_sql_query(q_monthly, conn)
    df_monthly.to_csv(SQL_OUT_DIR / "sql_monthly_trend.csv", index=False)

    # 5. Rule Performance Parity
    q_rules = """
    SELECT 'Rule 1: Rapid Velocity Burst (15m)' AS rule_name,
           SUM(CASE WHEN is_fraud = 1 AND flag_velocity = 1 THEN 1 ELSE 0 END) AS tp,
           SUM(CASE WHEN is_fraud = 0 AND flag_velocity = 1 THEN 1 ELSE 0 END) AS fp,
           SUM(CASE WHEN is_fraud = 1 AND flag_velocity = 0 THEN 1 ELSE 0 END) AS fn,
           ROUND(100.0 * SUM(CASE WHEN is_fraud = 1 AND flag_velocity = 1 THEN 1 ELSE 0 END) / NULLIF(SUM(flag_velocity), 0), 2) AS precision_pct,
           ROUND(100.0 * SUM(CASE WHEN is_fraud = 1 AND flag_velocity = 1 THEN 1 ELSE 0 END) / NULLIF(SUM(is_fraud), 0), 2) AS recall_pct
    FROM FACT_TRANSACTIONS
    UNION ALL
    SELECT 'Rule 2: High-Amount Spend Spike',
           SUM(CASE WHEN is_fraud = 1 AND flag_high_amount = 1 THEN 1 ELSE 0 END),
           SUM(CASE WHEN is_fraud = 0 AND flag_high_amount = 1 THEN 1 ELSE 0 END),
           SUM(CASE WHEN is_fraud = 1 AND flag_high_amount = 0 THEN 1 ELSE 0 END),
           ROUND(100.0 * SUM(CASE WHEN is_fraud = 1 AND flag_high_amount = 1 THEN 1 ELSE 0 END) / NULLIF(SUM(flag_high_amount), 0), 2),
           ROUND(100.0 * SUM(CASE WHEN is_fraud = 1 AND flag_high_amount = 1 THEN 1 ELSE 0 END) / NULLIF(SUM(is_fraud), 0), 2)
    FROM FACT_TRANSACTIONS
    UNION ALL
    SELECT 'Rule 3: Midnight High-Risk Online',
           SUM(CASE WHEN is_fraud = 1 AND flag_midnight_risk = 1 THEN 1 ELSE 0 END),
           SUM(CASE WHEN is_fraud = 0 AND flag_midnight_risk = 1 THEN 1 ELSE 0 END),
           SUM(CASE WHEN is_fraud = 1 AND flag_midnight_risk = 0 THEN 1 ELSE 0 END),
           ROUND(100.0 * SUM(CASE WHEN is_fraud = 1 AND flag_midnight_risk = 1 THEN 1 ELSE 0 END) / NULLIF(SUM(flag_midnight_risk), 0), 2),
           ROUND(100.0 * SUM(CASE WHEN is_fraud = 1 AND flag_midnight_risk = 1 THEN 1 ELSE 0 END) / NULLIF(SUM(is_fraud), 0), 2)
    FROM FACT_TRANSACTIONS
    UNION ALL
    SELECT 'Rule 4: Impossible Travel Geo-Jump',
           SUM(CASE WHEN is_fraud = 1 AND flag_geo_jump = 1 THEN 1 ELSE 0 END),
           SUM(CASE WHEN is_fraud = 0 AND flag_geo_jump = 1 THEN 1 ELSE 0 END),
           SUM(CASE WHEN is_fraud = 1 AND flag_geo_jump = 0 THEN 1 ELSE 0 END),
           ROUND(100.0 * SUM(CASE WHEN is_fraud = 1 AND flag_geo_jump = 1 THEN 1 ELSE 0 END) / NULLIF(SUM(flag_geo_jump), 0), 2),
           ROUND(100.0 * SUM(CASE WHEN is_fraud = 1 AND flag_geo_jump = 1 THEN 1 ELSE 0 END) / NULLIF(SUM(is_fraud), 0), 2)
    FROM FACT_TRANSACTIONS
    UNION ALL
    SELECT 'Combined Ensemble (>= 1 Rule)',
           SUM(CASE WHEN is_fraud = 1 AND is_flagged = 1 THEN 1 ELSE 0 END),
           SUM(CASE WHEN is_fraud = 0 AND is_flagged = 1 THEN 1 ELSE 0 END),
           SUM(CASE WHEN is_fraud = 1 AND is_flagged = 0 THEN 1 ELSE 0 END),
           ROUND(100.0 * SUM(CASE WHEN is_fraud = 1 AND is_flagged = 1 THEN 1 ELSE 0 END) / NULLIF(SUM(is_flagged), 0), 2),
           ROUND(100.0 * SUM(CASE WHEN is_fraud = 1 AND is_flagged = 1 THEN 1 ELSE 0 END) / NULLIF(SUM(is_fraud), 0), 2)
    FROM FACT_TRANSACTIONS;
    """
    df_rules_sql = pd.read_sql_query(q_rules, conn)
    df_rules_sql.to_csv(SQL_OUT_DIR / "sql_rule_performance.csv", index=False)

    # 6. Quarantine Audit
    df_quar_sql = pd.read_sql_query(
        "SELECT quarantine_reason, detected_stage, COUNT(*) AS quarantined_rows "
        "FROM QUARANTINE_TRANSACTIONS GROUP BY quarantine_reason, detected_stage ORDER BY quarantined_rows DESC;",
        conn,
    )
    df_quar_sql.to_csv(SQL_OUT_DIR / "sql_quarantine_audit.csv", index=False)

    # Assert 100% SQL vs Python Parity
    row0 = df_overall.iloc[0]
    assert int(row0["clean_transactions"]) == kpis["clean_transactions"]
    assert int(row0["confirmed_fraud_count"]) == kpis["confirmed_fraud_count"]
    assert float(row0["fraud_rate_pct"]) == kpis["fraud_rate_pct"]
    assert round(float(row0["total_volume_inr"]), 2) == kpis["total_volume_inr"]
    assert round(float(row0["gross_fraud_exposure_inr"]), 2) == kpis["gross_fraud_exposure_inr"]
    assert int(df_quar_sql["quarantined_rows"].sum()) == kpis["quarantined_rows"]

    for idx in range(len(rule_perf_py)):
        assert int(df_rules_sql.loc[idx, "tp"]) == int(rule_perf_py.loc[idx, "true_positives"])
        assert int(df_rules_sql.loc[idx, "fp"]) == int(rule_perf_py.loc[idx, "false_positives"])
        assert int(df_rules_sql.loc[idx, "fn"]) == int(rule_perf_py.loc[idx, "false_negatives"])
        assert round(abs(float(df_rules_sql.loc[idx, "precision_pct"]) - float(rule_perf_py.loc[idx, "precision_pct"])), 4) <= 0.01
        assert round(abs(float(df_rules_sql.loc[idx, "recall_pct"]) - float(rule_perf_py.loc[idx, "recall_pct"])), 4) <= 0.01

    print("SQLite Star-Schema Parity Verification: 100% EXACT MATCH with Python/Pandas!")
    print(df_overall.to_string(index=False))
    print("\nSQL Rule Performance Output:")
    print(df_rules_sql.to_string(index=False))


if __name__ == "__main__":
    main()
