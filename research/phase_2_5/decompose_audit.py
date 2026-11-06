"""Phase 2.5 Detailed Decomposition Script."""

import json
from pathlib import Path
import numpy as np
import pandas as pd

df = pd.read_csv("reports/corrected_trade_ledger.csv")
val_start = pd.to_datetime("2026-01-14").date()
test_start = pd.to_datetime("2026-06-10").date()
df["date_dt"] = pd.to_datetime(df["date"]).dt.date

conds = [
    df["date_dt"] < val_start,
    (df["date_dt"] >= val_start) & (df["date_dt"] < test_start),
    df["date_dt"] >= test_start,
]
df["split_tag"] = np.select(conds, ["train", "validation", "test"], default="train")
df["friction_pct"] = (df["cost_pips"] / df["risk_pips"]) * 100.0
# Floor: stop distance >= 9.0 pips
df["is_floor_9"] = df["risk_pips"] >= 9.0
df["is_drag_15"] = df["friction_pct"] <= 15.0  # stop >= 9.33 pips

def calc_metrics(sub):
    if len(sub) == 0:
        return {
            "trades": 0, "win_rate": 0.0, "gross_exp": 0.0, "cost_exp": 0.0,
            "net_exp": 0.0, "total_net": 0.0, "gross_pf": 0.0, "net_pf": 0.0, "max_dd": 0.0
        }
    n = len(sub)
    win_pct = round((sub["net_r"] > 0).mean() * 100.0, 2)
    g_exp = round(sub["gross_r"].mean(), 4)
    c_exp = round(sub["cost_r"].mean(), 4)
    n_exp = round(sub["net_r"].mean(), 4)
    tot_net = round(sub["net_r"].sum(), 2)
    
    gw = sub["gross_r"][sub["gross_r"] > 0].sum()
    gl = abs(sub["gross_r"][sub["gross_r"] < 0].sum())
    g_pf = round(gw / gl, 3) if gl > 0 else 0.0
    
    nw = sub["net_r"][sub["net_r"] > 0].sum()
    nl = abs(sub["net_r"][sub["net_r"] < 0].sum())
    n_pf = round(nw / nl, 3) if nl > 0 else 0.0
    
    equity = sub["net_r"].cumsum().values
    peak = np.maximum.accumulate(equity)
    dd = np.max(peak - equity) if len(equity) > 0 else 0.0
    
    return {
        "trades": n, "win_rate": win_pct, "gross_exp": g_exp, "cost_exp": c_exp,
        "net_exp": n_exp, "total_net": tot_net, "gross_pf": g_pf, "net_pf": n_pf, "max_dd": round(dd, 2)
    }

# Decompositions
print("=== DECOMPOSITION AUDIT ===")

# Strategy & Symbol (Full Sample)
rows_pair = []
for sym in ["EURUSD", "GBPUSD"]:
    for strat in ["LB-BO-01", "LB-SWEEP-01"]:
        base = df[(df["symbol"] == sym) & (df["strategy_id"] == strat)]
        c = calc_metrics(base)
        t = calc_metrics(base[base["is_floor_9"]])
        rows_pair.append({
            "symbol": sym, "strategy": strat, "cohort": "Control", **c
        })
        rows_pair.append({
            "symbol": sym, "strategy": strat, "cohort": "Stop >= 9p", **t
        })

df_pair = pd.DataFrame(rows_pair)
print("\n--- By Pair & Strategy ---")
print(df_pair.to_string(index=False))

# Direction (Long vs Short)
rows_dir = []
for d in ["long", "short"]:
    base = df[df["direction"] == d]
    c = calc_metrics(base)
    t = calc_metrics(base[base["is_floor_9"]])
    rows_dir.append({"direction": d, "cohort": "Control", **c})
    rows_dir.append({"direction": d, "cohort": "Stop >= 9p", **t})

df_dir = pd.DataFrame(rows_dir)
print("\n--- By Direction ---")
print(df_dir.to_string(index=False))

# Chronological Split (Train vs Val vs Full)
rows_split = []
for sp in ["train", "validation", "full"]:
    base = df[df["split_tag"] == sp] if sp != "full" else df
    c = calc_metrics(base)
    t = calc_metrics(base[base["is_floor_9"]])
    rows_split.append({"split": sp, "cohort": "Control", **c})
    rows_split.append({"split": sp, "cohort": "Stop >= 9p", **t})

df_split = pd.DataFrame(rows_split)
print("\n--- By Chronological Split ---")
print(df_split.to_string(index=False))

# Export to CSV for report integration
df_pair.to_csv("research/phase_2_5/reports/decomposition_pair_strategy.csv", index=False)
df_dir.to_csv("research/phase_2_5/reports/decomposition_direction.csv", index=False)
df_split.to_csv("research/phase_2_5/reports/decomposition_split.csv", index=False)
