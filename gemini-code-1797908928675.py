import math
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="Solar & Battery Backup Estimator | Aspire Tech",
    page_icon="⚡",
    layout="centered",
)

st.title("⚡ Solar & Battery Backup Estimator")
st.caption("Quick size & budget estimate in 30 seconds — no technical knowledge needed.")

# --- 3 Simple Client Questions ---
st.subheader("1. What do you want to run during a power outage?")
col_a, col_b = st.columns(2)
with col_a:
    lights_fans = st.checkbox("Lights & Fans (Basic Home Load)", value=True)
    fridge = st.checkbox("Refrigerator / Deep Freezer", value=True)
    tv_wifi = st.checkbox("Wi-Fi Router, TV & Laptops", value=True)
with col_b:
    ac_count = st.selectbox("Inverter ACs (1.5 Ton)", options=[0, 1, 2, 3], index=1)
    water_pump = st.checkbox("Water Pump (1 HP)", value=False)
    extra_kw = st.number_input("Any other load? (optional, kW)", min_value=0.0, max_value=50.0, value=0.0, step=0.5)

st.subheader("2. How many hours of battery backup do you need?")
backup_choice = st.radio(
    "Select backup time:",
    options=["2 Hours", "4 Hours", "6 Hours", "8 Hours (Overnight)"],
    horizontal=True,
    index=1,
    label_visibility="collapsed",
)
hours_map = {"2 Hours": 2.0, "4 Hours": 4.0, "6 Hours": 6.0, "8 Hours (Overnight)": 8.0}
backup_hours = hours_map[backup_choice]

# --- Estimate Load Automatically Behind the Scenes ---
essential_load_kw = 0.0
if lights_fans:
    essential_load_kw += 0.6
if fridge:
    essential_load_kw += 0.3
if tv_wifi:
    essential_load_kw += 0.25
if water_pump:
    essential_load_kw += 0.75
essential_load_kw += ac_count * 1.4
essential_load_kw += extra_kw

if essential_load_kw == 0:
    st.warning("Please select at least one appliance above to see your estimate.")
    st.stop()

# --- Hidden Engineering & Cost Defaults ---
with st.expander("Advanced Settings (For Engineers)"):
    dod_pct = st.slider("Battery Usable DoD (%)", 50, 95, 85)
    inv_eff_pct = st.slider("Inverter Efficiency (%)", 80, 98, 93)
    inv_rate_per_kw = st.number_input("Hybrid Inverter Cost (PKR / kW)", 15000, 80000, 32500, step=2500)
    battery_unit_kwh = st.number_input("Single Battery Module Size (kWh)", 2.4, 16.0, 5.0, step=0.1)
    battery_unit_cost = st.number_input("Price per Battery Module (PKR)", 100000, 900000, 255000, step=5000)
    bos_pct = st.slider("Installation, Cables & BOS (%)", 0, 30, 12)
    tariff_pkr = st.number_input("Grid Tariff (PKR / kWh)", 20.0, 120.0, 55.0, step=1.0)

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

annual_kwh_shifted = total_installed_kwh * (dod_pct / 100.0) * 365
annual_savings_pkr = annual_kwh_shifted * tariff_pkr
payback_years = total_cost / annual_savings_pkr if annual_savings_pkr > 0 else 0

# --- Clean Results ---
st.divider()
st.subheader("Your Recommended System")

c1, c2, c3 = st.columns(3)
c1.metric("Hybrid Inverter", f"{rec_inverter_kw:g} kW")
c2.metric("Lithium Battery", f"{total_installed_kwh:g} kWh", f"{num_modules} × {battery_unit_kwh:g} kWh")
c3.metric("Estimated Budget", f"PKR {total_cost:,.0f}", f"~{payback_years:.1f} yr payback")

st.info(
    f"Estimated running load: **{essential_load_kw:.2f} kW** for **{backup_choice}**. "
    f"Includes **{bos_pct}%** for installation, protection breakers, and cabling."
)

summary_df = pd.DataFrame(
    {
        "Item": [
            f"Hybrid Inverter ({rec_inverter_kw:g} kW)",
            f"LiFePO4 Battery Bank ({num_modules} × {battery_unit_kwh:g} kWh)",
            f"Installation & BOS ({bos_pct}%)",
            "Total Estimated Cost",
        ],
        "Cost (PKR)": [round(inv_cost), round(batt_cost), round(bos_cost), round(total_cost)],
    }
)

with st.expander("View Cost Breakdown & Download"):
    st.dataframe(summary_df, use_container_width=True, hide_index=True)
    csv_data = summary_df.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="Download Estimate (CSV)",
        data=csv_data,
        file_name="solar_battery_estimate.csv",
        mime="text/csv",
    )

st.divider()
st.caption("Built by Luqman Shah | Aspire Tech Solar — Preliminary feasibility estimate.")
