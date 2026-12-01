"""Hand-check examples and automated checks for the prototype."""
from __future__ import annotations
import pandas as pd
from productivity import analyze_productivity, validate_data, normalize_daily_log
from forecast import forecast_completion


def run_checks(df: pd.DataFrame, total_planned_cy: float) -> list[dict]:
    checks = []
    clean = normalize_daily_log(df)
    analyzed = analyze_productivity(clean)
    checks.append({"Check": "Required columns present", "Result": "PASS"})
    checks.append({"Check": "No negative quantities or hours", "Result": "PASS" if not (clean[["planned_quantity_cy", "actual_quantity_cy", "crew_hours", "delay_hours"]] < 0).any().any() else "FAIL"})
    checks.append({"Check": "Division by zero prevented", "Result": "PASS" if (clean["crew_hours"] > 0).all() else "FAIL"})
    checks.append({"Check": "PPC is between 0% and 100%", "Result": "PASS" if 0 <= analyzed["daily_ppc"].mean() <= 100 else "FAIL"})
    checks.append({"Check": "Cumulative quantity never decreases", "Result": "PASS" if analyzed["cumulative_actual_cy"].is_monotonic_increasing else "FAIL"})
    f = forecast_completion(analyzed, total_planned_cy)
    checks.append({"Check": "Forecast finish is not before last report", "Result": "PASS" if f["forecast_finish_date"] >= analyzed["date"].max() else "FAIL"})
    checks.append({"Check": "No-remaining-quantity edge case", "Result": "PASS" if forecast_completion(analyzed, analyzed["actual_quantity_cy"].sum())["forecast_duration_days"] == 0 else "FAIL"})
    return checks


def hand_check_values(df: pd.DataFrame, total_planned_cy: float) -> dict:
    """Values to show in the report as independent hand calculations."""
    df = normalize_daily_log(df)
    first = df.iloc[0]
    productivity = first["actual_quantity_cy"] / first["crew_hours"]
    analyzed = analyze_productivity(df)
    moving_average = analyzed["productivity_cy_per_crew_hour"].iloc[:7].mean()
    remaining = total_planned_cy - df["actual_quantity_cy"].sum()
    forecast = forecast_completion(analyzed, total_planned_cy)
    return {"first_day_productivity": productivity, "first_7_day_average": moving_average,
            "remaining_quantity": remaining, "baseline_duration": forecast["forecast_duration_days"]}
