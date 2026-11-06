# Phase 2 Research Plan: Controlled Market-Regime & Structural Investigation

**Project:** London Breakout Decision-Support Platform  
**System Baseline:** v0.3.0 (Post-Audit Reconciled True UTC)  
**Status:** Research Planning & Experimental Protocol (Read-Only Planning Phase)  
**Date:** November 2026  

---

## 1. Executive Mission & Strategic Context

Following the completion of the post-audit remediation (which corrected the raw MT5 Unix timestamp offset, enforced adverse stop-gap slippage, resolved intervening breakout state invalidation, and quantized broker step sizing), the true baseline performance of the unfiltered London Breakout (`LB-BO-01`) and Liquidity Sweep (`LB-SWEEP-01`) strategies was established.

### The Problem
Across 50,000 M15 bars (~2.01 years of Exness tick/bar history), every unfiltered baseline configuration failed all pre-registered validation gates:
- **EURUSD LB-BO-01**: $-29.07$ Net R, $0.669$ PF, $36.36\%$ Win Rate, $31.87$ R Drawdown
- **GBPUSD LB-BO-01**: $-42.28$ Net R, $0.640$ PF, $33.08\%$ Win Rate, $52.35$ R Drawdown
- **EURUSD LB-SWEEP-01**: $-11.49$ Net R, $0.927$ PF, $39.44\%$ Win Rate, $25.87$ R Drawdown
- **GBPUSD LB-SWEEP-01**: $-39.15$ Net R, $0.818$ PF, $34.89\%$ Win Rate, $57.06$ R Drawdown

### The Research Question
Is the pervasive negative expectancy of these strategies an intrinsic structural failure of the core setup, or is it caused by naive execution across adverse market regimes (e.g. low-volatility dead sessions, high-friction tight ranges, counter-trend higher-timeframe structures, or major economic release whipsaws)?

### Objective of Phase 2
Phase 2 establishes a **controlled, hypothesis-driven experimental framework** to systematically measure the sensitivity of strategy performance to six market dimensions without overfitting, parameter curve-fitting, or snooping the untouched test set.

---

## 2. Baseline Architecture & Fixed Research Assumptions

To prevent retrospective bias, the following parameters and configurations are frozen as immutable constants throughout Phase 2:

```
[System Baseline v0.3.0 Frozen Parameters]
├── Account Context: The5ers $5,000 funded account research parameters
│   ├── Nominal Risk per Trade: 0.25% ($12.50)
│   ├── Max Daily Loss Limit: 0.50% ($25.00)
│   ├── Drawdown Review Threshold: 3.00% ($150.00)
│   └── Max Account Drawdown Limit: 5.00% ($250.00)
├── Execution Friction Modeling:
│   ├── EURUSD Spread: 0.8 pips ($8.00/lot)
│   ├── GBPUSD Spread: 1.2 pips ($12.00/lot)
│   ├── Round-Turn Commission: $6.00 / lot ($3.00/lot per side)
│   ├── Slippage: 0.2 pips
│   └── Adverse Gap Execution: Clamped to candle open when gapping past stop loss
├── Timing & Session Geometry (Europe/London):
│   ├── Asian Range Accumulation: 00:00 to 07:00 London local (28 M15 bars)
│   ├── London Entry Monitoring Window: 08:00 to 10:00 London local (8 M15 bars)
│   ├── Intraday Hard Cutoff: 16:00 London local
│   └── Max Holding Period: 8.0 hours
├── Lifecycle & Execution Rules:
│   ├── Daily Cap: Max 1 trade per day per symbol
│   ├── Confirmed Bar Execution: Completed candle close (zero repainting)
│   ├── Intrabar Tie-Breaker: Stop loss hit first if both SL and TP touched on same bar
│   └── Lifecycle Invalidation: 5-state lifecycle (closes back inside or opposite side = INVALIDATED)
└── Chronological Dataset Partitioning:
    ├── Development / Training (60%): 2024-10-30 to 2026-01-14 (~312 trading days)
    ├── Validation (20%): 2026-01-15 to 2026-06-10 (~104 trading days)
    └── Untouched Test (20%): 2026-06-11 to 2026-11-04 (~104 trading days) [FROZEN]
```

---

## 3. Research Scope & Six Structural Dimensions

Phase 2 will investigate six specific market hypotheses categorized into structural and environmental factors:

```mermaid
flowchart TD
    subgraph Core ["v0.3.0 Baseline Strategies"]
        BO["LB-BO-01: Breakout & Retest"]
        SW["LB-SWEEP-01: Liquidity Sweep"]
    end

    subgraph Regimes ["Six Controlled Regime Investigations"]
        A["A. Asian Range Characteristics<br/>(Pips, ATR Ratio, Compression)"]
        B["B. Higher-Timeframe Structure<br/>(H1 Trend, EMA Alignment, Swing Proximity)"]
        C["C. London Entry Timing<br/>(Elapsed Open Time, Retest Delay, Decay)"]
        D["D. Volatility Dynamics<br/>(ATR Regimes, Asian/London Expansion)"]
        E["E. Friction & Cost Boundaries<br/>(Spread-to-Range, Stop-to-Cost Drag)"]
        F["F. Economic News Proximity<br/>(High-Impact GBP/USD Releases)"]
    end

    BO --> A & B & C & D & E & F
    SW --> A & B & C & D & E & F
```

1. **Dimension A — Asian Range Characteristics**: Evaluating whether breakout failure stems from ranges that are either too compressed (insufficient liquidity) or excessively stretched (energy already exhausted).
2. **Dimension B — Higher-Timeframe (H1) Market Structure**: Testing whether breakout follow-through requires alignment with prevailing H1 trend structure (e.g. 50 EMA slope or recent swing high/low break).
3. **Dimension C — London Entry Timing**: Investigating temporal decay, identifying whether signals forming within the first 30 minutes of London open exhibit higher momentum than late-session signals (09:30–10:00).
4. **Dimension D — Volatility Regimes**: Measuring performance across low, normal, and elevated volatility regimes categorized by daily ATR percentiles.
5. **Dimension E — Cost Friction Sensitivity**: Quantifying the friction-to-stop drag ratio ($Friction / (Stop\_Distance \times Pip\_Value)$) and assessing whether narrow-range trades are structurally unprofitable purely due to bid/ask drag.
6. **Dimension F — Economic Event Exposure**: Aligning historical high-impact event calendars (CPI, NFP, BoE, FOMC) to test whether news spikes cause immediate false breakouts and stop cascades.

---

## 4. Methodology & Sequencing Protocol

To protect scientific integrity and prevent combinatorial data mining:

1. **Independent Univariate Testing**: Each variable must be isolated and tested individually against the training dataset before any two-variable interactions are considered.
2. **Strict Chronological Separation**:
   - Hypotheses are conceived, implemented, and calibrated strictly on the **60% Development partition**.
   - Promising candidate rules (meeting pre-registered gates) are evaluated **once** on the **20% Validation partition**.
   - The **20% Untouched Test partition remains locked** until Phase 3 final verification.
3. **Pre-Registered Success Criteria**: Success is not defined by raw profit, but by positive validation expectancy ($> 0.00$ Net R), profit factor improvement ($\ge 1.20$), drawdown reduction, and a statistically sufficient sample size ($N \ge 30$ in validation).
4. **Preservation of Negative Results**: All disproven hypotheses and filtered underperformers must be recorded in the permanent experiment registry.

---

## 5. Phase 2 Deliverable Inventory

The planning documentation is organized modularly under `research/phase_2_market_regimes/`:

| Document Name | File Path | Focus Area |
| :--- | :--- | :--- |
| **Phase 2 Research Plan** | `PHASE_2_RESEARCH_PLAN.md` | Strategic framework, scope, baseline constants, and sequencing. |
| **Hypothesis Register** | `HYPOTHESIS_REGISTER.md` | Formal specifications, mathematical formulas, and hypotheses A through F. |
| **Experiment Design** | `EXPERIMENT_DESIGN.md` | Detailed experimental setup, control groups, and statistical metrics. |
| **Data Gap Assessment** | `DATA_GAP_ASSESSMENT.md` | Historical coverage limits, missing fields, and external data requirements. |
| **Overfitting Protocol** | `OVERFITTING_AND_VALIDATION_PROTOCOL.md` | Data partition governance, degrees of freedom controls, and snooping defenses. |
| **Implementation Roadmap** | `PHASE_2_IMPLEMENTATION_ROADMAP.md` | Phased development steps, technical tasks, and dependency graph. |
| **Decision Gate** | `DECISION_GATE.md` | Explicit, quantitative proceed/pivot/kill evaluation criteria. |
