# Phase 2.5 Final Recommendation & Audit Decision

**Project:** London Breakout Decision-Support Platform  
**Baseline Version:** v0.3.0 (Corrected UTC Baseline)  
**Phase:** Phase 2.5 Independent Quantitative Audit  
**Document Status:** Final Audit Verdict  
**Date:** November 6, 2026  

---

## 1. Executive Summary of the Audit

This Phase 2.5 independent research audit systematically examined the Phase 2 market-regime findings and the 9-pip stop-floor discovery across transaction cost attribution, threshold robustness, pair/strategy decomposition, and statistical methodology.

### Core Discoveries of the Audit:
1. **Transaction Cost Attribution Verified**:
   - The $-152.46$ R loss in the High-Drag cohort was **100% caused by transaction friction** ($153.47$ R cost deduction against $+1.01$ Gross R).
   - Before costs, the baseline strategy was essentially breakeven; retail spreads and slippage were the sole driver of unprofitability.
2. **Robustness Sweep**:
   - As stop distance increases from 5 to 16 pips, net expectancy improves smoothly and monotonically on training data (from $-0.10$ R up to $+0.46$ R), confirming a continuous physical relationship rather than a curve-fit anomaly.
3. **Severe Strategy Asymmetry (The Core Limitation)**:
   - **For `LB-BO-01` (Breakout)**: The 9-pip floor is **unviable**. It censors 91% of EURUSD trades (leaving only 9 trades in 2 years) and leaves GBPUSD net-negative ($-3.43$ R, PF 0.831).
   - **For `LB-SWEEP-01` (Liquidity Sweep)**: The 9-pip floor is **highly effective**, generating positive expectancy on both EURUSD ($+14.93$ R, PF 1.38) and GBPUSD ($+12.43$ R, PF 1.14) with 202 trades.
4. **Statistical Status Reconciled**:
   - Because Gate 1 was `SUB-THRESHOLD` on the training set ($p = 0.105 > 0.05$ after multiple testing penalties), the subsequent validation performance must be classified as **exploratory**, not confirmatory.

---

## 2. Final Audit Decision

Based on the empirical evidence, the formal verdict of this audit is:

### **DECISION: PROCEED TO CANDIDATE VALIDATION**
*(With Strict Strategy-Specific Partitioning and Gating Constraints)*

```
[Audit Decision Matrix]
├── LB-BO-01 (Breakout & Retest) : REJECT STOP-FLOOR HYPOTHESIS
│   └── Reason: 91% trade starvation on EURUSD (N=9 in 2 yrs); negative expectancy on GBPUSD.
└── LB-SWEEP-01 (Liquidity Sweep): PROCEED TO CANDIDATE VALIDATION
    └── Reason: Robust edge across both pairs (+27.36 R combined, PF 1.25, 202 trades).
```

### Pre-Conditions for Proceeding:
1. **Do NOT Apply Stop Floor to `LB-BO-01`**:
   The breakout strategy cannot be salvaged by a stop-distance floor. It must either be redesigned with alternative entry mechanics (e.g. ATR-scaled stops) or set aside.
2. **Freeze Candidate Specification for `LB-SWEEP-01`**:
   Freeze a pre-registered candidate: `LB-SWEEP-01` with `min_stop_distance_pips = 9.0` (or `max_friction_drag = 15%`).
3. **Maintain Test Split Firewall**:
   Under no circumstances may the 20% Untouched Test split be accessed until candidate validation protocols are pre-registered and approved.
4. **No Prop Firm Evaluation Purchase**:
   No funded challenge or live capital allocation is permitted at this stage.

---

## 3. Inventory of Phase 2.5 Audit Deliverables

All audit findings and reconciliations have been compiled under `research/phase_2_5/`:

1. [COST_ATTRIBUTION_REPORT.md](file:///C:/Users/27762/london_breakout_research_toolkit_v0_1/research/phase_2_5/COST_ATTRIBUTION_REPORT.md) — Itemized spread, slippage, and commission breakdown. Reconciles the $-152.46$ R loss as 100% friction-attributable.
2. [STOP_FLOOR_ROBUSTNESS_REPORT.md](file:///C:/Users/27762/london_breakout_research_toolkit_v0_1/research/phase_2_5/STOP_FLOOR_ROBUSTNESS_REPORT.md) — Sensitivity sweep across 0 to 16 pips, confidence intervals, and Holm-Bonferroni multiple testing corrections.
3. [PAIR_AND_STRATEGY_DECOMPOSITION.md](file:///C:/Users/27762/london_breakout_research_toolkit_v0_1/research/phase_2_5/PAIR_AND_STRATEGY_DECOMPOSITION.md) — Proves the stop-floor edge is 98.7% concentrated in `LB-SWEEP-01` and dominated by Long setups.
4. [STATISTICAL_METHOD_REVIEW.md](file:///C:/Users/27762/london_breakout_research_toolkit_v0_1/research/phase_2_5/STATISTICAL_METHOD_REVIEW.md) — Evaluates Gate 1 breach, exploratory vs confirmatory status, Gross vs Net PF, and non-normality diagnostics.
5. [PHASE_2_RECONCILIATION_REPORT.md](file:///C:/Users/27762/london_breakout_research_toolkit_v0_1/research/phase_2_5/PHASE_2_RECONCILIATION_REPORT.md) — Resolves the 24 vs 28 test count, 6 dimensions vs 5 experiments, trade count mappings, and mathematical derivation of the 9-pip/15% relationship.
6. [PHASE_2_5_FINAL_RECOMMENDATION.md](file:///C:/Users/27762/london_breakout_research_toolkit_v0_1/research/phase_2_5/PHASE_2_5_FINAL_RECOMMENDATION.md) — Formal audit verdict and pre-conditions for Phase 3.
7. Supporting Data Artifacts:
   - `research/phase_2_5/reports/stop_floor_robustness_sweep.csv`
   - `research/phase_2_5/reports/decomposition_pair_strategy.csv`
   - `research/phase_2_5/reports/decomposition_direction.csv`
   - `research/phase_2_5/reports/decomposition_split.csv`

---

*Phase 2.5 is complete. Execution is stopped here awaiting user instructions.*
