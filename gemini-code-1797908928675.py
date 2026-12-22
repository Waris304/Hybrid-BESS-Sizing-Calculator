import math
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="Hybrid Inverter & BESS Sizing Calculator",
    page_icon="⚡",
    layout="wide",
)

st.title("⚡ Hybrid Inverter & BESS Sizing Calculator")
st.caption("Engineering sizing & PKR budget estimator for Solar Hybrid + Lithium Battery systems.")

# --- Sidebar Inputs ---
st.sidebar.header("1. Load & Backup Requirements")
essential_load_kw = st.sidebar.number_input("Essential Backup Load (kW)", min_value=0.5, max_value=100.0, value=4.0, step=0.5)
backup_hours = st.sidebar.number_input("Required Backup Duration (Hours)", min_value=0.5, max_value=24.0, value=2.0, step=0.5)
dod_pct = st.sidebar.slider("Battery Usable DoD (%)", min_value=50, max_value=95, value=85)
inv_eff_pct = st.sidebar.slider("Inverter Efficiency (%)", min_value=80, max_value=98, value=93)

st.sidebar.header("2. Market Cost Presets (PKR)")
inv_rate_per_kw = st.sidebar.number_input("Hybrid Inverter Cost (PKR / kW est.)", min_value=15000, max_value=80000, value=32500, step=2500)
battery_unit_kwh = st.sidebar.number_input("Single Battery Module Size (kWh)", min_value=2.4, max_value=16.0, value=5.0, step=0.1)
battery_unit_cost = st.sidebar.number_input("Price per Battery Module (PKR)", min_value=100000, max_value=900000, value=255000, step=5000)
bos_pct = st.sidebar.slider("Installation, Cables & BOS (%)", min_value=0, max_value=30, value=12)

st.sidebar.header("3. Tariff & Payback")
tariff_pkr = st.sidebar.number_input("Grid Electricity Tariff (PKR / kWh)", min_value=20.0, max_value=120.0, value=55.0, step=1.0)
cycles_per_day = st.sidebar.slider("Average Daily Battery Cycles", min_value=0.5, max_value=2.0, value=1.0, step=0.1)

# --- Calculations ---
standard_inverters = [3.6, 5.0, 6.0, 8.0, 10.0, 12.0, 15.0, 20.0, 25.0, 30.0, 50.0, 100.0]
raw_inverter_kw = essential_load_kw * 1.25
rec_inverter_kw = next((s for s in standard_inverters if s >= raw_inverter_kw), math.ceil(raw_inverter_kw))

required_battery_kwh = (essential_load_kw * backup_hours) / ((dod_pct / 100.0) * (inv_eff_pct / 100.0))
num_modules = math.ceil(required_battery_kwh / battery_unit_kwh)
total_installed_kwh = round(num_modules * battery_unit_kwh, 2)

inv_cost = rec_inverter_kw * inv_rate_per_kw
batt_cost = num_modules * battery_unit_cost
subtotal = inv_cost + batt_cost
bos_cost = subtotal * (bos_pct / 100.0)
total_cost = subtotal + bos_cost

annual_kwh_shifted = total_installed_kwh * (dod_pct / 100.0) * cycles_per_day * 365
annual_savings_pkr = annual_kwh_shifted * tariff_pkr
payback_years = total_cost / annual_savings_pkr if annual_savings_pkr > 0 else 0

# --- KPI Cards ---
col1, col2, col3, col4 = st.columns(4)
col1.metric("Recommended Inverter", f"{rec_inverter_kw:g} kW", f"Min w/ 25% margin: {raw_inverter_kw:.1f} kW")
col2.metric("Battery Bank", f"{total_installed_kwh:g} kWh", f"{num_modules} × {battery_unit_kwh:g} kWh modules")
col3.metric("Estimated Total Cost", f"PKR {total_cost:,.0f}", f"Incl. {bos_pct}% BOS/Install")
col4.metric("Est. Simple Payback", f"{payback_years:.1f} yrs", f"PKR {annual_savings_pkr:,.0f}/yr savings")

st.divider()

# --- Breakdown Table & Chart ---
left, right = st.columns([1.1, 1])

summary_df = pd.DataFrame(
    {
        "Item": [
            f"Hybrid Inverter ({rec_inverter_kw:g} kW)",
            f"LiFePO4 Battery Bank ({num_modules} × {battery_unit_kwh:g} kWh)",
            f"Installation & BOS ({bos_pct}%)",
            "Total Estimated System Cost",
        ],
        "Cost (PKR)": [round(inv_cost), round(batt_cost), round(bos_cost), round(total_cost)],
    }
)

with left:
    st.subheader("Cost Breakdown (PKR)")
    st.dataframe(summary_df, use_container_width=True, hide_index=True)

with right:
    st.subheader("Budget Distribution")
    chart_df = summary_df.iloc[:3].set_index("Item")
    st.bar_chart(chart_df)

# --- Download Button ---
csv_data = summary_df.to_csv(index=False).encode("utf-8")
st.download_button(
    label="Download Sizing Summary (CSV)",
    data=csv_data,
    file_name="hybrid_bess_sizing_summary.csv",
    mime="text/csv",
)

st.divider()
st.caption("Built by Luqman Shah | Electrical Engineer — Designed for Solar PV & BESS feasibility checks.")