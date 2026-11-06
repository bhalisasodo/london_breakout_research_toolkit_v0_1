# GBPUSD LB-SWEEP-01 Empirical Validation Report

**Symbol:** GBPUSD  
**Strategy Version:** LB-SWEEP-01  
**Dataset Split:** full  
**Total Trades:** 218  
**Generated On:** 2026-11-04 13:39:13  

---

## 1. Executive Performance Summary

| Metric | Result | Target Benchmark | Gate Status |
| :--- | :--- | :--- | :--- |
| **Total Trades** | 218 | $\ge 50$ trades | ✅ PASS |
| **Win Rate** | 32.11% | 40% - 60% | ⚠️ |
| **Profit Factor** | 0.6648 | $\ge 1.30$ | ❌ FAIL |
| **Net Expectancy (Avg R)** | -0.2779 R | $> 0.00$ R | ❌ FAIL |
| **Total Net R** | -60.59 R | $> 0.00$ R | ❌ |
| **Max Drawdown (R)** | 74.61 R | $\le 10.0$ R | ⚠️ HIGH DD |
| **Average Winner** | 1.7163 R | $\approx 2.0$ R | - |
| **Average Loser** | -1.2211 R | $\approx -1.0$ R | - |

> **Overall Protocol Evaluation**: 🔴 DOES NOT CURRENTLY MEET ALL RESEARCH GATES

---

## 2. Directional Performance (Long vs Short)

### Long Trades
- **Trade Count:** 108
- **Total Net R:** -26.38 R
- **Win Rate:** 33.33%
- **Profit Factor:** 0.6974

### Short Trades
- **Trade Count:** 110
- **Total Net R:** -34.20 R
- **Win Rate:** 30.91%
- **Profit Factor:** 0.6344

---

## 3. Exit Reason Distribution

| Exit Type | Count | Percentage |
| :--- | :--- | :--- |
| `stop_loss` | 142 | 65.1% |
| `take_profit` | 67 | 30.7% |
| `stop_loss_same_bar` | 6 | 2.8% |
| `time_exit_1600` | 3 | 1.4% |

---

## 4. Transaction Cost Sensitivity Analysis

Evaluating resilience against higher execution friction (spread widening + slippage):

| Cost Multiplier | Total Net R | Average Net R | Win Rate % |
| :--- | :--- | :--- | :--- |
| 1.0x_cost | -60.59 R | -0.2779 R | 32.1% |
| 1.5x_cost | -85.16 R | -0.3907 R | 32.1% |
| 2.0x_cost | -109.74 R | -0.5034 R | 32.1% |

---

## 5. Prop Firm Readiness Considerations (The5ers $5k Challenge)
- **Account size:** $5,000
- **Risk per trade:** 0.25% ($12.50)
- **Daily loss threshold:** 0.50% ($25.00)
- **Maximum drawdown rule:** 5.0% ($250.00)
- **Internal review threshold:** 3.0% ($150.00)

*Notice: This system is strictly for research and strategy validation. Never purchase a prop firm challenge before validating across full out-of-sample datasets and forward demo testing.*
