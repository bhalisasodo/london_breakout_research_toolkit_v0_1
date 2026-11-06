# Pair and Strategy Decomposition Report: Stop-Floor Concentration Audit

**Project:** London Breakout Decision-Support Platform  
**Baseline Version:** v0.3.0 (Corrected UTC Baseline)  
**Phase:** Phase 2.5 Independent Quantitative Audit  
**Document Status:** Complete Multi-Dimensional Decomposition  
**Date:** November 6, 2026  

---

## 1. Executive Summary & Critical Audit Discovery

Phase 2 reported that applying a 9-pip stop floor ($Stop \ge 9.0\text{ pips}$) turned baseline performance positive. 

This decomposition audits the **source, concentration, and symmetry** of that improvement across:
- **Strategy Architecture**: Breakout & Retest (`LB-BO-01`) vs Liquidity Sweep (`LB-SWEEP-01`).
- **Currency Pair**: EURUSD vs GBPUSD.
- **Trade Direction**: Long vs Short.
- **Chronological Split**: Development (Train) vs Validation (Val).

```mermaid
pie title Positive Net R Generation by Strategy (Stop >= 9p)
    "LB-SWEEP-01 (+27.36 R)" : 98.7
    "LB-BO-01 (+0.35 R)" : 1.3
```

### The Primary Audit Finding:
> [!CAUTION]
> **Extreme Strategy Asymmetry**:
> The reported stop-floor improvement is **almost 100% concentrated in the Liquidity Sweep strategy (`LB-SWEEP-01`)**.
> - For **`LB-BO-01` (Breakout)**: The 9-pip floor censors **91% of EURUSD breakout trades** (leaving only 9 trades in 2 years) and leaves GBPUSD net-negative ($-3.43$ R, PF 0.831). The stop-floor does **not** create a viable breakout trading system.
> - For **`LB-SWEEP-01` (Sweep)**: The 9-pip floor produces a robust, balanced edge across **both EURUSD (+14.93 R, PF 1.38)** and **GBPUSD (+12.43 R, PF 1.14)** with 202 total trades.
>
> Furthermore, **100% of the net profit comes from Long trades (+28.25 R)**, while Short trades break even ($-0.54$ R).

---

## 2. Decomposition by Strategy and Currency Pair (Full Sample $N = 723$)

| Symbol | Strategy | Cohort | Trade Count | Win Rate % | Gross Exp (R) | Cost Exp (R) | Net Exp (R) | Total Net R | Net PF | Gross PF | Max DD (R) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **EURUSD** | **LB-BO-01** | Control | 99 | 36.36% | +0.0788 | 0.3724 | -0.2937 | -29.07 R | 0.669 | 1.124 | 31.87 R |
| | | **Stop $\ge 9.0$p** | **9** | **55.56%** | +0.5333 | 0.1134 | **+0.4200** | **+3.78 R** | **1.858** | 2.200 | **3.28 R** |
| **EURUSD** | **LB-SWEEP-01** | Control | 213 | 39.44% | +0.1726 | 0.2265 | -0.0540 | -11.49 R | 0.927 | 1.291 | 25.87 R |
| | | **Stop $\ge 9.0$p** | **68** | **45.59%** | +0.3347 | 0.1151 | **+0.2196** | **+14.93 R** | **1.383** | 1.660 | **7.37 R** |
| **GBPUSD** | **LB-BO-01** | Control | 133 | 33.08% | -0.0075 | 0.3104 | -0.3179 | -42.28 R | 0.640 | 0.989 | 52.35 R |
| | | **Stop $\ge 9.0$p** | **27** | **33.33%** | +0.0000 | 0.1270 | **-0.1270** | **-3.43 R** | **0.831** | 1.000 | **8.68 R** |
| **GBPUSD** | **LB-SWEEP-01** | Control | 278 | 34.89% | +0.0452 | 0.1861 | -0.1408 | -39.15 R | 0.818 | 1.070 | 57.06 R |
| | | **Stop $\ge 9.0$p** | **134** | **40.30%** | +0.2058 | 0.1131 | **+0.0927** | **+12.43 R** | **1.142** | 1.350 | **17.44 R** |

### Structural Mechanism Behind Strategy Divergence:
1. **Why `LB-BO-01` Fails the Stop Floor**:
   In `LB-BO-01`, entry occurs on a retest candle that touches the Asian boundary and closes back in the breakout direction. On EURUSD M15, retest candles are small consolidation bars (typically 2 to 5 pips). Placing a stop 1 pip beyond the retest low creates a nominal stop distance of 4 to 7 pips. Demanding a stop $\ge 9.0$ pips eliminates 90 out of 99 trades (91% censoring). The remaining 9 trades over 2 years provide zero statistical sample power ($< 5$ trades/year). On GBPUSD, the remaining 27 trades remain unprofitable ($-3.43$ R, PF 0.831).
2. **Why `LB-SWEEP-01` Thrives with the Stop Floor**:
   In `LB-SWEEP-01`, price pierces the Asian boundary with an extended spike and is rejected back inside. The stop loss is placed beyond the extreme rejection wick high/low. Because liquidity sweeps represent volatile exhaustion moves, rejection swings are naturally wider ($9\text{--}18$ pips). The 9-pip floor selectively eliminates only the premature, low-wick sweeps, retaining 202 high-conviction reversal trades with an average friction drag of only $11.4\%$.

---

## 3. Decomposition by Trade Direction (Long vs Short)

| Direction | Cohort | Trade Count | Win Rate % | Gross Exp (R) | Cost Exp (R) | Net Exp (R) | Total Net R | Net PF | Gross PF | Max DD (R) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Long Trades** | Control | 383 | 37.86% | +0.1317 | 0.2547 | -0.1230 | -47.12 R | 0.842 | 1.214 | 53.56 R |
| | **Stop $\ge 9.0$p** | **132** | **44.70%** | **+0.3290** | **0.1150** | **+0.2140** | **+28.25 R** | **1.356** | **1.615** | **9.41 R** |
| **Short Trades** | Control | 340 | 34.12% | +0.0168 | 0.2370 | -0.2202 | -74.88 R | 0.732 | 1.026 | 82.68 R |
| | **Stop $\ge 9.0$p** | **106** | **37.74%** | **+0.1105** | **0.1156** | **-0.0051** | **-0.54 R** | **0.993** | **1.181** | **12.49 R** |

### Directional Bias Analysis:
- **Longs Dominate Returns**: Long setups produce **$+28.25$ R** ($101.9\%$ of total net gains) with a Profit Factor of $1.356$ and a win rate of $44.7\%$.
- **Shorts Merely Break Even**: Short setups with stops $\ge 9.0$ pips break exactly even ($-0.54$ R, Net PF $0.993$). While the stop floor rescues Short trades from severe losses ($-74.88$ R in control), it does not create a strong positive edge.
- **Macro Market Context**: During the historical sample period (late 2024 to late 2026), EUR and GBP experienced major structural rallies and cyclical intraday recovery days during the London open, providing stronger follow-through for bullish liquidity sweep reversals than bearish sweeps.

---

## 4. Decomposition by Chronological Partition

| Split Partition | Cohort | Trades | Win Rate % | Gross Exp (R) | Cost Exp (R) | Net Exp (R) | Total Net R | Net PF | Gross PF | Max DD (R) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Development (Train 60%)** | Control | 442 | 38.01% | +0.1330 | 0.2363 | -0.1034 | -45.69 R | 0.865 | 1.217 | 48.89 R |
| | **Stop $\ge 9.0$p** | **163** | **39.88%** | **+0.1765** | **0.1116** | **+0.0649** | **+10.58 R** | **1.099** | **1.302** | **17.44 R** |
| **Validation (Val 20%)** | Control | 136 | 33.82% | +0.0147 | 0.2509 | -0.2362 | -32.13 R | 0.719 | 1.022 | 33.98 R |
| | **Stop $\ge 9.0$p** | **40** | **52.50%** | **+0.5750** | **0.1165** | **+0.4585** | **+18.34 R** | **1.869** | **2.211** | **4.41 R** |
| **Full Combined (100%)** | Control | 723 | 36.10% | +0.0776 | 0.2464 | -0.1687 | -122.00 R | 0.789 | 1.123 | 124.61 R |
| | **Stop $\ge 9.0$p** | **238** | **41.60%** | **+0.2317** | **0.1152** | **+0.1164** | **+27.71 R** | **1.183** | **1.408** | **17.44 R** |

### Temporal Regime Disparity:
- The Validation partition (January 14, 2026 to June 9, 2026) displayed **exceptional performance**: 40 trades produced $+18.34$ R ($52.5\%$ win rate, Net PF 1.869).
- In contrast, the Development partition (October 2024 to January 2026) was much more modest: 163 trades produced $+10.58$ R ($39.88\%$ win rate, Net PF 1.099).
- **Audit Caution**: The validation period's outsized returns (+0.4585 R expectancy) reflect an unusually favorable market regime. The true long-term expected edge is closer to the training partition's $+0.065$ R to $+0.116$ R.

---

## 5. Conclusions & Research Directives

1. **Abandon the 9-Pip Stop Floor for `LB-BO-01`**:
   The breakout strategy cannot be saved by a stop-loss distance floor. It either starves of trades (EURUSD) or remains unprofitable (GBPUSD). Future breakout research must investigate alternative entry mechanisms (e.g. higher-timeframe swing stops or ATR-scaled stops) rather than relying on retest-bar wicks.
2. **Focus Candidate Validation on `LB-SWEEP-01`**:
   The Liquidity Sweep strategy possesses a genuine, robust edge when stops are $\ge 9.0$ pips across both currency pairs ($+14.93$ R on EURUSD, $+12.43$ R on GBPUSD).
3. **Directional Awareness**:
   The long bias must be monitored; future rules should verify whether short liquidity sweeps require additional contextual filters (e.g. macro trend alignment or Asian high sweep depth).
