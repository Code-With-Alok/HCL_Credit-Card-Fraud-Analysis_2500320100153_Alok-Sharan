"""
streamlit_app.py
----------------
FinGuard Card Services — Interactive Credit Card Fraud Pattern Command Center.
Project #7: Credit Card Transaction and Fraud Pattern Analysis (HCL Analytics).
Author: Alok Sharan (Roll No. 2500320100153, Section 11)
"""

from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

BASE_DIR = Path(__file__).resolve().parent.parent
CLEAN_DIR = BASE_DIR / "data" / "clean"
REPORTS_DIR = BASE_DIR / "reports"

st.set_page_config(
    page_title="Credit Card Fraud Analytics | Alok Sharan",
    page_icon="💳",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Subtle custom CSS for clean KPI cards
st.markdown(
    """
    <style>
    div[data-testid="stMetric"] {
        background-color: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-top: 4px solid #0D9488;
        padding: 12px 16px;
        border-radius: 8px;
        box-shadow: 0 1px 3px rgba(15, 41, 66, 0.06);
    }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data
def load_data() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    df = pd.read_csv(CLEAN_DIR / "transactions_enriched.csv")
    quar = pd.read_csv(CLEAN_DIR / "quarantine_transactions.csv")
    dq_log = pd.read_csv(REPORTS_DIR / "data_quality_log.csv")
    return df, quar, dq_log


def compute_rule_metrics(sub: pd.DataFrame, col: str, label: str) -> dict:
    y_true = sub["is_fraud"] == 1
    y_pred = sub[col] == 1
    tp = int((y_true & y_pred).sum())
    fp = int((~y_true & y_pred).sum())
    fn = int((y_true & ~y_pred).sum())
    prec = round(100.0 * tp / (tp + fp), 2) if (tp + fp) > 0 else 0.0
    rec = round(100.0 * tp / (tp + fn), 2) if (tp + fn) > 0 else 0.0
    f1 = round(2 * prec * rec / (prec + rec), 2) if (prec + rec) > 0 else 0.0
    prev_amt = float(sub.loc[y_true & y_pred, "amount"].sum())
    return {
        "Rule": label,
        "TP": tp,
        "FP": fp,
        "FN": fn,
        "Precision %": prec,
        "Recall %": rec,
        "F1-Score %": f1,
        "Prevented Exposure (INR)": round(prev_amt, 2),
    }


def main() -> None:
    df, quar, dq_log = load_data()

    st.title("💳 Credit Card Transaction & Fraud Pattern Command Center")
    st.caption(
        "Source: Synthetic FinGuard Card Services Star-Schema Dataset (seed=42, 2024–2025, 25,080 clean transactions) | "
        "Built by Alok Sharan (Roll No. 2500320100153, Section 11)"
    )

    # -------------------------------------------------------------------------
    # Sidebar Filters
    # -------------------------------------------------------------------------
    st.sidebar.header("Filter Controls")
    months = sorted(df["txn_month"].unique().tolist())
    sel_months = st.sidebar.select_slider(
        "Transaction Month Range",
        options=months,
        value=(months[0], months[-1]),
    )
    sel_channels = st.sidebar.multiselect(
        "Payment Channel",
        options=sorted(df["channel"].unique()),
        default=sorted(df["channel"].unique()),
    )
    sel_cats = st.sidebar.multiselect(
        "Merchant Category",
        options=sorted(df["merchant_category"].unique()),
        default=sorted(df["merchant_category"].unique()),
    )
    sel_tiers = st.sidebar.multiselect(
        "Card Tier",
        options=["Classic", "Gold", "Platinum", "Signature"],
        default=["Classic", "Gold", "Platinum", "Signature"],
    )
    sel_regions = st.sidebar.multiselect(
        "Cardholder Home Region",
        options=sorted(df["home_region"].unique()),
        default=sorted(df["home_region"].unique()),
    )

    st.sidebar.divider()
    st.sidebar.subheader("Interactive Rule Simulator")
    use_r1 = st.sidebar.checkbox("Rule 1: Rapid Velocity Burst (15m)", value=True)
    use_r2 = st.sidebar.checkbox("Rule 2: High-Amount Spend Spike", value=True)
    use_r3 = st.sidebar.checkbox("Rule 3: Midnight High-Risk Online", value=True)
    use_r4 = st.sidebar.checkbox("Rule 4: Impossible Travel Geo-Jump", value=True)

    # Filter dataframe
    mask = (
        (df["txn_month"] >= sel_months[0])
        & (df["txn_month"] <= sel_months[1])
        & (df["channel"].isin(sel_channels))
        & (df["merchant_category"].isin(sel_cats))
        & (df["card_tier"].isin(sel_tiers))
        & (df["home_region"].isin(sel_regions))
    )
    fdf = df[mask].copy()

    if fdf.empty:
        st.warning("No transactions match your selected filters. Adjust the sidebar filters to view results.")
        st.stop()

    # Dynamic rule simulation based on sidebar checkboxes
    sim_flag = np.zeros(len(fdf), dtype=int)
    if use_r1:
        sim_flag = np.maximum(sim_flag, fdf["flag_velocity"].to_numpy())
    if use_r2:
        sim_flag = np.maximum(sim_flag, fdf["flag_high_amount"].to_numpy())
    if use_r3:
        sim_flag = np.maximum(sim_flag, fdf["flag_midnight_risk"].to_numpy())
    if use_r4:
        sim_flag = np.maximum(sim_flag, fdf["flag_geo_jump"].to_numpy())
    fdf["sim_flagged"] = sim_flag

    # -------------------------------------------------------------------------
    # Top KPI Strip (Updates Dynamically with Filters & Rule Simulator)
    # -------------------------------------------------------------------------
    total_txns = len(fdf)
    fraud_cnt = int(fdf["is_fraud"].sum())
    fraud_rate = 100.0 * fraud_cnt / total_txns if total_txns else 0.0
    total_vol = float(fdf["amount"].sum())
    fraud_exp = float(fdf.loc[fdf["is_fraud"] == 1, "amount"].sum())
    sim_metrics = compute_rule_metrics(fdf, "sim_flagged", "Active Rule Simulator")

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Clean Transactions", f"{total_txns:,}", f"Vol: Rs. {total_vol/1e5:,.1f}L")
    c2.metric("Confirmed Frauds", f"{fraud_cnt:,}", f"Rate: {fraud_rate:.2f}%")
    c3.metric("Gross Fraud Exposure", f"Rs. {fraud_exp/1e5:,.2f}L", f"{(100*fraud_exp/total_vol) if total_vol else 0:.1f}% of Volume")
    c4.metric("Simulator Recall %", f"{sim_metrics['Recall %']:.2f}%", f"Precision: {sim_metrics['Precision %']:.2f}%")
    c5.metric("Quarantined Rows", f"{len(quar):,}", "Excluded from Clean Fact")

    # -------------------------------------------------------------------------
    # Tabs
    # -------------------------------------------------------------------------
    tab1, tab2, tab3, tab4 = st.tabs([
        "Overview & Trends",
        "Fraud Rules & Midnight Velocity",
        "Risk Explorer & Export",
        "Dynamic Insights & Data Quality",
    ])

    with tab1:
        # Dual-axis monthly trend
        m_df = (
            fdf.groupby("txn_month")
            .agg(
                total_txns=("txn_id", "count"),
                fraud_txns=("is_fraud", "sum"),
                fraud_exposure=("amount", lambda s: s[fdf.loc[s.index, "is_fraud"] == 1].sum()),
            )
            .reset_index()
            .sort_values("txn_month")
        )
        m_df["fraud_rate_pct"] = 100.0 * m_df["fraud_txns"] / m_df["total_txns"]

        fig_m = make_subplots(specs=[[{"secondary_y": True}]])
        fig_m.add_trace(
            go.Bar(x=m_df["txn_month"], y=m_df["fraud_exposure"], name="Fraud Exposure (INR)", marker_color="#93C5FD"),
            secondary_y=False,
        )
        fig_m.add_trace(
            go.Scatter(x=m_df["txn_month"], y=m_df["fraud_rate_pct"], name="Fraud Rate %", mode="lines+markers", line=dict(color="#DC2626", width=2.5)),
            secondary_y=True,
        )
        fig_m.update_layout(title="Monthly Gross Fraud Exposure (INR) & Fraud Rate %", height=380, margin=dict(t=45, b=20))
        fig_m.update_yaxes(title_text="Exposure (INR)", secondary_y=False)
        fig_m.update_yaxes(title_text="Fraud Rate (%)", secondary_y=True)
        st.plotly_chart(fig_m, use_container_width=True)

        col_a, col_b = st.columns(2)
        with col_a:
            ch_df = fdf.groupby("channel").agg(txns=("txn_id", "count"), frauds=("is_fraud", "sum")).reset_index()
            ch_df["fraud_rate_pct"] = (100.0 * ch_df["frauds"] / ch_df["txns"]).round(2)
            fig_ch = px.bar(
                ch_df.sort_values("fraud_rate_pct"),
                x="fraud_rate_pct", y="channel", orientation="h",
                text="fraud_rate_pct", color="fraud_rate_pct",
                color_continuous_scale="Tealrose",
                title="Fraud Rate % by Payment Channel",
            )
            fig_ch.update_layout(height=360, showlegend=False, coloraxis_showscale=False)
            st.plotly_chart(fig_ch, use_container_width=True)

        with col_b:
            mc_df = fdf.groupby(["merchant_category", "is_high_risk_mcc"]).agg(txns=("txn_id", "count"), frauds=("is_fraud", "sum")).reset_index()
            mc_df["fraud_rate_pct"] = (100.0 * mc_df["frauds"] / mc_df["txns"]).round(2)
            mc_df["MCC Risk"] = np.where(mc_df["is_high_risk_mcc"] == 1, "High-Risk MCC", "Standard MCC")
            fig_mc = px.bar(
                mc_df.sort_values("fraud_rate_pct"),
                x="fraud_rate_pct", y="merchant_category", orientation="h",
                color="MCC Risk", text="fraud_rate_pct",
                color_discrete_map={"High-Risk MCC": "#DC2626", "Standard MCC": "#0D9488"},
                title="Merchant Category Risk Ranking",
            )
            fig_mc.update_layout(height=360)
            st.plotly_chart(fig_mc, use_container_width=True)

    with tab2:
        rules_list = [
            compute_rule_metrics(fdf, "flag_velocity", "Rule 1: Velocity Burst (15m)"),
            compute_rule_metrics(fdf, "flag_high_amount", "Rule 2: High-Amount Spike"),
            compute_rule_metrics(fdf, "flag_midnight_risk", "Rule 3: Midnight High-Risk Online"),
            compute_rule_metrics(fdf, "flag_geo_jump", "Rule 4: Impossible Travel Geo-Jump"),
            sim_metrics,
        ]
        r_df = pd.DataFrame(rules_list)
        st.subheader("Rule Precision, Recall & F1-Score (Live Filtered Scope)")
        st.dataframe(r_df, use_container_width=True, hide_index=True)

        col_r1, col_r2 = st.columns(2)
        with col_r1:
            r_melt = r_df.melt(id_vars="Rule", value_vars=["Precision %", "Recall %", "F1-Score %"], var_name="Metric", value_name="Score %")
            fig_rb = px.bar(r_melt, x="Rule", y="Score %", color="Metric", barmode="group", title="Rule Performance Benchmark")
            fig_rb.update_layout(height=370, xaxis_tickangle=-20)
            st.plotly_chart(fig_rb, use_container_width=True)

        with col_r2:
            hr_df = fdf.groupby("txn_hour").agg(txns=("txn_id", "count"), frauds=("is_fraud", "sum")).reindex(range(24), fill_value=0).reset_index()
            hr_df["fraud_rate_pct"] = np.where(hr_df["txns"] > 0, 100.0 * hr_df["frauds"] / hr_df["txns"], 0.0)
            fig_hr = px.line(hr_df, x="txn_hour", y="fraud_rate_pct", markers=True, title="24-Hour Fraud Rate Profile (00–04h Midnight Spike)")
            fig_hr.add_vrect(x0=-0.5, x1=4.5, fillcolor="red", opacity=0.12, line_width=0, annotation_text="Midnight Window")
            fig_hr.update_traces(line_color="#DC2626")
            fig_hr.update_layout(height=370, xaxis=dict(dtick=2))
            st.plotly_chart(fig_hr, use_container_width=True)

        # Channel x Card Tier Heatmap
        piv = (fdf.pivot_table(index="channel", columns="card_tier", values="is_fraud", aggfunc="mean") * 100.0).round(2)
        fig_hm = px.imshow(piv, text_auto=True, color_continuous_scale="YlOrRd", title="Fraud Rate (%) Matrix: Payment Channel vs Card Tier")
        fig_hm.update_layout(height=330)
        st.plotly_chart(fig_hm, use_container_width=True)

    with tab3:
        st.subheader("High-Risk Cards & Filtered Transaction Records")
        top_cards = (
            fdf[fdf["is_fraud"] == 1]
            .groupby(["card_id", "card_tier", "home_city"])
            .agg(fraud_txns=("txn_id", "count"), fraud_loss_inr=("amount", "sum"))
            .reset_index()
            .sort_values("fraud_loss_inr", ascending=False)
            .head(10)
        )
        st.markdown("**Top 10 Cards by Confirmed Fraud Loss (Filtered View)**")
        st.dataframe(top_cards, use_container_width=True, hide_index=True)

        show_only_alerts = st.checkbox("Show only flagged or fraudulent transactions", value=True)
        view_df = fdf[(fdf["sim_flagged"] == 1) | (fdf["is_fraud"] == 1)] if show_only_alerts else fdf
        st.write(f"Showing **{len(view_df):,}** records (previewing top 500 rows).")
        st.dataframe(
            view_df[[
                "txn_id", "txn_timestamp", "card_id", "channel", "merchant_category",
                "txn_city", "amount", "is_fraud", "rule_score", "risk_tier"
            ]].head(500),
            use_container_width=True,
            hide_index=True,
        )
        st.download_button(
            "Download Filtered Transactions CSV",
            data=view_df.to_csv(index=False).encode("utf-8"),
            file_name="filtered_credit_card_transactions.csv",
            mime="text/csv",
        )

    with tab4:
        st.subheader("Computed Analytical Insights (Live from Filtered Data)")
        top_chan = fdf.groupby("channel")["is_fraud"].mean().idxmax()
        top_chan_rate = 100.0 * fdf.groupby("channel")["is_fraud"].mean().max()
        top_mcc = fdf.groupby("merchant_category")["is_fraud"].mean().idxmax()
        top_mcc_rate = 100.0 * fdf.groupby("merchant_category")["is_fraud"].mean().max()
        mid_df = fdf[fdf["is_midnight_window"] == 1]
        mid_rate = 100.0 * mid_df["is_fraud"].mean() if len(mid_df) else 0.0
        day_df = fdf[fdf["is_midnight_window"] == 0]
        day_rate = 100.0 * day_df["is_fraud"].mean() if len(day_df) else 0.0

        st.info(
            f"- **Portfolio Fraud Snapshot:** {fraud_cnt:,} confirmed frauds out of {total_txns:,} transactions (**{fraud_rate:.2f}%**), representing **Rs. {fraud_exp:,.2f}** in gross exposure.\n"
            f"- **Highest-Risk Channel:** **{top_chan}** leads with a **{top_chan_rate:.2f}%** fraud rate in the current filter.\n"
            f"- **Highest-Risk Merchant Category:** **{top_mcc}** records a **{top_mcc_rate:.2f}%** fraud rate.\n"
            f"- **Midnight Velocity Anomaly:** Transactions during `00:00–04:59` exhibit a **{mid_rate:.2f}%** fraud rate versus **{day_rate:.2f}%** during daytime hours.\n"
            f"- **Active Rule Simulator Performance:** Catches **{sim_metrics['Recall %']:.2f}%** of fraud (**{sim_metrics['Precision %']:.2f}%** precision), preventing **Rs. {sim_metrics['Prevented Exposure (INR)']:,.2f}** in losses."
        )

        col_q1, col_q2 = st.columns(2)
        with col_q1:
            st.markdown("**Data Cleaning & Quarantine Log (`reports/data_quality_log.csv`)**")
            st.dataframe(dq_log, use_container_width=True, hide_index=True)
        with col_q2:
            st.markdown("**Quarantined Anomaly Records (`QUARANTINE_TRANSACTIONS`)**")
            st.dataframe(quar.head(100), use_container_width=True, hide_index=True)


if __name__ == "__main__":
    main()
