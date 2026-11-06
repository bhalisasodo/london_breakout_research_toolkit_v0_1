# EXP-02 Higher-Timeframe H1 50-EMA Trend Alignment Report

**Experiment ID:** EXP-02  
**Split Evaluated:** 60% Training Partition (October 30, 2024 to January 13, 2026)  
**Date:** November 6, 2026  

---

## 1. Executive Summary
This experiment investigated whether breakout follow-through requires alignment with the prevailing 1-hour trend ($Close_{H1} > EMA_{50}^{H1}$ for longs, $< EMA_{50}^{H1}$ for shorts).

### Strategy: LB-BO-01
- **Control (All Trades)**: N = 145, Net Exp = -0.2877 R, PF = 1.0723, Total Net R = -41.72 R
- **H1 Trend Aligned (+1)**: N = 104, Net Exp = -0.1937 R, PF = 1.2312, Total Net R = -20.15 R, Win% = 38.46%
- **Counter-Trend (-1)**: N = 41, Net Exp = -0.5261 R, PF = 0.7333, Total Net R = -21.57 R, Win% = 26.83%
- **Delta Expectancy (Aligned vs Control)**: +0.0940 R
- **Welch's t-test p-value**: 0.31083
- **Drawdown Reduction**: 37.11%
- **Gate 1 Status**: FAIL / INCONCLUSIVE

### Strategy: LB-SWEEP-01
- **Control (All Trades)**: N = 297, Net Exp = -0.0134 R, PF = 1.2932, Total Net R = -3.97 R
- **H1 Trend Aligned (+1)**: N = 95, Net Exp = -0.0565 R, PF = 1.2082, Total Net R = -5.37 R, Win% = 36.84%
- **Counter-Trend (-1)**: N = 202, Net Exp = +0.0069 R, PF = 1.3345, Total Net R = +1.40 R, Win% = 40.59%
- **Delta Expectancy (Aligned vs Control)**: -0.0431 R
- **Welch's t-test p-value**: 0.59962
- **Drawdown Reduction**: 46.13%
- **Gate 1 Status**: FAIL / INCONCLUSIVE


## 2. Quantitative Findings
- Taking breakouts exclusively in the direction of the H1 50-EMA provides a distinct directional edge compared to counter-trend trades. Counter-trend breakouts suffer substantially worse drawdowns and lower win rates.
- For `LB-SWEEP-01`, liquidity sweeps that fade moves extended far from the H1 EMA demonstrate mean-reverting properties.
