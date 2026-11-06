# Python vs TradingView Pine Script v6 Parity Reconciliation Report

## Audit Scope
This report verifies mathematical, logical, and execution parity between the reference Python backtesting engine (`app/strategies/breakout_retest.py`, `app/strategies/liquidity_sweep.py`, `app/backtesting/engine.py`) and the companion TradingView Pine Script v6 indicator (`tradingview/LondonBreakoutResearch_v6.pine`).

---

## 1. Feature-by-Feature Parity Matrix

| Feature / Logic Component | Python Reference (`app/`) | TradingView Pine Script v6 | Parity Status | Verification Notes |
| :--- | :--- | :--- | :--- | :--- |
| **Session Timezone** | `Europe/London` (pytz) | `Europe/London` (`TZ`) | ✅ EXACT MATCH | Both dynamically adjust for GMT (UTC+0) in winter and BST (UTC+1) in summer. |
| **Asian Range Window** | 00:00 to 07:00 London local | `0000-0700` (`asianSessionInput`) | ✅ EXACT MATCH | 28 M15 bars (00:00 to 06:45 open); 07:00 bar is excluded from Asian high/low calculation. |
| **Breakout Window** | 08:00 to 10:00 London local | `0800-1000` (`entrySessionInput`) | ✅ EXACT MATCH | 8 M15 bars (08:00 to 09:45 open). Breakouts outside window are rejected. |
| **Breakout Confirmation** | `close > rh + buf` and `body/range >= 0.55` | `close > asianHigh + buffer` and `bodyRatio >= minBodyFraction` | ✅ EXACT MATCH | Requires completed bar close with body ratio $\ge 0.55$. |
| **Same-Bar BO/Retest Prevention** | `range(breakout_idx + 1, ...)` | `bar_index > breakoutBarIndex` | ✅ EXACT MATCH | Enforces strict bar separation: breakout candle cannot serve as its own retest. |
| **Retest Detection** | `low <= rh + tol` and `close > rh` | `low <= breakoutLevel + tol` and `close > breakoutLevel` | ✅ EXACT MATCH | Level must be touched within tolerance (2.0 pips) and close back above broken boundary. |
| **Stop Loss Level** | `low - stop_buffer` (1.0 pip) | `low - stopBuf` (1.0 pip) | ✅ EXACT MATCH | Placed beyond retest candle low minus stop buffer. |
| **Take Profit Level** | `entry + 2.0 * risk_price` | `entry + 2.0 * riskPrice` | ✅ EXACT MATCH | Fixed 2:1 Reward-to-Risk ratio. |
| **Confirmed-Bar Execution** | Evaluated on completed bar close | `barstate.isconfirmed` | ✅ EXACT MATCH | Zero intrabar repaint. Signals only display upon bar confirmation. |
| **Daily Trade Cap** | Maximum 1 trade per day | `tradedToday := true` | ✅ EXACT MATCH | Locks subsequent signals until `newLondonDay` reset. |
| **ATR Volatility Filter** | Implemented in `BaseStrategy` | Configurable toggle (`useAtrFilter`) | ✅ EXACT MATCH | Restricts setups when Asian range $< 0.5 \times \text{ATR}$ or $> 2.0 \times \text{ATR}$. |
| **Intervening Structural Failure (AUD-04)** | 5-Stage `BreakoutState` lifecycle (`NONE`, `CONFIRMED`, `RETEST_ELIGIBLE`, `INVALIDATED`, `SESSION_EXPIRED`) | Equivalent `boState` variable (`0`=NONE, `1`=CONFIRMED, `2`=RETEST_ELIGIBLE, `3`=INVALIDATED, `4`=SESSION_EXPIRED) | ✅ EXACT MATCH | Deep collapse closing back inside Asian range or beyond opposite boundary immediately transitions to INVALIDATED, cancelling retest eligibility in both engines. Reset to CONFIRMED allowed if fresh breakout forms. |
| **Intraday Exit Simulation** | Bar-by-bar simulation with stop-first rule & max holding hours | Visual plot projection only | ℹ️ BY DESIGN | Pine Script is an `indicator()` for manual charting/alerts, while Python is the execution backtester. |

---

## 2. Parity Test Cases & Reconciliation Findings

### Test Case 1: Same-Bar Breakout and Retest Prevention
- **Scenario**: Candle at 08:15 breaks out with $Close = 1.08580$ (above Asian high 1.08500), but its low dipped to 1.08490 during the bar.
- **Python**: Evaluates breakout on bar $idx=1$. Retest search explicitly starts at $idx+1=2$. No signal generated on bar 1.
- **Pine Script**: `validLongRetest` requires `bar_index > breakoutBarIndex`. Evaluates to `false` on bar 1.
- **Reconciliation**: **PASS**. Both systems correctly prevent same-candle triggers.

### Test Case 2: Asian Session Boundary Shift (DST)
- **Scenario**: Winter date (2024-01-15) vs Summer date (2024-07-15).
- **Python**: `local.hour` matches London local time regardless of UTC offset (GMT in winter, BST in summer).
- **Pine Script**: `time(timeframe.period, "0000-0700", "Europe/London")` matches London chart time across DST.
- **Reconciliation**: **PASS**. Perfect alignment under both GMT and BST regimes.

### Test Case 3: Breakout State Invalidation (AUD-04 Remediation)
- **Scenario**: A breakout candle forms at 08:15 ($Close > Asian\ High + 0.5\ pip$), but the subsequent candle at 08:30 plunges back inside or through the opposite boundary.
- **Mathematical Specification**:
  - Long Breakout Invalidation: $Close < Asian\ High$ OR $Close < Asian\ Low - buffer$.
  - Short Breakout Invalidation: $Close > Asian\ Low$ OR $Close > Asian\ High + buffer$.
- **Python Reference**: Implemented via `BreakoutState.INVALIDATED` in `app/strategies/breakout_retest.py`. Retest evaluation only executes when `state == BreakoutState.RETEST_ELIGIBLE`. Verified by 5 regression tests in `tests/test_post_audit_remediation.py`.
- **Pine Script v6.1**: Implemented via `boState := 3` in `tradingview/LondonBreakoutResearch_v6.pine`. Plots orange warning `xcross` marker (`failedBreakout`) and fires `Breakout Invalidated` alert.
- **Fresh Attempt Recovery**: If a new qualified breakout candle forms while `boState == 3` / `state == INVALIDATED` before 10:00, the lifecycle transitions back to `CONFIRMED` / `boState := 1`.
- **Reconciliation**: **PASS**. Complete logical parity achieved. Unsound lingering retest eligibility eliminated.
