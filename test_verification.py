import pandas as pd
from productivity import analyze_productivity
from forecast import forecast_completion
from verification import run_checks


def load():
    return pd.read_csv("daily_production_log.csv").query("Activity == 'Concrete'").copy()


def test_productivity_first_record():
    a = analyze_productivity(load())
    assert round(a.loc[0, "productivity_cy_per_crew_hour"], 6) == round(18.6 / 48, 6)


def test_moving_average_first_week():
    a = analyze_productivity(load())
    assert round(a.loc[6, "moving_average_productivity"], 6) == round(a.loc[:6, "productivity_cy_per_crew_hour"].mean(), 6)


def test_forecast_not_before_last_report():
    a = analyze_productivity(load())
    f = forecast_completion(a, 900)
    assert f["forecast_finish_date"] >= a["date"].max()


def test_cumulative_quantity_is_monotonic():
    a = analyze_productivity(load())
    assert a["cumulative_actual_cy"].is_monotonic_increasing


def test_no_remaining_quantity_edge_case():
    a = analyze_productivity(load())
    f = forecast_completion(a, a["actual_quantity_cy"].sum())
    assert f["forecast_duration_days"] == 0


def test_required_checks_pass():
    checks = run_checks(load(), 900)
    assert all(x["Result"] == "PASS" for x in checks)
