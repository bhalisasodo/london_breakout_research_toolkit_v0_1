# Historical Data Guide

## Preferred starting point: MT5
1. Open MetaTrader 5 and log into the broker's demo account.
2. Open EURUSD (or the broker's exact symbol, e.g. EURUSD.a) on M15.
3. Load as much history as the broker provides (Home key / chart history controls; check Tools > History Center if available in your terminal build).
4. Export the OHLC history to CSV using a trusted exporter/script, or use TradingView's chart data export as described below.
5. Repeat for GBPUSD.
6. Keep a copy of the original unmodified export.

MT5 broker-server timestamps are not necessarily UTC. Determine the broker server's timezone and daylight-saving convention. Do not blindly label server timestamps as UTC. If historical server DST conversion is unknown, prefer a data source that explicitly provides UTC timestamps.

## TradingView export alternative
1. Open the relevant pair on a 15-minute chart.
2. Set the chart timezone to UTC.
3. Load the desired historical period.
4. Use the chart menu's Export chart data function, if available on your plan/account.
5. Save the CSV and map its timestamp/OHLC columns to the required schema.
6. Verify that exported timestamps are UTC and that the history covers the intended dates.

TradingView export availability and historical bar limits can vary by plan and symbol.

## Required CSV schema
```csv
timestamp,open,high,low,close
2025-01-06T00:00:00Z,1.03000,1.03050,1.02980,1.03020
```

- `timestamp`: ISO-8601 UTC
- `open/high/low/close`: numeric prices
- One row per M15 bar
- Sorted ascending
- No duplicate timestamps

## Data quality checks
- Confirm candle interval is 15 minutes.
- Inspect missing bars around holidays and weekends.
- Compare a sample of candles with the broker chart.
- Confirm decimal precision and pip size. For EUR/USD and GBP/USD, one pip is normally 0.0001.
- Do not fill missing OHLC bars with fabricated candles.
- Record download date, provider, broker and symbol suffix.

## Important
The initial Python script requires UTC ISO timestamps. If your export uses another timestamp format or server timezone, keep the original file and create a converted copy. Ask for help converting it rather than guessing the offset.
