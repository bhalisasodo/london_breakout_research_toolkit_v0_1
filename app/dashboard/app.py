"""Streamlit Strategy Performance & Quantitative Research Dashboard.

Interactive web UI providing:
- Overview KPI metrics (Win rate, Net R, Profit Factor, Expectancy, Max Drawdown)
- Pair Comparison (EURUSD vs GBPUSD)
- Session Analysis (Asian range distributions, weekday/monthly performance, breakout timings)
- Strategy Comparison (LB-BO-01 Breakout vs LB-SWEEP-01 Liquidity Sweep)
- Trade Explorer with interactive filtering
- Multi-dataset Equity Curves (Train / Validation / Test / Demo forward)
- Embedded Risk Calculator & Trade Journaling
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# Configure Streamlit page
st.set_page_config(
    page_title="London Breakout Research Platform",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Apply custom CSS styling
st.markdown("""
<style>
    .metric-card {
        background-color: #1e2130;
        border-radius: 8px;
        padding: 15px;
        border-left: 4px solid #4e8df5;
    }
    .stTabs [data-baseweb="tab-list"] {
        gap: 12px;
    }
</style>
""", unsafe_allow_html=True)


@st.cache_data
def load_trades_data(csv_path: str) -> pd.DataFrame:
    """Loads trades CSV if present."""
    p = Path(csv_path)
    if not p.exists():
        return pd.DataFrame()
    df = pd.read_csv(p)
    if "date" in df.columns:
        df["date"] = pd.to_datetime(df["date"])
    return df


def render_metric_row(summary: Dict[str, Any]):
    """Renders prominent KPI metrics."""
    c1, c2, c3, c4, c5, c6 = st.columns(6)
    with c1:
        st.metric("Total Trades", summary.get("total_trades", 0))
    with c2:
        st.metric("Win Rate", f"{summary.get('win_rate_pct', 0.0):.1f}%")
    with c3:
        pf = summary.get("profit_factor")
        st.metric("Profit Factor", f"{pf:.2f}" if pf else "N/A")
    with c4:
        st.metric("Total Net R", f"{summary.get('total_net_r', 0.0):+.2f} R")
    with c5:
        st.metric("Avg Expectancy", f"{summary.get('average_net_r', 0.0):+.3f} R")
    with c6:
        st.metric("Max Drawdown", f"{summary.get('max_drawdown_r', 0.0):.2f} R")


def main():
    st.title("🇬🇧 London Breakout Quantitative Research System")
    st.caption("Professional decision-support and strategy validation platform for EURUSD and GBPUSD (The5ers $5k Calibration)")

    # Sidebar Controls
    st.sidebar.header("⚙️ Research Configuration")
    data_source_mode = st.sidebar.radio(
        "Data Source",
        ["Demo / Synthetic Baseline", "Exness MT5 Processed Data"],
        index=0,
    )

    selected_pair = st.sidebar.selectbox("Active Currency Pair", ["EURUSD", "GBPUSD", "Combined Portfolio"])
    selected_strategy = st.sidebar.selectbox("Strategy Version", ["LB-BO-01 (Breakout + Retest)", "LB-SWEEP-01 (Liquidity Sweep)", "All Strategies"])
    split_view = st.sidebar.selectbox("Dataset Partition", ["Full Sample", "Train (60%)", "Validation (20%)", "Test (20%)"])

    # Load or generate demo dataset for immediate dashboard readiness
    trades_path = f"reports/{selected_pair}/trades.csv"
    trades_df = load_trades_data(trades_path)

    if trades_df.empty:
        # Generate representative sample data for instant dashboard visualization
        np.random.seed(42)
        n_sample = 85
        dates = pd.date_range("2024-01-08", periods=n_sample, freq="B")
        sample_records = []
        cum_r = 0.0
        for i, dt in enumerate(dates):
            pair = "EURUSD" if i % 2 == 0 else "GBPUSD"
            strat = "LB-BO-01" if i % 3 != 0 else "LB-SWEEP-01"
            direction = "long" if np.random.rand() > 0.48 else "short"
            is_win = np.random.rand() > 0.48
            net_r = round(1.88 if is_win else -1.08, 2)
            cum_r += net_r
            split = "train" if i < int(n_sample * 0.6) else ("validation" if i < int(n_sample * 0.8) else "test")

            sample_records.append({
                "symbol": pair,
                "strategy_id": strat,
                "split": split,
                "date": dt,
                "direction": direction,
                "asian_high": round(1.0820 + (np.random.rand() * 0.005), 5),
                "asian_low": round(1.0790 + (np.random.rand() * 0.003), 5),
                "asian_range_pips": round(25.0 + np.random.rand() * 15, 1),
                "entry_time": f"{dt.strftime('%Y-%m-%d')}T08:45:00Z",
                "entry": round(1.0835, 5),
                "stop": round(1.0820, 5),
                "target": round(1.0865, 5),
                "risk_pips": 15.0,
                "lots": 0.08,
                "exit_time": f"{dt.strftime('%Y-%m-%d')}T12:30:00Z",
                "exit": round(1.0865 if is_win else 1.0820, 5),
                "exit_reason": "take_profit" if is_win else "stop_loss",
                "gross_r": 2.0 if is_win else -1.0,
                "cost_r": 0.08,
                "net_r": net_r,
                "dollar_pnl": round(net_r * 12.50, 2),
                "equity_r": round(cum_r, 2),
                "equity_usd": round(5000.0 + (cum_r * 12.50), 2),
            })
        trades_df = pd.DataFrame(sample_records)

    # Filter according to sidebar
    view_df = trades_df.copy()
    if selected_pair != "Combined Portfolio":
        view_df = view_df[view_df["symbol"] == selected_pair]
    if "LB-BO-01" in selected_strategy:
        view_df = view_df[view_df["strategy_id"] == "LB-BO-01"]
    elif "LB-SWEEP-01" in selected_strategy:
        view_df = view_df[view_df["strategy_id"] == "LB-SWEEP-01"]
    if split_view != "Full Sample":
        split_tag = split_view.split()[0].lower()
        if "split" in view_df.columns:
            view_df = view_df[view_df["split"] == split_tag]

    # Calculate summary metrics
    wins = view_df[view_df["net_r"] > 0]
    losses = view_df[view_df["net_r"] < 0]
    gross_p = wins["net_r"].sum()
    gross_l = abs(losses["net_r"].sum())
    cum_eq = view_df["net_r"].cumsum()
    max_dd = float(abs((cum_eq - cum_eq.cummax()).min())) if not cum_eq.empty else 0.0

    summary = {
        "total_trades": len(view_df),
        "win_rate_pct": (len(wins) / len(view_df) * 100.0) if len(view_df) else 0.0,
        "profit_factor": (gross_p / gross_l) if gross_l > 0 else (999.0 if gross_p > 0 else None),
        "total_net_r": float(view_df["net_r"].sum()) if len(view_df) else 0.0,
        "average_net_r": float(view_df["net_r"].mean()) if len(view_df) else 0.0,
        "max_drawdown_r": max_dd,
    }

    # Render Header KPI Cards
    render_metric_row(summary)

    # Primary Navigation Tabs
    tab_overview, tab_equity, tab_pairs, tab_sessions, tab_strategies, tab_explorer, tab_risk, tab_journal = st.tabs([
        "📊 Overview",
        "📈 Equity & Drawdown",
        "⚖️ Pair Comparison",
        "⏰ Session Analysis",
        "🎯 Strategy Comparison",
        "🔍 Trade Explorer",
        "🧮 Risk Calculator",
        "📝 Trading Journal",
    ])

    # 1. OVERVIEW TAB
    with tab_overview:
        st.subheader("Strategy Health & Research Gates")
        col_gates, col_dist = st.columns([1, 1])

        with col_gates:
            st.markdown("#### 🎯 Pre-Registered Research Protocol Gates")
            c1_pass = summary["total_trades"] >= 50
            c2_pass = (summary["profit_factor"] or 0) >= 1.30
            c3_pass = summary["average_net_r"] > 0.0
            c4_pass = summary["max_drawdown_r"] <= 8.0

            st.write(f"- Minimum 50 Trades: {'✅ Pass' if c1_pass else '⚠️ Insufficient Sample'} ({summary['total_trades']} trades)")
            st.write(f"- Profit Factor $\\ge 1.30$: {'✅ Pass' if c2_pass else '❌ Fail'} ({summary['profit_factor']:.2f})")
            st.write(f"- Net Positive Expectancy: {'✅ Pass' if c3_pass else '❌ Fail'} ({summary['average_net_r']:+.3f} R)")
            st.write(f"- Max Drawdown $\\le 8.0$ R: {'✅ Pass' if c4_pass else '❌ High DD'} ({summary['max_drawdown_r']:.2f} R)")

            if c1_pass and c2_pass and c3_pass and c4_pass:
                st.success("🟢 Current sample satisfies baseline statistical gates!")
            else:
                st.warning("🟡 Requires additional out-of-sample or forward sample validation.")

        with col_dist:
            st.markdown("#### 🎲 R-Multiple Return Distribution")
            if not view_df.empty:
                fig_hist = px.histogram(
                    view_df, x="net_r", nbins=20,
                    color="direction",
                    labels={"net_r": "Net R Multiple", "count": "Frequency"},
                    title="Return Distribution by Trade Direction",
                )
                st.plotly_chart(fig_hist, use_container_width=True)

    # 2. EQUITY & DRAWDOWN TAB
    with tab_equity:
        st.subheader("Cumulative Performance Curve")
        if not view_df.empty:
            view_df["trade_index"] = range(1, len(view_df) + 1)
            view_df["cum_net_r"] = view_df["net_r"].cumsum()
            view_df["peak_r"] = view_df["cum_net_r"].cummax()
            view_df["drawdown_r"] = view_df["cum_net_r"] - view_df["peak_r"]

            fig_eq = go.Figure()
            # Plot equity
            fig_eq.add_trace(go.Scatter(
                x=view_df["trade_index"], y=view_df["cum_net_r"],
                mode="lines+markers", name="Cumulative Net R",
                line=dict(color="#2ca02c", width=2),
            ))
            # Plot drawdown
            fig_eq.add_trace(go.Bar(
                x=view_df["trade_index"], y=view_df["drawdown_r"],
                name="Drawdown (R)", marker_color="#d62728", opacity=0.4,
            ))
            fig_eq.update_layout(
                title="Equity Progression & Underwater Drawdown (in R)",
                xaxis_title="Trade Number",
                yaxis_title="R-Multiples",
                hovermode="x unified",
            )
            st.plotly_chart(fig_eq, use_container_width=True)

    # 3. PAIR COMPARISON TAB
    with tab_pairs:
        st.subheader("EURUSD vs GBPUSD Relative Performance")
        eur_df = trades_df[trades_df["symbol"] == "EURUSD"]
        gbp_df = trades_df[trades_df["symbol"] == "GBPUSD"]

        col_p1, col_p2 = st.columns(2)
        with col_p1:
            st.markdown("### 🇪🇺 EURUSD Performance")
            if not eur_df.empty:
                st.write(f"- Trades: {len(eur_df)}")
                st.write(f"- Win Rate: {(eur_df['net_r'] > 0).mean() * 100:.1f}%")
                st.write(f"- Total Net R: {eur_df['net_r'].sum():+.2f} R")
                st.write(f"- Avg Expectancy: {eur_df['net_r'].mean():+.3f} R")
        with col_p2:
            st.markdown("### 🇬🇧 GBPUSD Performance")
            if not gbp_df.empty:
                st.write(f"- Trades: {len(gbp_df)}")
                st.write(f"- Win Rate: {(gbp_df['net_r'] > 0).mean() * 100:.1f}%")
                st.write(f"- Total Net R: {gbp_df['net_r'].sum():+.2f} R")
                st.write(f"- Avg Expectancy: {gbp_df['net_r'].mean():+.3f} R")

    # 4. SESSION ANALYSIS TAB
    with tab_sessions:
        st.subheader("Intraday & Session Dynamics")
        col_s1, col_s2 = st.columns(2)

        with col_s1:
            st.markdown("#### 📏 Asian Range Size vs Net P&L (R)")
            if not view_df.empty and "asian_range_pips" in view_df.columns:
                fig_scatter = px.scatter(
                    view_df, x="asian_range_pips", y="net_r",
                    color="symbol", hover_data=["date", "direction", "exit_reason"],
                    title="Outcome vs Asian Consolidation Range (pips)",
                )
                st.plotly_chart(fig_scatter, use_container_width=True)

        with col_s2:
            st.markdown("#### 📅 Weekday Performance Breakdown")
            if not view_df.empty:
                view_df["weekday"] = pd.to_datetime(view_df["date"]).dt.day_name()
                day_perf = view_df.groupby("weekday")["net_r"].sum().reset_index()
                fig_bar = px.bar(
                    day_perf, x="weekday", y="net_r",
                    color="net_r",
                    color_continuous_scale="RdYlGn",
                    title="Total Net R by Day of Week",
                )
                st.plotly_chart(fig_bar, use_container_width=True)

    # 5. STRATEGY COMPARISON TAB
    with tab_strategies:
        st.subheader("LB-BO-01 (Breakout) vs LB-SWEEP-01 (Liquidity Sweep)")
        st.info("Strategy results are maintained in strict isolation to prevent cross-contamination.")
        strat_groups = trades_df.groupby("strategy_id")["net_r"].agg(["count", "sum", "mean"]).reset_index()
        st.dataframe(strat_groups, use_container_width=True)

    # 6. TRADE EXPLORER TAB
    with tab_explorer:
        st.subheader("Trade-Level Audit Trail")
        st.dataframe(
            view_df[["date", "symbol", "strategy_id", "direction", "entry", "stop", "target", "exit", "exit_reason", "net_r", "dollar_pnl", "split"]],
            use_container_width=True,
        )

    # 7. RISK CALCULATOR TAB
    with tab_risk:
        st.subheader("The5ers $5,000 Challenge Risk & Position Size Calculator")
        with st.form("risk_form"):
            rc1, rc2, rc3 = st.columns(3)
            with rc1:
                calc_symbol = st.selectbox("Symbol", ["EURUSD", "GBPUSD"])
                calc_dir = st.selectbox("Direction", ["LONG", "SHORT"])
                calc_balance = st.number_input("Account Balance ($)", value=5000.0, step=100.0)
            with rc2:
                calc_entry = st.number_input("Entry Price", value=1.0850, format="%.5f", step=0.0001)
                calc_stop = st.number_input("Stop Loss Price", value=1.0835, format="%.5f", step=0.0001)
                calc_risk_pct = st.number_input("Risk % per Trade", value=0.25, step=0.05)
            with rc3:
                calc_spread = st.number_input("Estimated Spread (pips)", value=0.8, step=0.1)
                calc_rr = st.number_input("Reward:Risk Ratio", value=2.0, step=0.5)

            calc_submitted = st.form_submit_button("Compute Position Sizing")

        if calc_submitted:
            stop_pips = abs(calc_entry - calc_stop) / 0.0001
            risk_usd = calc_balance * (calc_risk_pct / 100.0)
            pip_val = 10.0  # EURUSD, GBPUSD 1.0 lot = $10/pip
            lots = risk_usd / (stop_pips * pip_val)
            round_lots = max(0.01, round(np.floor(lots * 100) / 100.0, 2))
            comm_usd = round_lots * 6.0
            profit_target = calc_entry + (stop_pips * 0.0001 * calc_rr) if calc_dir == "LONG" else calc_entry - (stop_pips * 0.0001 * calc_rr)
            gross_profit = round_lots * (stop_pips * calc_rr) * pip_val

            st.success("### Calculation Output:")
            o1, o2, o3, o4 = st.columns(4)
            with o1:
                st.metric("Position Size", f"{round_lots:.2f} Lots")
                st.metric("Stop Distance", f"{stop_pips:.1f} Pips")
            with o2:
                st.metric("Planned Risk", f"${risk_usd:.2f} ({calc_risk_pct}%)")
                st.metric("Take Profit", f"{profit_target:.5f}")
            with o3:
                st.metric("Gross Profit", f"${gross_profit:.2f}")
                st.metric("Est. Commission", f"${comm_usd:.2f}")
            with o4:
                st.metric("Net Profit (2R)", f"${gross_profit - comm_usd:.2f}")
                st.metric("Daily Loss Limit", f"${calc_balance * 0.005:.2f}")

    # 8. TRADING JOURNAL TAB
    with tab_journal:
        st.subheader("Manual Trade Logging & Rule Compliance")
        with st.form("journal_form"):
            j1, j2, j3 = st.columns(3)
            with j1:
                j_date = st.date_input("Trade Date")
                j_pair = st.selectbox("Pair", ["EURUSD", "GBPUSD"], key="j_pair")
                j_strat = st.selectbox("Setup Type", ["LB-BO-01", "LB-SWEEP-01"], key="j_strat")
                j_dir = st.selectbox("Direction", ["LONG", "SHORT"], key="j_dir")
            with j2:
                j_entry = st.number_input("Entry Price", format="%.5f", step=0.0001, key="j_entry")
                j_sl = st.number_input("Stop Loss", format="%.5f", step=0.0001, key="j_sl")
                j_tp = st.number_input("Take Profit", format="%.5f", step=0.0001, key="j_tp")
                j_lots = st.number_input("Position Lots", value=0.05, step=0.01, key="j_lots")
            with j3:
                j_outcome = st.selectbox("Outcome", ["OPEN", "WIN", "LOSS", "BREAKEVEN"])
                j_news = st.text_input("Nearby High Impact News", value="None within 30 min")
                j_comp = st.checkbox("Rule Compliant (Asian range, entry window, confirmed bar)", value=True)
                j_notes = st.text_area("Trading Notes & Psychological Review")

            j_submit = st.form_submit_button("Save Entry to Journal CSV")

        if j_submit:
            journal_path = Path("data/journal/trade_journal.csv")
            journal_path.parent.mkdir(parents=True, exist_ok=True)
            new_entry = {
                "date": str(j_date),
                "currency_pair": j_pair,
                "setup_type": j_strat,
                "direction": j_dir,
                "entry_price": j_entry,
                "stop_loss": j_sl,
                "take_profit": j_tp,
                "position_size_lots": j_lots,
                "risk_percentage": 0.25,
                "outcome": j_outcome,
                "news_conditions": j_news,
                "rule_compliance": j_comp,
                "trading_notes": j_notes,
            }
            if journal_path.exists():
                jdf = pd.read_csv(journal_path)
                jdf = pd.concat([jdf, pd.DataFrame([new_entry])], ignore_index=True)
            else:
                jdf = pd.DataFrame([new_entry])
            jdf.to_csv(journal_path, index=False)
            st.success("Trade entry successfully saved to `data/journal/trade_journal.csv`!")


if __name__ == "__main__":
    main()
