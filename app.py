import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import os

# Base persistent path
BASE_PATH = os.path.dirname(os.path.abspath(__file__))

def get_path(filename):
    return os.path.join(BASE_PATH, filename)
import base64

# Helper to load and encode images to Base64 safely
def get_base64_image(filename):
    path = get_path(filename)
    if os.path.exists(path):
        with open(path, "rb") as img_file:
            data = img_file.read()
        b64 = base64.b64encode(data).decode()
        # Determine MIME type based on extension
        mime_type = "image/png" if filename.endswith(".png") else "image/jpeg"
        return f"data:{mime_type};base64,{b64}"
    return None


# Page config - light theme, wide layout, orange highlights
st.set_page_config(
    page_title="EV Motorway Analysis",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Custom CSS to hide header/toolbar/paddings, apply orange highlights, and fix compact styling
st.markdown("""
<style>
    #MainMenu, header, footer {visibility: hidden;}
    .stAppDeployButton {display:none;}
    .block-container {
        padding-top: 0.5rem !important;
        padding-bottom: 0.5rem !important;
        padding-left: 1.5rem !important;
        padding-right: 1.5rem !important;
    }
    .stButton>button {
        background-color: #FF5A00 !important;
        color: white !important;
        border-radius: 4px;
        height: auto;
        padding: 0.25rem 0.75rem;
    }
    div.stMetric {
        background: #fafafa;
        padding: 5px 10px;
        border-radius: 6px;
        border: 1px solid #eee;
    }
    .custom-footer {
        position: fixed;
        bottom: 10px;
        right: 15px;
        z-index: 1000;
        background: rgba(255,255,255,0.9);
        padding: 3px 8px;
        border-radius: 4px;
        font-size: 11px;
        border: 1px solid #ccc;
    }
</style>
""", unsafe_allow_html=True)

# Load Vehicle Dataset
@st.cache_data
def load_data():
    csv_path = get_path('vehicles.csv')
    if os.path.exists(csv_path):
        return pd.read_csv(csv_path)
    else:
        # Fallback dataset
        return pd.DataFrame({
            'vehicle': ['Xiaomi SU7 Standard RWD', 'Xiaomi YU7 Standard RWD'],
            'mass_kg': [2055, 2200],
            'battery_kWh': [73.0, 73.0],
            'Cd': [0.195, 0.245],
            'area_m2': [2.35, 2.66],
            'fr': [0.012, 0.012]
        })

vehicles = load_data()

# Setup State Values to maintain inputs across pages
for key, val in [
    ('student_name', 'Ali Rehman'),
    ('student_reg', '2025-AU-49'),
    ('selected_vehicle', 'Xiaomi SU7 Standard RWD'),
    ('drive_mode', 'Normal (80 km/h)'),
    ('distance', 250.0),
    ('load', 150.0),
    ('max_time', 3.5),
    ('initial_soc', 80.0),
    ('min_soc', 10.0),
    ('wind_speed', 0.0),
    ('heating', False),
    ('current_tab', 'HOME')
]:
    if key not in st.session_state:
        st.session_state[key] = val

# Physics Engine Model
def calculate_ev_metrics(v_kmh, mass_car, load, Cd, Area, fr, battery, SOCi, SOCmin, D, W, heating_on):
    if D <= 0 or v_kmh <= 0:
        return {
            'Fr': 0.0, 'Faero': 0.0, 'P': 0.0, 'E100': 0.0, 'Etrip': 0.0,
            'Range': 0.0, 'Usable_range': 0.0, 't': 0.0, 'SOCf': float(SOCi),
            'Feasible': False, 'Reason': "Invalid inputs"
        }
    m = float(mass_car) + float(load)
    g = 9.81
    rho = 1.2
    eff = 0.95
    v = float(v_kmh) / 3.6

    Fr = fr * m * g
    Faero = 0.5 * rho * Cd * Area * (v - W) * abs(v - W)
    Paux = 1000.0 if heating_on else 210.0
    P = ((Fr + Faero) * v) / eff + Paux

    t = float(D) / float(v_kmh)
    Etrip = (P * t) / 1000.0
    E100 = (Etrip / D) * 100.0 if D > 0 else 0.0
    Range = (battery * (SOCi / 100.0) / E100) * 100.0 if E100 > 0 else 0.0
    Usable_range = (battery * ((SOCi - SOCmin) / 100.0) / E100) * 100.0 if E100 > 0 else 0.0
    SOCf = SOCi - (Etrip / battery) * 100.0

    feasible = True
    reason = ""
    if SOCf < SOCmin:
        feasible = False
        reason = "Final SOC is below min SOC limit."
    if SOCf < 0:
        reason = "Insufficient battery capacity."
    if t > st.session_state.max_time:
        feasible = False
        reason += " Journey exceeds max time constraint."

    return {
        'Fr': Fr, 'Faero': Faero, 'P': P / 1000.0, 'E100': E100, 'Etrip': Etrip,
        'Range': Range, 'Usable_range': Usable_range, 't': t, 'SOCf': SOCf,
        'Feasible': feasible, 'Reason': reason if not feasible else "All criteria met."
    }

# TOP NAVIGATION TABS
chosen_tab = st.segmented_control(
    options=["HOME", "RESULTS", "GRAPHS"],
    label="Navigation",
    label_visibility="collapsed",
    default=st.session_state.current_tab
)
if chosen_tab:
    st.session_state.current_tab = chosen_tab

# Router logic
if st.session_state.current_tab == "HOME":
    col_logo1, col_title, col_logo2 = st.columns([1, 4, 1])
    with col_logo1:
        b64_uet = get_base64_image("uet_logo.png")
        if b64_uet:
            st.markdown(f'<div style="display: flex; justify-content: center; align-items: center; height: 110px;"><img src="{b64_uet}" style="height: 110px; width: auto; max-width: 100%; object-fit: contain;"></div>', unsafe_allow_html=True)
        else:
            st.markdown("<div style='height:110px; display:flex; align-items:center; justify-content:center; color:#FF5A00; font-weight:bold;'>UET Logo</div>", unsafe_allow_html=True)

    with col_title:
        st.markdown("<h2 style='text-align: center; color: #FF5A00; margin-bottom: 2px;'>Analysis and Optimization of EV Energy Consumption</h2>", unsafe_allow_html=True)
        st.markdown("<p style='text-align: center; font-weight: bold; margin-top: 0px;'>Automotive Department Project</p>", unsafe_allow_html=True)

    with col_logo2:
        b64_auto = get_base64_image("auto_logo.png")
        if b64_auto:
            st.markdown(f'<div style="display: flex; justify-content: center; align-items: center; height: 110px;"><img src="{b64_auto}" style="height: 110px; width: auto; max-width: 100%; object-fit: contain;"></div>', unsafe_allow_html=True)
        else:
            st.markdown("<div style='height:110px; display:flex; align-items:center; justify-content:center; color:#FF5A00; font-weight:bold;'>Auto Dept Logo</div>", unsafe_allow_html=True)

    col_stud1, col_stud2 = st.columns(2)
    with col_stud1:
        st.session_state.student_name = st.text_input("Student Name:", st.session_state.student_name)
    with col_stud2:
        st.session_state.student_reg = st.text_input("Reg. No:", st.session_state.student_reg)

    st.markdown("*This application analyzes optimization metrics, power flow physics, and range sustainability constraints for dynamic motorway driving environments with headwind profiles.*")

    col_vid1, col_vid2 = st.columns(2)
    with col_vid1:
        st.markdown("**Xiaomi SU7 Standard RWD**")
        vid1 = get_path("7f3e5c8efdf9630940fe58fa82f6813d.mp4")
        if os.path.exists(vid1):
            with open(vid1, "rb") as f1:
                st.video(f1.read(), format="video/mp4")
        else:
            st.info("SU7 Video File Not Found")
        st.caption("SU7 RWD dynamic aerodynamics demonstration")

    with col_vid2:
        st.markdown("**Xiaomi YU7 Standard RWD**")
        vid2 = get_path("yu7.mp4")
        if os.path.exists(vid2):
            with open(vid2, "rb") as f2:
                st.video(f2.read(), format="video/mp4")
        else:
            st.info("YU7 Media File Not Found")
        st.caption("YU7 utility chassis stability demonstration")

    st.markdown("#### Scenario Parameters Input")
    col_inp1, col_inp2, col_inp3, col_inp4 = st.columns(4)
    with col_inp1:
        st.session_state.selected_vehicle = st.selectbox(
            "Vehicle Model", vehicles['vehicle'].unique(),
            index=list(vehicles['vehicle'].unique()).index(st.session_state.selected_vehicle)
        )
        st.session_state.drive_mode = st.selectbox(
            "Driving Mode", ["Eco (60 km/h)", "Normal (80 km/h)", "Sport (100 km/h)"],
            index=["Eco (60 km/h)", "Normal (80 km/h)", "Sport (100 km/h)"].index(st.session_state.drive_mode)
        )
        st.session_state.heating = st.checkbox("Cabin Heating Active", st.session_state.heating)

    with col_inp2:
        st.session_state.distance = st.number_input("Distance (km)", min_value=1.0, value=float(st.session_state.distance), step=10.0)
        st.session_state.load = st.number_input("Load (kg)", min_value=0.0, value=float(st.session_state.load), step=5.0)
        st.session_state.max_time = st.number_input("Max Journey Time (h)", min_value=0.1, value=float(st.session_state.max_time), step=0.5)

    with col_inp3:
        st.session_state.initial_soc = st.slider("Initial SOC (%)", 10.0, 100.0, float(st.session_state.initial_soc), 1.0)
        st.session_state.min_soc = st.slider("Min Arrival SOC (%)", 0.0, 50.0, float(st.session_state.min_soc), 1.0)

    with col_inp4:
        st.session_state.wind_speed = st.slider("Wind Speed (m/s) [(-) Headwind]", -10.0, 10.0, float(st.session_state.wind_speed), 1.0)
        st.write("")
        btn_calc, btn_reset = st.columns(2)
        with btn_calc:
            if st.button("Calculate", use_container_width=True):
                st.session_state.current_tab = "RESULTS"
                st.rerun()
        with btn_reset:
            if st.button("Reset", use_container_width=True):
                st.session_state.selected_vehicle = "Xiaomi SU7 Standard RWD"
                st.session_state.drive_mode = "Normal (80 km/h)"
                st.session_state.distance = 250.0
                st.session_state.load = 150.0
                st.session_state.max_time = 3.5
                st.session_state.initial_soc = 80.0
                st.session_state.min_soc = 10.0
                st.session_state.wind_speed = 0.0
                st.session_state.heating = False
                st.rerun()

else:
    car_data = vehicles[vehicles['vehicle'] == st.session_state.selected_vehicle].iloc[0]
    speed_mode = 80.0
    if "Eco" in st.session_state.drive_mode: speed_mode = 60.0
    elif "Sport" in st.session_state.drive_mode: speed_mode = 100.0

    out = calculate_ev_metrics(
        speed_mode, car_data['mass_kg'], st.session_state.load,
        car_data['Cd'], car_data['area_m2'], car_data['fr'],
        car_data['battery_kWh'], st.session_state.initial_soc,
        st.session_state.min_soc, st.session_state.distance,
        st.session_state.wind_speed, st.session_state.heating
    )

    if st.session_state.current_tab == "RESULTS":
        res_tab1, res_tab2, res_tab3 = st.tabs(["Calculation Output", "Scenarios Explorer", "Engineering Advice"])
        with res_tab1:
            if out:
                col_met1, col_met2, col_met3 = st.columns(3)
                with col_met1:
                    st.metric("Fr (Rolling resistance)", f"{out['Fr']:.2f} N")
                    st.metric("Faero (Aerodynamic drag)", f"{out['Faero']:.2f} N")
                    st.metric("Calculated Motor Power", f"{out['P']:.2f} kW")
                with col_met2:
                    st.metric("Consumption Rate", f"{out['E100']:.2f} kWh/100km")
                    st.metric("Trip Total Energy", f"{out['Etrip']:.2f} kWh")
                    st.metric("Calculated Theoretical Range", f"{out['Range']:.2f} km")
                with col_met3:
                    st.metric("Usable Range under Constraints", f"{out['Usable_range']:.2f} km")
                    st.metric("Final SOC", f"{out['SOCf']:.2f} %")
                    st.metric("Feasibility Assessment", "Feasible" if out['Feasible'] else "NOT Feasible", delta=out['Reason'] if not out['Feasible'] else None, delta_color="inverse")

        with res_tab2:
            scenarios = []
            for veh_name in vehicles['vehicle'].unique():
                v_row = vehicles[vehicles['vehicle'] == veh_name].iloc[0]
                for mode_str, sp in [("Eco", 60.0), ("Normal", 80.0), ("Sport", 100.0)]:
                    for w in [0.0, -3.0]:
                        for ld in [150.0, 225.0, 300.0]:
                            for init_soc in [80.0, 60.0]:
                                res = calculate_ev_metrics(
                                    sp, v_row['mass_kg'], ld, v_row['Cd'], v_row['area_m2'], v_row['fr'],
                                    v_row['battery_kWh'], init_soc, st.session_state.min_soc,
                                    st.session_state.distance, w, st.session_state.heating
                                )
                                scenarios.append({
                                    'Vehicle': veh_name,
                                    'Mode': mode_str,
                                    'Wind (m/s)': w,
                                    'Load (kg)': ld,
                                    'Init SOC (%)': init_soc,
                                    'Power (kW)': round(res['P'], 2) if res else 0.0,
                                    'E100 (kWh/100km)': round(res['E100'], 2) if res else 0.0,
                                    'Final SOC (%)': round(res['SOCf'], 2) if res else 0.0,
                                    'Feasible': "Yes" if (res and res['Feasible']) else "No"
                                })
            scen_df = pd.DataFrame(scenarios)
            st.dataframe(scen_df, height=250, use_container_width=True)
            st.download_button("Download Scenarios CSV", scen_df.to_csv(index=False), "scenarios_explorer.csv", "text/csv")

        with res_tab3:
            st.markdown("#### Engineering Advisor Recommendation")
            options = [("Eco (60 km/h)", 60.0), ("Normal (80 km/h)", 80.0), ("Sport (100 km/h)", 100.0)]
            feasible_modes = []
            for label, sp in options:
                res = calculate_ev_metrics(
                    sp, car_data['mass_kg'], st.session_state.load,
                    car_data['Cd'], car_data['area_m2'], car_data['fr'],
                    car_data['battery_kWh'], st.session_state.initial_soc,
                    st.session_state.min_soc, st.session_state.distance,
                    st.session_state.wind_speed, st.session_state.heating
                )
                if res and res['Feasible']:
                    feasible_modes.append((label, res['Etrip'], res))
            if feasible_modes:
                feasible_modes.sort(key=lambda x: x[1])
                best_lbl, best_etrip, best_res = feasible_modes[0]
                st.success(f"**Recommended Mode: {best_lbl}**")
                st.write(f"This driving mode satisfies all constraints with the minimum energy footprint of **{best_etrip:.2f} kWh** (Efficiency: **{best_res['E100']:.2f} kWh/100km**), arriving safely with a final SOC of **{best_res['SOCf']:.2f}%**.")
            else:
                st.error("No standard driving modes are feasible under current operating parameters!")
                st.markdown("**Corrective Actions Proposed:**")
                st.markdown("""
1. Plan an intermediate fast-charging stop.
2. Increase initial state-of-charge (SOC).
3. Request more time allowance on this trip trajectory.
""")

    elif st.session_state.current_tab == "GRAPHS":
        g_tab1, g_tab2, g_tab3, g_tab4, g_tab5 = st.tabs([
            "1. Consumption vs Speed", "2. Range vs Speed",
            "3. SOC Profile", "4. Mode Comparison", "5. SU7 vs YU7"
        ])
        speeds = np.linspace(40, 130, 20)
        car_su7 = vehicles[vehicles['vehicle'] == 'Xiaomi SU7 Standard RWD'].iloc[0]
        car_yu7 = vehicles[vehicles['vehicle'] == 'Xiaomi YU7 Standard RWD'].iloc[0]

        with g_tab1:
            fig1 = go.Figure()
            su7_cons = [calculate_ev_metrics(s, car_su7['mass_kg'], st.session_state.load, car_su7['Cd'], car_su7['area_m2'], car_su7['fr'], car_su7['battery_kWh'], st.session_state.initial_soc, st.session_state.min_soc, st.session_state.distance, st.session_state.wind_speed, st.session_state.heating)['E100'] for s in speeds]
            yu7_cons = [calculate_ev_metrics(s, car_yu7['mass_kg'], st.session_state.load, car_yu7['Cd'], car_yu7['area_m2'], car_yu7['fr'], car_yu7['battery_kWh'], st.session_state.initial_soc, st.session_state.min_soc, st.session_state.distance, st.session_state.wind_speed, st.session_state.heating)['E100'] for s in speeds]
            fig1.add_trace(go.Scatter(x=speeds, y=su7_cons, name="SU7 Standard RWD", line=dict(color="#FF5A00")))
            fig1.add_trace(go.Scatter(x=speeds, y=yu7_cons, name="YU7 Standard RWD", line=dict(color="#333333")))
            fig1.update_layout(title="Energy Consumption vs Speed", xaxis_title="Speed (km/h)", yaxis_title="E100 (kWh/100km)", height=380, margin=dict(t=30,b=30,l=30,r=30))
            st.plotly_chart(fig1, use_container_width=True)

        with g_tab2:
            fig2 = go.Figure()
            su7_rng = [calculate_ev_metrics(s, car_su7['mass_kg'], st.session_state.load, car_su7['Cd'], car_su7['area_m2'], car_su7['fr'], car_su7['battery_kWh'], st.session_state.initial_soc, st.session_state.min_soc, st.session_state.distance, st.session_state.wind_speed, st.session_state.heating)['Range'] for s in speeds]
            yu7_rng = [calculate_ev_metrics(s, car_yu7['mass_kg'], st.session_state.load, car_yu7['Cd'], car_yu7['area_m2'], car_yu7['fr'], car_yu7['battery_kWh'], st.session_state.initial_soc, st.session_state.min_soc, st.session_state.distance, st.session_state.wind_speed, st.session_state.heating)['Range'] for s in speeds]
            fig2.add_trace(go.Scatter(x=speeds, y=su7_rng, name="SU7 Standard RWD", line=dict(color="#FF5A00")))
            fig2.add_trace(go.Scatter(x=speeds, y=yu7_rng, name="YU7 Standard RWD", line=dict(color="#333333")))
            fig2.update_layout(title="Theoretical Maximum Range vs Speed", xaxis_title="Speed (km/h)", yaxis_title="Range (km)", height=380, margin=dict(t=30,b=30,l=30,r=30))
            st.plotly_chart(fig2, use_container_width=True)

        with g_tab3:
            fig3 = go.Figure()
            dist_steps = np.linspace(0, float(st.session_state.distance), 15)
            soc_profile = []
            for ds in dist_steps:
                step_res = calculate_ev_metrics(float(speed_mode), car_data['mass_kg'], float(st.session_state.load), car_data['Cd'], car_data['area_m2'], car_data['fr'], car_data['battery_kWh'], float(st.session_state.initial_soc), float(st.session_state.min_soc), float(ds), float(st.session_state.wind_speed), st.session_state.heating)
                soc_profile.append(step_res['SOCf'] if step_res else float(st.session_state.initial_soc))
            fig3.add_trace(go.Scatter(x=dist_steps, y=soc_profile, name="Projected SOC", line=dict(color="#FF5A00", width=3)))
            fig3.add_trace(go.Scatter(x=[0, float(st.session_state.distance)], y=[float(st.session_state.min_soc), float(st.session_state.min_soc)], name="Min Limit", line=dict(color="red", dash="dash")))
            fig3.update_layout(title="State of Charge (SOC) Profile Over Distance", xaxis_title="Distance (km)", yaxis_title="SOC (%)", height=380, margin=dict(t=30,b=30,l=30,r=30))
            st.plotly_chart(fig3, use_container_width=True)

        with g_tab4:
            fig4 = go.Figure()
            modes_list = [("Eco", 60.0), ("Normal", 80.0), ("Sport", 100.0)]
            m_names = [x[0] for x in modes_list]
            m_energy = []
            m_fsoc = []
            for _, sp in modes_list:
                res = calculate_ev_metrics(float(sp), car_data['mass_kg'], float(st.session_state.load), car_data['Cd'], car_data['area_m2'], car_data['fr'], car_data['battery_kWh'], float(st.session_state.initial_soc), float(st.session_state.min_soc), float(st.session_state.distance), float(st.session_state.wind_speed), st.session_state.heating)
                m_energy.append(float(res['Etrip']) if res else 0.0)
                m_fsoc.append(float(res['SOCf']) if res else 0.0)
            fig4.add_trace(go.Bar(x=m_names, y=m_energy, name="Trip Energy (kWh)", marker_color="#FF5A00"))
            fig4.add_trace(go.Bar(x=m_names, y=m_fsoc, name="Final SOC (%)", marker_color="#333333"))
            fig4.update_layout(title="Comparison of Drive Modes", xaxis_title="Mode", height=380, bargroupgap=0.1, margin=dict(t=30,b=30,l=30,r=30))
            st.plotly_chart(fig4, use_container_width=True)

        with g_tab5:
            fig5 = go.Figure()
            su7_m = calculate_ev_metrics(float(speed_mode), car_su7['mass_kg'], float(st.session_state.load), car_su7['Cd'], car_su7['area_m2'], car_su7['fr'], car_su7['battery_kWh'], float(st.session_state.initial_soc), float(st.session_state.min_soc), float(st.session_state.distance), float(st.session_state.wind_speed), st.session_state.heating)
            yu7_m = calculate_ev_metrics(float(speed_mode), car_yu7['mass_kg'], float(st.session_state.load), car_yu7['Cd'], car_yu7['area_m2'], car_yu7['fr'], car_yu7['battery_kWh'], float(st.session_state.initial_soc), float(st.session_state.min_soc), float(st.session_state.distance), float(st.session_state.wind_speed), st.session_state.heating)
            fig5.add_trace(go.Bar(
                x=["SU7 Standard RWD", "YU7 Standard RWD"],
                y=[float(su7_m['E100']), float(yu7_m['E100'])],
                name="E100 (kWh/100km)",
                marker_color=["#FF5A00", "#333333"],
                customdata=[float(su7_m['E100']), float(yu7_m['E100'])],
                hovertemplate="<b>%{x}</b><br>Consumption: %{customdata:.2f} kWh/100km<extra></extra>"
            ))
            fig5.update_layout(title="SU7 vs YU7 Energy Consumption comparison", xaxis_title="Vehicle Model", yaxis_title="kWh/100km", height=380, margin=dict(t=30,b=30,l=30,r=30))
            st.plotly_chart(fig5, use_container_width=True)

# PERMANENT FLOATING FOOTER
st.markdown("""
<div class='custom-footer'>
    <a href='https://www.xiaomiauto.com' target='_blank' style='color:#FF5A00; text-decoration:none; font-weight:bold; margin-right:8px;'>Xiaomi Auto</a> |
    <a href='https://www.xiaomiev.com' target='_blank' style='color:#FF5A00; text-decoration:none; font-weight:bold; margin-left:8px;'>Xiaomi EV</a>
</div>
""", unsafe_allow_html=True)
