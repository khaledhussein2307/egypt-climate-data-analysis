"""
Core analysis helpers for the Egypt climate project.

Everything downstream (scripts, notebook, dashboard) imports from here so the
numbers in the README, the figures and the dashboard all come from one place.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "outputs"

CITIES = ["Cairo", "Alexandria", "Minya", "Aswan"]

# GHCN-Daily stations used to validate the ERA5 series (NOAA NCEI).
GHCN_STATIONS = {
    "Aswan": "EG000062414",
    "Alexandria": "EGM00062318",
    "Minya": "EGM00062387",
}

CITY_COLORS = {
    "Cairo": "#1b6ca8",
    "Alexandria": "#2a9d8f",
    "Minya": "#d9a441",
    "Aswan": "#d1543b",
}

START_YEAR = 1940
END_YEAR = 2024
# WMO reference normals used for anomalies and the seasonality comparison.
BASE_START, BASE_END = 1961, 1990
RECENT_START, RECENT_END = 1991, 2020

HOT_DAY_C = 40.0          # daily maximum at or above this is a "hot day"
TROPICAL_NIGHT_C = 25.0   # daily minimum at or above this is a "tropical night"
MIN_DAYS_PER_YEAR = 330   # a year must have at least this many valid days
MIN_DAYS_PER_MONTH = 25   # a month must have at least this many valid days


def load_city(city: str) -> pd.DataFrame:
    """Daily ERA5 series for one city, 1940-2024."""
    frame = pd.read_csv(RAW / f"era5_{city.lower()}_daily.csv", parse_dates=["date"])
    frame = frame.sort_values("date").drop_duplicates("date")
    frame["year"] = frame["date"].dt.year
    frame["month"] = frame["date"].dt.month
    return frame


def load_ghcn(station_id: str) -> pd.DataFrame:
    """Daily GHCN-Daily observations, with NOAA's -9999 sentinels set to NaN."""
    raw = pd.read_csv(RAW / f"ghcn_{station_id}.csv", dtype=str)
    frame = pd.DataFrame({"date": pd.to_datetime(raw["DATE"])})
    for source, target in [("TAVG", "tmean_c"), ("TMAX", "tmax_c"), ("TMIN", "tmin_c")]:
        # GHCN stores temperatures in tenths of a degree Celsius.
        frame[target] = pd.to_numeric(raw[source], errors="coerce") / 10.0
    # GHCN stores precipitation in tenths of a millimetre.
    frame["precip_mm"] = pd.to_numeric(raw["PRCP"], errors="coerce") / 10.0
    for column in ["tmean_c", "tmax_c", "tmin_c", "precip_mm"]:
        frame.loc[frame[column] <= -900, column] = np.nan
    frame["station"] = raw["NAME"].iloc[0]
    frame["year"] = frame["date"].dt.year
    frame["month"] = frame["date"].dt.month
    return frame.sort_values("date").reset_index(drop=True)


def annual_summary(daily: pd.DataFrame, min_days: int = MIN_DAYS_PER_YEAR) -> pd.DataFrame:
    """One row per year: means, extremes and rainfall, only for complete years."""
    grouped = daily.groupby("year")
    annual = pd.DataFrame(
        {
            "valid_days": grouped["tmean_c"].count(),
            "tmean_c": grouped["tmean_c"].mean(),
            "tmax_c": grouped["tmax_c"].mean(),
            "tmin_c": grouped["tmin_c"].mean(),
            "hot_days": grouped["tmax_c"].apply(lambda s: int((s >= HOT_DAY_C).sum())),
            "tropical_nights": grouped["tmin_c"].apply(
                lambda s: int((s >= TROPICAL_NIGHT_C).sum())
            ),
            "precip_mm": grouped["precip_mm"].sum(min_count=1),
            "rain_days": grouped["precip_mm"].apply(lambda s: int((s >= 1.0).sum())),
        }
    )
    annual = annual[annual["valid_days"] >= min_days].copy()
    annual["diurnal_range_c"] = annual["tmax_c"] - annual["tmin_c"]
    return annual.reset_index()


def trend_stats(years: pd.Series, values: pd.Series, per_decade: bool = True) -> dict:
    """Ordinary least squares slope with 95% CI, plus a Kendall tau trend test."""
    mask = values.notna()
    x = years[mask].to_numpy(dtype=float)
    y = values[mask].to_numpy(dtype=float)
    if len(x) < 10:
        return {
            "n_years": int(len(x)),
            "slope_per_decade": np.nan,
            "ci_low": np.nan,
            "ci_high": np.nan,
            "p_value": np.nan,
            "kendall_tau": np.nan,
            "kendall_p": np.nan,
            "r_squared": np.nan,
        }
    fit = stats.linregress(x, y)
    scale = 10.0 if per_decade else 1.0
    half_width = stats.t.ppf(0.975, len(x) - 2) * fit.stderr * scale
    tau, kendall_p = stats.kendalltau(x, y)
    return {
        "n_years": int(len(x)),
        "slope_per_decade": fit.slope * scale,
        "ci_low": fit.slope * scale - half_width,
        "ci_high": fit.slope * scale + half_width,
        "p_value": fit.pvalue,
        "kendall_tau": float(tau),
        "kendall_p": float(kendall_p),
        "r_squared": fit.rvalue**2,
    }


def monthly_climatology(daily: pd.DataFrame, start: int, end: int) -> pd.Series:
    """Mean temperature per calendar month over a reference period."""
    window = daily[(daily["year"] >= start) & (daily["year"] <= end)]
    monthly = window.groupby(["year", "month"])["tmean_c"].agg(["mean", "count"])
    monthly = monthly[monthly["count"] >= MIN_DAYS_PER_MONTH]
    return monthly.groupby("month")["mean"].mean()


def monthly_series(daily: pd.DataFrame) -> pd.DataFrame:
    """Monthly means, used to validate ERA5 against the station observations."""
    monthly = daily.groupby(["year", "month"]).agg(
        tmean_c=("tmean_c", "mean"), valid_days=("tmean_c", "count")
    )
    monthly = monthly[monthly["valid_days"] >= MIN_DAYS_PER_MONTH]
    return monthly.reset_index()


def validation_table(city: str, station_id: str) -> pd.DataFrame:
    """Match ERA5 and station monthly means month by month."""
    reanalysis = monthly_series(load_city(city))[["year", "month", "tmean_c"]]
    observed = monthly_series(load_ghcn(station_id))[["year", "month", "tmean_c"]]
    merged = reanalysis.merge(observed, on=["year", "month"], suffixes=("_era5", "_station"))
    merged["difference_c"] = merged["tmean_c_era5"] - merged["tmean_c_station"]
    merged["city"] = city
    merged["station_id"] = station_id
    return merged


def validation_metrics(matched: pd.DataFrame) -> dict:
    diff = matched["difference_c"]
    correlation = matched[["tmean_c_era5", "tmean_c_station"]].corr().iloc[0, 1]
    return {
        "months_matched": int(len(matched)),
        "bias_c": float(diff.mean()),
        "mae_c": float(diff.abs().mean()),
        "rmse_c": float(np.sqrt((diff**2).mean())),
        "correlation": float(correlation),
    }


def anomaly_against_baseline(annual: pd.DataFrame, column: str = "tmean_c") -> pd.Series:
    baseline = annual[(annual["year"] >= BASE_START) & (annual["year"] <= BASE_END)][column].mean()
    return annual[column] - baseline


def decade_labels(years: pd.Series) -> pd.Series:
    return (years // 10 * 10).astype(int).astype(str) + "s"
