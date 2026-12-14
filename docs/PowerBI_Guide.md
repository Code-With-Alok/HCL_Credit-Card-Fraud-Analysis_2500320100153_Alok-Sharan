# Power BI Desktop Step-by-Step Build Guide
**Project:** Credit Card Transaction and Fraud Pattern Analysis (`Credit_Card_Fraud_Dashboard.pbix`)  
**Audience:** Beginner-friendly walkthrough for Windows Power BI Desktop

---

## Step 1: Load Clean Data from `data/clean/`
1. Open **Microsoft Power BI Desktop**.
2. Click **Home -> Get data -> Text/CSV** and load these **6 CSV files** one by one from `data/clean/`:
   - `fact_transactions.csv`
   - `dim_date.csv`
   - `dim_cards.csv`
   - `dim_cardholders.csv`
   - `dim_merchants.csv`
   - `quarantine_transactions.csv`
3. In the preview dialog for each file, check data types before clicking **Load** (or click **Transform Data** to open Power Query if any column imported incorrectly):
   - `dim_date[full_date]` and `dim_cards[issue_date]` must be **Date** (not Text).
   - `fact_transactions[txn_timestamp]` must be **Date/Time**.
   - `fact_transactions[amount]`, `dim_cards[credit_limit]` must be **Decimal Number**; flag columns (`is_fraud`, `is_flagged`, `rule_score`, `date_key`, `txn_hour`) must be **Whole Number**.
   - In `quarantine_transactions`, keep all `raw_*` columns as **Text** so malformed raw values (`INVALID_TS_99/99`) never trigger Power Query type errors.

---

## Step 2: Configure Star-Schema Relationships (Model View)
1. Click the **Model view** icon (bottom icon on the far-left sidebar — three connected boxes).
2. Keep / create **ONLY** these 1-to-Many (`1 -> *`) single-direction relationships:
   - `dim_date[date_key]` (`1`) $\rightarrow$ `fact_transactions[date_key]` (`*`)
   - `dim_cards[card_id]` (`1`) $\rightarrow$ `fact_transactions[card_id]` (`*`)
   - `dim_cardholders[cardholder_id]` (`1`) $\rightarrow$ `fact_transactions[cardholder_id]` (`*`)
   - `dim_merchants[merchant_id]` (`1`) $\rightarrow$ `fact_transactions[merchant_id]` (`*`)
   - *(Optional)* `dim_cardholders[cardholder_id]` (`1`) $\rightarrow$ `dim_cards[cardholder_id]` (`*`) — if Power BI marks this inactive (dotted line) due to an ambiguous path with `fact_transactions`, leave it inactive or use the direct `dim_cardholders -> fact_transactions` link.
   - To add a missing link manually: drag `date_key` from `dim_date` and drop it directly onto `date_key` in `fact_transactions`.
3. **CRITICAL WARNING:** Check `quarantine_transactions` in Model view. If Power BI auto-detected ANY line connecting `quarantine_transactions` to any other table, **right-click that line -> Delete**! It must remain completely standalone.

---

## Step 3: Switch Back to Report View
- Click the **top bar-chart icon (Report view)** on the far-left edge before renaming pages, adding visuals, or clicking **Insert -> Text box**. Do **not** stay in Model view.

---

## Step 4: Create DAX Measures (One at a Time!)
- Click `fact_transactions` in the **Data** pane on the right, then click **Home -> New measure**.
- **Rule:** Paste **ONLY ONE** formula per **New measure** click (never paste multiple lines/measures together). Use straight quotes (`"..."`) and check closing parentheses.
- Format `%` measures to **2 decimal places** and currency measures as **INR / Currency**.

```dax
Clean Transactions = COUNTROWS(fact_transactions)
```
```dax
Confirmed Fraud Count = SUM(fact_transactions[is_fraud])
```
```dax
Fraud Rate % = DIVIDE([Confirmed Fraud Count], [Clean Transactions], 0) * 100
```
```dax
Total Transaction Volume = SUM(fact_transactions[amount])
```
```dax
Gross Fraud Exposure = CALCULATE(SUM(fact_transactions[amount]), fact_transactions[is_fraud] = 1)
```
```dax
Fraud Value Share % = DIVIDE([Gross Fraud Exposure], [Total Transaction Volume], 0) * 100
```
```dax
Flagged Transactions = SUM(fact_transactions[is_flagged])
```
```dax
True Positives = CALCULATE(COUNTROWS(fact_transactions), fact_transactions[is_fraud] = 1, fact_transactions[is_flagged] = 1)
```
```dax
Rule Precision % = DIVIDE([True Positives], [Flagged Transactions], 0) * 100
```
```dax
Rule Recall % = DIVIDE([True Positives], [Confirmed Fraud Count], 0) * 100
```
```dax
Prevented Fraud Exposure = CALCULATE(SUM(fact_transactions[amount]), fact_transactions[is_fraud] = 1, fact_transactions[is_flagged] = 1)
```
Now click `quarantine_transactions` in the Data pane -> **Home -> New measure**:
```dax
Quarantined Rows = COUNTROWS(quarantine_transactions)
```

### Expected KPI Check Values (Verify Immediately!)
When all slicers are cleared, your cards must display:
- **Clean Transactions:** `25,080`
- **Confirmed Fraud Count:** `600`
- **Fraud Rate %:** `2.39%`
- **Total Transaction Volume:** `81,953,898.59` (`81.95M`)
- **Gross Fraud Exposure:** `14,954,259.14` (`14.95M`)
- **Rule Precision %:** `53.13%` (`493 / 928`)
- **Rule Recall %:** `82.17%` (`493 / 600`)
- **Quarantined Rows:** `140`

---

## Step 5: Build the 3 Report Pages
> **GOLDEN RULE:** ALWAYS click **empty white space** on the canvas before clicking a new visual icon so you do not overwrite the previously selected visual!

### Page 1: `Overview` (Right-click `Page 1` tab -> Rename -> `Overview`)
1. **5 KPI Cards (`123` Card visual):** Add 5 separate cards for `[Clean Transactions]`, `[Confirmed Fraud Count]`, `[Fraud Rate %]`, `[Gross Fraud Exposure]`, and `[Rule Recall %]`.
2. **Monthly Fraud Trend (Line chart):**
   - **X-axis:** `dim_date[full_date]` (click the small dropdown -> **Date Hierarchy**, or expand Year + Month with the double-down-arrow drill button).
   - **Y-axis:** `[Fraud Rate %]`
   - **Secondary Y-axis:** `[Gross Fraud Exposure]`
3. **Fraud Rate by Channel (Clustered bar chart):**
   - **Y-axis:** `fact_transactions[channel]`
   - **X-axis:** `[Fraud Rate %]`
4. **Merchant Category Risk (Clustered bar chart):**
   - **Y-axis:** `dim_merchants[merchant_category]`
   - **X-axis:** `[Fraud Rate %]`
5. **Slicers (4 Slicer visuals):** Convert plain single-column tables into checkboxes by clicking the **Slicer** icon, then Format pane -> Slicer settings -> Vertical list / Dropdown:
   - `dim_date[year]`
   - `fact_transactions[channel]`
   - `dim_cards[card_tier]`
   - `dim_merchants[is_high_risk_mcc]`

### Page 2: `Fraud Rules & Drill-Down`
1. **24-Hour Midnight Risk Curve (Line chart):**
   - **X-axis:** `fact_transactions[txn_hour]` (ensure `txn_hour` is set to **Don't summarize** and Categorical axis).
   - **Y-axis:** `[Fraud Rate %]`
2. **Channel x Card Tier Matrix (Matrix visual):**
   - **Rows:** `fact_transactions[channel]` (first), then `dim_merchants[merchant_category]` (second, for row drill-down!).
   - **Columns:** `dim_cards[card_tier]` (or leave empty if you prefer pure row drill-down).
   - **Values:** `[Clean Transactions]`, `[Confirmed Fraud Count]`, `[Fraud Rate %]`, `[Gross Fraud Exposure]`.
   - Use the **forked drill-down arrow** in the top-right header of the Matrix to expand rows!
3. **Alert Severity Validation (Clustered column chart):**
   - **X-axis:** `fact_transactions[risk_tier]`
   - **Y-axis:** `[Fraud Rate %]`
4. **Enable Drill-Through:** Drag `dim_merchants[merchant_category]` into the **Add drill-through fields here** well at the bottom of the Visualizations pane on Page 2. Now right-clicking any Merchant Category bar on Page 1 lets you **Drill through -> Fraud Rules & Drill-Down**.

### Page 3: `Data Quality`
1. **Quarantine KPI Card (`123` Card):** `[Quarantined Rows]` (`140`).
2. **Cleaning Reconciliation Text Box (`Insert -> Text box`):** Summarize:
   - Raw Loaded: `25,285` | Duplicates Removed: `65` | Quarantined: `140` | Clean Retained: `25,080` | Manual Verification: `16/16 PASS`.
3. **Quarantine Reasons Chart (Clustered bar chart):**
   - **Y-axis:** `quarantine_transactions[quarantine_reason]`
   - **X-axis:** `[Quarantined Rows]`
4. **Full Quarantined Records Table (Table visual):**
   - **Columns:** `quarantine_id`, `raw_txn_id`, `raw_card_id`, `raw_merchant_id`, `raw_timestamp`, `raw_amount`, `quarantine_reason`, `detected_stage`.
   - Set any numeric ID/amount fields to **Don't summarize** via the column dropdown in the Columns well.

---

## Step 6: Save & Capture Screenshots
1. Save your file as **`Credit_Card_Fraud_Dashboard.pbix`** in the project root folder.
2. Take clean canvas-only screenshots with **`Win + Shift + S`** if embedding native Power BI captures:
   - `Overview` with 1 slicer checked (e.g., `Online E-Com`)
   - `Fraud Rules & Drill-Down` with 1 Matrix row expanded
   - `Data Quality` page showing `140` quarantined rows
