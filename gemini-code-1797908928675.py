import math
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="Solar & Battery Backup Estimator | Aspire Tech",
    page_icon="⚡",
    layout="centered",
)

st.title("⚡ Solar & Battery Backup Estimator")
st.caption("Accurate residential hybrid sizing — Basic and Heavy loads separated.")

# --- 1. Choose Backup Mode ---
st.subheader("1. What do you want battery backup for?")
backup_mode = st.radio(
    "Select backup option:",
    options=["Basic Load Only", "Heavy Load Only", "Both (Basic + Heavy Load)"],
    horizontal=True,
    index=2,
    label_visibility="collapsed",
)

use_basic = backup_mode in ["Basic Load Only", "Both (Basic + Heavy Load)"]
use_heavy = backup_mode in ["Heavy Load Only", "Both (Basic + Heavy Load)"]

# --- 2. Basic Load ---
basic_load_kw = 0.0
basic_hours = 0.0
if use_basic:
    st.subheader("2. Basic Load (Lights, Fans, Fridge, Wi-Fi, TV)")
    col_a, col_b = st.columns(2)
    with col_a:
        lights_fans = st.checkbox("Lights & Fans (Basic Home Load)", value=True)
        fridge = st.checkbox("Refrigerator / Deep Freezer", value=True)
    with col_b:
        tv_wifi = st.checkbox("Wi-Fi Router, TV & Laptops", value=True)
        basic_hours = st.selectbox("Basic Load Backup Hours", [2, 4, 6, 8, 10, 12], index=1)

    if lights_fans:
        basic_load_kw += 0.6
    if fridge:
        basic_load_kw += 0.25
    if tv_wifi:
        basic_load_kw += 0.25

# --- 3. Heavy Load ---
heavy_avg_kw = 0.0
heavy_peak_kw = 0.0
heavy_hours = 0.0
ac_count = 0
water_pump = False
kitchen_oven = False
extra_kw = 0.0

if use_heavy:
    st.subheader("3. Heavy Load (Inverter ACs, Water Pump, Oven & Kitchen)")
    col_h1, col_h2 = st.columns(2)
    with col_h1:
        ac_count = st.selectbox("Inverter ACs (1.5 Ton)", options=[0, 1, 2, 3], index=1)
        water_pump = st.checkbox("Water Pump (1 HP)", value=False)
        kitchen_oven = st.checkbox("Oven / Microwave / Kitchen Appliances", value=False)
    with col_h2:
        extra_kw = st.number_input(
            "Other Heavy Load (optional, kW)", min_value=0.0, max_value=20.0, value=0.0, step=0.5
        )
        heavy_hours = st.selectbox(
            "Heavy Load Backup Hours",
            options=[0.5, 1.0, 1.5, 2.0, 3.0, 4.0],
            index=1,
        )

# --- 4. Brand Selection & Editable PKR Price Lists ---
st.subheader("4. Select Preferred Brands")
col_b1, col_b2 = st.columns(2)

# Edit any PKR number below whenever market rates change
inverter_prices = {
    "Solis": {6: 215000, 8: 310000, 10: 410000, 12: 495000},
    "Inverex": {6: 205000, 8: 295000, 10: 385000, 12: 465000},
    "GoodWe": {6: 235000, 8: 335000, 10: 440000, 12: 530000},
}

battery_prices = {
    "Dyness": {5: 245000, 10: 490000, 16: 620000},
    "Pylontech": {5: 255000, 10: 510000, 16: 660000},
}

with col_b1:
    selected_inv_brand = st.selectbox("Inverter Brand", list(inverter_prices.keys()))
with col_b2:
    selected_batt_brand = st.selectbox("Battery Brand", list(battery_prices.keys()))

# --- Hidden Engineering & BOS Settings ---
with st.expander("Advanced Settings (For Engineers)"):
    dod_pct = st.slider("Battery Usable DoD (%)", 50, 95, 85)
    inv_eff_pct = st.slider("Inverter Efficiency (%)", 80, 98, 93)
    ac_avg_kw = st.number_input(
        "1.5 Ton Inverter AC Throttled Avg Power (kW)", 0.4, 1.5, 0.80, step=0.05
    )
    ac_peak_kw = st.number_input(
        "1.5 Ton Inverter AC Peak Startup Power (kW)", 0.8, 2.2, 1.40, step=0.1
    )
    oven_avg_kw = st.number_input(
        "Oven / Kitchen Avg Duty-Cycle Power (kW)", 0.1, 2.0, 0.35, step=0.05
    )
    oven_peak_kw = st.number_input(
        "Oven / Kitchen Peak Power (kW)", 0.5, 3.0, 1.20, step=0.1
    )
    bos_pct = st.slider("AC Wiring, Breakers & Installation (%)", 0, 30, 9)
    tariff_pkr = st.number_input("Grid Tariff (PKR / kWh)", 20.0, 120.0, 55.0, step=1.0)

# --- Calculations ---
if use_heavy:
    # Peak power for inverter sizing
    heavy_peak_kw = (
        (ac_count * ac_peak_kw)
        + (0.75 if water_pump else 0.0)
        + (oven_peak_kw if kitchen_oven else 0.0)
        + extra_kw
    )
    # Throttled/average power for battery energy sizing
    heavy_avg_kw = (
        (ac_count * ac_avg_kw)
        + (0.25 if water_pump else 0.0)
        + (oven_avg_kw if kitchen_oven else 0.0)
        + extra_kw
    )

total_peak_kw = basic_load_kw + heavy_peak_kw

if total_peak_kw == 0:
    st.warning("Please select at least one appliance above to see your estimate.")
    st.stop()

# Inverter Sizing (6, 8, 10, 12 kW)
inverter_ratings = [6, 8, 10, 12]
raw_inverter_kw = total_peak_kw * 1.25
rec_inverter_kw = next((r for r in inverter_ratings if r >= raw_inverter_kw), 12)
load_exceeds_max_inv = raw_inverter_kw > 12

# Battery Energy Sizing (Basic + Heavy separated)
basic_energy_kwh = basic_load_kw * basic_hours if use_basic else 0.0
heavy_energy_kwh = heavy_avg_kw * heavy_hours if use_heavy else 0.0

total_energy_kwh = basic_energy_kwh + heavy_energy_kwh
required_battery_kwh = total_energy_kwh / ((dod_pct / 100.0) * (inv_eff_pct / 100.0))

# Battery Sizing (5, 10, 16 kWh options)
battery_options = [5, 10, 16]
rec_battery_kwh = next((b for b in battery_options if b >= required_battery_kwh), 16)
needs_custom_bank = required_battery_kwh > 16

# --- Cost Calculations ---
inv_cost = inverter_prices[selected_inv_brand][rec_inverter_kw]
batt_cost = battery_prices[selected_batt_brand][rec_battery_kwh]
subtotal = inv_cost + batt_cost
bos_cost = subtotal * (bos_pct / 100.0)
total_cost = subtotal + bos_cost

annual_kwh_shifted = rec_battery_kwh * (dod_pct / 100.0) * 365
annual_savings_pkr = annual_kwh_shifted * tariff_pkr
payback_years = total_cost / annual_savings_pkr if annual_savings_pkr > 0 else 0

# --- Clean Results ---
st.divider()
st.subheader("Your Recommended System")

c1, c2, c3 = st.columns(3)
c1.metric("Hybrid Inverter", f"{rec_inverter_kw} kW", selected_inv_brand)
c2.metric("Lithium Battery", f"{rec_battery_kwh} kWh", selected_batt_brand)
c3.metric("Estimated Budget", f"PKR {total_cost:,.0f}", f"~{payback_years:.1f} yr payback")

breakdown_lines = []
if use_basic:
    breakdown_lines.append(
        f"**Basic load:** {basic_load_kw:.2f} kW for **{basic_hours:g} hrs** ({basic_energy_kwh:.2f} kWh)"
    )
if use_heavy:
    breakdown_lines.append(
        f"**Heavy load (throttled avg):** {heavy_avg_kw:.2f} kW for **{heavy_hours:g} hrs** ({heavy_energy_kwh:.2f} kWh)"
    )
breakdown_lines.append(
    f"**Total battery energy needed:** {required_battery_kwh:.2f} kWh "
    f"(incl. {dod_pct}% DoD & {inv_eff_pct}% efficiency) → **Recommended: {rec_battery_kwh} kWh**"
)
breakdown_lines.append(
    f"**Note:** Includes **{bos_pct}%** for AC wiring, breakers & installation "
    f"(OEM battery power & comm cables included with {selected_inv_brand}/{selected_batt_brand})."
)
st.info("  \n".join(breakdown_lines))

if load_exceeds_max_inv:
    st.warning(
        f"Your peak load (~{total_peak_kw:.2f} kW, min {raw_inverter_kw:.1f} kW inverter) "
        "exceeds the largest single residential option (12 kW). Consider paralleling inverters."
    )

if needs_custom_bank:
    st.warning(
        f"Your backup requirement (~{required_battery_kwh:.1f} kWh) exceeds the 16 kWh single option. "
        "For 20 kWh or more, connect multiple 5 kWh modules (e.g., 4 × 5 kWh)."
    )

summary_df = pd.DataFrame(
    {
        "Item": [
            f"{selected_inv_brand} Hybrid Inverter ({rec_inverter_kw} kW)",
            f"{selected_batt_brand} LiFePO4 Battery ({rec_battery_kwh} kWh)",
            f"AC Wiring, Breakers & Installation ({bos_pct}%)",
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
