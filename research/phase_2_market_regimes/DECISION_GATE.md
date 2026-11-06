# Decision Gate: Quantitative Evaluation Criteria & Kill Switches

**Project:** London Breakout Decision-Support Platform  
**System Baseline:** v0.3.0  
**Phase:** Phase 2 Controlled Research  
**Document Status:** Formal Gating Standard  

---

## 1. Overview & Gating Philosophy

To prevent research inertia and ensure capital protection, every hypothesis and candidate filter must pass through explicit, pre-registered **Quantitative Decision Gates**.

A candidate filter is never promoted based on visual appeal or anecdotal performance. It must satisfy rigorous numerical criteria at each checkpoint. If all hypotheses fail the Validation Gate, the system will formally conclude that retail London Breakout strategies possess **no exploitable edge** under realistic trading costs.

---

## 2. Gate Hierarchy & Decision Matrix

```mermaid
flowchart TD
    Start["Univariate Hypothesis Evaluation (Training 60%)"] --> Gate1{"Gate 1: Training Gate<br/>• Net Expectancy ≥ -0.05 R<br/>• PF ≥ 1.10<br/>• N ≥ 30 trades<br/>• p < 0.05"}
    
    Gate1 -- "FAIL" --> Reject["REJECT / FALSIFY<br/>Permanently log in negative registry"]
    Gate1 -- "N < 30" --> Inconclusive["INCONCLUSIVE<br/>Insufficient sample size"]
    Gate1 -- "PASS" --> Gate2{"Gate 2: Validation Gate<br/>(One-Pass Out-of-Sample 20%)<br/>• Net Expectancy > 0.00 R<br/>• PF ≥ 1.25<br/>• Max DD ≤ 12.0 R<br/>• N ≥ 15 trades"}
    
    Gate2 -- "FAIL" --> Reject
    Gate2 -- "PASS" --> Candidate["PROMOTED CANDIDATE<br/>Advance to Phase 3 Final Protocol"]
```

---

## 3. Explicit Numerical Criteria

### Gate 1: Development / Training Gate (Evaluated on 60% Train Split)
To qualify for a single out-of-sample validation test, a candidate filter must satisfy **all** of the following conditions on the training split:

| Metric | Required Threshold | Rationalization |
| :--- | :--- | :--- |
| **Sample Size ($N_{train}$)** | $\ge 30\text{ trades}$ | Prevents small-sample curve-fitting on rare outlier days. |
| **Net Expectancy Shift ($\Delta \mathbb{E}[R]$)** | $\ge +0.10\text{ R improvement}$ | The improvement must be substantial enough to overcome selection penalty. |
| **Absolute Net Expectancy ($\mathbb{E}[R]_{train}$)** | $\ge -0.05\text{ R}$ | Must bring the training performance within striking distance of breakeven. |
| **Profit Factor ($PF_{train}$)** | $\ge 1.05$ | Gross winning R must exceed gross losing R on the development set. |
| **Statistical Significance** | $p < 0.05$ (Welch's t-test) | Treatment mean R must be significantly higher than Control baseline. |
| **Drawdown Reduction** | $\ge 25\%$ reduction in Max DD (R) | Filter must eliminate severe cluster loss runs. |

*Action if Gate 1 fails*: **IMMEDIATE REJECTION**. The hypothesis is marked as falsified. No validation evaluation is permitted.

---

### Gate 2: Validation Confirmation Gate (Evaluated on 20% Val Split)
The candidate filter is run **once** against the 20% Validation split (2026-01-15 to 2026-06-10). It must satisfy **all** of the following conditions:

| Metric | Required Threshold | Rationalization |
| :--- | :--- | :--- |
| **Validation Net Expectancy ($\mathbb{E}[R]_{val}$)** | **$> 0.00\text{ Net R}$** | **MANDATORY**: Strategy must demonstrate actual out-of-sample profitability. |
| **Validation Profit Factor ($PF_{val}$)** | $\ge 1.25$ | Out-of-sample profit factor must satisfy minimum institutional threshold. |
| **Validation Sample Size ($N_{val}$)** | $\ge 15\text{ trades}$ | Ensures market regime presented sufficient occurrences in validation period. |
| **Validation Drawdown Containment** | $\le 12.0\text{ R}$ | Under The5ers $5k / 0.25\%$ risk, $12\text{ R} = 3.0\%$ review threshold. |
| **Consistency Ratio ($PF_{val} / PF_{train}$)** | $\ge 0.75$ | Severe degradation ($> 25\%$ drop) signals training overfit. |

*Action if Gate 2 fails*: **REJECT CANDIDATE**. The filter failed out-of-sample confirmation. Do NOT re-tune parameters to fit validation.

---

## 4. Platform-Level Kill Switches & Stopping Rules

The quantitative research project will be **permanently halted** if any of the following stopping rules trigger:

1. **The Comprehensive Falsification Rule**:
   If all six core hypotheses (Asian Range, HTF Structure, Entry Timing, Volatility, Cost Drag, News Shock) fail Gate 1 on the training partition, research is stopped. The formal verdict will document that the London Breakout structure possesses no statistical edge on EURUSD or GBPUSD after retail friction.
2. **The Validation Failure Rule**:
   If candidate filters passing Gate 1 systematically produce negative net expectancy on the Validation partition across both currency pairs, all research is terminated.
3. **The Data Integrity Violation Rule**:
   If any researcher fabricates market candles, modifies historical timestamps, or snoops the 20% Untouched Test partition, the experiment is instantly disqualified.
4. **The Capital Preservation Imperative**:
   Under no circumstances will a live funded account challenge be recommended while net expectancy remains $\le 0.00$ R.
