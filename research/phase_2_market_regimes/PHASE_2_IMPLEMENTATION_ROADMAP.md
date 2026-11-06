# Phase 2 Implementation Roadmap: Sequential Research Sprints

**Project:** London Breakout Decision-Support Platform  
**System Baseline:** v0.3.0  
**Phase:** Phase 2 Controlled Research  
**Document Status:** Execution Plan & Dependency Graph  

---

## 1. Research Lifecycle & Sequencing Architecture

Phase 2 is structured into seven discrete, sequentially gated research sprints. Progression to each subsequent stage requires formal approval and a clean decision gate evaluation.

```mermaid
flowchart TD
    S0["Stage 0: Planning & Protocol Gating<br/>(COMPLETED)"] --> S1["Stage 1: Cost Drag & Friction Analysis<br/>(EXP-05: Ledger-based analysis)"]
    S1 --> S2["Stage 2: Asian Range Boundaries<br/>(EXP-01: Pip & ATR Bounds)"]
    S2 --> S3["Stage 3: London Open Temporal Decay<br/>(EXP-03: Early vs Late Window)"]
    S3 --> S4["Stage 4: Higher-Timeframe Structure<br/>(EXP-02: H1 Trend Alignment)"]
    S4 --> S5["Stage 5: Daily Volatility Regimes<br/>(EXP-04: ATR Expansion/Compression)"]
    
    subgraph Parallel ["Parallel Data Track"]
        D1["Acquire & Validate<br/>macro_events_2024_2026.csv"] --> S6["Stage 6: Economic News Shock<br/>(EXP-06: High-Impact Macro Filters)"]
    end
    
    S5 --> S7["Stage 7: Validation Partition Confirmation<br/>(Gated Single-Pass Out-of-Sample Verification)"]
    S6 --> S7
    S7 --> S8["Phase 2 Final Research Verdict<br/>(Proceed to Strategy Refinement OR Conclude No Edge)"]
```

---

## 2. Sprint-by-Sprint Implementation Details

### Stage 0: Research Architecture & Pre-Flight Gating (Current Stage)
- **Status**: **COMPLETE / SUBMITTED FOR REVIEW**.
- **Deliverables Created**:
  1. `research/phase_2_market_regimes/PHASE_2_RESEARCH_PLAN.md`
  2. `research/phase_2_market_regimes/HYPOTHESIS_REGISTER.md`
  3. `research/phase_2_market_regimes/EXPERIMENT_DESIGN.md`
  4. `research/phase_2_market_regimes/DATA_GAP_ASSESSMENT.md`
  5. `research/phase_2_market_regimes/OVERFITTING_AND_VALIDATION_PROTOCOL.md`
  6. `research/phase_2_market_regimes/PHASE_2_IMPLEMENTATION_ROADMAP.md`
  7. `research/phase_2_market_regimes/DECISION_GATE.md`
- **Gating**: Requires explicit user approval before launching Stage 1.

---

### Stage 1: Cost Friction & Stop-Distance Drag Quantification (EXP-05)
- **Objective**: Determine mathematically whether trades with tight stops ($< 10$ pips) are doomed to negative expectancy solely due to fixed transaction friction ($1.0\text{--}1.4$ pips spread + slippage + commission).
- **Implementation**: Pure post-hoc statistical analysis of `reports/corrected_trade_ledger.csv` ($N = 723$). Requires zero changes to backtest code or strategy rules.
- **Estimated Effort**: 1 day (1–2 hours).
- **Deliverable**: `research/phase_2_market_regimes/reports/cost_drag_analysis.md`.
- **Exit Criteria**: Quantifies exact minimum stop-loss distance required for mathematical survival under Exness/The5ers cost structures.

---

### Stage 2: Asian Range Structural Bounding (EXP-01)
- **Objective**: Test whether eliminating compressed ($< 15$ pip) and exhausted ($> 40$ pip) Asian ranges improves LB-BO-01 and LB-SWEEP-01 on the 60% Training split.
- **Implementation**: Build a clean regime analysis module `app/research/regime_analyzer.py` that evaluates trade performance grouped by Asian range bins.
- **Data Dependency**: Verified local `EURUSD_M15.csv` and `GBPUSD_M15.csv`.
- **Estimated Effort**: 2 days.
- **Deliverable**: `research/phase_2_market_regimes/reports/asian_range_regime_report.md`.

---

### Stage 3: London Open Temporal Decay & Retest Latency (EXP-03)
- **Objective**: Measure whether signals forming early (08:00–08:45) possess superior follow-through compared to late signals (09:00–10:00).
- **Implementation**: Temporal breakdown across candle minutes using existing trade entry timestamps.
- **Estimated Effort**: 1 day.
- **Deliverable**: `research/phase_2_market_regimes/reports/london_timing_decay_report.md`.

---

### Stage 4: Higher-Timeframe Market Structure & H1 Alignment (EXP-02)
- **Objective**: Resample M15 bars to H1 candles and evaluate whether taking breakouts exclusively in the direction of the H1 50-EMA trend restores positive expectancy.
- **Implementation**: Add programmatic H1 resampler and trend classifier strictly in research engine.
- **Estimated Effort**: 2 days.
- **Deliverable**: `research/phase_2_market_regimes/reports/htf_alignment_report.md`.

---

### Stage 5: Daily Volatility Dynamics (EXP-04)
- **Objective**: Map performance against daily 14-period ATR percentiles to determine if edge exists only in specific market volatility regimes.
- **Implementation**: Rolling daily ATR computation; distribution tertile filtering.
- **Estimated Effort**: 1 day.
- **Deliverable**: `research/phase_2_market_regimes/reports/volatility_regime_report.md`.

---

### Stage 6: Macroeconomic News Shock Analysis (EXP-06)
- **Objective**: Test whether filtering out Tier-1 UK/US news announcements prevents cluster stop-outs.
- **Implementation**: Ingest and validate external `macro_events_2024_2026.csv`; map against trade entry times.
- **Estimated Effort**: 2 days (dependent on calendar acquisition).
- **Deliverable**: `research/phase_2_market_regimes/reports/macro_news_shock_report.md`.

---

### Stage 7: Validation Confirmation & Phase 2 Synthesis
- **Objective**: Run surviving candidates from Stages 1–6 strictly **once** against the 20% Validation partition.
- **Decision Verdict**: Formally determine whether a viable, cost-adjusted market edge exists.
- **Deliverable**: `research/phase_2_market_regimes/PHASE_2_FINAL_SYNTHESIS_REPORT.md`.
