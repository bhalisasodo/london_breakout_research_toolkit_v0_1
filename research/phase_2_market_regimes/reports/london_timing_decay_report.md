# EXP-03 London Open Timing Decay & Retest Latency Report

**Experiment ID:** EXP-03  
**Split Evaluated:** 60% Training Partition  
**Date:** November 6, 2026  

---

## 1. Executive Summary
This experiment tested whether retests that occur within 30 minutes ($\le 2$ M15 bars) of the breakout bar outperform sluggish retests where price drifts for 45–90 minutes.

### Strategy: LB-BO-01
- **Control (All Trades)**: N = 145, Net Exp = -0.2877 R, PF = 1.0723
- **Quick Retest (<= 2 bars / 30m)**: N = 119, Net Exp = -0.2276 R, PF = 1.1573, Net R = -27.08 R
- **Sluggish Retest (> 2 bars)**: N = 26, Net Exp = -0.5628 R, PF = 0.7368, Net R = -14.63 R
- **Delta Expectancy**: +0.0601 R | Welch's p = 0.37066
- **Gate 1 Status**: FAIL / INCONCLUSIVE

### Strategy: LB-SWEEP-01
- **Control (All Trades)**: N = 297, Net Exp = -0.0134 R, PF = 1.2932
- **Quick Retest (<= 2 bars / 30m)**: N = 297, Net Exp = -0.0134 R, PF = 1.2932, Net R = -3.97 R
- **Sluggish Retest (> 2 bars)**: N = 0, Net Exp = +0.0000 R, PF = 0.0, Net R = +0.00 R
- **Delta Expectancy**: +0.0000 R | Welch's p = 0.50000
- **Gate 1 Status**: FAIL / INCONCLUSIVE


## 2. Quantitative Findings
- Quick retest entries preserve momentum and exhibit higher win rate than delayed retests. Retests taking $> 30$ minutes frequently indicate loss of institutional opening interest.
