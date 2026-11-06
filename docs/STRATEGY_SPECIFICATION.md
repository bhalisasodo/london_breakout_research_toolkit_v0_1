# Strategy Specifications: LB-BO-01 and LB-SWEEP-01

## 1. System Parameters & Calibration
- **Timezone Reference**: `Europe/London` (accounts dynamically for GMT/BST transitions)
- **Target Prop Evaluation Profile**: The5ers $5,000 High-Stakes / Bootcamp Challenge
- **Risk per Trade**: 0.25% ($12.50 on $5,000 balance)
- **Internal Daily Loss Limit**: 0.50% ($25.00 on $5,000 balance)
- **Internal Drawdown Review Threshold**: 3.00% ($150.00 on $5,000 balance)
- **Maximum Daily Trades**: 1 trade per pair per London trading day
- **Intraday Session Cutoff**: Force flat at 16:00 London time

---

## 2. LB-BO-01: Breakout & Retest Model

### Asian Session Consolidation
- **Window**: 00:00:00 to 06:59:59 London local time.
- **Asian High ($H_A$)**: $\max(High_i)$ for all bars in Asian window.
- **Asian Low ($L_A$)**: $\min(Low_i)$ for all bars in Asian window.
- **Asian Range ($R_A$)**: $(H_A - L_A) / \text{PipSize}$.
- **Midpoint ($M_A$)**: $(H_A + L_A) / 2.0$.

### London Breakout Monitoring Window
- **Window**: 08:00:00 to 09:59:59 London local time.

### Bullish Breakout Confirmation
A valid breakout candle at index $k$ requires:
1. $Close_k > H_A + \text{BreakoutBuffer}$ (where buffer = 0.5 pips).
2. $\text{BodyRatio}_k = \frac{|Close_k - Open_k|}{High_k - Low_k} \ge 0.55$.
3. Bar must be confirmed closed (`barstate.isconfirmed`).

### Bullish Retest Entry
On a subsequent bar $j > k$ within the entry window:
1. $Low_j \le H_A + \text{RetestTolerance}$ (where tolerance = 2.0 pips).
2. $Close_j > H_A$ (closes back above the broken level).
3. **Entry**: At the close of bar $j$.
4. **Stop Loss**: $Low_j - \text{StopBuffer}$ (where stop buffer = 1.0 pip).
5. **Take Profit**: $Entry + 2.0 \times (Entry - StopLoss)$.

### Bearish Inverse
1. Breakout: $Close_k < L_A - \text{BreakoutBuffer}$ with $\text{BodyRatio}_k \ge 0.55$.
2. Retest on bar $j > k$: $High_j \ge L_A - \text{RetestTolerance}$ and $Close_j < L_A$.
3. **Stop Loss**: $High_j + \text{StopBuffer}$.
4. **Take Profit**: $Entry - 2.0 \times (StopLoss - Entry)$.

---

## 3. LB-SWEEP-01: Liquidity-Sweep Reversal Model

Designed to capture failed breakouts and false stop-runs beyond the Asian session range. Results are maintained strictly separate from LB-BO-01.

### Bearish Sweep (Short Entry)
During 08:00 to 10:00 London window:
1. $High_j \ge H_A + \text{BreakoutBuffer}$ (price pierced buy-stops above Asian high).
2. $Close_j < H_A$ (candle rejected and closed back inside Asian range).
3. **Entry**: At close of bar $j$.
4. **Stop Loss**: $High_j + \text{StopBuffer}$.
5. **Take Profit**: $Entry - 2.0 \times (StopLoss - Entry)$.

### Bullish Sweep (Long Entry)
During 08:00 to 10:00 London window:
1. $Low_j \le L_A - \text{BreakoutBuffer}$ (price pierced sell-stops below Asian low).
2. $Close_j > L_A$ (candle rejected and closed back inside Asian range).
3. **Entry**: At close of bar $j$.
4. **Stop Loss**: $Low_j - \text{StopBuffer}$.
5. **Take Profit**: $Entry + 2.0 \times (Entry - StopLoss)$.

---

## 4. Execution Simulation Rules
1. **Conservative Intrabar Resolution**: If a candle's $High \ge \text{Target}$ and $Low \le \text{Stop}$ within the same bar, the backtester assumes the **Stop Loss was triggered first**.
2. **Session Force Flat**: Any open position remaining active at 16:00 London local time is closed at the 16:00 bar close.
3. **Transaction Costs**:
   - Spread: 0.8 pips (EURUSD) / 1.2 pips (GBPUSD).
   - Commission: $6.00 per lot round-turn.
   - Slippage: 0.2 pips.
   - Deducted from net R-multiples and dollar P&L.
