# EURUSD LB-SWEEP-01 Empirical Validation Report

**Symbol:** EURUSD  
**Strategy Version:** LB-SWEEP-01  
**Dataset Split:** full  
**Total Trades:** 216  
**Generated On:** 2026-11-04 13:39:13  

---

## 1. Executive Performance Summary

| Metric | Result | Target Benchmark | Gate Status |
| :--- | :--- | :--- | :--- |
| **Total Trades** | 216 | $\ge 50$ trades | ✅ PASS |
| **Win Rate** | 31.48% | 40% - 60% | ⚠️ |
| **Profit Factor** | 0.6228 | $\ge 1.30$ | ❌ FAIL |
| **Net Expectancy (Avg R)** | -0.3211 R | $> 0.00$ R | ❌ FAIL |
| **Total Net R** | -69.37 R | $> 0.00$ R | ❌ |
| **Max Drawdown (R)** | 70.30 R | $\le 10.0$ R | ⚠️ HIGH DD |
| **Average Winner** | 1.6841 R | $\approx 2.0$ R | - |
| **Average Loser** | -1.2425 R | $\approx -1.0$ R | - |

> **Overall Protocol Evaluation**: 🔴 DOES NOT CURRENTLY MEET ALL RESEARCH GATES

---

## 2. Directional Performance (Long vs Short)

### Long Trades
- **Trade Count:** 117
- **Total Net R:** -49.33 R
- **Win Rate:** 28.21%
- **Profit Factor:** 0.5288

### Short Trades
- **Trade Count:** 99
- **Total Net R:** -20.03 R
- **Win Rate:** 35.35%
- **Profit Factor:** 0.747

---

## 3. Exit Reason Distribution

| Exit Type | Count | Percentage |
| :--- | :--- | :--- |
| `stop_loss` | 145 | 67.1% |
| `take_profit` | 65 | 30.1% |
| `time_exit_1600` | 3 | 1.4% |
| `stop_loss_same_bar` | 3 | 1.4% |

---

## 4. Transaction Cost Sensitivity Analysis

Evaluating resilience against higher execution friction (spread widening + slippage):

| Cost Multiplier | Total Net R | Average Net R | Win Rate % |
| :--- | :--- | :--- | :--- |
| 1.0x_cost | -69.37 R | -0.3211 R | 31.5% |
| 1.5x_cost | -96.06 R | -0.4447 R | 31.5% |
| 2.0x_cost | -122.75 R | -0.5683 R | 31.5% |

---

## 5. Prop Firm Readiness Considerations (The5ers $5k Challenge)
- **Account size:** $5,000
- **Risk per trade:** 0.25% ($12.50)
- **Daily loss threshold:** 0.50% ($25.00)
- **Maximum drawdown rule:** 5.0% ($250.00)
- **Internal review threshold:** 3.0% ($150.00)

*Notice: This system is strictly for research and strategy validation. Never purchase a prop firm challenge before validating across full out-of-sample datasets and forward demo testing.*
