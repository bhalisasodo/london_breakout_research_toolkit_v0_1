# Exness MetaTrader 5 Data Acquisition Guide

## Overview
This toolkit connects directly to a locally installed, running MetaTrader 5 terminal through the official `MetaTrader5` Python package.

> [!IMPORTANT]
> **Strict Security Discipline**:
> The system **never** asks for, stores, or transmits your account password. It connects exclusively via IPC (Inter-Process Communication) to the already logged-in terminal process (`terminal64.exe`). It performs **read-only** historical bar queries and will **never** execute trades or manage accounts.

---

## Symbol Suffix Auto-Discovery
Exness accounts use different symbol suffixes depending on account type:
- **Standard Account**: Suffix `m` (e.g. `EURUSDm`, `GBPUSDm`)
- **Raw Spread / Zero Account**: Suffix `.a` or clean (e.g. `EURUSD`, `GBPUSD`)
- **Cent Account**: Suffix `c` (e.g. `EURUSDc`)

The `MT5DataFetcher` module (`app/data/mt5_fetcher.py`) automatically queries `symbols_get()`, matches the base currency pair, and selects the active symbol variant without requiring manual configuration.

---

## Server Timezone to UTC Conversion
Exness broker servers operate on Eastern European Time (`Europe/Athens` / EET/EEST: GMT+2 in winter, GMT+3 in summer).

The data fetcher:
1. Extracts Unix timestamps from MT5 rates.
2. Localizes timestamps to the broker server timezone (`Europe/Athens`).
3. Converts all timestamps strictly to UTC (`datetime64[ns, UTC]`).
4. Outputs clean ISO-8601 UTC strings (`YYYY-MM-DDTHH:MM:SSZ`).
5. Generates data provenance metadata in `data/metadata/{symbol}_{tf}_metadata.json`.

---

## Step-by-Step Acquisition Commands

### 1. Fetch Latest 50,000 M15 Bars (~2 Years)
```powershell
python -m app.data.mt5_fetcher --symbols EURUSD GBPUSD --timeframe M15 --bars 50000
```

### 2. Fetch Latest 50,000 M5 Bars
```powershell
python -m app.data.mt5_fetcher --symbols EURUSD GBPUSD --timeframe M5 --bars 50000
```

### 3. Fetch Specific Date Range
```powershell
python -m app.data.mt5_fetcher --symbols EURUSD GBPUSD --timeframe M15 --start 2024-01-01 --end 2026-11-01
```

### 4. Clean and Validate
Run data sanitization to verify zero duplicate timestamps, valid OHLC geometry, and no candle fabrication:
```powershell
python -c "
from app.data.cleaner import DataCleaner
c = DataCleaner()
c.clean_file('data/raw/EURUSD_M15_raw.csv', 'EURUSD', 'M15')
c.clean_file('data/raw/GBPUSD_M15_raw.csv', 'GBPUSD', 'M15')
"
```

Processed data is stored in `data/processed/` ready for the backtesting engine.
