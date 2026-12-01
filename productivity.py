"""Module 1: productivity and performance analytics."""
from __future__ import annotations
import pandas as pd

REQUIRED_COLUMNS = {
    "date", "activity", "planned_quantity_cy", "actual_quantity_cy",
    "crew_size", "crew_hours", "weather", "delay_hours", "delay_reason",
}

PROFESSOR_COLUMN_MAP = {
    "Date": "date", "Activity": "activity", "Planned_Quantity": "planned_quantity_cy",
    "Actual_Quantity": "actual_quantity_cy", "Crew_Size": "crew_size", "Crew_Hours": "crew_hours",
    "Weather": "weather", "Delay_Hours": "delay_hours", "Delay_Reason": "delay_reason",
}


def normalize_daily_log(df: pd.DataFrame) -> pd.DataFrame:
    """Convert the professor-provided daily log to the calculation schema."""
    out = df.rename(columns={k: v for k, v in PROFESSOR_COLUMN_MAP.items() if k in df.columns}).copy()
    missing = REQUIRED_COLUMNS - set(out.columns)
    if missing:
        raise ValueError(f"Missing required columns in the daily production log: {', '.join(sorted(missing))}")
    out["date"] = pd.to_datetime(out["date"])
    out["delay_reason"] = out["delay_reason"].fillna("None")
    return out


def validate_data(df: pd.DataFrame) -> None:
    missing = REQUIRED_COLUMNS - set(df.columns)
    if missing:
        raise ValueError(f"Missing required columns: {', '.join(sorted(missing))}")
    numeric = ["planned_quantity_cy", "actual_quantity_cy", "crew_size", "crew_hours", "delay_hours"]
    if (df[numeric] < 0).any().any():
        raise ValueError("Quantities, crew values, and delay hours cannot be negative.")
    if (df["crew_hours"] == 0).any():
        raise ValueError("Crew hours must be greater than zero.")
    if (df["actual_quantity_cy"] > df["planned_quantity_cy"]).any():
        # Overproduction is valid, but the daily PPC is capped at 100 percent.
        pass


def analyze_productivity(df: pd.DataFrame, moving_window: int = 7, crew_hours_override: float | None = None) -> pd.DataFrame:
    out = normalize_daily_log(df)
    validate_data(out)
    out["date"] = pd.to_datetime(out["date"])
    out = out.sort_values("date").reset_index(drop=True)
    if crew_hours_override is not None:
        if crew_hours_override <= 0:
            raise ValueError("Crew hours per day must be greater than zero.")
        out["crew_hours_used"] = float(crew_hours_override)
    else:
        out["crew_hours_used"] = out["crew_hours"]
    out["productivity_cy_per_crew_hour"] = out["actual_quantity_cy"] / out["crew_hours_used"]
    out["moving_average_productivity"] = out["productivity_cy_per_crew_hour"].rolling(
        moving_window, min_periods=1
    ).mean()
    out["daily_ppc"] = (out["actual_quantity_cy"] / out["planned_quantity_cy"] * 100).clip(upper=100)
    out["cumulative_actual_cy"] = out["actual_quantity_cy"].cumsum()
    threshold = out["moving_average_productivity"] * 0.80
    out["anomaly"] = out["productivity_cy_per_crew_hour"] < threshold
    return out


def summary_metrics(analyzed: pd.DataFrame, total_planned_cy: float | None = None) -> dict:
    total_planned = float(total_planned_cy if total_planned_cy is not None else analyzed["planned_quantity_cy"].sum())
    cumulative = float(analyzed["actual_quantity_cy"].sum())
    ppc = min(cumulative / float(analyzed["planned_quantity_cy"].sum()) * 100, 100.0)
    if "PPC_Task_Complete" in analyzed.columns:
        ppc = float(analyzed["PPC_Task_Complete"].astype(str).str.strip().str.lower().eq("yes").mean() * 100)
    else:
        ppc = float(min(cumulative / float(analyzed["planned_quantity_cy"].sum()) * 100, 100.0))
    return {
        "average_productivity": float(analyzed["productivity_cy_per_crew_hour"].mean()),
        "latest_moving_average": float(analyzed["moving_average_productivity"].iloc[-1]),
        "ppc": ppc,
        "cumulative_actual_cy": cumulative,
        "remaining_cy": max(total_planned - cumulative, 0.0),
        "anomaly_count": int(analyzed["anomaly"].sum()),
        "total_delay_hours": float(analyzed["delay_hours"].sum()),
        "last_report_date": analyzed["date"].max(),
    }
