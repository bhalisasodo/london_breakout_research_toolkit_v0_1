# Cost Attribution Report: Decomposition of Transaction Friction

**Project:** London Breakout Decision-Support Platform  
**Baseline Version:** v0.3.0 (Corrected UTC Baseline)  
**Phase:** Phase 2.5 Independent Quantitative Audit  
**Document Status:** Complete Audit Reconciliation  
**Date:** November 6, 2026  

---

## 1. Executive Summary & Audit Question

In the Phase 2 research report (`cost_drag_analysis.md`), a headline figure of **$-152.46$ R** was associated with High-Drag trades ($Stop < 9\text{ pips}$). 

This audit investigates the precise attribution of this figure:
1. Does $-152.46$ R represent gross trading failure or the cumulative deduction of transaction friction?
2. What are the independent contributions of spread, slippage, and commission?
3. How do these cost components behave across friction tiers and reconcile against the master trade ledger?

### Primary Audit Verdict:
The $-152.46$ R loss on tight-stop trades is **entirely attributable to transaction friction**. 
- Across the 503 trades with stops $< 9.33$ pips, the **Gross P&L before costs was $+1.01$ R** (breakeven).
- Deducted transaction friction totaled **$153.47$ R** ($131.55$ R spread $+ 21.92$ R slippage).
- Therefore, the $-152.46$ R net outcome represents the **net loss after transaction costs**, while the **actual incremental loss caused directly by transaction costs was $153.47$ R**. Without friction, these trades were net positive.

---

## 2. Mathematical Cost Modeling in Baseline v0.3.0

In the reference backtest engine (`app/backtesting/engine.py` and `app/backtesting/costs.py`):
- `pip_size` = $0.0001$
- `default_spread_pips` = $1.2\text{ pips}$
- `slippage_pips` = $0.2\text{ pips}$
- `total_cost_pips` = $1.4\text{ pips}$
- Position sizing: $Risk_{USD} = \$12.50$ ($0.25\%$ of $\$5,000$ account).
- For a stop distance of $S$ pips, lots are quantized: $Lots = \lfloor \frac{12.50}{S \times 10} \times 100 \rfloor / 100$.

### Component Formulas:
$$\text{Gross R} = \text{Direction} \times \frac{Price_{Exit} - Price_{Entry}}{Price_{Stop} - Price_{Entry}}$$
$$\text{Spread Cost (R)} = \frac{Spread_{Pips}}{Stop\_Distance_{Pips}} = \frac{1.2}{S}$$
$$\text{Slippage Cost (R)} = \frac{Slippage_{Pips}}{Stop\_Distance_{Pips}} = \frac{0.2}{S}$$
$$\text{Engine Cost (R)} = \text{Spread Cost (R)} + \text{Slippage Cost (R)} = \frac{1.4}{S}$$
$$\text{Commission (USD)} = Lots \times \$6.00 \implies \text{Commission Cost (R)} = \frac{Commission_{USD}}{\$12.50}$$
$$\text{Net R} = \text{Gross R} - \text{Engine Cost (R)}$$

> [!IMPORTANT]
> **Audit Reconciliation Note on Commission**:
> In the v0.3.0 backtest engine, `commission_usd` was logged to the trade ledger and incorporated into `equity_usd`, but `net_r` in the trade ledger was calculated strictly as $\text{Gross R} - \text{Engine Cost (R)}$. If commission were also subtracted from the R-multiple column, the total friction would increase by an additional $74.71$ R across the 723 trades.

---

## 3. Full-Sample Transaction Cost Reconciliation (723 Trades)

Reconciliation of all 723 trades in `reports/corrected_trade_ledger.csv`:

| Component | Total Pips | Total in R-Multiples | Average per Trade (R) | % of Total Friction | Ledger Column |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Gross Trade Outcome** | N/A | **+56.14 Gross R** | +0.0776 R | N/A | `gross_r` |
| **Spread Friction** | 867.6 pips | **-152.69 R** | -0.2112 R | 85.7% | Derived ($1.2 / S$) |
| **Slippage Friction** | 144.6 pips | **-25.45 R** | -0.0352 R | 14.3% | Derived ($0.2 / S$) |
| **Total Engine Friction** | 1,012.2 pips | **-178.14 R** | -0.2464 R | 100.0% | `cost_r` |
| **Recorded Net Outcome** | N/A | **-122.00 Net R** | -0.1687 R | N/A | `net_r` |
| *Commission (Unapplied to R)* | N/A | *-74.71 R ($933.90)* | -0.1033 R | N/A | `commission_usd` |
| *Net Outcome if Comm in R* | N/A | *-196.71 Net R* | -0.2721 R | N/A | `dollar_pnl / 12.5` |

$$\text{Gross R (+56.14 R)} - \text{Engine Cost R (178.14 R)} = \text{Recorded Net R (-122.00 R)}$$
The mathematical identity holds to 4 decimal places across all 723 rows.

---

## 4. Friction Tier Attribution Breakdown

The trades are segmented into three pre-registered friction tiers based on friction drag percentage ($Friction\_Ratio = \frac{1.4}{Stop} \times 100\%$):
- **High Drag Tier**: $Friction > 15\%$ ($Stop < 9.33\text{ pips}$)
- **Moderate Drag Tier**: $8\% \le Friction \le 15\%$ ($9.33\text{ pips} \le Stop \le 17.5\text{ pips}$)
- **Low Drag Tier**: $Friction < 8\%$ ($Stop > 17.5\text{ pips}$)

| Friction Tier | Trade Count | % of All Trades | Avg Stop (pips) | Avg Friction Drag | Gross R Total | Spread Cost (R) | Slippage Cost (R) | Total Cost (R) | Net R Total | Net Expectancy (R) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **High Drag ($Stop < 9.33\text{p}$)** | 503 | 69.6% | 5.59 pips | 30.51% | **+1.01 R** | -131.55 R | -21.92 R | **-153.47 R** | **-152.46 R** | -0.3031 R |
| **Moderate Drag ($9.33\text{--}17.5\text{p}$)** | 191 | 26.4% | 12.11 pips | 11.93% | **+43.62 R** | -19.53 R | -3.25 R | **-22.78 R** | **+20.84 R** | +0.1091 R |
| **Low Drag ($Stop > 17.5\text{p}$)** | 29 | 4.0% | 23.01 pips | 6.54% | **+11.51 R** | -1.61 R | -0.27 R | **-1.88 R** | **+9.62 R** | +0.3318 R |
| **Total / Overall** | **723** | **100.0%** | **8.02 pips** | **24.64%** | **+56.14 R** | **-152.69 R** | **-25.45 R** | **-178.14 R** | **-122.00 R** | **-0.1687 R** |

---

## 5. Key Findings & Insights

1. **The Core Mechanism of Baseline Failure**:
   The baseline strategies are not generating losing setups in raw price terms ($+56.14$ Gross R across 723 trades). However, **69.6% of trade entries produce stops so tight ($5.59$ pips average) that friction consumes $30.5\%$ of every trade**. On a 2:1 R:R target, a $30.5\%$ drag requires a win rate $> 44.5\%$ merely to break even.
2. **Attribution of $-152.46$ R**:
   The headline figure of $-152.46$ R represents the **net outcome** of the High Drag cohort. The **pure transaction cost deduction** for this cohort was $153.47$ R. Before costs, these 503 trades broke even ($+1.01$ Gross R).
3. **Friction Disparity**:
   The High Drag tier absorbed **$86.2\%$ of all transaction costs** ($153.47$ R out of $178.14$ R total), while accounting for only $69.6\%$ of trade volume.
