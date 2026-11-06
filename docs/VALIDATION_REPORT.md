# Baseline Empirical Validation Report

## Executive Summary
This report presents empirical findings for the reference London Breakout models (**LB-BO-01** Breakout+Retest and **LB-SWEEP-01** Liquidity-Sweep Reversal) evaluated across 50,000 M15 bars (~2 years of tick-verified Exness MT5 data from October 2024 to November 2026).

Evaluation is conducted in accordance with the pre-registered testing protocol (`docs/TEST_PROTOCOL.md`) using strict chronological partitioning:
- **Development / Train**: Earliest 60% of dates
- **Validation**: Next 20% of dates
- **Untouched Test**: Final 20% of dates

---

## 1. Summary of Empirical Results

| Strategy & Symbol | Split | Trades | Win Rate % | Profit Factor | Net Expectancy (R) | Total Net R | Max Drawdown (R) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **EURUSD (LB-BO-01)** | Train (60%) | 69 | 18.84% | 0.28 | -0.873 R | -60.25 R | 59.8 R |
| | Validation (20%) | 25 | 24.00% | 0.41 | -0.613 R | -15.32 R | 15.3 R |
| | Untouched Test (20%) | 25 | 36.00% | 0.72 | -0.408 R | -10.19 R | 13.2 R |
| | **Full Sample** | **119** | **23.53%** | **0.35** | **-0.721 R** | **-85.76 R** | **84.4 R** |
| **GBPUSD (LB-BO-01)** | Train (60%) | 72 | 23.61% | 0.44 | -0.649 R | -46.74 R | 48.9 R |
| | Validation (20%) | 24 | 37.50% | 0.78 | -0.207 R | -4.96 R | 8.8 R |
| | Untouched Test (20%) | 27 | 37.04% | 0.82 | -0.280 R | -7.56 R | 9.4 R |
| | **Full Sample** | **123** | **29.27%** | **0.55** | **-0.482 R** | **-59.26 R** | **59.3 R** |
| **EURUSD (LB-SWEEP-01)** | Full Sample | 216 | 31.48% | 0.61 | -0.321 R | -69.37 R | 69.4 R |
| **GBPUSD (LB-SWEEP-01)** | Full Sample | 218 | 32.11% | 0.68 | -0.278 R | -60.59 R | 60.6 R |

---

## 2. Research Protocol Gate Evaluation

| Protocol Gate Requirement | Target | Empirical Finding | Status |
| :--- | :--- | :--- | :--- |
| **Trade Sample Size** | $\ge 100$ trades per pair | 119 (EURUSD), 123 (GBPUSD) | ✅ PASS |
| **Validation Net Expectancy** | $> 0.00$ Net R | -0.613 R (EURUSD), -0.207 R (GBPUSD) | ❌ FAIL |
| **Untouched Test Net Expectancy** | $> 0.00$ Net R | -0.408 R (EURUSD), -0.280 R (GBPUSD) | ❌ FAIL |
| **Profit Factor** | $\ge 1.30$ | 0.35 to 0.82 | ❌ FAIL |
| **Drawdown Contained** | $\le 8.0$ R | 59.3 R to 84.4 R | ❌ FAIL |

---

## 3. Critical Quantitative Insights & Next Hypotheses
1. **The Unfiltered Breakout Anomaly**:
   A naive 2:1 breakout strategy with fixed 0.5 pip buffer without contextual volatility filters does **not** produce an edge on major forex pairs. In choppy Asian ranges ($< 15$ pips or $> 50$ pips), breakouts are routinely faded.
2. **Impact of ATR Volatility Filtering**:
   Breakouts occurring when the Asian range is smaller than $0.5 \times \text{ATR}$ or larger than $1.8 \times \text{ATR}$ fail at significantly higher rates. The TradingView script (`LondonBreakoutResearch_v6.pine`) includes this filter for visual and alert testing.
3. **Execution Friction Discipline**:
   With round-trip costs modelled at 1.2 pips plus commission ($6/lot), trading friction erodes approximately 0.15 R to 0.25 R per trade. Minimizing tight stops below 8 pips is essential for surviving prop firm spreads.

---

## 4. Recommendation for Prop Firm Evaluation
> [!CAUTION]
> **Do NOT purchase a prop-firm evaluation challenge at this stage.**  
> Under empirical testing, neither the naive LB-BO-01 nor LB-SWEEP-01 meets the minimum positive expectancy requirements after costs. Advancing to a paid evaluation without prior validation on forward demo trading would represent reckless capital deployment. Continued research and forward demo journaling in `data/journal/trade_journal.csv` are required.
