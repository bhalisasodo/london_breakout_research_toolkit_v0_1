# Data Gap Assessment: Historical Feeds & External Data Requirements

**Project:** London Breakout Decision-Support Platform  
**System Baseline:** v0.3.0  
**Phase:** Phase 2 Controlled Research  
**Document Status:** Production Data Audit  

---

## 1. Existing Historical Data Inventory

An audit of the local data repository in `data/processed/` and `data/raw/` confirms the following coverage as of November 6, 2026:

| Dataset Identifier | Granularity | Bar Count | Start Timestamp (UTC) | End Timestamp (UTC) | Historical Span | Integrity Verdict |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `EURUSD_M15.csv` | 15 Minutes | 50,000 | 2024-10-30T14:00:00Z | 2026-11-04T12:15:00Z | 735 calendar days (2.01 yrs) | **FULL COVERAGE (VALID)** |
| `GBPUSD_M15.csv` | 15 Minutes | 50,000 | 2024-10-30T14:00:00Z | 2026-11-04T12:15:00Z | 735 calendar days (2.01 yrs) | **FULL COVERAGE (VALID)** |
| `EURUSD_M5.csv` | 5 Minutes | 100,000 | 2025-07-02T20:55:00Z | 2026-11-04T12:50:00Z | 490 calendar days (16 months) | **PARTIAL (TERMINAL LIMIT)** |
| `GBPUSD_M5.csv` | 5 Minutes | 100,000 | 2025-07-02T15:35:00Z | 2026-11-04T12:50:00Z | 490 calendar days (16 months) | **PARTIAL (TERMINAL LIMIT)** |
| `corrected_trade_ledger.csv` | Trade Event | 723 rows | 2024-10-31T08:15:00Z | 2026-11-04T09:30:00Z | 735 calendar days | **FULL RECONCILED LEDGER** |

---

## 2. Hypothesis Feasibility Matrix (Existing Data vs Gaps)

| Research Hypothesis | Primary Data Needed | Existing Data Status | Feasibility With Current Data | Required External Action |
| :--- | :--- | :--- | :--- | :--- |
| **HYP-A1: Asian Range Pip Bounds** | M15 Asian High/Low | `EURUSD_M15`, `GBPUSD_M15` | **100% FEASIBLE NOW** | None. Fully supported. |
| **HYP-A2: Asian Range vs Daily ATR** | M15 + Daily resampled ATR | Resampled from M15 | **100% FEASIBLE NOW** | Resample daily bars in Python. |
| **HYP-A3: Pre-London Price Drift** | M15 07:00–07:45 bars | `EURUSD_M15`, `GBPUSD_M15` | **100% FEASIBLE NOW** | None. Fully supported. |
| **HYP-B1: H1 Trend Alignment (EMA)** | H1 OHLC | Resampled from M15 | **100% FEASIBLE NOW** | Resample M15 to H1 in Python. |
| **HYP-B2: Swing High/Low Proximity** | Daily / H4 swing levels | Resampled from M15 | **100% FEASIBLE NOW** | Compute rolling daily highs/lows. |
| **HYP-C1: London Open Entry Timing** | M15 trade timestamps | `corrected_trade_ledger.csv` | **100% FEASIBLE NOW** | None. Fully supported. |
| **HYP-C2: Breakout-to-Retest Delay** | M15 bar indexing | `corrected_trade_ledger.csv` | **100% FEASIBLE NOW** | None. Fully supported. |
| **HYP-D1: Volatility Expansion Ratio** | M15 bar ranges | `EURUSD_M15`, `GBPUSD_M15` | **100% FEASIBLE NOW** | None. Fully supported. |
| **HYP-E1: Cost-to-Risk Friction Drag** | Pip stop, spread, lots | `corrected_trade_ledger.csv` | **100% FEASIBLE NOW** | None. Fully supported. |
| **HYP-F1: Macro Economic News Shock** | Tier-1 release timestamps | **MISSING** | **BLOCKED (DATA GAP)** | Requires external calendar dataset. |
| **M5 Fine Granularity Retest Sim** | 24-month M5 OHLC | Only 16 months available | **PARTIALLY BLOCKED** | Requires external tick/M5 archive. |
| **Dynamic Spread Sensitivity** | Real tick spread distribution | Fixed spread assumption | **PARTIALLY BLOCKED** | Requires MT5 tick export or tick feed. |

---

## 3. Data Gaps & Technical Acquisition Plans

### Gap 1: High-Impact Macroeconomic Event Calendar (HYP-F1)
- **Defect Description**: The system currently possesses zero historical records of central bank interest rate decisions, UK CPI/GDP releases, ECB statements, or US Non-Farm Payrolls/CPI releases. Without accurate historical UTC release timestamps, testing news avoidance is impossible without fabrication.
- **Required Data Fields**:
  - `timestamp_utc`: Exact release date and time (ISO-8601 UTC).
  - `currency`: Currency affected (`GBP`, `USD`, `EUR`).
  - `event_name`: Title of the release (e.g., "BoE Monetary Policy Summary", "US CPI YoY").
  - `impact_level`: Categorical impact (`High`, `Medium`, `Low`).
  - `actual_value`, `forecast_value`, `previous_value`.
- **Target History**: 2024-10-30 to 2026-11-04 (matching M15 coverage).
- **Recommended Acquisition Sources**:
  1. **ForexFactory Calendar Historical Dump**: Community GitHub archives or CSV scrapers.
  2. **DailyFX / FXStreet Historical Economic Calendar API / CSV Export**.
  3. **Econdb API**: Python client (`pip install econdb`) providing exact UTC macro series.
- **Standardized Storage Path**: `data/external/macro_events_2024_2026.csv`.
- **Pre-Ingestion Validation**: Timestamps must be cross-checked against known fixed announcement windows (e.g. BoE rate decisions at 12:00 UTC / 13:00 London; UK CPI at 07:00 UTC / 08:00 London; US CPI at 12:30 or 13:30 UTC).

---

### Gap 2: Extended M5 Historical Data (24 Months)
- **Defect Description**: Exness MT5 trial server limits M5 historical bar requests to ~100,000 bars (ending July 2, 2025). The remaining 8 months (October 2024 to July 2025) are unobtainable from this terminal.
- **Impact Assessment**: **Non-fatal for M15 research**. All primary strategy logic (Asian range, breakout confirmation, and daily cutoff) is calibrated on M15 bars. M5 is only used for sub-bar entry precision experiments.
- **Alternative Acquisition Procedure**:
  - Download Dukascopy Swiss Forex tick data via `ncfetch` / `dukascopy-node` / `yfinance` for EURUSD and GBPUSD.
  - Resample true tick data to 5-minute OHLC with strict UTC timestamps.
  - Deduplicate, validate geometry, and store in `data/external/dukascopy_M5/`.

---

### Gap 3: Intraday Variable Spread Modeling
- **Defect Description**: The engine currently applies static spread assumptions (0.8 pips EURUSD, 1.2 pips GBPUSD). In live trading, spreads frequently widen 2x to 5x between 21:00 and 22:00 UTC and around the 08:00 London bell.
- **Impact Assessment**: The fixed spread model may *underestimate* friction on the opening 08:00 candle.
- **Remediation Procedure**:
  - Sample 1,000,000 live ticks via MT5 `copy_ticks_range` across representative sessions.
  - Construct an hourly empirical spread profile: $\overline{Spread}(hour, minute)$.
  - Inject time-of-day spread multipliers into `app/backtesting/costs.py`.

---

## 4. Minimum Immediate Data Recommendation

To proceed immediately into Phase 2 execution without blocking on external infrastructure:
1. **Immediate Execution (Sprint 1)**: Focus strictly on **Hypotheses A1, A2, A3, B1, B2, C1, C2, D1, and E1**, which utilize 100% verified, local, true-UTC M15 data and the existing trade ledger.
2. **Parallel Acquisition (Sprint 2)**: Acquire the `macro_events_2024_2026.csv` calendar feed to unlock Hypothesis F1.
