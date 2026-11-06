# London Breakout Quantitative Research System

**Version 0.2.0** — Professional research and decision-support platform for London-session forex trading on EUR/USD and GBP/USD.

> [!IMPORTANT]
> **Research & Decision Support Only**:
> This platform does NOT execute live trades, manage funded accounts, or store broker credentials. It is designed to provide statistically rigorous validation, risk modeling (The5ers $5,000 challenge), and manual trade logging.

---

## Architecture Overview

```
london-breakout/
├── app/
│   ├── data/           # MT5 Exness acquisition, validator & cleaner
│   ├── strategies/     # LB-BO-01 (Breakout+Retest) & LB-SWEEP-01 (Liquidity Sweep)
│   ├── backtesting/    # Event-driven engine, cost model, metrics, 60/20/20 splits
│   ├── risk/           # Position sizing & correlated USD exposure calculator
│   ├── journal/        # CSV trade journal manager
│   ├── reporting/      # Markdown validation reports & TV parity checker
│   └── dashboard/      # Interactive Streamlit research dashboard
├── config/             # Default and The5ers $5k configuration JSON files
├── data/
│   ├── raw/            # Raw MT5 CSV exports
│   ├── processed/      # Cleaned, UTC-standardized OHLC datasets
│   ├── metadata/       # Data provenance JSON records
│   └── journal/        # Trade journal CSV files
├── docs/               # Strategy specifications, guides, and validation reports
├── reports/            # Output trades, summary metrics, and equity plots
├── tests/              # Pytest unit test suite
├── tradingview/        # Pine Script v6 indicators and alert definitions
├── backtest.py         # Backward-compatible CLI backtest runner
├── requirements.txt    # Python dependencies
└── README.md
```

---

## 1. Installation

```powershell
pip install -r requirements.txt
```

Verify the environment with the unit test suite:
```powershell
python -m pytest tests/ -v
```

---

## 2. Exness MT5 Historical Data Acquisition

Ensure your MetaTrader 5 terminal (`terminal64.exe`) is running and logged in. The data fetcher connects automatically via IPC and auto-discovers Exness symbol suffixes (e.g. `EURUSDm`, `GBPUSDm`):

```powershell
# Fetch M15 and M5 historical bars (50,000 bars each)
python -m app.data.mt5_fetcher --symbols EURUSD GBPUSD --timeframe M15 --bars 50000
python -m app.data.mt5_fetcher --symbols EURUSD GBPUSD --timeframe M5 --bars 50000

# Clean and validate (removes duplicates, validates OHLC geometry)
python -c "from app.data.cleaner import DataCleaner; c = DataCleaner(); c.clean_file('data/raw/EURUSD_M15_raw.csv', 'EURUSD', 'M15'); c.clean_file('data/raw/GBPUSD_M15_raw.csv', 'GBPUSD', 'M15')"
```

---

## 3. Running Backtests with Chronological Splits

Run event-driven backtesting with 60% Development, 20% Validation, and 20% Untouched Out-of-Sample testing:

```powershell
# EURUSD Breakout & Retest (LB-BO-01)
python -m app.backtesting.engine --symbol EURUSD --strategy LB-BO-01 --input data/processed/EURUSD_M15.csv --split

# GBPUSD Breakout & Retest (LB-BO-01)
python -m app.backtesting.engine --symbol GBPUSD --strategy LB-BO-01 --input data/processed/GBPUSD_M15.csv --split

# Backward-compatible CLI
python backtest.py --symbol EURUSD --input data/processed/EURUSD_M15.csv --out reports/EURUSD_run
```

---

## 4. Interactive Streamlit Research Dashboard

Launch the web dashboard:
```powershell
streamlit run app/dashboard/app.py
```
Includes:
- **Overview KPIs**: Total trades, win rate %, profit factor, expectancy R, max drawdown.
- **Pair Comparison**: Side-by-side EURUSD vs GBPUSD metrics.
- **Session Analysis**: Asian range size distributions and weekday breakdowns.
- **Strategy Comparison**: LB-BO-01 vs LB-SWEEP-01 unpooled comparisons.
- **Trade Explorer**: Interactive table of individual trades with filterable parameters.
- **Risk Calculator**: The5ers $5k lot sizing, pip value, and correlated USD exposure warnings.
- **Trade Journal**: Interactive logging of manual trades into `data/journal/trade_journal.csv`.

---

## 5. TradingView Pine Script v6 Companion

Open `tradingview/LondonBreakoutResearch_v6.pine` in TradingView's Pine Editor:
- Set chart timeframe to **M15**.
- Set chart timezone to **Europe/London**.
- Configure alerts for: Bullish Breakout, Bearish Breakout, Bullish Retest, Bearish Retest, and Failed Breakout.

---

## 6. Pre-Registered Testing Protocol & Gates
Refer to [docs/TEST_PROTOCOL.md](file:///docs/TEST_PROTOCOL.md) and [docs/VALIDATION_REPORT.md](file:///docs/VALIDATION_REPORT.md). Never purchase a funded account evaluation before passing all pre-registered validation gates.
