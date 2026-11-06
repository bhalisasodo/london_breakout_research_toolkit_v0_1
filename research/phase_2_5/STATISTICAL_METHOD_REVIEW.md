# Statistical Methodology Review: Critical Examination of Phase 2 Testing

**Project:** London Breakout Decision-Support Platform  
**Baseline Version:** v0.3.0 (Corrected UTC Baseline)  
**Phase:** Phase 2.5 Independent Quantitative Audit  
**Document Status:** Statistical Integrity & Methodological Audit  
**Date:** November 6, 2026  

---

## 1. Executive Summary

This review critically audits the statistical procedures, testing assumptions, metrics definitions, and validation discipline applied during Phase 2. 

The audit identified five important methodological nuances and discrepancies:
1. **Procedural Breach at Gate 1**: EXP-05 was evaluated on the Validation split despite failing Gate 1 significance ($p = 0.105 > 0.05$). The validation result must be strictly categorized as **exploratory**, not confirmatory.
2. **Gross vs Net Profit Factor Ambiguity**: `app/research/evaluator.py` calculated Profit Factor using `gross_r` rather than `net_r`, creating an inflated appearance of PF ($1.30$ vs $1.099$ on Train; $2.22$ vs $1.869$ on Val).
3. **Violated Normality Assumptions**: Trade returns exhibit severe non-normality (Shapiro-Wilk $p = 5.39 \times 10^{-28}$; platykurtic bimodal distribution), challenging standard Student's / Welch's t-test assumptions.
4. **Multiple Testing Adjustments**: Testing 5 experiments and 12 stop thresholds without adjusting $\alpha$ inflated family-wise error rates. Under Holm-Bonferroni correction, the training set p-values do not meet $0.05$.
5. **Consistency of Expectancy Units**: Units were confirmed to be strictly consistent ($1.0\text{ R} = \$12.50 = 0.25\%$ account risk) across all files.

---

## 2. Analysis of the Gate 1 Gating Anomaly

### 2.1 The Issue
In `DECISION_GATE.md`, Gate 1 criteria explicitly mandated:
- Sample size $N \ge 30$ trades
- $\Delta \mathbb{E}[R] \ge +0.10$ R improvement
- $\mathbb{E}[R]_{train} \ge -0.05$ R
- $PF_{train} \ge 1.05$
- **Welch's t-test $p < 0.05$**
- Drawdown reduction $\ge 25\%$

In `app/research/cost_analyzer.py`, EXP-05 produced:
- $\Delta \mathbb{E}[R] = +0.1695$ R (Pass)
- $\mathbb{E}[R]_{train} = +0.0661$ R (Pass)
- Drawdown reduction = $64.33\%$ (Pass)
- **Welch's p-value = $0.10537$ (FAIL, $> 0.05$)**
- **Gate 1 Status**: `GATE 1 INCONCLUSIVE / SUB-THRESHOLD`

Despite this sub-threshold verdict, EXP-05 was subsequently evaluated against the 20% Validation partition in the research runner.

### 2.2 Methodological Verdict: Exploratory vs Confirmatory
- **Scientific Standard**: A confirmatory test occurs *only* when a hypothesis strictly satisfies all pre-registered training gates before a single out-of-sample test is run.
- **Audit Classification**: Because EXP-05 did not meet the statistical significance threshold on the training partition ($p = 0.105$), the subsequent run against the validation split **cannot be considered confirmatory evidence**.
- **Formal Status**: The validation outcome ($+17.64$ R, Net PF 1.869) must be classified as **Exploratory Sensitivity Evidence**. It demonstrates strong out-of-sample alignment with the physical cost model, but does not constitute a certified production strategy.

---

## 3. Metric Definition Discrepancy: Gross vs Net Profit Factor

### 3.1 The Code Discrepancy
In `app/research/evaluator.py` (lines 49–56):
```python
gross_wins = gross_r[gross_r > 0]
gross_losses = gross_r[gross_r < 0]
pf = sum_gross_wins / sum_gross_losses
```
The evaluator computed **Gross Profit Factor** using `gross_r`.

Conversely, the core backtesting engine in `app/backtesting/metrics.py` calculates **Net Profit Factor** using `net_r`:
$$\text{Net PF} = \frac{\sum \text{Net Wins}}{\sum |\text{Net Losers}|}$$

### 3.2 Impact on Reported Results

| Partition / Cohort | Reported PF in Phase 2 (`evaluator.py`) | Actual Net PF (`metrics.py`) | Difference |
| :--- | :--- | :--- | :--- |
| **Train Control (All)** | 1.217 (Gross) | **0.865 (Net)** | -0.352 (-28.9%) |
| **Train Stop $\ge 9.0$p** | 1.300 (Gross) | **1.099 (Net)** | -0.201 (-15.5%) |
| **Val Control (All)** | 1.022 (Gross) | **0.719 (Net)** | -0.303 (-29.6%) |
| **Val Stop $\ge 9.0$p** | 2.222 (Gross) | **1.869 (Net)** | -0.353 (-15.9%) |
| **Full Stop $\ge 9.0$p** | 1.408 (Gross) | **1.183 (Net)** | -0.225 (-16.0%) |

### 3.3 Audit Finding:
While both Gross PF and Net PF exceed $1.0$ for the Stop $\ge 9$p cohort, presenting Gross PF in a transaction friction study creates an overly optimistic impression of trading efficiency. All future reporting must strictly present **Net Profit Factor** as the primary metric, with Gross PF labeled explicitly as secondary.

---

## 4. Evaluation of Distributional Assumptions (Welch's t-test)

### 4.1 Normality Test on Trade Returns
Trade returns (`net_r`) across all 723 baseline trades were subjected to distribution diagnostics:
- **Skewness**: $+0.5651$ (moderate right skew due to 2:1 R:R target)
- **Excess Kurtosis**: $-1.6061$ (severely platykurtic / flat distribution)
- **Shapiro-Wilk Normality Test**: $W = 0.7223$, $p = 5.388 \times 10^{-28}$

The null hypothesis of normality is **conclusively rejected**. Financial trade returns under fixed stop and take-profit targets form a bimodal discrete-continuous mixture (clustered at approximately $-1.14$ R and $+1.86$ R).

### 4.2 Validity of Welch's t-test
- **Central Limit Theorem (CLT)**: For sample sizes $N > 100$, the sample mean $\bar{X}$ is asymptotically normal, allowing Welch's t-test to provide a reasonable approximation for large samples.
- **Small Sample Vulnerability**: When sample sizes drop below $N = 30$ (e.g. EURUSD LB-BO-01 with $N = 9$), t-test p-values become unreliable.
- **Recommended Non-Parametric Standard**:
  Future research should adopt the **Mann-Whitney U rank test** and **Stationary Bootstrap Permutation Test** (10,000 resamples) to evaluate $\Delta \mathbb{E}[R]$ without relying on normality assumptions.

---

## 5. Multiple Hypothesis Testing Corrections

In Phase 2, multiple experiments and thresholds were tested:
1. **Experiment Level (5 experiments)**:
   - Bonferroni threshold: $\alpha = 0.05 / 5 = 0.010$.
   - None of the 5 experiments achieved $p < 0.010$ on the training split.
2. **Threshold Level (12 stop thresholds)**:
   - As documented in `STOP_FLOOR_ROBUSTNESS_REPORT.md`, applying Holm-Bonferroni correction across thresholds from 5 to 16 pips yields adjusted p-values of $p_{adj} \ge 0.158$.

### Summary Table of Adjustments:
$$\text{Raw p-value (9 pips)} = 0.1019 \implies \text{Holm-Bonferroni Adjusted p-value} = 0.2039$$

---

## 6. Audit Conclusion & Gating Guidance

1. **Exploratory Nature of Findings**: The out-of-sample validation success (+17.64 Net R) is an **exploratory finding**, not a validated production edge.
2. **Pre-Registration Requirement**: Before any strategy implementation occurs, the proposed stop-floor rule must be formally pre-registered in a new Phase 3 protocol and evaluated on fresh data without retrofitting.
3. **Metric Standardization**: Replace all references to Gross PF with Net PF.
