"""Module 2: concrete completion forecasting."""
from __future__ import annotations
from datetime import timedelta
import pandas as pd


def forecast_completion(analyzed: pd.DataFrame, total_planned_cy: float, productivity_multiplier: float = 1.0,
                        delay_reduction: float = 0.0, crew_multiplier: float = 1.0,
                        crew_hours_per_day: float | None = None) -> dict:
    actual = float(analyzed["actual_quantity_cy"].sum())
    remaining = max(float(total_planned_cy) - actual, 0.0)
    base_rate = float(analyzed["productivity_cy_per_crew_hour"].mean())
    effective_rate = base_rate * productivity_multiplier * crew_multiplier
    # A delay reduction is modeled as recovered productive time per future workday.
    avg_delay = float(analyzed["delay_hours"].mean())
    base_hours = float(crew_hours_per_day if crew_hours_per_day is not None else analyzed["crew_hours_used"].mean())
    effective_hours = base_hours - avg_delay * (1.0 - delay_reduction)
    effective_hours = max(effective_hours, 1.0)
    daily_rate = effective_rate * effective_hours
    duration_days = 0.0 if remaining == 0 else remaining / daily_rate
    finish_date = analyzed["date"].max() + timedelta(days=duration_days)
    return {"remaining_cy": remaining, "average_productivity": base_rate,
            "effective_daily_rate_cy": daily_rate, "forecast_duration_days": duration_days,
            "forecast_finish_date": finish_date}
