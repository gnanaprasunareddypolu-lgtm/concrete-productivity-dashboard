"""Scenario comparison for concrete completion decisions."""
from __future__ import annotations
import pandas as pd
from forecast import forecast_completion


def compare_scenarios(analyzed: pd.DataFrame, total_planned_cy: float,
                      productivity_improvement: float = 0.10,
                      delay_reduction: float = 0.50,
                      crew_increase: float = 0.20,
                      crew_hours_per_day: float | None = None,
                      base_crew_multiplier: float = 1.0) -> pd.DataFrame:
    definitions = [
        ("Baseline", 1.00, 0.00, base_crew_multiplier, "Current performance continues"),
        ("Productivity improvement", 1.00 + productivity_improvement, 0.00, 1.00, "Training or improved work methods"),
        ("Delay reduction", 1.00, delay_reduction, 1.00, "Better delivery and equipment reliability"),
        ("Larger crew", 1.00, 0.00, base_crew_multiplier * (1.00 + crew_increase), "Add crew capacity"),
    ]
    rows = []
    for name, prod, delay, crew, action in definitions:
        f = forecast_completion(analyzed, total_planned_cy, prod, delay, crew, crew_hours_per_day)
        rows.append({"Scenario": name, "Action": action, "Duration (days)": round(f["forecast_duration_days"], 1),
                     "Finish date": f["forecast_finish_date"].date(), "Daily rate (CY/day)": round(f["effective_daily_rate_cy"], 2)})
    return pd.DataFrame(rows)
