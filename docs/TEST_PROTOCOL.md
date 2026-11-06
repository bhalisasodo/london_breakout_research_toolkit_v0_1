# London Breakout — Pre-registered Test Protocol

## Research question
Does a rules-based London-session Asian-range breakout/retest produce positive net expectancy on EUR/USD and/or GBP/USD after realistic trading costs?

## Hypotheses
- H0: Net expectancy is less than or equal to zero after costs.
- H1: Net expectancy is greater than zero after costs and remains positive out of sample.

## Strategy versions
- LB-BO-01: M15 close breakout + later retest, fixed 2R target.
- LB-SWEEP-01: false-breakout/liquidity-sweep reversal. Not implemented in v0.1; must be separately specified and coded before testing.
- Do not pool the results of different versions.

## Data requirements
- At least 12 months of M15 data per pair; preferably 24 months.
- UTC timestamps with documented source and conversion.
- Check missing bars, duplicate timestamps, bad OHLC values and unusual gaps.
- Record broker, symbol suffix, spread, commission and swap assumptions.
- A broker's historical candles may not represent the exact spread/execution of the eventual prop-firm feed.

## Split
- Development/training: earliest 60% of dates.
- Validation: next 20%.
- Untouched test: final 20%.
- Do not tune parameters on validation/test data. If parameters are changed after seeing results, those periods become development data and a new untouched period is required.

## Baseline parameters
See `config.json`. Freeze them before running the first complete test.

## Minimum reporting
- Number of trades
- Win rate
- Average net R and total net R
- Profit factor
- Maximum peak-to-trough drawdown in R
- Average winner/loser
- Results by pair, year, month, weekday and long/short direction
- Cost sensitivity (base cost and 1.5x / 2x base cost)
- Train/validation/test results separately

## Initial research gates (not guarantees)
- At least 100 trades per pair in development data, where data availability permits.
- Positive net expectancy in validation and untouched test.
- Profit factor >= 1.30 in validation and test.
- No single month or small cluster of trades should explain most of the profit.
- Results remain viable under higher transaction-cost assumptions.
- Forward demo sample of at least 20 sessions and preferably 30+ trades.
- No material rule violations during forward testing.

A sample smaller than the stated minimum is inconclusive, not a pass.

## Execution assumptions
- Enter at retest candle close in the M15 baseline.
- Fixed round-trip cost in pips is deducted from P&L.
- Stop is assumed first when stop and target are both touched in one OHLC bar.
- This conservative convention reduces optimistic intrabar bias but does not recreate tick-level fills.
- The prototype does not yet model variable spreads, commissions by lot, latency, partial fills or slippage distribution.

## Prop-firm readiness
Before paying:
1. Read the live rules for the exact account/programme and save a dated copy.
2. Confirm daily drawdown methodology, overall loss, news rules, minimum days, inactivity, weekend holding and prohibited strategies.
3. Confirm the challenge fee is affordable to lose in full.
4. Use internal risk limits lower than the firm's hard limits.
5. Never increase risk to meet a target or minimum-day condition.

## Daily research routine (1–2 hours)
- 10 min: data/news and session checks
- 30–45 min: replay or forward-test the setup
- 15 min: record screenshots and journal fields
- 15–20 min: validate alerts, reconcile Python vs TradingView, note anomalies
- Weekly: review results without changing frozen rules mid-sample
