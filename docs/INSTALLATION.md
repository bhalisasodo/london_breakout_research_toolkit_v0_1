# Installation & Environment Setup Guide

## Requirements
- Windows 10/11 64-bit
- Python 3.10+ (tested and verified on Python 3.12.10)
- MetaTrader 5 terminal (installed and logged into your Exness demo/trial account)
- TradingView account (free or paid) for charting and alerts

## Setup Steps

### 1. Clone / Navigate to Workspace
```powershell
cd C:\Users\27762\london_breakout_research_toolkit_v0_1
```

### 2. Install Required Dependencies
All dependencies are specified in `requirements.txt`:
```powershell
pip install -r requirements.txt
```

Packages installed:
- `MetaTrader5` (Official MT5 Python integration)
- `pandas` & `numpy` (Time series manipulation)
- `matplotlib` & `plotly` (Visualizations)
- `streamlit` (Research dashboard UI)
- `pytest` (Automated testing suite)
- `pytz` (Daylight saving timezone resolution)

### 3. Verify Pytest Unit Tests
Run the comprehensive unit test suite:
```powershell
python -m pytest tests/ -v
```
All 10 unit tests should pass with green status.

### 4. Verify MT5 Terminal Connectivity
Ensure your Exness MetaTrader 5 terminal is open and logged in, then run:
```powershell
python -c "from app.data.mt5_fetcher import MT5DataFetcher; f = MT5DataFetcher(); print('Connected:', f.connect()); f.disconnect()"
```
This should report: `Connected: True` and output your MT5 terminal build and account login.

### 5. Launch Research Dashboard
Launch the interactive Streamlit dashboard:
```powershell
streamlit run app/dashboard/app.py
```
This opens the local web interface at `http://localhost:8501`.
