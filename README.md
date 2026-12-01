# CE 236 Term Project 2 Week 2 Prototype

This prototype implements Track E: concrete productivity and completion forecasting using only the professor-provided sample files.

## Easiest way to run

Double-click `run_app.bat`. The launcher opens the project from its own folder, finds Python, installs the required packages if needed, and starts the Streamlit dashboard in a browser.

## Run in PyCharm terminal

```text
pip install -r requirements.txt
streamlit run app.py
```

The application loads the Concrete, Formwork, and Rebar CSV files from the project folder. Concrete uses the activity-filtered Concrete rows. Formwork and Rebar are included as linked extension stages.

## Week 2 coverage

- Module 1: daily productivity, moving average, PPC, delays, anomalies, and cumulative quantity for each selected activity.
- Module 2: remaining quantity, forecast duration, and forecast finish date.
- Scenario comparison: baseline, work-method improvement, delay reduction, and larger crew capacity.
- Linked elevated sequence: Formwork -> Rebar -> Concrete.
- Concrete placement productivity remains measured; crew-hours and crew capacity are the recovery controls.
- CSV and Excel output support.
- Planned work quantity remains fixed from the professor's schedule; labor assumptions change the projected future work plan.
- Projected future Concrete work plan based on actual productivity.
- PPC calculated from the professor-provided `PPC_Task_Complete` field.
- PPC reporting-period visualization and clearly labeled two-module dashboard.
- Three hand-check values and seven automated verification checks.
- Four visual outputs, detailed results, scenario results, and CSV export.
