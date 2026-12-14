# Synthetic Data Generator Logic (`scripts/generate_data.py`)

**Random Seed:** `42` (via `numpy.random.default_rng(42)` and deterministic DataFrame sampling)  
**Time Horizon:** 24 Months (`2024-01-01` to `2025-12-31`)

---

## 1. Entity Sizing & Relationships
- `dim_date.csv`: 731 daily rows (`20240101`–`20251231`).
- `dim_cardholders.csv`: 600 synthetic masked cardholders (`CH-1001`–`CH-1600`) across 10 Indian metro cities, 5 age bands, and 4 income tiers.
- `dim_cards.csv`: 750 cards (`CARD-2001`–`CARD-2750`) mapped 1:N from cardholders, with realistic credit limits aligned to income band and card tier (`Classic`, `Gold`, `Platinum`, `Signature`).
- `dim_merchants.csv`: 120 merchants (`MER-301`–`MER-420`) across 8 MCC categories, with 4 high-risk MCCs (`Electronics`, `Travel & Airlines`, `Digital Goods`, `Jewelry & Luxury`) and select international merchants (`Dubai`, `Singapore`, `London`, `New York`).
- `fact_transactions.csv`: ~25,120 clean-base authorizations (~2.4% confirmed fraud) + 205 intentional defective/duplicate rows = ~25,325 raw rows.

## 2. Simulated Fraud Drivers & Seasonality
1. **Monthly Seasonality:** Transaction volume peaks during October–December (festive shopping) and June–July (mid-year sales).
2. **Midnight & Velocity Bursts:** 55 compromised-card bursts fire 3–4 authorizations within 2–5 minutes apart, including **18 cross-midnight bursts** (`23:51–23:58` rolling past `00:00`) to test timestamp rollover logic.
3. **High-Amount Spikes:** 150 fraudulent transactions jump to Rs. 24,000–Rs. 95,000 (up to 85% of credit limit), strongly exceeding baseline personal spend.
4. **Midnight High-Risk Online:** 125 `Online E-Com` frauds occur between `00:00` and `04:59` at high-risk MCCs.
5. **Cross-Region Impossible Travel:** 40 card pairs exhibit a local domestic `POS Chip` swipe followed 12–42 minutes later by a foreign/distant `POS Chip` authorization.
6. **Realistic Noise:** 40 high-value legitimate festive purchases act as natural false positives, while subtle low-value `Contactless` frauds ensure realistic Recall/Precision metrics rather than synthetic perfection.

## 3. Controlled Data-Quality Anomalies (`reports/injected_issues_manifest.csv`)
- **Duplicate `txn_id` (65 rows):** Exact duplicate transaction submissions.
- **Orphan Foreign Keys (35 `card_id` + 25 `merchant_id`):** Non-existent `CARD-99XX` and `MER-99XX` keys.
- **Negative / Zero Amounts (40 rows):** Corrupted `amount <= 0`.
- **Extreme Outlier Amounts (20 rows):** Corrupted sensor/batch values `> Rs. 15,000,000`.
- **Unparseable Timestamps (20 rows):** Corrupted strings (`INVALID_TS_99/99`) and blank timestamps.
- **Mixed Recoverable Date Formats (90 rows):** `DD/MM/YYYY HH:MM:SS` and `DD-Mon-YYYY HH:MM`.
- **Inconsistent Channel Text (120 rows):** Casing and leading/trailing spaces (` online e-com `, `POS_CHIP`).
- **Inconsistent Boolean Flags (100 rows):** `Y`/`Yes`/`True`/`1` and `N`/`no`/`False`/`0`.
- **Missing Non-Key `txn_city` (55 rows):** `NaN` values imputed cleanly from merchant city.
- **Legitimate Non-Approved Statuses:** `Pending`, `Reversed`, and `Declined` rows intentionally retained.
