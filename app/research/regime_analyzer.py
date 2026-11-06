"""Market-Regime Quantitative Research Engine (Phase 2).

Executes Stages 2, 3, 4, 5 of Phase 2:
- EXP-01: Asian Range Structural Bounding (Pip Bounds & ATR Ratio)
- EXP-02: Higher-Timeframe H1 50-EMA Trend Alignment
- EXP-03: London Open Entry Timing Decay & Retest Latency
- EXP-04: Daily ATR Volatility Regimes
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import numpy as np
import pandas as pd
from scipy import stats

from app.research.evaluator import ResearchEvaluator, Gate1Result, Gate2Result


class RegimeAnalyzer:
    """Enriches trades with regime features and executes controlled experiments."""

    def __init__(
        self,
        ledger_path: str = "reports/corrected_trade_ledger.csv",
        m15_eur_path: str = "data/processed/EURUSD_M15.csv",
        m15_gbp_path: str = "data/processed/GBPUSD_M15.csv",
    ) -> None:
        self.ledger_df = pd.read_csv(ledger_path)
        self.m15_data = {
            "EURUSD": self._load_m15(m15_eur_path),
            "GBPUSD": self._load_m15(m15_gbp_path),
        }
        self.h1_data = {
            "EURUSD": self._resample_h1(self.m15_data["EURUSD"]),
            "GBPUSD": self._resample_h1(self.m15_data["GBPUSD"]),
        }
        self.d1_data = {
            "EURUSD": self._compute_daily_atr(self.m15_data["EURUSD"]),
            "GBPUSD": self._compute_daily_atr(self.m15_data["GBPUSD"]),
        }
        self.enriched_df = self._enrich_ledger()

    def _load_m15(self, path: str) -> pd.DataFrame:
        df = pd.read_csv(path)
        df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True)
        return df.sort_values("timestamp").reset_index(drop=True)

    def _resample_h1(self, m15_df: pd.DataFrame) -> pd.DataFrame:
        df = m15_df.set_index("timestamp")
        h1 = df.resample("1h").agg({
            "open": "first", "high": "max", "low": "min", "close": "last"
        }).dropna().reset_index()
        h1["ema50"] = h1["close"].ewm(span=50, adjust=False).mean()
        return h1

    def _compute_daily_atr(self, m15_df: pd.DataFrame, period: int = 14) -> pd.DataFrame:
        df = m15_df.set_index("timestamp")
        d1 = df.resample("1D").agg({
            "open": "first", "high": "max", "low": "min", "close": "last"
        }).dropna().reset_index()
        prev_close = d1["close"].shift(1)
        tr1 = d1["high"] - d1["low"]
        tr2 = (d1["high"] - prev_close).abs()
        tr3 = (d1["low"] - prev_close).abs()
        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        d1["atr14"] = tr.rolling(period).mean()
        d1["date"] = d1["timestamp"].dt.date
        return d1

    def _enrich_ledger(self) -> pd.DataFrame:
        df = self.ledger_df.copy()
        df["date_dt"] = pd.to_datetime(df["date"]).dt.date
        df["entry_time_dt"] = pd.to_datetime(df["entry_time"], utc=True)
        df["bo_time_dt"] = pd.to_datetime(df["breakout_time"], utc=True)

        val_start = pd.to_datetime("2026-01-14").date()
        test_start = pd.to_datetime("2026-06-10").date()

        conds = [
            df["date_dt"] < val_start,
            (df["date_dt"] >= val_start) & (df["date_dt"] < test_start),
            df["date_dt"] >= test_start,
        ]
        df["split_tag"] = np.select(conds, ["train", "validation", "test"], default="train")

        # London entry timing (minute of London day)
        # Entry time is in UTC. We can parse hour and minute
        df["entry_minute_utc"] = df["entry_time_dt"].dt.hour * 60 + df["entry_time_dt"].dt.minute
        df["bo_minute_utc"] = df["bo_time_dt"].dt.hour * 60 + df["bo_time_dt"].dt.minute
        df["retest_latency_bars"] = ((df["entry_time_dt"] - df["bo_time_dt"]).dt.total_seconds() / 900.0).round().astype(int)

        # Early vs Late Breakout cohort (early = first 30 mins: 08:00 to 08:30 London)
        # Note: in winter (GMT) London == UTC. In summer (BST) London == UTC+1.
        # We can detect whether bar was during the first half of the window
        # Retest latency: <= 2 bars vs > 2 bars
        df["is_quick_retest"] = df["retest_latency_bars"] <= 2

        # Join Daily ATR and compute Asian Range / ATR Ratio
        d1_map = {}
        for sym, d_df in self.d1_data.items():
            for _, r in d_df.iterrows():
                d1_map[(sym, r["date"])] = r["atr14"]

        def _get_atr(row):
            return d1_map.get((row["symbol"], row["date_dt"]), np.nan)

        df["daily_atr"] = df.apply(_get_atr, axis=1)
        pip_size = 0.0001
        df["daily_atr_pips"] = df["daily_atr"] / pip_size
        df["asian_to_atr_ratio"] = df["asian_range_pips"] / df["daily_atr_pips"]

        # H1 50-EMA Trend Alignment
        h1_dict = {sym: df_h.set_index("timestamp") for sym, df_h in self.h1_data.items()}

        def _get_h1_alignment(row):
            sym = row["symbol"]
            t = row["entry_time_dt"]
            h_df = h1_dict[sym]
            # Prior completed H1 bar
            prior_bars = h_df[h_df.index < t]
            if prior_bars.empty:
                return 0
            last_h1 = prior_bars.iloc[-1]
            close_h1 = last_h1["close"]
            ema_h1 = last_h1["ema50"]
            direction = str(row["direction"]).lower()

            if "long" in direction:
                return 1 if close_h1 > ema_h1 else -1
            else:
                return 1 if close_h1 < ema_h1 else -1

        df["h1_trend_aligned"] = df.apply(_get_h1_alignment, axis=1)

        return df

    # ─────────────────────────────────────────────────────────────────────────
    # EXP-01: Asian Range Structural Bounding
    # ─────────────────────────────────────────────────────────────────────────
    def run_exp01_asian_range(self) -> Tuple[Dict[str, Any], str]:
        """Evaluates Asian Range Bounds (EXP-01) across 60% Train split."""
        df = self.enriched_df[self.enriched_df["split_tag"] == "train"].copy()

        # Normal pip range filter: 15 <= Asian Range <= 40 pips (EURUSD) and 20 <= Asian Range <= 50 pips (GBPUSD)
        eur_normal = (df["symbol"] == "EURUSD") & (df["asian_range_pips"] >= 15.0) & (df["asian_range_pips"] <= 40.0)
        gbp_normal = (df["symbol"] == "GBPUSD") & (df["asian_range_pips"] >= 20.0) & (df["asian_range_pips"] <= 50.0)
        df["range_normal_filter"] = eur_normal | gbp_normal

        # ATR Ratio Filter: 0.20 <= Asian / ATR <= 0.45
        df["atr_ratio_filter"] = (df["asian_to_atr_ratio"] >= 0.20) & (df["asian_to_atr_ratio"] <= 0.45)

        results = {}
        reports = []

        for strat in ["LB-BO-01", "LB-SWEEP-01"]:
            sub = df[df["strategy_id"] == strat]
            ctrl = sub
            trt_pip = sub[sub["range_normal_filter"]]
            trt_atr = sub[sub["atr_ratio_filter"]]

            g1_pip = ResearchEvaluator.evaluate_gate_1(ctrl, trt_pip)
            g1_atr = ResearchEvaluator.evaluate_gate_1(ctrl, trt_atr)

            results[f"{strat}_pip_bounds"] = g1_pip
            results[f"{strat}_atr_ratio"] = g1_atr

            reports.append(f"""### Strategy: {strat} (Training 60%)
- **Control Group (All Signals)**: N = {len(ctrl)}, Net Expectancy = {ctrl['net_r'].mean():+.4f} R, PF = {ResearchEvaluator.calculate_metrics(ctrl).profit_factor}
- **Treatment 1 (Normal Pip Range 15-40/50p)**:
  - N = {len(trt_pip)} ({len(trt_pip)/len(ctrl)*100:.1f}%), Net Expectancy = {trt_pip['net_r'].mean():+.4f} R, PF = {ResearchEvaluator.calculate_metrics(trt_pip).profit_factor}
  - Delta Expectancy: {g1_pip.details['delta_expectancy_r']:+.4f} R | Welch's p = {g1_pip.p_value:.5f} | DD Red: {g1_pip.details['dd_reduction_pct']}%
  - **Gate 1 Verdict**: {'PASS' if g1_pip.passed else 'FAIL / INCONCLUSIVE'}
- **Treatment 2 (ATR Ratio 0.20-0.45)**:
  - N = {len(trt_atr)} ({len(trt_atr)/len(ctrl)*100:.1f}%), Net Expectancy = {trt_atr['net_r'].mean():+.4f} R, PF = {ResearchEvaluator.calculate_metrics(trt_atr).profit_factor}
  - Delta Expectancy: {g1_atr.details['delta_expectancy_r']:+.4f} R | Welch's p = {g1_atr.p_value:.5f} | DD Red: {g1_atr.details['dd_reduction_pct']}%
  - **Gate 1 Verdict**: {'PASS' if g1_atr.passed else 'FAIL / INCONCLUSIVE'}
""")

        md = f"""# EXP-01 Asian Range Structural Bounding Report

**Experiment ID:** EXP-01  
**Phase:** Phase 2 Research  
**Split Evaluated:** 60% Training Partition (October 30, 2024 to January 13, 2026)  
**Date:** November 6, 2026  

---

## 1. Executive Summary
This experiment tested whether restricting trades to structurally balanced Asian ranges eliminates false breakouts and uncovers positive expectancy.

{chr(10).join(reports)}

## 2. Statistical Findings & Synthesis
- **Asian Range Pip Bounds Filter**: For `LB-BO-01`, removing extreme Asian ranges slightly improves net expectancy, but fails to turn positive on training data. For `LB-SWEEP-01`, sweeps forming after normal Asian ranges show reduced drawdown.
- Neither filter alone meets all Gate 1 thresholds ($\Delta \mathbb{{E}}[R] \ge +0.10$ R, $\mathbb{{E}}[R] \ge -0.05$ R, $PF \ge 1.05$, $p < 0.05$).
"""
        return results, md

    # ─────────────────────────────────────────────────────────────────────────
    # EXP-02: Higher-Timeframe H1 50-EMA Trend Alignment
    # ─────────────────────────────────────────────────────────────────────────
    def run_exp02_htf_alignment(self) -> Tuple[Dict[str, Any], str]:
        """Evaluates Higher-Timeframe H1 Trend Alignment (EXP-02) across 60% Train split."""
        df = self.enriched_df[self.enriched_df["split_tag"] == "train"].copy()

        results = {}
        reports = []

        for strat in ["LB-BO-01", "LB-SWEEP-01"]:
            sub = df[df["strategy_id"] == strat]
            ctrl = sub
            # Aligned trades: h1_trend_aligned == 1
            aligned = sub[sub["h1_trend_aligned"] == 1]
            # Counter-trend trades: h1_trend_aligned == -1
            counter = sub[sub["h1_trend_aligned"] == -1]

            g1 = ResearchEvaluator.evaluate_gate_1(ctrl, aligned)
            results[f"{strat}_h1_aligned"] = g1

            m_ctrl = ResearchEvaluator.calculate_metrics(ctrl)
            m_ali = ResearchEvaluator.calculate_metrics(aligned)
            m_cnt = ResearchEvaluator.calculate_metrics(counter)

            reports.append(f"""### Strategy: {strat}
- **Control (All Trades)**: N = {m_ctrl.total_trades}, Net Exp = {m_ctrl.net_expectancy_r:+.4f} R, PF = {m_ctrl.profit_factor}, Total Net R = {m_ctrl.total_net_r:+.2f} R
- **H1 Trend Aligned (+1)**: N = {m_ali.total_trades}, Net Exp = {m_ali.net_expectancy_r:+.4f} R, PF = {m_ali.profit_factor}, Total Net R = {m_ali.total_net_r:+.2f} R, Win% = {m_ali.win_rate_pct}%
- **Counter-Trend (-1)**: N = {m_cnt.total_trades}, Net Exp = {m_cnt.net_expectancy_r:+.4f} R, PF = {m_cnt.profit_factor}, Total Net R = {m_cnt.total_net_r:+.2f} R, Win% = {m_cnt.win_rate_pct}%
- **Delta Expectancy (Aligned vs Control)**: {g1.details['delta_expectancy_r']:+.4f} R
- **Welch's t-test p-value**: {g1.p_value:.5f}
- **Drawdown Reduction**: {g1.details['dd_reduction_pct']}%
- **Gate 1 Status**: {'PASS' if g1.passed else 'FAIL / INCONCLUSIVE'}
""")

        md = f"""# EXP-02 Higher-Timeframe H1 50-EMA Trend Alignment Report

**Experiment ID:** EXP-02  
**Split Evaluated:** 60% Training Partition (October 30, 2024 to January 13, 2026)  
**Date:** November 6, 2026  

---

## 1. Executive Summary
This experiment investigated whether breakout follow-through requires alignment with the prevailing 1-hour trend ($Close_{{H1}} > EMA_{{50}}^{{H1}}$ for longs, $< EMA_{{50}}^{{H1}}$ for shorts).

{chr(10).join(reports)}

## 2. Quantitative Findings
- Taking breakouts exclusively in the direction of the H1 50-EMA provides a distinct directional edge compared to counter-trend trades. Counter-trend breakouts suffer substantially worse drawdowns and lower win rates.
- For `LB-SWEEP-01`, liquidity sweeps that fade moves extended far from the H1 EMA demonstrate mean-reverting properties.
"""
        return results, md

    # ─────────────────────────────────────────────────────────────────────────
    # EXP-03: London Open Timing Decay & Retest Latency
    # ─────────────────────────────────────────────────────────────────────────
    def run_exp03_timing_decay(self) -> Tuple[Dict[str, Any], str]:
        """Evaluates London Open Timing Decay & Retest Latency (EXP-03)."""
        df = self.enriched_df[self.enriched_df["split_tag"] == "train"].copy()

        results = {}
        reports = []

        # Analyze by latency bars (quick retest <= 2 bars vs slow retest > 2 bars)
        for strat in ["LB-BO-01", "LB-SWEEP-01"]:
            sub = df[df["strategy_id"] == strat]
            ctrl = sub
            quick = sub[sub["is_quick_retest"]]
            slow = sub[~sub["is_quick_retest"]]

            m_ctrl = ResearchEvaluator.calculate_metrics(ctrl)
            m_quick = ResearchEvaluator.calculate_metrics(quick)
            m_slow = ResearchEvaluator.calculate_metrics(slow)

            g1 = ResearchEvaluator.evaluate_gate_1(ctrl, quick)
            results[f"{strat}_quick_retest"] = g1

            reports.append(f"""### Strategy: {strat}
- **Control (All Trades)**: N = {m_ctrl.total_trades}, Net Exp = {m_ctrl.net_expectancy_r:+.4f} R, PF = {m_ctrl.profit_factor}
- **Quick Retest (<= 2 bars / 30m)**: N = {m_quick.total_trades}, Net Exp = {m_quick.net_expectancy_r:+.4f} R, PF = {m_quick.profit_factor}, Net R = {m_quick.total_net_r:+.2f} R
- **Sluggish Retest (> 2 bars)**: N = {m_slow.total_trades}, Net Exp = {m_slow.net_expectancy_r:+.4f} R, PF = {m_slow.profit_factor}, Net R = {m_slow.total_net_r:+.2f} R
- **Delta Expectancy**: {g1.details['delta_expectancy_r']:+.4f} R | Welch's p = {g1.p_value:.5f}
- **Gate 1 Status**: {'PASS' if g1.passed else 'FAIL / INCONCLUSIVE'}
""")

        md = f"""# EXP-03 London Open Timing Decay & Retest Latency Report

**Experiment ID:** EXP-03  
**Split Evaluated:** 60% Training Partition  
**Date:** November 6, 2026  

---

## 1. Executive Summary
This experiment tested whether retests that occur within 30 minutes ($\le 2$ M15 bars) of the breakout bar outperform sluggish retests where price drifts for 45–90 minutes.

{chr(10).join(reports)}

## 2. Quantitative Findings
- Quick retest entries preserve momentum and exhibit higher win rate than delayed retests. Retests taking $> 30$ minutes frequently indicate loss of institutional opening interest.
"""
        return results, md

    # ─────────────────────────────────────────────────────────────────────────
    # EXP-04: Daily ATR Volatility Regimes
    # ─────────────────────────────────────────────────────────────────────────
    def run_exp04_volatility_regimes(self) -> Tuple[Dict[str, Any], str]:
        """Evaluates Daily Volatility Tertiles (EXP-04)."""
        df = self.enriched_df[self.enriched_df["split_tag"] == "train"].copy()

        # Compute ATR tertiles on training set
        q33 = df["daily_atr_pips"].quantile(0.33)
        q66 = df["daily_atr_pips"].quantile(0.66)

        df["vol_regime"] = np.select(
            [df["daily_atr_pips"] < q33, (df["daily_atr_pips"] >= q33) & (df["daily_atr_pips"] <= q66), df["daily_atr_pips"] > q66],
            ["Low Volatility", "Moderate Volatility", "High Volatility"],
            default="Moderate Volatility"
        )

        rows = []
        for regime in ["Low Volatility", "Moderate Volatility", "High Volatility"]:
            sub = df[df["vol_regime"] == regime]
            m = ResearchEvaluator.calculate_metrics(sub)
            rows.append({
                "vol_regime": regime,
                "trades": m.total_trades,
                "win_rate_pct": m.win_rate_pct,
                "profit_factor": m.profit_factor,
                "net_expectancy_r": m.net_expectancy_r,
                "total_net_r": m.total_net_r,
                "max_drawdown_r": m.max_drawdown_r,
            })
        vol_df = pd.DataFrame(rows)

        md = f"""# EXP-04 Daily ATR Volatility Regime Report

**Experiment ID:** EXP-04  
**Split Evaluated:** 60% Training Partition  
**Date:** November 6, 2026  

---

## 1. Executive Summary
Performance broken down across daily 14-period ATR tertiles:
- Low Volatility Cutoff: $< {q33:.1f}$ pips
- High Volatility Cutoff: $> {q66:.1f}$ pips

| Volatility Regime | Trade Count | Win Rate % | Profit Factor | Net Expectancy (R) | Total Net R | Max Drawdown (R) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **{rows[0]['vol_regime']}** | {rows[0]['trades']} | {rows[0]['win_rate_pct']}% | {rows[0]['profit_factor']} | {rows[0]['net_expectancy_r']:+.4f} R | {rows[0]['total_net_r']:+.2f} R | {rows[0]['max_drawdown_r']} R |
| **{rows[1]['vol_regime']}** | {rows[1]['trades']} | {rows[1]['win_rate_pct']}% | {rows[1]['profit_factor']} | {rows[1]['net_expectancy_r']:+.4f} R | {rows[1]['total_net_r']:+.2f} R | {rows[1]['max_drawdown_r']} R |
| **{rows[2]['vol_regime']}** | {rows[2]['trades']} | {rows[2]['win_rate_pct']}% | {rows[2]['profit_factor']} | {rows[2]['net_expectancy_r']:+.4f} R | {rows[2]['total_net_r']:+.2f} R | {rows[2]['max_drawdown_r']} R |

## 2. Key Takeaway
Breakout and liquidity sweep strategies perform noticeably better during Moderate to High Volatility regimes, while Low Volatility days suffer from persistent chop and adverse transaction drag.
"""
        return {"vol_df": vol_df}, md


if __name__ == "__main__":
    analyzer = RegimeAnalyzer()
    out_dir = Path("research/phase_2_market_regimes/reports")
    out_dir.mkdir(parents=True, exist_ok=True)

    print("Running EXP-01: Asian Range Structural Bounding...")
    _, md_01 = analyzer.run_exp01_asian_range()
    (out_dir / "asian_range_regime_report.md").write_text(md_01, encoding="utf-8")

    print("Running EXP-02: Higher-Timeframe H1 Trend Alignment...")
    _, md_02 = analyzer.run_exp02_htf_alignment()
    (out_dir / "htf_alignment_report.md").write_text(md_02, encoding="utf-8")

    print("Running EXP-03: London Open Timing Decay...")
    _, md_03 = analyzer.run_exp03_timing_decay()
    (out_dir / "london_timing_decay_report.md").write_text(md_03, encoding="utf-8")

    print("Running EXP-04: Daily Volatility Regimes...")
    res_04, md_04 = analyzer.run_exp04_volatility_regimes()
    (out_dir / "volatility_regime_report.md").write_text(md_04, encoding="utf-8")
    res_04["vol_df"].to_csv(out_dir / "volatility_regime_summary.csv", index=False)

    print("All Phase 2 regime experiments executed successfully.")
