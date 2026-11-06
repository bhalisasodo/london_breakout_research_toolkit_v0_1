# EURUSD LB-BO-01 Empirical Validation Report

**Symbol:** EURUSD  
**Strategy Version:** LB-BO-01  
**Dataset Split:** full  
**Total Trades:** 119  
**Generated On:** 2026-11-04 13:39:13  

---

## 1. Executive Performance Summary

| Metric | Result | Target Benchmark | Gate Status |
| :--- | :--- | :--- | :--- |
| **Total Trades** | 119 | $\ge 50$ trades | ✅ PASS |
| **Win Rate** | 23.53% | 40% - 60% | ⚠️ |
| **Profit Factor** | 0.3485 | $\ge 1.30$ | ❌ FAIL |
| **Net Expectancy (Avg R)** | -0.7207 R | $> 0.00$ R | ❌ FAIL |
| **Total Net R** | -85.76 R | $> 0.00$ R | ❌ |
| **Max Drawdown (R)** | 84.39 R | $\le 10.0$ R | ⚠️ HIGH DD |
| **Average Winner** | 1.6386 R | $\approx 2.0$ R | - |
| **Average Loser** | -1.4466 R | $\approx -1.0$ R | - |

> **Overall Protocol Evaluation**: 🔴 DOES NOT CURRENTLY MEET ALL RESEARCH GATES

---

## 2. Directional Performance (Long vs Short)

### Long Trades
- **Trade Count:** 49
- **Total Net R:** -35.35 R
- **Win Rate:** 24.49%
- **Profit Factor:** 0.3551

### Short Trades
- **Trade Count:** 70
- **Total Net R:** -50.42 R
- **Win Rate:** 22.86%
- **Profit Factor:** 0.3439

---

## 3. Exit Reason Distribution

| Exit Type | Count | Percentage |
| :--- | :--- | :--- |
| `stop_loss` | 85 | 71.4% |
| `take_profit` | 28 | 23.5% |
| `stop_loss_same_bar` | 6 | 5.0% |

---

## 4. Transaction Cost Sensitivity Analysis

Evaluating resilience against higher execution friction (spread widening + slippage):

| Cost Multiplier | Total Net R | Average Net R | Win Rate % |
| :--- | :--- | :--- | :--- |
| 1.0x_cost | -85.76 R | -0.7207 R | 23.5% |
| 1.5x_cost | -111.14 R | -0.9340 R | 23.5% |
| 2.0x_cost | -136.52 R | -1.1473 R | 23.5% |

---

## 5. Prop Firm Readiness Considerations (The5ers $5k Challenge)
- **Account size:** $5,000
- **Risk per trade:** 0.25% ($12.50)
- **Daily loss threshold:** 0.50% ($25.00)
- **Maximum drawdown rule:** 5.0% ($250.00)
- **Internal review threshold:** 3.0% ($150.00)

*Notice: This system is strictly for research and strategy validation. Never purchase a prop firm challenge before validating across full out-of-sample datasets and forward demo testing.*
