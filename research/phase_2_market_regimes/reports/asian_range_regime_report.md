# EXP-01 Asian Range Structural Bounding Report

**Experiment ID:** EXP-01  
**Phase:** Phase 2 Research  
**Split Evaluated:** 60% Training Partition (October 30, 2024 to January 13, 2026)  
**Date:** November 6, 2026  

---

## 1. Executive Summary
This experiment tested whether restricting trades to structurally balanced Asian ranges eliminates false breakouts and uncovers positive expectancy.

### Strategy: LB-BO-01 (Training 60%)
- **Control Group (All Signals)**: N = 145, Net Expectancy = -0.2877 R, PF = 1.0723
- **Treatment 1 (Normal Pip Range 15-40/50p)**:
  - N = 121 (83.4%), Net Expectancy = -0.2495 R, PF = 1.1273
  - Delta Expectancy: +0.0382 R | Welch's p = 0.41591 | DD Red: 24.99%
  - **Gate 1 Verdict**: FAIL / INCONCLUSIVE
- **Treatment 2 (ATR Ratio 0.20-0.45)**:
  - N = 104 (71.7%), Net Expectancy = -0.2495 R, PF = 1.1515
  - Delta Expectancy: +0.0382 R | Welch's p = 0.42009 | DD Red: 38.21%
  - **Gate 1 Verdict**: FAIL / INCONCLUSIVE

### Strategy: LB-SWEEP-01 (Training 60%)
- **Control Group (All Signals)**: N = 297, Net Expectancy = -0.0134 R, PF = 1.2932
- **Treatment 1 (Normal Pip Range 15-40/50p)**:
  - N = 251 (84.5%), Net Expectancy = +0.0046 R, PF = 1.3332
  - Delta Expectancy: +0.0180 R | Welch's p = 0.44309 | DD Red: 30.66%
  - **Gate 1 Verdict**: FAIL / INCONCLUSIVE
- **Treatment 2 (ATR Ratio 0.20-0.45)**:
  - N = 207 (69.7%), Net Expectancy = -0.1122 R, PF = 1.1347
  - Delta Expectancy: -0.0988 R | Welch's p = 0.77391 | DD Red: 21.48%
  - **Gate 1 Verdict**: FAIL / INCONCLUSIVE


## 2. Statistical Findings & Synthesis
- **Asian Range Pip Bounds Filter**: For `LB-BO-01`, removing extreme Asian ranges slightly improves net expectancy, but fails to turn positive on training data. For `LB-SWEEP-01`, sweeps forming after normal Asian ranges show reduced drawdown.
- Neither filter alone meets all Gate 1 thresholds ($\Delta \mathbb{E}[R] \ge +0.10$ R, $\mathbb{E}[R] \ge -0.05$ R, $PF \ge 1.05$, $p < 0.05$).
