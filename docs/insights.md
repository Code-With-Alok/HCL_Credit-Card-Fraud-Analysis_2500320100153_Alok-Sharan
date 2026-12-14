# Insights & Business Recommendations (`docs/insights.md`)

> **Analytical Transparency Note:** All findings below are computed directly from the cleaned synthetic FinGuard Card Services dataset (`seed=42`, 25,080 clean transactions across 2024–2025). Observed relationships reflect simulated fraud patterns and drivers rather than real-world customer records.

---

## 1. Key Data-Driven Findings
1. **Disproportionate Financial Exposure:** Although confirmed fraud accounts for only **2.39%** of transactions (`600` of `25,080`), it drives **18.25% of total rupee volume** (`Rs. 14,954,259.14` out of `Rs. 81,953,898.59`). The average fraudulent ticket size is **Rs. 24,923.77** versus the portfolio-wide average of **Rs. 3,267.70** (~7.6x higher).
2. **Online E-Com Concentrates Over Half of Fraud Losses:** `Online E-Com` records the highest channel fraud rate at **4.25%** (`295` frauds, **Rs. 82.5 Lakhs** exposure), compared to **2.11%** on `Mobile Wallet`, **1.78%** on `Contactless`, and **1.41%** on `POS Chip`.
3. **Midnight Window (`00:00–04:59`) Exhibits Extreme Risk Concentration:** `259` of the `600` confirmed frauds (**43.17%** of all frauds) occur between `00:00` and `04:59`, where hourly fraud rates spike to **26.2%–36.1%**, versus **< 1.8%** during standard daytime business hours (`07:00–21:00`).
4. **High-Risk Merchant Categories (MCCs) Lead Loss Rates:** `Electronics` (**7.06%**, Rs. 65.0L exposure), `Digital Goods` (**6.19%**, Rs. 50.5L), `Jewelry & Luxury` (**5.90%**, Rs. 6.3L), and `Travel & Airlines` (**5.39%**, Rs. 24.8L) exhibit 6x–16x higher fraud rates than `Groceries` (**0.42%**) and `Dining & Cafes` (**0.61%**).
5. **Multi-Rule Ensemble Captures 82.17% of Fraud with Strong Tier Separation:**
   - **Rule 1 (Rapid Velocity Burst, 15m):** `100.00%` Precision (`178` TP, `0` FP), `29.67%` Recall — zero false friction on genuine customers.
   - **Rule 3 (Midnight High-Risk Online):** `89.27%` Precision (`208` TP, `25` FP), `34.67%` Recall.
   - **Rule 4 (Impossible Travel Geo-Jump):** `80.37%` Precision (`86` TP, `21` FP), `14.33%` Recall.
   - **Rule 2 (High-Amount Spend Spike):** `48.65%` Precision (`378` TP, `399` FP), `63.00%` Recall — broad coverage but triggers false positives on legitimate festive purchases.
   - **Combined Ensemble (`>= 1 Rule`):** Achieves **82.17% Recall** (`493/600` frauds caught), **53.13% Precision** (SQL) / **53.12%** (Python banker's rounding), preventing **Rs. 146.6 Lakhs** (`98.0%` of gross rupee exposure!). Crucially, **Critical (`rule_score >= 2`) alerts are 96.6% confirmed fraud** (`281` frauds).
6. **Data-Quality Audit Prevents Metric Distortion:** Out of `25,285` raw rows, `65` exact duplicates and `140` invalid records (`40` negative/zero amounts, `35` orphan `card_id`, `25` orphan `merchant_id`, `20` corrupted outlier amounts `> Rs. 1.5 Cr`, `20` unparseable timestamps) were quarantined before modeling. Without quarantine, those `20` corrupted extreme amounts alone would inflate total transaction volume massively.

---

## 2. Practical Business Recommendations
1. **Enforce Step-Up 3DS / OTP Friction on `Online E-Com` High-Risk MCCs During Midnight Hours (`00:00–04:59`):** Requiring biometric or OTP step-up authentication on `Online E-Com` transactions `>= Rs. 8,000` at `Electronics`, `Digital Goods`, `Jewelry & Luxury`, and `Travel & Airlines` targets the exact segment generating **89.27% precision** in Rule 3.
2. **Deploy Tiered Auto-Decline vs Soft-Challenge Workflow Using `rule_score`:**
   - **`Critical` (`rule_score >= 2`, 96.6% fraud rate):** Auto-hold authorization and trigger instant cardholder SMS/app verification + `SP_HIGH_RISK_CARD_AUDIT` escalation.
   - **`High` (`rule_score == 1`, 33.3% fraud rate):** Route to soft OTP challenge instead of hard decline to protect genuine high-value festive shoppers.
3. **Activate 15-Minute Sliding-Window Velocity Throttling:** Given **100.00% precision** (`0` false positives) on `>= 3` transactions in 15 minutes across midnight boundaries, implement real-time `PARTITION BY card_id RANGE BETWEEN INTERVAL '15' MINUTE PRECEDING` throttling in the authorization gateway.
4. **Upgrade Rule 2 (Spend Spike) with Seasonal Baselines:** Because Rule 2 generates `399` of the `435` total false positives—mostly on legitimate Oct–Dec festive purchases—incorporate seasonal/card-tier thresholds rather than static `3.5x` historical mean multipliers.
5. **Tighten Gateway Schema & Referential Integrity Controls:** Enforce non-null `card_id` / `merchant_id` FK checks, ISO-8601 UTC timestamp validation, and upper-bound amount sanity checks (`<= credit_limit * 1.2`) at ingestion so `orphan_card_id` and `extreme_outlier_amount` rows never reach downstream analytics.

---

## 3. Operational Improvements
1. **Cross-Midnight Session Continuity:** Replace daily batch counters with rolling epoch-based or `INTERVAL '15' MINUTE` window counters so bursts spanning `23:54 -> 00:04` are never split across date partitions.
2. **Quarantine Feedback Loop:** Route `QUARANTINE_TRANSACTIONS` daily summaries to payment gateway engineering teams to resolve upstream duplicate retries (`65` rows) and missing `txn_city` payloads (`55` rows).
3. **Human-in-the-Loop Model Calibration:** Combine deterministic rules with the benchmarked **Balanced Random Forest** (`ROC-AUC 0.9897`, `PR-AUC 0.8051`, `88.67% Recall`) in shadow mode to prioritize analyst review queues.

---

## 4. Limitations
1. **Synthetic Data Assumptions:** All relationships, seasonality weights, and fraud ratios (`2.39%`) reflect simulated data (`seed=42`) created for academic demonstration and privacy compliance.
2. **City-Level Geo-Jump Approximation:** Rule 4 evaluates city/country changes within `<= 60` / `<= 120` minutes rather than exact Haversine airport-to-airport travel speeds.
3. **Static Historical Mean:** Cardholder baseline averages are computed over the full 24-month window; a production real-time engine should compute trailing 90-day expanding averages to prevent future-data leakage.
