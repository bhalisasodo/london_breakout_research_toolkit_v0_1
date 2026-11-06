# GBPUSD LB-BO-01 Empirical Validation Report

**Symbol:** GBPUSD  
**Strategy Version:** LB-BO-01  
**Dataset Split:** full  
**Total Trades:** 123  
**Generated On:** 2026-11-04 13:39:13  

---

## 1. Executive Performance Summary

| Metric | Result | Target Benchmark | Gate Status |
| :--- | :--- | :--- | :--- |
| **Total Trades** | 123 | $\ge 50$ trades | ✅ PASS |
| **Win Rate** | 29.27% | 40% - 60% | ⚠️ |
| **Profit Factor** | 0.4986 | $\ge 1.30$ | ❌ FAIL |
| **Net Expectancy (Avg R)** | -0.4818 R | $> 0.00$ R | ❌ FAIL |
| **Total Net R** | -59.26 R | $> 0.00$ R | ❌ |
| **Max Drawdown (R)** | 63.15 R | $\le 10.0$ R | ⚠️ HIGH DD |
| **Average Winner** | 1.6366 R | $\approx 2.0$ R | - |
| **Average Loser** | -1.3583 R | $\approx -1.0$ R | - |

> **Overall Protocol Evaluation**: 🔴 DOES NOT CURRENTLY MEET ALL RESEARCH GATES

---

## 2. Directional Performance (Long vs Short)

### Long Trades
- **Trade Count:** 56
- **Total Net R:** -24.63 R
- **Win Rate:** 30.36%
- **Profit Factor:** 0.53

### Short Trades
- **Trade Count:** 67
- **Total Net R:** -34.63 R
- **Win Rate:** 28.36%
- **Profit Factor:** 0.4735

---

## 3. Exit Reason Distribution

| Exit Type | Count | Percentage |
| :--- | :--- | :--- |
| `stop_loss` | 80 | 65.0% |
| `take_profit` | 35 | 28.5% |
| `stop_loss_same_bar` | 7 | 5.7% |
| `time_exit_1600` | 1 | 0.8% |

---

## 4. Transaction Cost Sensitivity Analysis

Evaluating resilience against higher execution friction (spread widening + slippage):

| Cost Multiplier | Total Net R | Average Net R | Win Rate % |
| :--- | :--- | :--- | :--- |
| 1.0x_cost | -59.26 R | -0.4818 R | 29.3% |
| 1.5x_cost | -80.75 R | -0.6565 R | 29.3% |
| 2.0x_cost | -102.25 R | -0.8313 R | 29.3% |

---

## 5. Prop Firm Readiness Considerations (The5ers $5k Challenge)
- **Account size:** $5,000
- **Risk per trade:** 0.25% ($12.50)
- **Daily loss threshold:** 0.50% ($25.00)
- **Maximum drawdown rule:** 5.0% ($250.00)
- **Internal review threshold:** 3.0% ($150.00)

*Notice: This system is strictly for research and strategy validation. Never purchase a prop firm challenge before validating across full out-of-sample datasets and forward demo testing.*
