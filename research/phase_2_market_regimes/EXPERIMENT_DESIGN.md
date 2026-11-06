# Controlled Experiment Design: Market-Regime Testing Protocol

**Project:** London Breakout Decision-Support Platform  
**System Baseline:** v0.3.0  
**Phase:** Phase 2 Controlled Research  
**Document Status:** Pre-Registered Experimental Protocol  

---

## 1. Experimental Methodology & Standard Controls

To guarantee scientific reproducibility and guard against p-hacking, every experiment in Phase 2 adheres to a standardized **Controlled Treatment Framework**.

```mermaid
flowchart LR
    subgraph Baseline ["Control Group"]
        C["v0.3.0 Unfiltered Engine<br/>(Full Trades on Train Split)"]
    end

    subgraph Experiment ["Treatment Group"]
        T["Regime Filter Applied<br/>(Univariate Binary or Threshold)"]
    end

    subgraph Evaluation ["Comparative Statistical Evaluation"]
        M1["Δ Net Expectancy (R)"]
        M2["Δ Profit Factor"]
        M3["Δ Max Drawdown (R)"]
        M4["Two-Sample Welch's t-test<br/>(p < 0.05)"]
    end

    C --> Evaluation
    T --> Evaluation
```

### 1.1 Strict Rules of Execution
1. **Univariate Independence**: Every experiment must test exactly **one** variable or threshold in isolation against the control baseline. Multivariate interactions are strictly prohibited until univariate efficacy is proven.
2. **Fixed Engine Parameters**: Sizing (0.25%), friction (spread + commission + slippage), stop gap rules, and trade lifecycles remain identical between control and treatment.
3. **Partition Isolation**:
   - **Training Set (60%)**: Used for exploratory regime segmentation, distribution mapping, and threshold selection.
   - **Validation Set (20%)**: Evaluated once per hypothesis to verify that observed improvements persist out-of-sample.
   - **Test Set (20%)**: Preserved untouched. Zero access during Phase 2.

---

## 2. Standard Experiment Specification Template

Each experiment must be documented using the following 10-point quantitative specification:

```
[Experiment Specification Blueprint]
1. Experiment ID & Title
2. Primary Hypothesis & Expected Economic Mechanism
3. Affected Strategy & Asset (EURUSD or GBPUSD; LB-BO-01 or LB-SWEEP-01)
4. Required Input Data & Derived Indicators
5. Exact Quantitative Classification Formula (Zero Subjectivity)
6. Sample Partitioning & Period Coverage
7. Control vs Treatment Group Definitions
8. Evaluation Metrics & Statistical Testing Protocol
9. Known Data Limitations & Overfitting Hazards
10. Explicit Gate Thresholds: Accept / Inconclusive / Reject
```

---

## 3. Pre-Registered Experiment Specifications

### Experiment EXP-01: Asian Range Compression & Expansion Filter
- **Hypothesis**: Extreme Asian ranges (too tight $< 15$ pips, or too wide $> 40$ pips) destroy breakout edge.
- **Affected Strategy & Pair**: LB-BO-01 on EURUSD and GBPUSD (tested separately).
- **Required Data**: M15 OHLC `data/processed/{symbol}_M15.csv`.
- **Classification Method**:
  $$Range_{Asian} = \frac{High_{Asian} - Low_{Asian}}{Pip\_Size}$$
  - Control: Unfiltered ($0 < Range < \infty$).
  - Treatment 1 (Normal Filter): Exclude days where $Range_{Asian} < 15.0$ or $Range_{Asian} > 40.0$ pips.
  - Treatment 2 (Quartile Categorization): Segment into $Q_1$ ($0\text{--}25\%$), $Q_2\text{--}Q_3$ ($25\text{--}75\%$), $Q_4$ ($75\text{--}100\%$).
- **Sample Coverage**:
  - Training: 2024-10-30 to 2026-01-14.
  - Validation: 2026-01-15 to 2026-06-10.
- **Evaluation Metrics**:
  - Trade Retention % ($N_{treatment} / N_{control} \ge 50\%$).
  - Net Expectancy shift: $\Delta \mathbb{E}[R] = \mathbb{E}[R]_{treatment} - \mathbb{E}[R]_{control}$.
  - Profit Factor shift: $\Delta PF$.
  - Welch's two-sample t-test on per-trade R-multiples ($H_0: \mu_{treatment} \le \mu_{control}$).
- **Acceptance Gate**:
  - Training: $\mathbb{E}[R]_{treatment} \ge -0.05$ R (improvement $\ge +0.10$ R over baseline), $PF \ge 0.95$.
  - Validation: $\mathbb{E}[R] > 0.00$ Net R, $PF \ge 1.15$, $N_{val} \ge 15$.
- **Rejection Gate**: If $\Delta \mathbb{E}[R] \le +0.03$ R on training, or if validation expectancy is negative, **REJECT**.

---

### Experiment EXP-02: Higher-Timeframe H1 Trend-Following Filter
- **Hypothesis**: Taking breakouts in the direction of the H1 trend improves momentum follow-through and eliminates high-friction whipsaws.
- **Affected Strategy & Pair**: LB-BO-01 on EURUSD and GBPUSD.
- **Required Data**: M15 OHLC resampled to H1 OHLC.
- **Classification Method**:
  Compute 50-period Exponential Moving Average on completed H1 candles ($EMA_{50}^{H1}$).
  $$\text{Trend Alignment} = \begin{cases}
  +1 & \text{if } Close_{H1}[t-1] > EMA_{50}^{H1}[t-1] \text{ and } EMA_{50}[t-1] \ge EMA_{50}[t-2] \\
  -1 & \text{if } Close_{H1}[t-1] < EMA_{50}^{H1}[t-1] \text{ and } EMA_{50}[t-1] \le EMA_{50}[t-2] \\
  0 & \text{otherwise}
  \end{cases}$$
  - Long Breakout qualified only when $\text{Trend Alignment} == +1$.
  - Short Breakout qualified only when $\text{Trend Alignment} == -1$.
- **Sample Coverage**: Training (60%) followed by Validation (20%).
- **Evaluation Metrics**:
  - Aligned vs Counter-Trend Win Rate & Net R.
  - Directional symmetry: EURUSD vs GBPUSD consistency.
  - Maximum drawdown reduction.
- **Acceptance Gate**:
  - Net R improvement $\ge +15.0$ R on training.
  - Validation Profit Factor $\ge 1.20$.
- **Rejection Gate**: Counter-trend breakouts exhibit equal or higher expectancy than trend-aligned breakouts ($p > 0.20$).

---

### Experiment EXP-03: London Open Timing & Signal Decay
- **Hypothesis**: Breakout signals generated in the first 45 minutes of London trading (08:00–08:45) have higher velocity and follow-through than late signals (09:00–10:00).
- **Affected Strategy & Pair**: LB-BO-01 and LB-SWEEP-01 on EURUSD & GBPUSD.
- **Required Data**: M15 signal timestamps.
- **Classification Method**:
  Partition trades into two discrete non-overlapping cohorts:
  - Cohort Early: Breakout bar timestamp $\in [08:00, 08:30]$ London local.
  - Cohort Late: Breakout bar timestamp $\in [08:45, 09:45]$ London local.
- **Evaluation Metrics**:
  - Win rate by candle minute (08:15, 08:30, 08:45, 09:00, 09:15, 09:30, 09:45).
  - Time-to-stop vs time-to-target distributions.
  - Average trade duration in hours.
- **Acceptance Gate**: Cohort Early exhibits a statistically significant higher mean R ($p < 0.05$) and reduces false breakout rate by at least 10 percentage points.
- **Rejection Gate**: No monotonic decay observed across the 8 entry bars.

---

### Experiment EXP-04: Daily ATR Volatility Regime Partitioning
- **Hypothesis**: Naive breakout models fail during low-volatility compression regimes where average daily range cannot cover transaction costs.
- **Affected Strategy & Pair**: LB-BO-01 on EURUSD.
- **Required Data**: Daily resampled ATR (14-period).
- **Classification Method**:
  Compute rolling 100-day percentile of $ATR_{14}^{D1}$:
  - Low Volatility Regime ($LV$): $Percentile < 30\%$
  - Moderate Volatility Regime ($MV$): $30\% \le Percentile \le 70\%$
  - High Volatility Regime ($HV$): $Percentile > 70\%$
- **Evaluation Metrics**: Net R and PF broken down across $LV, MV, HV$.
- **Acceptance Gate**: Clear regime concentration showing viable expectancy ($PF \ge 1.10$) concentrated exclusively in Moderate/High volatility regimes.
- **Rejection Gate**: Strategy underperforms uniformly across all three volatility regimes.

---

### Experiment EXP-05: Stop-Loss Distance & Cost-Drag Sensitivity
- **Hypothesis**: Fixed spread and commission create an insurmountable mathematical drag when stop distances are under 10 pips.
- **Affected Strategy & Pair**: LB-BO-01 and LB-SWEEP-01 (pooled analysis of trade ledgers).
- **Required Data**: `reports/corrected_trade_ledger.csv` ($N = 723$ historical trades).
- **Classification Method**:
  $$Friction\_Ratio = \frac{Cost_{USD}}{Nominal\_Risk_{USD}} = \frac{Spread_{Pips} + Slippage_{Pips} + Commission_{Pips}}{Stop\_Distance_{Pips}}$$
  Bin trades into 3 drag tiers:
  - High Friction Drag: $Friction\_Ratio > 15\%$ ($Stop < 8.0\text{ pips}$)
  - Moderate Friction Drag: $8\% \le Friction\_Ratio \le 15\%$ ($8.0 \le Stop \le 15.0\text{ pips}$)
  - Low Friction Drag: $Friction\_Ratio < 8\%$ ($Stop > 15.0\text{ pips}$)
- **Evaluation Metrics**: Gross R vs Net R delta across tiers.
- **Acceptance Gate**: Demonstrates that trades with $Friction\_Ratio \le 10\%$ have statistically superior Net R ($p < 0.01$).
- **Rejection Gate**: Friction ratio has no correlation with trade outcome ($R^2 < 0.02$).

---

## 4. Prioritized Execution Order

To minimize data dependencies and maximize learning efficiency:

```
[Phase 2 Experiment Sequencing]
Stage 1: Cost Drag & Sizing Analysis (EXP-05)  --> Uses existing ledger (0 code changes to engine)
Stage 2: Asian Range Boundaries (EXP-01)      --> Uses existing M15 OHLC data
Stage 3: London Open Timing Decay (EXP-03)    --> Uses existing timestamps & ledger
Stage 4: H1 Trend Alignment (EXP-02)          --> Uses M15 resampled to H1
Stage 5: Daily Volatility Regimes (EXP-04)    --> Uses daily resampled ATR
Stage 6: Economic News Release Shock (EXP-06) --> Depends on external calendar data acquisition
```
