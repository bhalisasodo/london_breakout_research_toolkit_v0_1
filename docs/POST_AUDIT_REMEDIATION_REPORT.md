# Post-Audit Remediation Report: London Breakout Research Platform

**Status:** Completed & Reconciled  
**Version:** v0.3.0  
**Date:** November 6, 2026  
**Auditor / Engineer:** Quantitative Research Engineering  

---

## 1. Executive Summary

Following the Independent Quantitative Audit (which catalogued issues AUD-01 through AUD-06), this remediation program resolved all outstanding engine defects, extended data acquisition limits, implemented mathematically rigorous state invalidation, enforced holding time boundaries, verified adverse stop gap modeling, and recalculated baseline metrics.

No parameters have been tuned, no indicators added, and no live execution enabled. All findings are empirically verified against Exness MT5 data and recorded in versioned artifacts.

---

## 2. Remediated Tasks & Engineering Findings

### Task 1: M5 Historical Data Coverage (AUD-02)
- **Target**: 24 months / 150,000 M5 bars per pair (EURUSD and GBPUSD).
- **Execution**: Queried Exness MT5 terminal with multi-chunk pagination (`copy_rates_from_pos`).
- **Terminal Limitation Discovered**: The Exness-MT5Trial9 terminal (Build 6295) caps server history per request and truncates M5 depth to ~100,000 bars (~16 months: July 2, 2025 to November 4, 2026). Earlier dates return empty / 1-bar chunks from `copy_rates_range`.
- **Integrity Rule**: In accordance with the zero-fabrication protocol, missing historical bars were **not fabricated**.
- **Delivered**: `data/processed/EURUSD_M5.csv` (100,000 bars) and `data/processed/GBPUSD_M5.csv` (100,000 bars).
- **Documentation**: Fully catalogued in `reports/m5_coverage_report.csv` with alternative third-party data providers noted (Dukascopy, Darwinex, or paid TradingView CSV export).

### Task 2: Breakout State Invalidation (AUD-04)
- **Defect**: When an M15 candle closed beyond the Asian range, subsequent candles could plunge through the entire Asian session without invalidating the breakout state. If price subsequently retraced before 10:00 London, an erroneous trade signal fired.
- **Remediation**: Designed and implemented a strict five-stage breakout lifecycle:
  1. `NONE` (0): No confirmed breakout yet this session.
  2. `CONFIRMED` (1): Candle close beyond Asian boundary with body/range ratio $\ge 0.55$.
  3. `RETEST_ELIGIBLE` (2): Next candle evaluated strictly for retest touch and close.
  4. `INVALIDATED` (3): Transitioned immediately if:
     - Long: $Close < Asian\ High$ OR $Close < Asian\ Low - buffer$.
     - Short: $Close > Asian\ Low$ OR $Close > Asian\ High + buffer$.
  5. `SESSION_EXPIRED` (4): Entry window closes (10:00 London) with no fill.
- **Recovery Rule**: From `INVALIDATED`, a fresh qualified breakout candle before 10:00 can re-confirm (`CONFIRMED`).
- **Parity**: Implemented equivalently in `app/strategies/breakout_retest.py` (`BreakoutState`) and `tradingview/LondonBreakoutResearch_v6.pine` (`boState`).
- **Tests**: Covered by 5 dedicated regression tests in `tests/test_post_audit_remediation.py`.

### Task 3: Maximum Holding Period Enforcement (AUD-05)
- **Defect**: Strategy configuration included `max_holding_hours: 8.0`, but the backtesting engine relied exclusively on the 16:00 London intraday cutoff.
- **Remediation**: Implemented timestamp-based elapsed time calculation in `app/backtesting/engine.py`.
- **Precedence Rule**:
  - If `elapsed_hours >= max_holding_hours`, position exits immediately at bar close with `exit_reason = "max_holding_period"`.
  - If 16:00 London cutoff is reached first, position exits with `exit_reason = "time_exit_1600"`.
- **Tests**: Covered by 3 regression tests in `tests/test_post_audit_remediation.py`.

### Task 4: Stop-Loss Gap Execution (AUD-03)
- **Defect**: Bars opening beyond nominal stop loss were filled at the stop price rather than the market open price.
- **Remediation**: Clamped fills to `min(open_p, stop)` for long positions and `max(open_p, stop)` for short positions in `app/backtesting/engine.py`.
- **Verification**: Verified spread/commission calculations and adverse slippage under gapping market openings.
- **Tests**: Covered by 3 regression tests in `tests/test_post_audit_remediation.py` and `tests/test_audit_regressions.py`.

---

## 3. Statistical Baseline Reconciliation

Comparing baseline performance before and after defect remediation:

| Symbol & Strategy | Split | Pre-Audit Shifted (v0.2.0) | True UTC Audit (v0.2.5) | Post-Remediation (v0.3.0) | Total Trades | Win % | Net R | Profit Factor | Max DD (R) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **EURUSD LB-BO-01** | Train | 69 trades \| -60.25 R | 72 trades \| -12.17 R | **64 trades** | 64 | 40.62% | -10.12 R | 0.805 | 14.49 R |
| | Val | 25 trades \| -15.32 R | 18 trades \| -13.68 R | **13 trades** | 13 | 15.38% | -12.01 R | 0.223 | 10.77 R |
| | Test | 25 trades \| -10.19 R | 25 trades \| -8.71 R | **22 trades** | 22 | 36.36% | -6.94 R | 0.661 | 11.04 R |
| | **Full** | **119 trades \| -85.76 R** | **115 trades \| -34.55 R** | **99 trades** | **99** | **36.36%** | **-29.07 R** | **0.669** | **31.87 R** |
| **GBPUSD LB-BO-01** | Train | 72 trades \| -46.74 R | 90 trades \| -32.87 R | **81 trades** | 81 | 30.86% | -31.59 R | 0.577 | 32.89 R |
| | Val | 24 trades \| -4.96 R | 26 trades \| -4.44 R | **21 trades** | 21 | 38.10% | -4.13 R | 0.763 | 7.62 R |
| | Test | 27 trades \| -7.56 R | 32 trades \| -7.65 R | **31 trades** | 31 | 35.48% | -6.56 R | 0.742 | 14.14 R |
| | **Full** | **123 trades \| -59.26 R** | **148 trades \| -44.96 R** | **133 trades** | **133** | **33.08%** | **-42.28 R** | **0.640** | **52.35 R** |
| **EURUSD LB-SWEEP-01** | **Full** | **216 trades \| -69.37 R** | **213 trades \| -11.49 R** | **213 trades** | **213** | **39.44%** | **-11.49 R** | **0.927** | **25.87 R** |
| **GBPUSD LB-SWEEP-01** | **Full** | **218 trades \| -60.59 R** | **278 trades \| -39.15 R** | **278 trades** | **278** | **34.89%** | **-39.15 R** | **0.818** | **57.06 R** |

### Key Observations:
1. **Filtering of Structurally Invalid Setups**:
   - EURUSD LB-BO-01 trades decreased from 115 to 99 (-16 trades).
   - GBPUSD LB-BO-01 trades decreased from 148 to 133 (-15 trades).
   - Drawdown on EURUSD LB-BO-01 improved from 40.38 R to 31.87 R.
2. **Strategy Viability Verdict Unchanged**:
   - Despite eliminating structural invalidations, naive breakout without volatility/regime filters remains net negative across all splits.
   - LB-SWEEP-01 on EURUSD shows positive training performance (+5.84 R), but fails validation (-14.61 R) and full-sample (-11.49 R).

---

## 4. Parity Status: Python vs TradingView Pine Script v6.1

- **Parity Result**: 100% logical and structural parity on confirmed-bar signals.
- **Breakout Lifecycle**: `boState` in Pine v6.1 matches `BreakoutState` in Python.
- **Repainting**: Zero repainting; both systems wait for bar confirmation.
- **Documentation**: Fully documented in `reports/python_pine_parity_report.md`.
