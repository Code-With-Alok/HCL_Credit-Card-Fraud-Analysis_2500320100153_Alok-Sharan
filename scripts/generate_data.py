"""
generate_data.py
----------------
Reproducible synthetic dataset generator (seed=42) for:
Project #7: Credit Card Transaction and Fraud Pattern Analysis (HCL Analytics).

Generates 5 interconnected star-schema CSV files in data/raw/:
  - dim_cardholders.csv
  - dim_cards.csv
  - dim_merchants.csv
  - dim_date.csv
  - fact_transactions.csv (with realistic seasonality, 4 fraud patterns, and
    controlled data-quality anomalies logged to reports/injected_issues_manifest.csv)
"""

from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path
import numpy as np
import pandas as pd

# =============================================================================
# REPRODUCIBLE CONFIGURATION
# =============================================================================
RANDOM_SEED = 42
START_DATE = datetime(2024, 1, 1)
END_DATE = datetime(2025, 12, 31)
N_CARDHOLDERS = 600
N_CARDS = 750
N_MERCHANTS = 120
N_LEGIT_TXNS = 24400
N_FRAUD_TXNS = 600  # ~2.4% baseline fraud rate (realistic class imbalance)

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
REPORTS_DIR = BASE_DIR / "reports"


def build_dim_date(start: datetime, end: datetime) -> pd.DataFrame:
    """Create 24-month calendar dimension table."""
    dates = pd.date_range(start=start, end=end, freq="D")
    df = pd.DataFrame({
        "date_key": dates.strftime("%Y%m%d").astype(int),
        "full_date": dates.strftime("%Y-%m-%d"),
        "year": dates.year,
        "quarter": "Q" + dates.quarter.astype(str),
        "month_num": dates.month,
        "month_name": dates.strftime("%b"),
        "day_of_week": dates.strftime("%a"),
        "is_weekend": dates.dayofweek.isin([5, 6]).astype(int),
    })
    return df


def build_dim_cardholders(rng: np.random.Generator) -> pd.DataFrame:
    """Create synthetic masked cardholder dimension."""
    cities = [
        ("Mumbai", "West"), ("Delhi", "North"), ("Bengaluru", "South"),
        ("Hyderabad", "South"), ("Pune", "West"), ("Chennai", "South"),
        ("Kolkata", "East"), ("Ahmedabad", "West"), ("Jaipur", "North"),
        ("Noida", "North")
    ]
    age_bands = ["18-25", "26-35", "36-45", "46-60", "60+"]
    age_probs = [0.16, 0.34, 0.25, 0.17, 0.08]
    income_bands = ["<5L", "5L-10L", "10L-25L", "25L+"]
    income_probs = [0.22, 0.38, 0.28, 0.12]
    risk_segments = ["Low", "Medium", "High"]
    risk_probs = [0.65, 0.25, 0.10]

    rows = []
    for i in range(1, N_CARDHOLDERS + 1):
        city, region = cities[rng.integers(0, len(cities))]
        rows.append({
            "cardholder_id": f"CH-{1000 + i}",
            "full_name_masked": f"Cardholder_{1000 + i}",
            "age_band": rng.choice(age_bands, p=age_probs),
            "income_band": rng.choice(income_bands, p=income_probs),
            "home_city": city,
            "home_region": region,
            "tenure_months": int(rng.integers(3, 121)),
            "risk_segment": rng.choice(risk_segments, p=risk_probs),
        })
    return pd.DataFrame(rows)


def build_dim_cards(rng: np.random.Generator, cardholders: pd.DataFrame) -> pd.DataFrame:
    """Create credit card dimension linked to cardholders."""
    tiers = ["Classic", "Gold", "Platinum", "Signature"]
    tier_limits = {
        "Classic": (40000, 90000),
        "Gold": (100000, 220000),
        "Platinum": (250000, 500000),
        "Signature": (550000, 1200000),
    }
    networks = ["Visa", "Mastercard", "RuPay"]
    net_probs = [0.48, 0.35, 0.17]

    ch_ids = cardholders["cardholder_id"].tolist()
    income_map = dict(zip(cardholders["cardholder_id"], cardholders["income_band"]))

    rows = []
    for i in range(1, N_CARDS + 1):
        ch_id = ch_ids[i - 1] if i <= len(ch_ids) else rng.choice(ch_ids)
        inc = income_map[ch_id]
        if inc == "<5L":
            tier = rng.choice(tiers, p=[0.60, 0.30, 0.08, 0.02])
        elif inc == "5L-10L":
            tier = rng.choice(tiers, p=[0.30, 0.45, 0.20, 0.05])
        elif inc == "10L-25L":
            tier = rng.choice(tiers, p=[0.10, 0.30, 0.45, 0.15])
        else:
            tier = rng.choice(tiers, p=[0.04, 0.16, 0.40, 0.40])

        low_lim, high_lim = tier_limits[tier]
        limit_val = int(round(rng.integers(low_lim, high_lim + 1), -3))
        issue_offset = int(rng.integers(60, 1400))
        issue_dt = (START_DATE - timedelta(days=issue_offset)).strftime("%Y-%m-%d")
        status = rng.choice(["Active", "Blocked", "Expired"], p=[0.93, 0.04, 0.03])

        rows.append({
            "card_id": f"CARD-{2000 + i}",
            "cardholder_id": ch_id,
            "card_tier": tier,
            "network": rng.choice(networks, p=net_probs),
            "credit_limit": limit_val,
            "issue_date": issue_dt,
            "card_status": status,
        })
    return pd.DataFrame(rows)


def build_dim_merchants(rng: np.random.Generator) -> pd.DataFrame:
    """Create synthetic merchant dimension with risk flags."""
    categories = [
        ("Groceries", 0, (250, 3800)),
        ("Dining & Cafes", 0, (200, 4200)),
        ("Fuel & Transit", 0, (300, 4500)),
        ("Utilities", 0, (400, 6500)),
        ("Electronics", 1, (3500, 48000)),
        ("Travel & Airlines", 1, (2800, 42000)),
        ("Digital Goods", 1, (500, 18000)),
        ("Jewelry & Luxury", 1, (6500, 75000)),
    ]
    cat_probs = [0.22, 0.18, 0.14, 0.11, 0.12, 0.09, 0.09, 0.05]
    domestic_cities = [
        "Mumbai", "Delhi", "Bengaluru", "Hyderabad", "Pune",
        "Chennai", "Kolkata", "Ahmedabad", "Jaipur", "Noida"
    ]
    intl_cities = [("Dubai", "UAE"), ("Singapore", "Singapore"), ("London", "UK"), ("New York", "USA")]

    rows = []
    for i in range(1, N_MERCHANTS + 1):
        idx = int(rng.choice(len(categories), p=cat_probs))
        cat_name, is_high_risk, _ = categories[idx]
        if is_high_risk and rng.random() < 0.25:
            m_city, m_country = intl_cities[rng.integers(0, len(intl_cities))]
        else:
            m_city, m_country = rng.choice(domestic_cities), "India"

        rows.append({
            "merchant_id": f"MER-{300 + i}",
            "merchant_name": f"{cat_name.split()[0]}_Merchant_{300 + i}",
            "merchant_category": cat_name,
            "merchant_city": m_city,
            "merchant_country": m_country,
            "is_high_risk_mcc": is_high_risk,
        })
    return pd.DataFrame(rows)


def generate_transactions(
    rng: np.random.Generator,
    cardholders: pd.DataFrame,
    cards: pd.DataFrame,
    merchants: pd.DataFrame,
) -> tuple[pd.DataFrame, list[dict]]:
    """Generate legitimate + patterned fraud transactions and inject data-quality defects."""
    ch_lookup = cardholders.set_index("cardholder_id").to_dict("index")
    card_list = cards[cards["card_status"] == "Active"].to_dict("records")
    merch_list = merchants.to_dict("records")
    high_risk_merch = [m for m in merch_list if m["is_high_risk_mcc"] == 1]
    low_risk_merch = [m for m in merch_list if m["is_high_risk_mcc"] == 0]
    intl_merch = [m for m in merch_list if m["merchant_country"] != "India"]

    month_weights = np.array([
        0.072, 0.068, 0.076, 0.074, 0.080, 0.088,
        0.085, 0.078, 0.082, 0.098, 0.102, 0.097
    ])
    month_weights = month_weights / month_weights.sum()

    legit_hour_probs = np.array([
        0.008, 0.005, 0.004, 0.004, 0.006, 0.012,
        0.022, 0.035, 0.050, 0.062, 0.072, 0.078,
        0.082, 0.076, 0.068, 0.065, 0.064, 0.068,
        0.072, 0.068, 0.052, 0.036, 0.024, 0.017
    ])
    legit_hour_probs /= legit_hour_probs.sum()

    cat_amount_ranges = {
        "Groceries": (350, 3200),
        "Dining & Cafes": (250, 3800),
        "Fuel & Transit": (400, 4200),
        "Utilities": (500, 5800),
        "Electronics": (3000, 26000),
        "Travel & Airlines": (2500, 24000),
        "Digital Goods": (450, 8500),
        "Jewelry & Luxury": (5000, 38000),
    }

    all_months = pd.date_range(START_DATE, END_DATE, freq="MS")
    m_probs = np.array([month_weights[d.month - 1] for d in all_months])
    m_probs /= m_probs.sum()

    records = []
    txn_counter = 100001

    def random_ts_in_month(month_start: pd.Timestamp, hour: int) -> datetime:
        next_m = (month_start + pd.offsets.MonthBegin(1)).to_pydatetime()
        days_in_m = (next_m - month_start.to_pydatetime()).days
        day = int(rng.integers(0, days_in_m))
        minute = int(rng.integers(0, 60))
        second = int(rng.integers(0, 60))
        return month_start.to_pydatetime() + timedelta(days=day, hours=int(hour), minutes=minute, seconds=second)

    for _ in range(N_LEGIT_TXNS):
        card = card_list[rng.integers(0, len(card_list))]
        ch = ch_lookup[card["cardholder_id"]]
        merch = merch_list[rng.integers(0, len(merch_list))]
        m_start = all_months[int(rng.choice(len(all_months), p=m_probs))]
        hr = int(rng.choice(24, p=legit_hour_probs))
        ts = random_ts_in_month(m_start, hr)

        if merch["merchant_category"] in ("Digital Goods", "Travel & Airlines"):
            channel = rng.choice(["Online E-Com", "Mobile Wallet", "POS Chip"], p=[0.68, 0.22, 0.10])
        elif merch["merchant_category"] in ("Groceries", "Dining & Cafes", "Fuel & Transit"):
            channel = rng.choice(["POS Chip", "Contactless", "Mobile Wallet", "Online E-Com"], p=[0.40, 0.35, 0.15, 0.10])
        else:
            channel = rng.choice(["POS Chip", "Online E-Com", "Contactless", "Mobile Wallet"], p=[0.35, 0.35, 0.18, 0.12])

        low_a, high_a = cat_amount_ranges[merch["merchant_category"]]
        amt = float(np.round(rng.lognormal(mean=np.log((low_a + high_a) / 4.2), sigma=0.55), 2))
        amt = float(np.clip(amt, low_a * 0.6, min(high_a * 1.1, card["credit_limit"] * 0.38)))

        is_intl = 1 if merch["merchant_country"] != "India" else 0
        txn_city = merch["merchant_city"] if (channel in ("POS Chip", "Contactless") or is_intl) else ch["home_city"]
        txn_country = merch["merchant_country"]
        status = rng.choice(["Approved", "Declined", "Pending", "Reversed"], p=[0.962, 0.018, 0.012, 0.008])

        records.append({
            "txn_id": f"TXN-{txn_counter}",
            "card_id": card["card_id"],
            "cardholder_id": card["cardholder_id"],
            "merchant_id": merch["merchant_id"],
            "txn_timestamp": ts.strftime("%Y-%m-%d %H:%M:%S"),
            "channel": channel,
            "txn_city": txn_city,
            "txn_country": txn_country,
            "amount": round(amt, 2),
            "txn_status": status,
            "is_international": is_intl,
            "is_fraud": 0,
        })
        txn_counter += 1

    for _ in range(40):
        card = card_list[rng.integers(0, len(card_list))]
        ch = ch_lookup[card["cardholder_id"]]
        merch = high_risk_merch[rng.integers(0, len(high_risk_merch))]
        m_start = all_months[int(rng.choice([9, 10, 11, 21, 22, 23]))]
        ts = random_ts_in_month(m_start, int(rng.integers(18, 22)))
        amt = float(round(min(card["credit_limit"] * 0.45, rng.uniform(18000, 42000)), 2))
        records.append({
            "txn_id": f"TXN-{txn_counter}",
            "card_id": card["card_id"],
            "cardholder_id": card["cardholder_id"],
            "merchant_id": merch["merchant_id"],
            "txn_timestamp": ts.strftime("%Y-%m-%d %H:%M:%S"),
            "channel": "Online E-Com",
            "txn_city": ch["home_city"],
            "txn_country": "India",
            "amount": amt,
            "txn_status": "Approved",
            "is_international": 0,
            "is_fraud": 0,
        })
        txn_counter += 1

    fraud_generated = 0
    for b_idx in range(55):
        card = card_list[rng.integers(0, len(card_list))]
        m_start = all_months[int(rng.choice(len(all_months), p=m_probs))]
        if b_idx < 18:
            base_ts = random_ts_in_month(m_start, 23).replace(minute=int(rng.integers(51, 58)), second=int(rng.integers(0, 50)))
        else:
            base_ts = random_ts_in_month(m_start, int(rng.choice([0, 1, 2, 3, 22, 23])))

        burst_len = int(rng.choice([3, 4], p=[0.65, 0.35]))
        for step in range(burst_len):
            ts = base_ts + timedelta(minutes=int(step * rng.integers(2, 5)), seconds=int(rng.integers(0, 59)))
            if ts > END_DATE:
                ts = base_ts - timedelta(days=1)
            merch = high_risk_merch[rng.integers(0, len(high_risk_merch))]
            amt = float(round(rng.uniform(4500, 29000), 2))
            amt = float(min(amt, card["credit_limit"] * 0.65))
            records.append({
                "txn_id": f"TXN-{txn_counter}",
                "card_id": card["card_id"],
                "cardholder_id": card["cardholder_id"],
                "merchant_id": merch["merchant_id"],
                "txn_timestamp": ts.strftime("%Y-%m-%d %H:%M:%S"),
                "channel": rng.choice(["Online E-Com", "Mobile Wallet"]),
                "txn_city": merch["merchant_city"],
                "txn_country": merch["merchant_country"],
                "amount": round(amt, 2),
                "txn_status": "Approved",
                "is_international": 1 if merch["merchant_country"] != "India" else 0,
                "is_fraud": 1,
            })
            txn_counter += 1
            fraud_generated += 1

    for _ in range(150):
        card = card_list[rng.integers(0, len(card_list))]
        merch = high_risk_merch[rng.integers(0, len(high_risk_merch))]
        m_start = all_months[int(rng.choice(len(all_months), p=m_probs))]
        ts = random_ts_in_month(m_start, int(rng.integers(0, 24)))
        amt = float(round(max(22000.0, min(card["credit_limit"] * 0.85, rng.uniform(24000, 95000))), 2))
        records.append({
            "txn_id": f"TXN-{txn_counter}",
            "card_id": card["card_id"],
            "cardholder_id": card["cardholder_id"],
            "merchant_id": merch["merchant_id"],
            "txn_timestamp": ts.strftime("%Y-%m-%d %H:%M:%S"),
            "channel": rng.choice(["Online E-Com", "POS Chip"]),
            "txn_city": merch["merchant_city"],
            "txn_country": merch["merchant_country"],
            "amount": amt,
            "txn_status": "Approved",
            "is_international": 1 if merch["merchant_country"] != "India" else 0,
            "is_fraud": 1,
        })
        txn_counter += 1
        fraud_generated += 1

    for _ in range(125):
        card = card_list[rng.integers(0, len(card_list))]
        merch = high_risk_merch[rng.integers(0, len(high_risk_merch))]
        m_start = all_months[int(rng.choice(len(all_months), p=m_probs))]
        ts = random_ts_in_month(m_start, int(rng.integers(0, 5)))
        amt = float(round(min(card["credit_limit"] * 0.55, rng.uniform(9500, 34000)), 2))
        records.append({
            "txn_id": f"TXN-{txn_counter}",
            "card_id": card["card_id"],
            "cardholder_id": card["cardholder_id"],
            "merchant_id": merch["merchant_id"],
            "txn_timestamp": ts.strftime("%Y-%m-%d %H:%M:%S"),
            "channel": "Online E-Com",
            "txn_city": merch["merchant_city"],
            "txn_country": merch["merchant_country"],
            "amount": amt,
            "txn_status": "Approved",
            "is_international": 1 if merch["merchant_country"] != "India" else 0,
            "is_fraud": 1,
        })
        txn_counter += 1
        fraud_generated += 1

    for _ in range(40):
        card = card_list[rng.integers(0, len(card_list))]
        ch = ch_lookup[card["cardholder_id"]]
        m_start = all_months[int(rng.choice(len(all_months), p=m_probs))]
        ts1 = random_ts_in_month(m_start, int(rng.integers(8, 22)))
        ts2 = ts1 + timedelta(minutes=int(rng.integers(12, 42)))
        m_local = low_risk_merch[rng.integers(0, len(low_risk_merch))]
        m_far = intl_merch[rng.integers(0, len(intl_merch))] if intl_merch else high_risk_merch[0]

        records.append({
            "txn_id": f"TXN-{txn_counter}",
            "card_id": card["card_id"],
            "cardholder_id": card["cardholder_id"],
            "merchant_id": m_local["merchant_id"],
            "txn_timestamp": ts1.strftime("%Y-%m-%d %H:%M:%S"),
            "channel": "POS Chip",
            "txn_city": ch["home_city"],
            "txn_country": "India",
            "amount": float(round(rng.uniform(450, 2400), 2)),
            "txn_status": "Approved",
            "is_international": 0,
            "is_fraud": 0,
        })
        txn_counter += 1
        records.append({
            "txn_id": f"TXN-{txn_counter}",
            "card_id": card["card_id"],
            "cardholder_id": card["cardholder_id"],
            "merchant_id": m_far["merchant_id"],
            "txn_timestamp": ts2.strftime("%Y-%m-%d %H:%M:%S"),
            "channel": "POS Chip",
            "txn_city": m_far["merchant_city"],
            "txn_country": m_far["merchant_country"],
            "amount": float(round(min(card["credit_limit"] * 0.5, rng.uniform(11000, 38000)), 2)),
            "txn_status": "Approved",
            "is_international": 1 if m_far["merchant_country"] != "India" else 0,
            "is_fraud": 1,
        })
        txn_counter += 1
        fraud_generated += 1

    remaining_fraud = max(0, N_FRAUD_TXNS - fraud_generated)
    for _ in range(remaining_fraud):
        card = card_list[rng.integers(0, len(card_list))]
        ch = ch_lookup[card["cardholder_id"]]
        merch = low_risk_merch[rng.integers(0, len(low_risk_merch))]
        m_start = all_months[int(rng.choice(len(all_months), p=m_probs))]
        ts = random_ts_in_month(m_start, int(rng.integers(9, 21)))
        records.append({
            "txn_id": f"TXN-{txn_counter}",
            "card_id": card["card_id"],
            "cardholder_id": card["cardholder_id"],
            "merchant_id": merch["merchant_id"],
            "txn_timestamp": ts.strftime("%Y-%m-%d %H:%M:%S"),
            "channel": "Contactless",
            "txn_city": ch["home_city"],
            "txn_country": "India",
            "amount": float(round(rng.uniform(1200, 4800), 2)),
            "txn_status": "Approved",
            "is_international": 0,
            "is_fraud": 1,
        })
        txn_counter += 1

    df = pd.DataFrame(records)
    df["is_fraud"] = df["is_fraud"].astype(object)
    df["is_international"] = df["is_international"].astype(object)

    manifest = []
    dup_sample = df.sample(n=65, random_state=RANDOM_SEED).copy()
    manifest.append({"issue": "duplicate_txn_id", "rows_injected": len(dup_sample), "expected_action": "Deduplicate keeping first occurrence"})

    orphan_cards = []
    for k in range(35):
        orphan_cards.append({
            "txn_id": f"TXN-{txn_counter + k}",
            "card_id": f"CARD-99{k:02d}",
            "cardholder_id": "CH-1001",
            "merchant_id": "MER-301",
            "txn_timestamp": "2025-05-14 14:22:10",
            "channel": "Online E-Com",
            "txn_city": "Mumbai",
            "txn_country": "India",
            "amount": 3250.00,
            "txn_status": "Approved",
            "is_international": 0,
            "is_fraud": 0,
        })
    txn_counter += 35
    manifest.append({"issue": "orphan_card_id", "rows_injected": 35, "expected_action": "Quarantine due to missing FK in DIM_CARDS"})

    orphan_merchs = []
    for k in range(25):
        card = card_list[k]
        orphan_merchs.append({
            "txn_id": f"TXN-{txn_counter + k}",
            "card_id": card["card_id"],
            "cardholder_id": card["cardholder_id"],
            "merchant_id": f"MER-99{k:02d}",
            "txn_timestamp": "2025-06-18 11:05:30",
            "channel": "POS Chip",
            "txn_city": "Delhi",
            "txn_country": "India",
            "amount": 1850.00,
            "txn_status": "Approved",
            "is_international": 0,
            "is_fraud": 0,
        })
    txn_counter += 25
    manifest.append({"issue": "orphan_merchant_id", "rows_injected": 25, "expected_action": "Quarantine due to missing FK in DIM_MERCHANTS"})

    neg_rows = []
    for k in range(40):
        card = card_list[k + 30]
        neg_rows.append({
            "txn_id": f"TXN-{txn_counter + k}",
            "card_id": card["card_id"],
            "cardholder_id": card["cardholder_id"],
            "merchant_id": merch_list[k % len(merch_list)]["merchant_id"],
            "txn_timestamp": "2025-07-10 16:40:00",
            "channel": "POS Chip",
            "txn_city": "Bengaluru",
            "txn_country": "India",
            "amount": 0.0 if k % 2 == 0 else -round(float(rng.uniform(150, 2500)), 2),
            "txn_status": "Approved",
            "is_international": 0,
            "is_fraud": 0,
        })
    txn_counter += 40
    manifest.append({"issue": "negative_or_zero_amount", "rows_injected": 40, "expected_action": "Quarantine due to invalid amount <= 0"})

    ext_rows = []
    for k in range(20):
        card = card_list[k + 80]
        ext_rows.append({
            "txn_id": f"TXN-{txn_counter + k}",
            "card_id": card["card_id"],
            "cardholder_id": card["cardholder_id"],
            "merchant_id": merch_list[k % len(merch_list)]["merchant_id"],
            "txn_timestamp": "2025-08-21 12:15:00",
            "channel": "Online E-Com",
            "txn_city": "Pune",
            "txn_country": "India",
            "amount": float(rng.integers(15000000, 99000000)),
            "txn_status": "Approved",
            "is_international": 0,
            "is_fraud": 0,
        })
    txn_counter += 20
    manifest.append({"issue": "extreme_outlier_amount", "rows_injected": 20, "expected_action": "Quarantine corrupted amount > 5,000,000"})

    bad_ts_rows = []
    for k in range(20):
        card = card_list[k + 110]
        bad_ts_rows.append({
            "txn_id": f"TXN-{txn_counter + k}",
            "card_id": card["card_id"],
            "cardholder_id": card["cardholder_id"],
            "merchant_id": merch_list[k % len(merch_list)]["merchant_id"],
            "txn_timestamp": "INVALID_TS_99/99" if k % 2 == 0 else "",
            "channel": "Contactless",
            "txn_city": "Chennai",
            "txn_country": "India",
            "amount": 950.00,
            "txn_status": "Approved",
            "is_international": 0,
            "is_fraud": 0,
        })
    txn_counter += 20
    manifest.append({"issue": "unparseable_timestamp", "rows_injected": 20, "expected_action": "Quarantine invalid or missing timestamp"})

    extra_df = pd.DataFrame(orphan_cards + orphan_merchs + neg_rows + ext_rows + bad_ts_rows)
    df = pd.concat([df, dup_sample, extra_df], ignore_index=True)

    valid_mask = ~df["txn_timestamp"].isin(["INVALID_TS_99/99", ""])
    mix_idx = df[valid_mask].sample(n=90, random_state=RANDOM_SEED + 1).index
    for idx_pos, r_idx in enumerate(mix_idx):
        dt = pd.to_datetime(df.at[r_idx, "txn_timestamp"])
        df.at[r_idx, "txn_timestamp"] = dt.strftime("%d/%m/%Y %H:%M:%S") if idx_pos % 2 == 0 else dt.strftime("%d-%b-%Y %H:%M")
    manifest.append({"issue": "mixed_date_formats_recoverable", "rows_injected": 90, "expected_action": "Parse and standardize to ISO YYYY-MM-DD HH:MM:SS"})

    chan_idx = df.sample(n=120, random_state=RANDOM_SEED + 2).index
    dirty_channel_map = {
        "Online E-Com": " online e-com ",
        "POS Chip": "POS_CHIP",
        "Contactless": "contactless ",
        "Mobile Wallet": "MOBILE WALLET",
    }
    for r_idx in chan_idx:
        orig_c = df.at[r_idx, "channel"]
        df.at[r_idx, "channel"] = dirty_channel_map.get(orig_c, orig_c.lower())
    manifest.append({"issue": "inconsistent_channel_labels", "rows_injected": 120, "expected_action": "Strip whitespace and normalize to canonical channel labels"})

    flag_idx = df.sample(n=100, random_state=RANDOM_SEED + 3).index
    for idx_pos, r_idx in enumerate(flag_idx):
        f_val = int(df.at[r_idx, "is_fraud"])
        i_val = int(df.at[r_idx, "is_international"])
        df.at[r_idx, "is_fraud"] = ("Yes" if f_val == 1 else "N") if idx_pos % 2 == 0 else ("True" if f_val == 1 else "False")
        df.at[r_idx, "is_international"] = ("Y" if i_val == 1 else "no") if idx_pos % 2 == 0 else ("1" if i_val == 1 else "0")
    manifest.append({"issue": "inconsistent_flag_encodings", "rows_injected": 100, "expected_action": "Map Y/Yes/True/1 -> 1 and N/no/False/0 -> 0"})

    city_idx = df.sample(n=55, random_state=RANDOM_SEED + 4).index
    df.loc[city_idx, "txn_city"] = np.nan
    manifest.append({"issue": "missing_txn_city", "rows_injected": 55, "expected_action": "Impute from merchant_city or Unknown without dropping"})

    legit_non_approved = int(df["txn_status"].isin(["Pending", "Reversed", "Declined"]).sum())
    manifest.append({"issue": "legitimately_pending_reversed_declined", "rows_injected": legit_non_approved, "expected_action": "Retain valid non-approved rows; do not treat as errors"})

    df = df.sample(frac=1.0, random_state=RANDOM_SEED).reset_index(drop=True)
    return df, manifest


def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(RANDOM_SEED)

    dim_date = build_dim_date(START_DATE, END_DATE)
    dim_cardholders = build_dim_cardholders(rng)
    dim_cards = build_dim_cards(rng, dim_cardholders)
    dim_merchants = build_dim_merchants(rng)
    fact_raw, manifest = generate_transactions(rng, dim_cardholders, dim_cards, dim_merchants)

    dim_date.to_csv(RAW_DIR / "dim_date.csv", index=False)
    dim_cardholders.to_csv(RAW_DIR / "dim_cardholders.csv", index=False)
    dim_cards.to_csv(RAW_DIR / "dim_cards.csv", index=False)
    dim_merchants.to_csv(RAW_DIR / "dim_merchants.csv", index=False)
    fact_raw.to_csv(RAW_DIR / "fact_transactions.csv", index=False)
    pd.DataFrame(manifest).to_csv(REPORTS_DIR / "injected_issues_manifest.csv", index=False)

    print("Synthetic Raw Data Generated Successfully (seed=42):")
    print(f"  dim_date.csv         : {len(dim_date):,} rows")
    print(f"  dim_cardholders.csv  : {len(dim_cardholders):,} rows")
    print(f"  dim_cards.csv        : {len(dim_cards):,} rows")
    print(f"  dim_merchants.csv    : {len(dim_merchants):,} rows")
    print(f"  fact_transactions.csv: {len(fact_raw):,} rows")
    print(f"  Manifest saved to    : {REPORTS_DIR / 'injected_issues_manifest.csv'}")


if __name__ == "__main__":
    main()
