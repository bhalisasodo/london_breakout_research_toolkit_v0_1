# Overfitting Prevention & Validation Protocol

**Project:** London Breakout Decision-Support Platform  
**System Baseline:** v0.3.0  
**Phase:** Phase 2 Controlled Research  
**Document Status:** Pre-Registered Governance Standard  

---

## 1. Principles of Empirical Governance

Quantitative strategies developed on intraday financial data are acutely susceptible to **selection bias, data snooping, and curve-fitting**. When multiple filter variations are tested on historical data, standard statistical significance tests break down, and false discoveries proliferate.

This protocol defines strict procedural defenses to ensure that any observed edge in Phase 2 represents a repeatable market phenomenon rather than an artifact of optimization.

---

## 2. Partition Governance & Data Firewalls

The historical dataset (October 30, 2024 to November 4, 2026; 735 calendar days; 50,000 M15 bars) is strictly partitioned into three chronological zones:

```
[Historical Dataset Partitioning Timeline]
|=============================|===============|===============|
|      TRAIN / DEV (60%)      |   VAL (20%)   |  TEST (20%)   |
|  2024-10-30 to 2026-01-14   | 2026-01-15 to | 2026-06-11 to |
|     (~312 Trading Days)     |  2026-06-10   |  2026-11-04   |
|=============================|===============|===============|
             │                        │               │
             ▼                        ▼               ▼
      [UNRESTRICTED]              [GATED]         [FROZEN]
   Exploratory research,       One evaluation    Zero access.
   hypothesis calibration,     per approved      Preserved for
   distribution analysis.      candidate.        Phase 3 audit.
```

### 2.1 The Training Firewall (Development Partition)
- **Permissions**: Exploratory data analysis, regime binning, hypothesis falsification, and parameter sensitivity studies are restricted entirely to this 60% sample.
- **Trade Ledger Representation**: 64 trades (EURUSD LB-BO-01), 81 trades (GBPUSD LB-BO-01), 134 trades (EURUSD LB-SWEEP-01), 163 trades (GBPUSD LB-SWEEP-01).

### 2.2 The Validation Firewall (Confirmation Partition)
- **Permissions**: **Single-access evaluation**. A filter rule or regime hypothesis may only be evaluated on the Validation partition if it has formally satisfied the Development Decision Gate.
- **Prohibitions**: Iterative re-tuning of thresholds after viewing validation results is strictly prohibited. If a candidate fails validation, the hypothesis is classified as **FALSIFIED / REJECTED** and permanently logged.

### 2.3 The Test Firewall (Untouched Out-of-Sample Partition)
- **Permissions**: **COMPLETELY FROZEN**.
- **Prohibitions**: Zero backtests, zero visualizations, and zero trade evaluations on this period during Phase 2. The test partition will only be unlocked during the final production audit prior to paper-trading deployment.

---

## 3. Defense Against Data Snooping & Multiple Hypothesis Testing

### 3.1 Prohibition of Fine-Grained Parameter Grids
- **The Danger**: Running a grid sweep of Asian range cutoffs from 10 pips to 60 pips in 1-pip increments ($51$ variations) guarantees finding a pseudo-profitable threshold by pure chance.
- **The Rule**: Fine-grained optimization grids are **banned**. All regime boundaries must be defined prior to testing using coarse, economically motivated intervals or robust distribution quartiles:
  - Permitted: Tertiles ($33\% / 33\% / 33\%$), Quartiles ($25\% / 50\% / 25\%$), or pre-registered whole numbers ($15\text{ pips}, 40\text{ pips}$).
  - Banned: Brute-force parameter sweeps, genetic algorithm optimizers, and automated threshold searching.

### 3.2 Degrees of Freedom Accounting
- Any proposed strategy modification adds degrees of freedom ($\Delta DoF$).
- A candidate filter may add at most **one** single binary or threshold degree of freedom to the strategy. Complex multi-condition nested rules are rejected a priori.

### 3.3 Multiple Testing Penalty (Bonferroni / False Discovery Rate)
- If $M$ independent hypotheses are evaluated on the development dataset, the significance threshold $\alpha$ for each individual test must be adjusted:
  $$\alpha_{adjusted} = \frac{\alpha_{base}}{M} = \frac{0.05}{6} \approx 0.0083$$
- P-values from Student's or Welch's t-tests must meet this adjusted threshold to be declared statistically significant.

---

## 4. Minimum Sample Size & Censoring Rules

1. **Development Sample Size**: An experiment must evaluate a minimum of $N_{train} \ge 30$ trades. If a proposed filter leaves fewer than 30 trades across the 15-month training window, the sample size is inadequate, and the experiment is classified as **INCONCLUSIVE (UNDERPOWERED)**.
2. **Validation Sample Size**: An experiment must evaluate a minimum of $N_{val} \ge 15$ trades.
3. **Symmetry Requirement**: A filter that functions only on one currency pair (e.g. works on EURUSD but catastrophically degrades GBPUSD) must provide a compelling economic justification (e.g. UK-specific news timing) or be treated as a likely overfitting artifact.

---

## 5. Negative Result Preservation Protocol

1. **Zero Deletion Policy**: Every backtest run, whether profitable or catastrophic, must be committed to the experiment log.
2. **Experiment Log Schema**: All experimental outcomes will be recorded in `research/phase_2_market_regimes/EXPERIMENT_RESULTS_LOG.csv` with fields:
   `experiment_id, date_tested, hypothesis_id, symbol, strategy, split, trades, win_rate, pf, net_r, max_dd_r, p_value, verdict, notes`.
3. No historical audit record or baseline file may ever be edited to improve reported performance.
