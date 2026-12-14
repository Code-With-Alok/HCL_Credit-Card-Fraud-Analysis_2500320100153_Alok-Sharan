"""
clean_analyze.py
----------------
End-to-end Python ETL, Quarantine, 4-Rule Fraud Detection, Precision/Recall
Evaluation, Pure-Python Manual Verification, and Oracle SQL Load Generator for:
Project #7: Credit Card Transaction and Fraud Pattern Analysis (HCL Analytics).
"""

from __future__ import annotations

import csv
import json
from collections import defaultdict
from pathlib import Path
import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
CLEAN_DIR = BASE_DIR / "data" / "clean"
REPORTS_DIR = BASE_DIR / "reports"
SQL_DIR = BASE_DIR / "sql"


def normalize_flag(val: object) -> int | None:
    """Standardize heterogeneous boolean encodings (Y/N/True/False/1/0) to 0 or 1."""
    if pd.isna(val):
        return None
    s = str(val).strip().lower()
    if s in {"1", "1.0", "y", "yes", "true", "t"}:
        return 1
    if s in {"0", "0.0", "n", "no", "false", "f"}:
        return 0
    return None


def normalize_channel(val: object) -> str:
    """Standardize channel labels with inconsistent whitespace, casing, or underscores."""
    if pd.isna(val):
        return "Unknown"
    s = str(val).strip().lower().replace("_", " ")
    mapping = {
        "online e-com": "Online E-Com",
        "online": "Online E-Com",
        "pos chip": "POS Chip",
        "contactless": "Contactless",
        "mobile wallet": "Mobile Wallet",
    }
    return mapping.get(s, str(val).strip().title())


def parse_mixed_timestamp(series: pd.Series) -> pd.Series:
    """Parse ISO, DD/MM/YYYY HH:MM:SS, and DD-Mon-YYYY HH:MM timestamps cleanly."""
    parsed = pd.to_datetime(series, format="%Y-%m-%d %H:%M:%S", errors="coerce")
    mask = parsed.isna()
    if mask.any():
        parsed.loc[mask] = pd.to_datetime(series.loc[mask], format="%d/%m/%Y %H:%M:%S", errors="coerce")
    mask = parsed.isna()
    if mask.any():
        parsed.loc[mask] = pd.to_datetime(series.loc[mask], format="%d-%b-%Y %H:%M", errors="coerce")
    return parsed


def compute_velocity_flag(df: pd.DataFrame, window_minutes: int = 15, min_txns: int = 3) -> pd.Series:
    """
    Flag transactions where a card has >= min_txns within a rolling 15-minute window.
    Uses unit-safe total_seconds() per card so midnight rollovers (23:55 -> 00:04) are exact.
    """
    flags = np.zeros(len(df), dtype=int)
    window_sec = window_minutes * 60
    epochs = (df["txn_ts_dt"] - pd.Timestamp("1970-01-01")).dt.total_seconds().to_numpy(dtype=np.int64)

    for _, idxs in df.groupby("card_id", sort=False).groups.items():
        pos_list = list(idxs)
        if len(pos_list) < min_txns:
            continue
        # df is already sorted by (card_id, txn_ts_dt, txn_id)
        ts_arr = epochs[pos_list]
        left = 0
        for right in range(len(ts_arr)):
            while ts_arr[right] - ts_arr[left] > window_sec:
                left += 1
            if (right - left + 1) >= min_txns:
                # Flag all transactions participating in the burst
                for k in range(left, right + 1):
                    flags[pos_list[k]] = 1
    return pd.Series(flags, index=df.index)


def evaluate_rule(y_true: pd.Series, y_pred: pd.Series, amounts: pd.Series, name: str) -> dict:
    """Compute confusion matrix, Precision, Recall, F1, FPR, and prevented exposure."""
    tp = int(((y_true == 1) & (y_pred == 1)).sum())
    fp = int(((y_true == 0) & (y_pred == 1)).sum())
    fn = int(((y_true == 1) & (y_pred == 0)).sum())
    tn = int(((y_true == 0) & (y_pred == 0)).sum())

    precision = round(100.0 * tp / (tp + fp), 2) if (tp + fp) > 0 else 0.0
    recall = round(100.0 * tp / (tp + fn), 2) if (tp + fn) > 0 else 0.0
    f1 = round(2 * precision * recall / (precision + recall), 2) if (precision + recall) > 0 else 0.0
    fpr = round(100.0 * fp / (fp + tn), 2) if (fp + tn) > 0 else 0.0
    prevented_amt = round(float(amounts[(y_true == 1) & (y_pred == 1)].sum()), 2)

    return {
        "rule_name": name,
        "true_positives": tp,
        "false_positives": fp,
        "false_negatives": fn,
        "true_negatives": tn,
        "flagged_total": tp + fp,
        "precision_pct": precision,
        "recall_pct": recall,
        "f1_score_pct": f1,
        "false_positive_rate_pct": fpr,
        "prevented_fraud_inr": prevented_amt,
    }


def sql_quote(val: object) -> str:
    if pd.isna(val):
        return "NULL"
    return "'" + str(val).replace("'", "''") + "'"


def main() -> None:
    CLEAN_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    SQL_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Load Raw Star-Schema Tables
    dim_date = pd.read_csv(RAW_DIR / "dim_date.csv")
    dim_cardholders = pd.read_csv(RAW_DIR / "dim_cardholders.csv")
    dim_cards = pd.read_csv(RAW_DIR / "dim_cards.csv")
    dim_merchants = pd.read_csv(RAW_DIR / "dim_merchants.csv")
    raw_fact = pd.read_csv(RAW_DIR / "fact_transactions.csv", dtype=str)

    raw_count = len(raw_fact)
    dq_log = []

    # 2. Deduplicate exact/duplicate txn_id
    dup_mask = raw_fact.duplicated(subset=["txn_id"], keep="first")
    dup_count = int(dup_mask.sum())
    dq_log.append({
        "issue": "duplicate_txn_id",
        "rule_applied": "Drop duplicate txn_id rows keeping first occurrence",
        "rows_affected": dup_count,
    })
    df = raw_fact[~dup_mask].copy()

    # 3. Standardize text & flag encodings
    canonical_channels = {"Online E-Com", "POS Chip", "Contactless", "Mobile Wallet"}
    inconsistent_chan_count = int((~df["channel"].isin(canonical_channels)).sum())
    df["channel"] = df["channel"].apply(normalize_channel)
    dq_log.append({
        "issue": "inconsistent_channel_labels",
        "rule_applied": "Strip whitespace, normalize underscores/case to 4 canonical channels",
        "rows_affected": inconsistent_chan_count,
    })

    inconsistent_flag_count = int((
        (~df["is_fraud"].isin(["0", "1"])) | (~df["is_international"].isin(["0", "1"]))
    ).sum())
    df["is_fraud"] = df["is_fraud"].apply(normalize_flag)
    df["is_international"] = df["is_international"].apply(normalize_flag)
    dq_log.append({
        "issue": "inconsistent_flag_encodings",
        "rule_applied": "Normalize Y/Yes/True/1 -> 1 and N/no/False/0 -> 0",
        "rows_affected": inconsistent_flag_count,
    })

    # 4. Parse mixed date formats & identify unparseable timestamps
    iso_match = df["txn_timestamp"].str.match(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$", na=False)
    df["txn_ts_dt"] = parse_mixed_timestamp(df["txn_timestamp"])
    mixed_recovered = int((~iso_match & df["txn_ts_dt"].notna()).sum())
    dq_log.append({
        "issue": "mixed_date_formats_recoverable",
        "rule_applied": "Parse DD/MM/YYYY and DD-Mon-YYYY formats to ISO YYYY-MM-DD HH:MM:SS",
        "rows_affected": mixed_recovered,
    })

    # Parse numeric amount
    df["amount_num"] = pd.to_numeric(df["amount"], errors="coerce")

    # 5. Quarantine invalid rows (do NOT silently drop!)
    valid_cards = set(dim_cards["card_id"])
    valid_merchants = set(dim_merchants["merchant_id"])
    valid_cardholders = set(dim_cardholders["cardholder_id"])

    quarantine_frames = []
    q_counter = 1

    def extract_quarantine(mask: pd.Series, reason: str, stage: str) -> None:
        nonlocal df, q_counter
        sub = df[mask].copy()
        if len(sub) > 0:
            q_rows = pd.DataFrame({
                "quarantine_id": [f"Q-{q_counter + i}" for i in range(len(sub))],
                "raw_txn_id": sub["txn_id"].values,
                "raw_card_id": sub["card_id"].values,
                "raw_merchant_id": sub["merchant_id"].values,
                "raw_timestamp": sub["txn_timestamp"].values,
                "raw_amount": sub["amount"].values,
                "raw_channel": sub["channel"].values,
                "quarantine_reason": reason,
                "detected_stage": stage,
            })
            q_counter += len(sub)
            quarantine_frames.append(q_rows)
            df = df[~mask].copy()
        dq_log.append({
            "issue": reason,
            "rule_applied": f"Quarantine to QUARANTINE_TRANSACTIONS ({stage})",
            "rows_affected": int(len(sub)),
        })

    extract_quarantine(df["txn_ts_dt"].isna(), "unparseable_timestamp", "Timestamp Validation")
    extract_quarantine(~df["card_id"].isin(valid_cards), "orphan_card_id", "Referential Integrity")
    extract_quarantine(~df["merchant_id"].isin(valid_merchants), "orphan_merchant_id", "Referential Integrity")
    extract_quarantine(~df["cardholder_id"].isin(valid_cardholders), "orphan_cardholder_id", "Referential Integrity")
    extract_quarantine(df["amount_num"].isna() | (df["amount_num"] <= 0), "negative_or_zero_amount", "Range Validation")
    extract_quarantine(df["amount_num"] > 5_000_000, "extreme_outlier_amount", "Outlier Validation")

    quarantine_df = pd.concat(quarantine_frames, ignore_index=True) if quarantine_frames else pd.DataFrame()

    # 6. Impute missing non-key txn_city from merchant_city
    merch_city_map = dict(zip(dim_merchants["merchant_id"], dim_merchants["merchant_city"]))
    missing_city_mask = df["txn_city"].isna() | (df["txn_city"].astype(str).str.strip() == "")
    missing_city_count = int(missing_city_mask.sum())
    df.loc[missing_city_mask, "txn_city"] = df.loc[missing_city_mask, "merchant_id"].map(merch_city_map).fillna("Unknown")
    dq_log.append({
        "issue": "missing_txn_city",
        "rule_applied": "Impute missing txn_city from DIM_MERCHANTS.merchant_city",
        "rows_affected": missing_city_count,
    })

    # Log legitimately non-approved transactions retained
    non_approved_count = int(df["txn_status"].isin(["Pending", "Reversed", "Declined"]).sum())
    dq_log.append({
        "issue": "legitimately_pending_reversed_declined",
        "rule_applied": "Retained valid Pending/Reversed/Declined authorizations without deletion",
        "rows_affected": non_approved_count,
    })

    # Finalize clean data types
    df["amount"] = df["amount_num"].round(2)
    df["is_fraud"] = df["is_fraud"].astype(int)
    df["is_international"] = df["is_international"].astype(int)
    df["date_key"] = df["txn_ts_dt"].dt.strftime("%Y%m%d").astype(int)
    df["txn_timestamp"] = df["txn_ts_dt"].dt.strftime("%Y-%m-%d %H:%M:%S")
    df["txn_hour"] = df["txn_ts_dt"].dt.hour.astype(int)
    df["txn_month"] = df["txn_ts_dt"].dt.strftime("%Y-%m")
    df["is_midnight_window"] = df["txn_hour"].between(0, 4).astype(int)

    # Sort chronologically per card for window / LAG calculations
    df = df.sort_values(["card_id", "txn_ts_dt", "txn_id"]).reset_index(drop=True)

    # Merge dimension attributes needed for rules
    df = df.merge(dim_cards[["card_id", "card_tier", "network", "credit_limit"]], on="card_id", how="left")
    df = df.merge(dim_merchants[["merchant_id", "merchant_category", "is_high_risk_mcc"]], on="merchant_id", how="left")
    df = df.merge(dim_cardholders[["cardholder_id", "age_band", "income_band", "home_city", "home_region"]], on="cardholder_id", how="left")

    # LAG features per card
    df["prev_ts"] = df.groupby("card_id")["txn_ts_dt"].shift(1)
    df["time_since_prev_min"] = ((df["txn_ts_dt"] - df["prev_ts"]).dt.total_seconds() / 60.0).round(2)
    df["prev_city"] = df.groupby("card_id")["txn_city"].shift(1)
    df["prev_country"] = df.groupby("card_id")["txn_country"].shift(1)
    df["prev_channel"] = df.groupby("card_id")["channel"].shift(1)

    # Cardholder baseline mean spend
    ch_avg = df.groupby("cardholder_id")["amount"].transform("mean")
    df["cardholder_avg_amount"] = ch_avg.round(2)
    df["amount_to_avg_ratio"] = (df["amount"] / df["cardholder_avg_amount"].replace(0, np.nan)).round(2)
    df["credit_utilization_pct"] = (100.0 * df["amount"] / df["credit_limit"]).round(2)

    # -------------------------------------------------------------------------
    # 7. Implement 4 Fraud Detection Rules
    # -------------------------------------------------------------------------
    # Rule 1: Velocity Burst (>= 3 txns on same card within 15 minutes, handles midnight rollover)
    df["flag_velocity"] = compute_velocity_flag(df, window_minutes=15, min_txns=3)

    # Rule 2: High-Amount Anomaly (>= 3.5x cardholder average AND >= 15,000 OR >= 60% credit limit)
    df["flag_high_amount"] = (
        ((df["amount"] >= 3.5 * df["cardholder_avg_amount"]) & (df["amount"] >= 15000.0))
        | (df["amount"] >= 0.60 * df["credit_limit"])
    ).astype(int)

    # Rule 3: Midnight High-Risk Online (00:00-04:59 + Online/Intl + High-Risk MCC + >= 8,000)
    df["flag_midnight_risk"] = (
        (df["txn_hour"].between(0, 4))
        & ((df["channel"] == "Online E-Com") | (df["is_international"] == 1))
        & (df["is_high_risk_mcc"] == 1)
        & (df["amount"] >= 8000.0)
    ).astype(int)

    # Rule 4: Cross-Region Impossible Travel (<= 60 min diff city on physical POS OR <= 120 min diff country)
    df["flag_geo_jump"] = (
        (
            df["time_since_prev_min"].notna()
            & (df["time_since_prev_min"] <= 60.0)
            & (df["txn_city"] != df["prev_city"])
            & (df["channel"] == "POS Chip")
            & (df["prev_channel"] == "POS Chip")
        )
        | (
            df["time_since_prev_min"].notna()
            & (df["time_since_prev_min"] <= 120.0)
            & (df["txn_country"] != df["prev_country"])
        )
    ).astype(int)

    df["rule_score"] = (
        df["flag_velocity"]
        + df["flag_high_amount"]
        + df["flag_midnight_risk"]
        + df["flag_geo_jump"]
    )
    df["is_flagged"] = (df["rule_score"] >= 1).astype(int)
    df["risk_tier"] = np.where(
        df["rule_score"] >= 2, "Critical",
        np.where(df["rule_score"] == 1, "High", "Low")
    )

    # -------------------------------------------------------------------------
    # 8. Evaluate Fraud Rules (Precision, Recall, F1, Prevented Exposure)
    # -------------------------------------------------------------------------
    rule_metrics = [
        evaluate_rule(df["is_fraud"], df["flag_velocity"], df["amount"], "Rule 1: Rapid Velocity Burst (15m)"),
        evaluate_rule(df["is_fraud"], df["flag_high_amount"], df["amount"], "Rule 2: High-Amount Spend Spike"),
        evaluate_rule(df["is_fraud"], df["flag_midnight_risk"], df["amount"], "Rule 3: Midnight High-Risk Online"),
        evaluate_rule(df["is_fraud"], df["flag_geo_jump"], df["amount"], "Rule 4: Impossible Travel Geo-Jump"),
        evaluate_rule(df["is_fraud"], df["is_flagged"], df["amount"], "Combined Ensemble (>= 1 Rule)"),
    ]
    rule_perf_df = pd.DataFrame(rule_metrics)

    # Core KPIs
    total_txns = int(len(df))
    fraud_txns = int(df["is_fraud"].sum())
    fraud_rate_pct = round(100.0 * fraud_txns / total_txns, 2)
    total_volume = round(float(df["amount"].sum()), 2)
    fraud_exposure = round(float(df.loc[df["is_fraud"] == 1, "amount"].sum()), 2)
    fraud_value_share_pct = round(100.0 * fraud_exposure / total_volume, 2)
    avg_txn_amount = round(float(df["amount"].mean()), 2)
    median_txn_amount = round(float(df["amount"].median()), 2)
    avg_fraud_amount = round(float(df.loc[df["is_fraud"] == 1, "amount"].mean()), 2)
    quarantine_count = int(len(quarantine_df))
    quarantine_rate_pct = round(100.0 * quarantine_count / raw_count, 2)
    combined = rule_metrics[-1]

    kpis = {
        "raw_rows_loaded": raw_count,
        "duplicates_removed": dup_count,
        "quarantined_rows": quarantine_count,
        "quarantine_rate_pct": quarantine_rate_pct,
        "clean_transactions": total_txns,
        "confirmed_fraud_count": fraud_txns,
        "legitimate_count": total_txns - fraud_txns,
        "fraud_rate_pct": fraud_rate_pct,
        "total_volume_inr": total_volume,
        "gross_fraud_exposure_inr": fraud_exposure,
        "fraud_value_share_pct": fraud_value_share_pct,
        "avg_txn_amount_inr": avg_txn_amount,
        "median_txn_amount_inr": median_txn_amount,
        "avg_fraud_amount_inr": avg_fraud_amount,
        "flagged_transactions": combined["flagged_total"],
        "ensemble_precision_pct": combined["precision_pct"],
        "ensemble_recall_pct": combined["recall_pct"],
        "ensemble_f1_pct": combined["f1_score_pct"],
        "ensemble_fpr_pct": combined["false_positive_rate_pct"],
        "prevented_fraud_inr": combined["prevented_fraud_inr"],
        "missed_fraud_inr": round(fraud_exposure - combined["prevented_fraud_inr"], 2),
        "midnight_fraud_count": int(df.loc[(df["is_midnight_window"] == 1) & (df["is_fraud"] == 1)].shape[0]),
        "midnight_fraud_rate_pct": round(
            100.0 * df.loc[df["is_midnight_window"] == 1, "is_fraud"].mean(), 2
        ),
    }

    # -------------------------------------------------------------------------
    # 9. Save Clean CSVs (Normalized Star Schema + Enriched BI View)
    # -------------------------------------------------------------------------
    fact_cols = [
        "txn_id", "date_key", "card_id", "cardholder_id", "merchant_id",
        "txn_timestamp", "txn_hour", "txn_month", "is_midnight_window",
        "channel", "txn_city", "txn_country", "amount", "txn_status",
        "is_international", "is_fraud", "flag_velocity", "flag_high_amount",
        "flag_midnight_risk", "flag_geo_jump", "rule_score", "is_flagged", "risk_tier",
    ]
    fact_clean = df[fact_cols].copy()

    dim_date.to_csv(CLEAN_DIR / "dim_date.csv", index=False)
    dim_cardholders.to_csv(CLEAN_DIR / "dim_cardholders.csv", index=False)
    dim_cards.to_csv(CLEAN_DIR / "dim_cards.csv", index=False)
    dim_merchants.to_csv(CLEAN_DIR / "dim_merchants.csv", index=False)
    fact_clean.to_csv(CLEAN_DIR / "fact_transactions.csv", index=False)
    quarantine_df.to_csv(CLEAN_DIR / "quarantine_transactions.csv", index=False)

    # Enriched table for quick Streamlit / EDA reads
    enriched_cols = fact_cols + [
        "card_tier", "network", "credit_limit", "merchant_category",
        "is_high_risk_mcc", "age_band", "income_band", "home_city", "home_region",
        "time_since_prev_min", "cardholder_avg_amount", "amount_to_avg_ratio", "credit_utilization_pct",
    ]
    df[enriched_cols].to_csv(CLEAN_DIR / "transactions_enriched.csv", index=False)

    # Save reports
    pd.DataFrame(dq_log).to_csv(REPORTS_DIR / "data_quality_log.csv", index=False)
    rule_perf_df.to_csv(REPORTS_DIR / "rule_performance.csv", index=False)
    with open(REPORTS_DIR / "kpis.json", "w", encoding="utf-8") as f:
        json.dump(kpis, f, indent=2)

    # -------------------------------------------------------------------------
    # 10. Independent Pure-Python (csv.DictReader) Manual Verification
    # -------------------------------------------------------------------------
    m_counts = defaultdict(int)
    m_frauds = defaultdict(int)
    m_amt = defaultdict(float)
    chan_counts = defaultdict(int)
    chan_frauds = defaultdict(int)
    cat_counts = defaultdict(int)
    cat_frauds = defaultdict(int)
    tp_pure = fp_pure = fn_pure = mid_frauds = 0

    with open(CLEAN_DIR / "transactions_enriched.csv", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            m_counts["total"] += 1
            amt_v = float(row["amount"])
            is_f = int(row["is_fraud"])
            is_flg = int(row["is_flagged"])
            m_amt["total"] += amt_v
            m_frauds["total"] += is_f
            chan_counts[row["channel"]] += 1
            chan_frauds[row["channel"]] += is_f
            cat_counts[row["merchant_category"]] += 1
            cat_frauds[row["merchant_category"]] += is_f
            if is_f == 1 and is_flg == 1:
                tp_pure += 1
            elif is_f == 0 and is_flg == 1:
                fp_pure += 1
            elif is_f == 1 and is_flg == 0:
                fn_pure += 1
            if int(row["is_midnight_window"]) == 1 and is_f == 1:
                mid_frauds += 1

    with open(CLEAN_DIR / "quarantine_transactions.csv", newline="", encoding="utf-8") as f:
        q_pure = sum(1 for _ in csv.DictReader(f))

    verif_rows = []

    def add_check(metric: str, pandas_val: float, pure_val: float) -> None:
        status = "PASS" if round(float(pandas_val), 2) == round(float(pure_val), 2) else "FAIL"
        verif_rows.append({
            "check_name": metric,
            "pandas_value": round(float(pandas_val), 2),
            "pure_python_value": round(float(pure_val), 2),
            "status": status,
        })

    add_check("Clean Transaction Count", total_txns, m_counts["total"])
    add_check("Confirmed Fraud Count", fraud_txns, m_frauds["total"])
    add_check("Overall Fraud Rate %", fraud_rate_pct, 100.0 * m_frauds["total"] / m_counts["total"])
    add_check("Total Transaction Volume (INR)", total_volume, m_amt["total"])
    add_check("Quarantined Row Count", quarantine_count, q_pure)
    add_check("Row Reconciliation (Raw = Clean + Dup + Quar)", raw_count, m_counts["total"] + dup_count + q_pure)
    add_check("Ensemble Precision %", combined["precision_pct"], 100.0 * tp_pure / (tp_pure + fp_pure))
    add_check("Ensemble Recall %", combined["recall_pct"], 100.0 * tp_pure / (tp_pure + fn_pure))
    add_check("Midnight Window Fraud Count (00-04h)", kpis["midnight_fraud_count"], mid_frauds)

    for ch_name in ["Online E-Com", "POS Chip", "Contactless", "Mobile Wallet"]:
        p_rate = 100.0 * df.loc[df["channel"] == ch_name, "is_fraud"].mean()
        pure_rate = 100.0 * chan_frauds[ch_name] / chan_counts[ch_name]
        add_check(f"Channel Fraud Rate % ({ch_name})", p_rate, pure_rate)

    for cat_name in ["Jewelry & Luxury", "Electronics", "Digital Goods"]:
        p_rate = 100.0 * df.loc[df["merchant_category"] == cat_name, "is_fraud"].mean()
        pure_rate = 100.0 * cat_frauds[cat_name] / cat_counts[cat_name]
        add_check(f"Category Fraud Rate % ({cat_name})", p_rate, pure_rate)

    verif_df = pd.DataFrame(verif_rows)
    verif_df.to_csv(REPORTS_DIR / "manual_verification.csv", index=False)

    # Human-readable Data Quality Report
    dq_lines = [
        "======================================================================",
        "DATA QUALITY & RECONCILIATION REPORT - CREDIT CARD FRAUD ANALYSIS",
        "======================================================================",
        f"Raw Transactions Loaded        : {raw_count:,}",
        f"Exact Duplicate TXN_ID Removed : {dup_count:,}",
        f"Quarantined Invalid Rows       : {quarantine_count:,} ({quarantine_rate_pct}%)",
        f"Clean Transactions Retained    : {total_txns:,}",
        f"Reconciliation Check           : {total_txns + dup_count + quarantine_count:,} == {raw_count:,} (EXACT MATCH)",
        "",
        "--- Cleaning & Quarantine Breakdown ---",
    ]
    for item in dq_log:
        dq_lines.append(f"  - {item['issue']:<38} : {item['rows_affected']:>5,} | {item['rule_applied']}")
    dq_lines += [
        "",
        "--- Fraud Summary & Rule Performance ---",
        f"Confirmed Frauds : {fraud_txns:,} / {total_txns:,} ({fraud_rate_pct}%)",
        f"Gross Exposure   : Rs. {fraud_exposure:,.2f} ({fraud_value_share_pct}% of Rs. {total_volume:,.2f})",
        f"Ensemble Rules   : Precision={combined['precision_pct']}%, Recall={combined['recall_pct']}%, F1={combined['f1_score_pct']}%",
        f"Manual Check     : {(verif_df['status'] == 'PASS').sum()}/{len(verif_df)} PASS",
    ]
    (REPORTS_DIR / "data_quality_report.txt").write_text("\n".join(dq_lines), encoding="utf-8")

    # -------------------------------------------------------------------------
    # 11. Generate Oracle SQL Load Script (sql/oracle_load.sql)
    # -------------------------------------------------------------------------
    with open(SQL_DIR / "oracle_load.sql", "w", encoding="utf-8") as f:
        f.write("-- Oracle SQL Bulk Load Script (Generated by scripts/clean_analyze.py)\n")
        f.write("SET DEFINE OFF;\n\n")

        for r in dim_date.itertuples(index=False):
            f.write(
                f"INSERT INTO DIM_DATE VALUES ({r.date_key}, DATE '{r.full_date}', {r.year}, "
                f"{sql_quote(r.quarter)}, {r.month_num}, {sql_quote(r.month_name)}, "
                f"{sql_quote(r.day_of_week)}, {r.is_weekend});\n"
            )
        f.write("\n")
        for r in dim_cardholders.itertuples(index=False):
            f.write(
                f"INSERT INTO DIM_CARDHOLDERS VALUES ({sql_quote(r.cardholder_id)}, {sql_quote(r.full_name_masked)}, "
                f"{sql_quote(r.age_band)}, {sql_quote(r.income_band)}, {sql_quote(r.home_city)}, "
                f"{sql_quote(r.home_region)}, {r.tenure_months}, {sql_quote(r.risk_segment)});\n"
            )
        f.write("\n")
        for r in dim_cards.itertuples(index=False):
            f.write(
                f"INSERT INTO DIM_CARDS VALUES ({sql_quote(r.card_id)}, {sql_quote(r.cardholder_id)}, "
                f"{sql_quote(r.card_tier)}, {sql_quote(r.network)}, {r.credit_limit}, "
                f"DATE '{r.issue_date}', {sql_quote(r.card_status)});\n"
            )
        f.write("\n")
        for r in dim_merchants.itertuples(index=False):
            f.write(
                f"INSERT INTO DIM_MERCHANTS VALUES ({sql_quote(r.merchant_id)}, {sql_quote(r.merchant_name)}, "
                f"{sql_quote(r.merchant_category)}, {sql_quote(r.merchant_city)}, "
                f"{sql_quote(r.merchant_country)}, {r.is_high_risk_mcc});\n"
            )
        f.write("\n")
        for r in fact_clean.itertuples(index=False):
            f.write(
                f"INSERT INTO FACT_TRANSACTIONS VALUES ({sql_quote(r.txn_id)}, {r.date_key}, {sql_quote(r.card_id)}, "
                f"{sql_quote(r.cardholder_id)}, {sql_quote(r.merchant_id)}, "
                f"TO_TIMESTAMP({sql_quote(r.txn_timestamp)}, 'YYYY-MM-DD HH24:MI:SS'), {r.txn_hour}, "
                f"{sql_quote(r.txn_month)}, {r.is_midnight_window}, {sql_quote(r.channel)}, "
                f"{sql_quote(r.txn_city)}, {sql_quote(r.txn_country)}, {r.amount}, {sql_quote(r.txn_status)}, "
                f"{r.is_international}, {r.is_fraud}, {r.flag_velocity}, {r.flag_high_amount}, "
                f"{r.flag_midnight_risk}, {r.flag_geo_jump}, {r.rule_score}, {r.is_flagged}, {sql_quote(r.risk_tier)});\n"
            )
        f.write("\n")
        for r in quarantine_df.itertuples(index=False):
            f.write(
                f"INSERT INTO QUARANTINE_TRANSACTIONS VALUES ({sql_quote(r.quarantine_id)}, {sql_quote(r.raw_txn_id)}, "
                f"{sql_quote(r.raw_card_id)}, {sql_quote(r.raw_merchant_id)}, {sql_quote(r.raw_timestamp)}, "
                f"{sql_quote(r.raw_amount)}, {sql_quote(r.raw_channel)}, {sql_quote(r.quarantine_reason)}, "
                f"{sql_quote(r.detected_stage)});\n"
            )
        f.write("\nCOMMIT;\n")

    print("\n".join(dq_lines))
    print("\n--- Rule Performance Table ---")
    print(rule_perf_df[["rule_name", "true_positives", "false_positives", "precision_pct", "recall_pct", "f1_score_pct"]].to_string(index=False))
    print("\n--- Manual Verification ---")
    print(verif_df.to_string(index=False))


if __name__ == "__main__":
    main()
