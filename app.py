from __future__ import annotations
from pathlib import Path
import io
from datetime import timedelta
import pandas as pd
import streamlit as st

from productivity import analyze_productivity, normalize_daily_log, summary_metrics
from forecast import forecast_completion
from scenarios import compare_scenarios
from verification import run_checks

ROOT = Path(__file__).resolve().parent
ORDER = ["Formwork", "Rebar", "Concrete"]
FILES = {
    "Concrete": ("daily_production_log.csv", "project_schedule.csv", "delay_events.csv"),
    "Formwork": ("formwork_daily_production_log.csv", "formwork_rebar_schedule.csv", "formwork_rebar_delay_events.csv"),
    "Rebar": ("rebar_daily_production_log.csv", "formwork_rebar_schedule.csv", "formwork_rebar_delay_events.csv"),
}

def load_stage(name):
    log, schedule, delays = FILES[name]
    raw = pd.read_csv(ROOT / log)
    if "Activity" in raw.columns:
        raw = raw[raw.Activity.astype(str).str.lower().eq(name.lower())].copy()
    sch = pd.read_csv(ROOT / schedule)
    sch = sch[sch.Activity.str.lower().eq(name.lower())]
    de = pd.read_csv(ROOT / delays)
    de = de[de.Activity.str.lower().eq(name.lower())]
    return raw, sch, de

def qty(x, unit):
    return f"{x:,.1f} {unit}"

def stage_summary(name):
    log, sch, _ = load_stage(name)
    total = float(sch.iloc[0].Total_Planned_Quantity)
    u = str(sch.iloc[0].Unit)
    base_hours = float(log.Crew_Hours.sum())
    a = analyze_productivity(log, moving_window=7, crew_hours_override=float(log.Crew_Hours.median()))
    m = summary_metrics(a, total)
    finish = forecast_completion(a, total, crew_hours_per_day=float(log.Crew_Hours.median()))
    return log, sch, u, total, m, finish, base_hours

def forward_plan(selected_stage, selected_finish):
    """Create a linked look-ahead plan from the selected stage downstream."""
    rows = []
    start = pd.Timestamp(selected_finish).normalize()
    first = ORDER.index(selected_stage)
    for idx, name in enumerate(ORDER[first:], start=first):
        log, sch, u, total, m, fc, base_hours = stage_summary(name)
        if name == selected_stage:
            finish = pd.Timestamp(selected_finish).normalize()
            plan_start = pd.Timestamp(m["last_report_date"]).normalize()
            basis = "Selected-stage forecast"
        else:
            plan_start = start + timedelta(days=1)
            remaining = max(total - m["cumulative_actual_cy"], 0)
            rate = max(m["average_productivity"] * float(log.Crew_Hours.median()), 0.001)
            finish = plan_start + timedelta(days=float(remaining / rate))
            start = finish
            basis = "Starts after predecessor handoff"
        rows.append({"Sequence": idx + 1, "Activity": name, "Predecessor": "None" if idx == first else ORDER[idx - 1], "Planned quantity": qty(total, u), "Actual complete": qty(m["cumulative_actual_cy"], u), "Remaining": qty(max(total - m["cumulative_actual_cy"], 0), u), "Plan start": plan_start.date(), "Forecast finish": finish.date(), "Forecast basis": basis})
    return pd.DataFrame(rows)

st.set_page_config(page_title="Elevated Project Production Control", page_icon="🏗️", layout="wide")
st.markdown("""
<style>
.main{background:#f7f9fc}.hero{background:linear-gradient(115deg,#10233f,#1d5b8f);padding:26px 30px;border-radius:16px;color:white;margin-bottom:18px}.hero h1{margin:0;font-size:2.1rem}.hero p{margin:5px 0 0;color:#dbeafe}.section{font-size:1.25rem;font-weight:700;color:#10233f;margin:18px 0 8px}.stage{padding:15px;border-radius:12px;border:1px solid #d9e2ef;background:white;min-height:100px}.stage.active{border:2px solid #2f80ed;box-shadow:0 4px 16px #2f80ed22}.stage.done{border-top:5px solid #10a37f}.stage.next{border-top:5px solid #f59e0b}.stMetric{background:white}
</style>
""", unsafe_allow_html=True)

st.sidebar.markdown("## 🏗️ Control panel")
st.sidebar.caption("Elevated project sequence: Formwork → Rebar → Concrete")
stage = st.sidebar.selectbox("Analyze activity", ORDER, index=2)
raw, schedule, delay_events = load_stage(stage)
unit = str(schedule.iloc[0].Unit)
planned = float(schedule.iloc[0].Total_Planned_Quantity)
crew_default = int(round(raw.Crew_Size.median()))
hours_default = float(raw.Crew_Hours.median())
crew = st.sidebar.number_input("Crew size", 1, 100, crew_default, 1)
hours = st.sidebar.number_input("Crew-hours per report", 1.0, 500.0, hours_default, 1.0)
window = st.sidebar.slider("Moving-average records", 3, 14, 7)
st.sidebar.markdown("### What-if capacity")
if stage == "Concrete":
    st.sidebar.slider("Placement productivity improvement", 0, 30, 0, format="%d%%", disabled=True)
    st.sidebar.caption("Concrete placement productivity is fixed from measured data. Change crew-hours or crew capacity instead.")
    prod_gain = 0.0
    delay_cut = 0.0
else:
    prod_gain = st.sidebar.slider("Work-method improvement", 0, 30, 10, format="%d%%") / 100
    delay_cut = st.sidebar.slider("Recoverable delay reduction", 0, 100, 50, format="%d%%") / 100
crew_gain = st.sidebar.slider("Additional crew capacity", 0, 50, 20, format="%d%%") / 100
st.sidebar.info(f"Fixed planned work: {planned:,.1f} {unit}\n\nOnly capacity assumptions change. The scheduled quantity stays fixed.")

# Keep measured productivity based on the actual hours in the daily log.
# The sidebar hours control changes future capacity/forecast only; it must not
# rewrite historical Concrete placement productivity.
analyzed = analyze_productivity(raw, moving_window=window)
met = summary_metrics(analyzed, total_planned_cy=planned)
complete = min(met["cumulative_actual_cy"] / planned * 100, 100) if planned else 0
fc = forecast_completion(analyzed, planned, crew_hours_per_day=hours)
scenario = compare_scenarios(analyzed, planned, prod_gain, delay_cut, crew_gain, crew_hours_per_day=hours)
planned_hours_total = float(raw.Crew_Hours.sum())
modeled_hours_total = float(len(raw) * hours)
hours_variance = modeled_hours_total - planned_hours_total
lookahead = forward_plan(stage, fc["forecast_finish_date"])

st.markdown(f'<div class="hero"><h1>Elevated Project Production Control</h1><p>Fixed work quantities · actual completion · crew-hour capacity · {stage} detail</p></div>', unsafe_allow_html=True)
st.markdown('<div class="section">1. Work sequence and handoff status</div>', unsafe_allow_html=True)
cards = st.columns(3)
stage_table = []
for i, name in enumerate(ORDER):
    l, s, d = load_stage(name)
    a = analyze_productivity(l, 7, float(l.Crew_Hours.median()))
    m = summary_metrics(a, float(s.iloc[0].Total_Planned_Quantity))
    p = float(s.iloc[0].Total_Planned_Quantity)
    pct = min(m["cumulative_actual_cy"] / p * 100, 100)
    status = "Complete" if pct >= 99.5 else ("In progress" if pct > 0 else "Not started")
    cls = "active" if name == stage else ("done" if status == "Complete" else "next" if i == 0 else "")
    with cards[i]:
        st.markdown(f'<div class="stage {cls}"><b>{i+1} · {name}</b><br>{qty(m["cumulative_actual_cy"], str(s.iloc[0].Unit))} / {qty(p, str(s.iloc[0].Unit))}<br><small>{pct:.1f}% complete · {status}</small></div>', unsafe_allow_html=True)
    stage_table.append({"Activity":name,"Planned":p,"Unit":str(s.iloc[0].Unit),"Actual complete":m["cumulative_actual_cy"],"Remaining":max(p-m["cumulative_actual_cy"],0),"Complete %":pct,"PPC %":m["ppc"],"Delay hours":m["total_delay_hours"],"Status":status})
with st.expander("View stage control table", expanded=True):
    st.dataframe(pd.DataFrame(stage_table), use_container_width=True, hide_index=True)

st.markdown(f'<div class="section">2. {stage} production snapshot</div>', unsafe_allow_html=True)
k1,k2,k3,k4,k5,k6 = st.columns(6)
k1.metric("Planned work", qty(planned, unit))
k2.metric("Actual completed", qty(met["cumulative_actual_cy"], unit))
k3.metric("Remaining work", qty(met["remaining_cy"], unit))
k4.metric("Completion", f"{complete:.1f}%")
k5.metric("PPC", f"{met['ppc']:.1f}%")
k6.metric("Avg productivity", f"{met['average_productivity']:.3f} {unit}/crew-hr")

overview, productivity, forecast, verify = st.tabs(["Overview", "Productivity analysis", "Completion forecast", "Verification & export"])
with overview:
    left, right = st.columns([1.5, 1])
    with left:
        st.subheader("Planned versus actual production and hours")
        chart = analyzed.set_index("date")[["cumulative_actual_cy"]].rename(columns={"cumulative_actual_cy":f"Cumulative actual ({unit})"})
        chart[f"Cumulative plan ({unit})"] = analyzed["planned_quantity_cy"].cumsum().values
        st.line_chart(chart, height=280)
        hour_view = pd.DataFrame({"Planned crew-hours": raw["Crew_Hours"].values, "Actual / modeled crew-hours": [hours] * len(raw)}, index=analyzed["date"])
        st.line_chart(hour_view, height=200)
        st.caption("Planned quantity stays fixed. For Concrete, placement productivity stays fixed; any recovery is represented by additional crew-hours/capacity.")
    with right:
        st.subheader("Planning decision")
        if met["remaining_cy"] > 0:
            st.warning(f"{qty(met['remaining_cy'], unit)} remains. Plan further work from actual productivity and available crew-hours.")
        else:
            st.success("This stage is complete. Prepare the next sequence handoff.")
        next_stage = ORDER[min(ORDER.index(stage)+1, 2)] if stage != "Concrete" else "Closeout / next pour area"
        st.markdown(f"**Next activity:** {next_stage}\n\n**Report date:** {met['last_report_date'].date()}\n\n**Anomalies:** {met['anomaly_count']}\n\n**Recorded additional effort:** {met['total_delay_hours']:.1f} hours")
        h1, h2 = st.columns(2)
        h1.metric("Planned hours", f"{planned_hours_total:,.0f}")
        h2.metric("Modeled actual hours", f"{modeled_hours_total:,.0f}", f"{hours_variance:+,.0f}")
    st.subheader("Daily control log")
    view = analyzed.copy(); view["date"] = view["date"].dt.date
    st.dataframe(view[["date","planned_quantity_cy","actual_quantity_cy","crew_hours_used","productivity_cy_per_crew_hour","daily_ppc","delay_hours","delay_reason","anomaly"]], use_container_width=True, hide_index=True)

with productivity:
    st.subheader("Productivity trend and anomalies")
    p = analyzed.set_index("date")[["productivity_cy_per_crew_hour","moving_average_productivity"]].rename(columns={"productivity_cy_per_crew_hour":f"Daily ({unit}/crew-hr)","moving_average_productivity":f"{window}-record average ({unit}/crew-hr)"})
    st.line_chart(p, height=360)
    a,b,c = st.columns(3)
    a.metric("Latest moving average", f"{met['latest_moving_average']:.3f} {unit}/crew-hr")
    b.metric("Modeled crew-hours", f"{len(analyzed)*hours:,.0f}")
    c.metric("Average delay", f"{met['total_delay_hours']/len(analyzed):.1f} hr/record")
    st.info(f"The moving average uses {window} valid production records. For the professor Concrete data, records are every three days, so this is a record average—not seven calendar days.")

with forecast:
    st.subheader("Remaining-work forecast")
    a,b,c,d = st.columns(4)
    a.metric("Remaining", qty(fc["remaining_cy"], unit)); b.metric("Effective rate", f"{fc['effective_daily_rate_cy']:.1f} {unit}/day"); c.metric("Duration", f"{fc['forecast_duration_days']:.1f} days"); d.metric("Forecast finish", str(fc["forecast_finish_date"].date()))
    st.caption("Remaining work = fixed planned quantity − actual completed quantity. Future duration = remaining work ÷ modeled production rate. Concrete placement productivity is not increased in scenarios.")
    st.subheader("Capacity scenarios")
    st.dataframe(scenario, use_container_width=True, hide_index=True)
    st.subheader("Linked look-ahead plan")
    st.caption("The next activity cannot start until the predecessor is verified. The list uses each stage's actual completion and measured production rate.")
    st.dataframe(lookahead, use_container_width=True, hide_index=True)

with verify:
    st.subheader("Automated verification")
    checks = pd.DataFrame(run_checks(raw, planned))
    checks["Status"] = checks.Result.map({"PASS":"✅ PASS","FAIL":"❌ FAIL"})
    st.dataframe(checks[["Check","Status"]], use_container_width=True, hide_index=True)
    st.subheader("Export current analysis")
    export = analyzed.copy(); export["Activity"] = stage; export["Fixed_Total_Planned"] = planned; export["Modeled_Crew_Size"] = crew; export["Modeled_Crew_Hours"] = hours
    st.download_button("Download analysis CSV", export.to_csv(index=False).encode(), f"{stage.lower()}_analysis.csv", "text/csv", use_container_width=True)
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        export.to_excel(writer, index=False, sheet_name="Daily analysis"); pd.DataFrame(stage_table).to_excel(writer,index=False,sheet_name="Stage control"); scenario.to_excel(writer,index=False,sheet_name="Scenarios"); checks.to_excel(writer,index=False,sheet_name="Verification")
    st.download_button("Download analysis Excel", output.getvalue(), f"{stage.lower()}_production_control.xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", use_container_width=True)
    st.caption("Concrete uses the professor-provided data. Formwork and Rebar are synthetic extensions and must be replaced with measured data if the professor supplies it.")

st.divider()
st.caption("Prototype decision support only: field verification, pour release, safety review, and superintendent judgment remain required.")
