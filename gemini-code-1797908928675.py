import math
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="Solar & Battery Backup Estimator | Aspire Tech",
    page_icon="⚡",
    layout="centered",
)

st.title("⚡ Solar & Battery Backup Estimator")
st.caption("Quick residential hybrid size & budget estimate — no technical knowledge needed.")

# --- 1. Simple Client Load Questions ---
st.subheader("1. What do you want to run during a power outage?")
col_a, col_b = st.columns(2)
with col_a:
    lights_fans = st.checkbox("Lights & Fans (Basic Home Load)", value=True)
    fridge = st.checkbox("Refrigerator / Deep Freezer", value=True)
    tv_wifi = st.checkbox("Wi-Fi Router, TV & Laptops", value=True)
with col_b:
    ac_count = st.selectbox("Inverter ACs (1.5 Ton)", options=[0, 1, 2, 3], index=1)
    water_pump = st.checkbox("Water Pump (1 HP)", value=False)
    extra_kw = st.number_input(
        "Any other load? (optional, kW)", min_value=0.0, max_value=20.0, value=0.0, step=0.5
    )

# --- 2. Backup Duration ---
st.subheader("2. How many hours of battery backup do you need?")
backup_choice = st.radio(
    "Select backup time:",
    options=["2 Hours", "4 Hours", "6 Hours", "8 Hours (Overnight)"],
    horizontal=True,
    index=1,
    label_visibility="collapsed",
)
hours_map = {
    "2 Hours": 2.0,
    "4 Hours": 4.0,
    "6 Hours": 6.0,
    "8 Hours (Overnight)": 8.0,
}
backup_hours = hours_map[backup_choice]

# --- 3. Brand Selection & Editable PKR Price Lists ---
st.subheader("3. Select Preferred Brands")
col_b1, col_b2 = st.columns(2)

# Exact residential hybrid inverter pricing (PKR) by brand & rating
inverter_prices = {
    "Solis": {6: 195000, 8: 240000, 10: 410000, 12: 495000},
    "Inverex": {6: 205000, 8: 295000, 10: 385000, 12: 465000},
    "GoodWe": {6: 235000, 8: 335000, 10: 440000, 12: 530000},
}

# Exact battery pricing (PKR) by brand & capacity (kWh)
battery_prices = {
    "Dyness": {5: 235000, 10: 470000, 16: 590000},
    "Pylontech": {5: 245000, 10: 490000, 16: 610000},
}

with col_b1:
    selected_inv_brand = st.selectbox("Inverter Brand", list(inverter_prices.keys()))
with col_b2:
    selected_batt_brand = st.selectbox("Battery Brand", list(battery_prices.keys()))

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

# --- Hidden Engineering & BOS Settings ---
with st.expander("Advanced Settings (For Engineers)"):
    dod_pct = st.slider("Battery Usable DoD (%)", 50, 95, 85)
    inv_eff_pct = st.slider("Inverter Efficiency (%)", 80, 98, 93)
    bos_pct = st.slider("Installation, Cables & BOS (%)", 0, 30, 12)
    tariff_pkr = st.number_input("Grid Tariff (PKR / kWh)", 20.0, 120.0, 55.0, step=1.0)

# --- Inverter Sizing (6, 8, 10, 12 kW only) ---
inverter_ratings = [6, 8, 10, 12]
raw_inverter_kw = essential_load_kw * 1.25
rec_inverter_kw = next((r for r in inverter_ratings if r >= raw_inverter_kw), 12)
load_exceeds_max_inv = raw_inverter_kw > 12

# --- Battery Sizing (5, 10, 16 kWh options) ---
battery_options = [5, 10, 16]
required_battery_kwh = (essential_load_kw * backup_hours) / (
    (dod_pct / 100.0) * (inv_eff_pct / 100.0)
)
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

st.info(
    f"Estimated running load: **{essential_load_kw:.2f} kW** for **{backup_choice}** "
    f"using **{selected_inv_brand} {rec_inverter_kw} kW** + "
    f"**{selected_batt_brand} {rec_battery_kwh} kWh**. "
    f"Includes **{bos_pct}%** for installation, protection breakers, and cabling."
)

if load_exceeds_max_inv:
    st.warning(
        f"Your selected load (~{essential_load_kw:.2f} kW, min {raw_inverter_kw:.1f} kW inverter) "
        "exceeds the largest single residential option (12 kW). Consider paralleling inverters or a commercial setup."
    )

if needs_custom_bank:
    st.warning(
        f"Your backup requirement (~{required_battery_kwh:.1f} kWh usable/installed) exceeds the 16 kWh single option. "
        "For 20 kWh or more, connect multiple 5 kWh modules (e.g., 4 × 5 kWh)."
    )

summary_df = pd.DataFrame(
    {
        "Item": [
            f"{selected_inv_brand} Hybrid Inverter ({rec_inverter_kw} kW)",
            f"{selected_batt_brand} LiFePO4 Battery ({rec_battery_kwh} kWh)",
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
