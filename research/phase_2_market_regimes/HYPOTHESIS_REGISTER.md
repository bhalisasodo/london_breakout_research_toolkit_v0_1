# Hypothesis Register: Market-Regime & Structural Explanations

**Project:** London Breakout Decision-Support Platform  
**System Baseline:** v0.3.0  
**Phase:** Phase 2 Controlled Research  
**Document Status:** Formal Pre-Registration  

---

## 1. Overview & Pre-Registration Discipline

This Hypothesis Register formally documents all potential explanations for the baseline underperformance of `LB-BO-01` and `LB-SWEEP-01`. Each hypothesis is assigned a unique identifier, an economic/market rationale, explicit mathematical variables, affected strategies, data requirements, and falsification criteria.

No hypothesis may be evaluated retrospectively or altered after viewing test outcomes.

---

## 2. Hypothesis Catalog

### Group A: Asian Session Range Characteristics

#### HYP-A1: Asian Range Size Boundary Effect (Absolute Pips)
- **Problem Observation**: The baseline strategy trades regardless of Asian range width. In tiny ranges ($< 15$ pips), false breakouts occur due to random noise. In massive ranges ($> 50$ pips), daily directional range is already depleted before London opens.
- **Hypothesis**: Breakout follow-through (`LB-BO-01`) is positively correlated with an optimal "Goldilocks" Asian range ($20 \le Range_{Asian} \le 40$ pips for EURUSD; $25 \le Range_{Asian} \le 50$ pips for GBPUSD). Conversely, Liquidity Sweeps (`LB-SWEEP-01`) perform superiorly when Asian ranges are extended ($> 45$ pips) and ripe for mean reversion.
- **Mathematical Definition**:
  $$Range_{Asian} = \frac{High_{Asian} - Low_{Asian}}{Pip\_Size}$$
  - Regime A1.1 (Compressed): $Range_{Asian} < 15\text{ pips}$
  - Regime A1.2 (Normal): $15 \le Range_{Asian} \le 40\text{ pips}$
  - Regime A1.3 (Expanded): $Range_{Asian} > 40\text{ pips}$
- **Affected Strategies**: LB-BO-01 (Primary), LB-SWEEP-01 (Secondary).
- **Required Data**: M15 OHLC (existing).
- **Falsification / Kill Rule**: If Normal regime win rate or net expectancy on Development split is not statistically higher than Compressed/Expanded regimes ($p > 0.10$), reject hypothesis.

#### HYP-A2: Asian Range Relative to Daily Volatility (ATR Ratio)
- **Problem Observation**: Absolute pip thresholds fail across changing macro volatility regimes (e.g., 2024 low volatility vs 2025 high volatility).
- **Hypothesis**: The ratio of Asian session range to the 14-day Daily ATR ($ATR_{14}^{D1}$) indicates whether the overnight session accumulated sufficient energy without exhausting daily range. Breakouts require $0.20 \le \frac{Range_{Asian}}{ATR_{14}^{D1}} \le 0.45$. If the ratio exceeds $0.50$, the daily range is largely consumed, leading to failure/reversal.
- **Mathematical Definition**:
  $$Ratio_{Asian/ATR} = \frac{High_{Asian} - Low_{Asian}}{ATR_{14}^{D1}}$$
- **Affected Strategies**: LB-BO-01, LB-SWEEP-01.
- **Required Data**: M15 OHLC + daily resampled ATR (existing).
- **Falsification Rule**: Reject if filtering by $0.20 \le Ratio \le 0.45$ fails to increase LB-BO-01 profit factor by at least $+0.20$ on training data.

#### HYP-A3: Pre-London Opening Price Position (Drift Bias)
- **Problem Observation**: Breakouts occurring when price was already sitting pinned at the Asian High at 06:45 London often lack momentum because institutional accumulation occurred overnight.
- **Hypothesis**: Clean breakouts require price to travel across the range before breaking out. A breakout to the upside is more sustainable if the 07:45 pre-London candle opens in the lower half of the Asian range ($Close_{07:45} < Midpoint_{Asian}$).
- **Mathematical Definition**:
  $$RelPos = \frac{Close_{07:45} - Low_{Asian}}{High_{Asian} - Low_{Asian}}$$
  - Long Breakout Qualified if $RelPos < 0.60$
  - Short Breakout Qualified if $RelPos > 0.40$
- **Affected Strategies**: LB-BO-01.
- **Required Data**: M15 OHLC (existing).

---

### Group B: Higher-Timeframe Market Structure (HTF)

#### HYP-B1: H1 Trend Alignment (Moving Average Direction)
- **Problem Observation**: Baseline rules trade long breakouts into strong downward hourly trends, resulting in immediate structural rejections.
- **Hypothesis**: Long breakouts (`LB-BO-01`) have positive expectancy only when price is above the 50-period Exponential Moving Average on the 1-hour timeframe ($Close_{H1} > EMA_{50}^{H1}$) and the EMA slope is non-negative. Short breakouts require $Close_{H1} < EMA_{50}^{H1}$. Conversely, `LB-SWEEP-01` reversals thrive when fading breakouts that move *against* the H1 trend.
- **Mathematical Definition**:
  $$Alignment_{Long} = \mathbb{I}(Close_{H1} > EMA_{50}^{H1} \land EMA_{50}^{H1}[t] \ge EMA_{50}^{H1}[t-1])$$
- **Affected Strategies**: LB-BO-01 (Trend-following filter), LB-SWEEP-01 (Counter-breakout filter).
- **Required Data**: M15 OHLC resampled to H1 (existing).
- **Falsification Rule**: Reject if counter-trend breakouts exhibit equal or superior expectancy to trend-aligned breakouts on training split.

#### HYP-B2: Proximity to Key Daily Swing Structure (Prior Day High/Low)
- **Problem Observation**: Asian high/low often forms immediately below the Previous Day High (PDH) or above Previous Day Low (PDL). A breakout of the Asian high into PDH encounters immediate institutional sell liquidity.
- **Hypothesis**: If distance from Asian High to PDH is less than 1.5R (average trade risk), upside breakout potential is truncated. Breakouts require clearance: $|PDH - Asian_{High}| \ge 1.5 \times Risk_{Pips}$.
- **Mathematical Definition**:
  $$Clearance_{Long} = PDH - Asian_{High} \ge 1.5 \times (Entry - Stop)$$
- **Affected Strategies**: LB-BO-01.
- **Required Data**: Daily resampled High/Low (existing).

---

### Group C: London Entry Window Timing & Temporal Decay

#### HYP-C1: Breakout Window Decay (Early vs Late London Open)
- **Problem Observation**: The 08:00 to 10:00 London monitoring window contains 8 M15 candles. Institutional volume peaks in the first 45 minutes (08:00–08:45).
- **Hypothesis**: Breakouts confirmed between 08:00 and 08:45 London time have significantly higher velocity and win rate than late signals (09:15–09:45). Late signals represent low-volume drift or exhausted moves subject to New York pre-market reversals.
- **Mathematical Definition**:
  $$Minute_{BO} = Hour_{BO} \times 60 + Min_{BO}$$
  - Early Window: $480 \le Minute_{BO} \le 525$ (08:00 to 08:45)
  - Late Window: $540 \le Minute_{BO} \le 585$ (09:00 to 09:45)
- **Affected Strategies**: LB-BO-01, LB-SWEEP-01.
- **Required Data**: M15 timestamp (existing).
- **Falsification Rule**: Reject if Late Window expectancy is equal to or greater than Early Window expectancy.

#### HYP-C2: Retest Latency (Elapsed Time to Fill)
- **Problem Observation**: If price takes 5 or 6 candles to retest the Asian boundary after breaking out, the initial momentum has dissolved into consolidation.
- **Hypothesis**: High-quality breakout-retests occur within 1 to 2 candles ($15\text{–}30$ minutes) of the breakout bar. Retests occurring $\ge 3$ bars after breakout represent sluggish drift with negative expectancy.
- **Mathematical Definition**:
  $$\Delta Bar_{Retest} = BarIndex_{Retest} - BarIndex_{Breakout}$$
  - Filter Rule: $\Delta Bar_{Retest} \le 2$
- **Affected Strategies**: LB-BO-01.
- **Required Data**: M15 bar indexing (existing).

---

### Group D: Volatility Dynamics

#### HYP-D1: Intraday Volatility Expansion Ratio (London vs Asia)
- **Problem Observation**: When the London opening candle (08:00–08:15) displays lower range than the average Asian session candle, it signifies an absence of institutional opening interest.
- **Hypothesis**: A valid breakout requires volume and range expansion at the London open: the range of the 08:00 or 08:15 candle must exceed $1.5 \times$ the average Asian session candle range ($\overline{Range}_{Asian}$).
- **Mathematical Definition**:
  $$Range_{08:00} \ge 1.5 \times \left(\frac{1}{28}\sum_{i \in Asian} (High_i - Low_i)\right)$$
- **Affected Strategies**: LB-BO-01, LB-SWEEP-01.
- **Required Data**: M15 OHLC (existing).

---

### Group E: Transaction Cost Friction & Stop-Loss Distance

#### HYP-E1: Friction-to-Risk Drag Threshold
- **Problem Observation**: Strategy transaction costs are fixed at 1.0–1.4 pips total ($0.8\text{--}1.2$ spread $+ 0.2$ slippage $+ 0.06$ commission equiv). When stop loss distance is tight (e.g. 5–7 pips), friction represents $15\%\text{--}25\%$ of trade risk.
- **Hypothesis**: The strategy cannot achieve positive expectancy when trade risk is $< 10$ pips due to mathematical friction drag. Conversely, trades with stop distance $\ge 12$ pips experience $< 10\%$ friction drag and have significantly higher net expectancy.
- **Mathematical Definition**:
  $$Drag_{Pct} = \frac{Cost_{Total\_Pips}}{Stop\_Distance_{Pips}} \times 100\%$$
  - Filter: $Drag_{Pct} \le 12.0\%$ (equivalent to $Stop\_Distance \ge 10\text{ pips}$ for EURUSD)
- **Affected Strategies**: Both LB-BO-01 and LB-SWEEP-01.
- **Required Data**: Trade ledger stop distances (existing).

---

### Group F: High-Impact Macroeconomic Event Exposure

#### HYP-F1: News Announcement Shock Window
- **Problem Observation**: Major economic announcements (UK CPI/GDP at 07:00 UTC / 08:00 London; ECB announcements; US NFP/CPI) generate violent two-way spikes that trigger breakout orders and immediately stop them out.
- **Hypothesis**: Excluding trading days with Tier-1 macroeconomic releases scheduled within $\pm 60$ minutes of the London open (07:00 to 09:00 London) will eliminate extreme outlier losses and clustered stop-outs.
- **Mathematical Definition**:
  $$NewsShock = \mathbb{I}(\exists Release \in Tier1 \text{ with } |Time_{Release} - Time_{Entry}| \le 60\text{ min})$$
  - Filter: Trade only when $NewsShock == 0$.
- **Affected Strategies**: LB-BO-01, LB-SWEEP-01.
- **Required Data**: **DATA GAP** — Requires external economic calendar with historical release times and impact tags (ForexFactory, FXStreet, or DailyFX archive).
- **Status**: Flagged for External Data Acquisition.
