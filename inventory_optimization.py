import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path
import numpy as np




INPUT_PATH = "inventory_sales_daily.xlsx"

# folders
OUT_DIR = Path("outputs/charts")
DATA_DIR = Path("outputs")
OUT_DIR.mkdir(parents=True, exist_ok=True)
DATA_DIR.mkdir(parents=True, exist_ok=True)

# data
df = pd.read_excel(INPUT_PATH)

# cleaning
df["date"] = pd.to_datetime(df["date"])
df["qty"] = pd.to_numeric(df["qty"], errors="coerce").fillna(0)

# month column
df["month"] = df["date"].dt.to_period("M").dt.to_timestamp()

# daily data to monthly data
monthly = (
    df.groupby(["sku", "month"], as_index=False)["qty"]
      .sum()
      .rename(columns={"qty": "monthly_demand"})
)

# saving
monthly.to_csv(DATA_DIR / "monthly_demand.csv", index=False)

# figures
for sku in monthly["sku"].unique():
    m = monthly[monthly["sku"] == sku].sort_values("month")

    plt.figure(figsize=(8, 4.5))
    plt.plot(m["month"], m["monthly_demand"], marker="o", linewidth=1.5)

    plt.title(f"Monthly Demand Trend — {sku}", pad=10)
    plt.xlabel("Month")
    plt.ylabel("Units")
    plt.grid(True, alpha=0.3)
    plt.xticks(rotation=45, ha="right")

    out_path = OUT_DIR / f"monthly_demand_{sku}.png"
    plt.tight_layout()
    plt.savefig(out_path, dpi=200)
    plt.close()

# overal figure
plt.figure(figsize=(9, 5))
for sku in monthly["sku"].unique():
    m = monthly[monthly["sku"] == sku].sort_values("month")
    plt.plot(m["month"], m["monthly_demand"], marker="o", linewidth=1.2, label=sku)

plt.title("Monthly Demand Trend — All SKUs", pad=10)
plt.xlabel("Month")
plt.ylabel("Units")
plt.grid(True, alpha=0.3)
plt.xticks(rotation=45, ha="right")
plt.legend()
plt.tight_layout()
plt.savefig(OUT_DIR / "monthly_demand_all_skus.png", dpi=200)
plt.close()

print(f"Saved charts to: {OUT_DIR.resolve()}")




# Senario
params = pd.DataFrame({
    "sku": ["SKU-001", "SKU-002", "SKU-003", "SKU-004", "SKU-005"],

    # Lead time
    "lead_time_days": [7, 10, 14, 12, 9],

    # Ordering cost per order (S)
    "ordering_cost": [20, 25, 18, 30, 22],

    # Unit cost (C)
    "unit_cost": [18, 22, 15, 25, 20],

    # Annual holding rate i (20%_30%)
    "holding_rate": [0.25, 0.25, 0.25, 0.28, 0.25],

    # Service level for calculating safety stock (90% or 95%)
    "service_level": [0.95, 0.95, 0.90, 0.95, 0.95],
})

params["holding_cost_per_unit_year"] = params["unit_cost"] * params["holding_rate"]

params.to_excel("outputs/sku_parameters.xlsx", index=False)
params







# sales data
df = pd.read_excel("inventory_sales_daily.xlsx")
df["date"] = pd.to_datetime(df["date"])
df["qty"] = pd.to_numeric(df["qty"], errors="coerce").fillna(0)

# parameter table
params = pd.read_excel("outputs/sku_parameters.xlsx")

# Daily demand statistics for each SKU
daily_stats = (
    df.groupby("sku")["qty"]
      .agg(avg_daily_demand="mean", std_daily_demand="std", total_units="sum")
      .reset_index()
)

# total units
daily_stats["annual_demand_D"] = daily_stats["total_units"]

# Merge
m = daily_stats.merge(params, on="sku", how="left")

# z-score
z_map = {0.90: 1.282, 0.95: 1.645}
m["z"] = m["service_level"].map(z_map).fillna(1.645)

# EOQ
# EOQ = sqrt( (2 * D * S) / H )
m["EOQ_units"] = np.sqrt((2 * m["annual_demand_D"] * m["ordering_cost"]) / m["holding_cost_per_unit_year"])

# Safety stock و ROP
# demand during lead time mean = avg_daily * L
# std during lead time = std_daily * sqrt(L)
m["LT_mean_demand"] = m["avg_daily_demand"] * m["lead_time_days"]
m["LT_std_demand"] = m["std_daily_demand"] * np.sqrt(m["lead_time_days"])
m["safety_stock"] = m["z"] * m["LT_std_demand"]
m["ROP_units"] = m["LT_mean_demand"] + m["safety_stock"]

# rounding for presentation
result = m[[
    "sku",
    "avg_daily_demand", "std_daily_demand", "annual_demand_D",
    "lead_time_days", "ordering_cost", "holding_cost_per_unit_year", "service_level",
    "EOQ_units", "safety_stock", "ROP_units"
]].copy()

result = result.round({
    "avg_daily_demand": 2,
    "std_daily_demand": 2,
    "holding_cost_per_unit_year": 2,
    "EOQ_units": 0,
    "safety_stock": 0,
    "ROP_units": 0
})

# save output
result.to_excel("outputs/eoq_rop_results.xlsx", index=False)

result






base = pd.read_excel("outputs/eoq_rop_results.xlsx")

scenarios = []

for service_level, z in [(0.90, 1.282), (0.95, 1.645), (0.98, 2.054)]:
    temp = base.copy()
    temp["service_level"] = service_level
    temp["z"] = z

    temp["LT_std_demand"] = temp["std_daily_demand"] * np.sqrt(temp["lead_time_days"])
    temp["safety_stock"] = temp["z"] * temp["LT_std_demand"]
    temp["ROP_units"] = (
        temp["avg_daily_demand"] * temp["lead_time_days"]
        + temp["safety_stock"]
    )

    temp["scenario"] = f"Service level {int(service_level*100)}%"
    scenarios.append(temp)

scenario_results = pd.concat(scenarios, ignore_index=True)

scenario_results.to_excel("outputs/sensitivity_analysis.xlsx", index=False)

scenario_results.head()



