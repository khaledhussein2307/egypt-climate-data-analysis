"""
Run the full analysis and write every figure, table and headline number.

    python src/run_analysis.py

Outputs land in outputs/figures, outputs/tables and outputs/summary.json.
The README, the notebook and the dashboard all read from these files.
"""
from __future__ import annotations

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import climate_analysis as ca

FIG = ca.OUT / "figures"
TAB = ca.OUT / "tables"

plt.rcParams.update(
    {
        "figure.dpi": 150,
        "savefig.dpi": 150,
        "font.size": 10,
        "axes.titlesize": 11,
        "axes.titleweight": "bold",
        "axes.labelsize": 10,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "grid.alpha": 0.25,
        "grid.linewidth": 0.6,
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "legend.frameon": False,
    }
)

INDICATORS = [
    ("tmean_c", "Annual mean temperature", "degC per decade"),
    ("tmax_c", "Annual mean daily maximum", "degC per decade"),
    ("tmin_c", "Annual mean daily minimum", "degC per decade"),
    ("diurnal_range_c", "Diurnal temperature range", "degC per decade"),
    ("hot_days", "Hot days (Tmax >= 40 C)", "days per decade"),
    ("tropical_nights", "Tropical nights (Tmin >= 25 C)", "nights per decade"),
    ("precip_mm", "Annual precipitation", "mm per decade"),
    ("rain_days", "Rain days (>= 1 mm)", "days per decade"),
]

SOURCE_NOTE = (
    "Data: ERA5 reanalysis via Open-Meteo Historical Weather API (1940-2024) | "
    "Station check: NOAA GHCN-Daily"
)


def load_everything() -> pd.DataFrame:
    frames = []
    for city in ca.CITIES:
        daily = ca.load_city(city)
        annual = ca.annual_summary(daily)
        annual["city"] = city
        annual["anomaly_c"] = ca.anomaly_against_baseline(annual)
        annual["anomaly_10yr"] = annual["anomaly_c"].rolling(10, min_periods=5).mean()
        frames.append(annual)
    return pd.concat(frames, ignore_index=True)


def trend_table(annual: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for city, group in annual.groupby("city"):
        group = group.sort_values("year")
        for column, label, unit in INDICATORS:
            stats = ca.trend_stats(group["year"], group[column])
            rows.append(
                {
                    "city": city,
                    "indicator": label,
                    "unit": unit,
                    **stats,
                }
            )
    return pd.DataFrame(rows)


def period_change(annual: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for city, group in annual.groupby("city"):
        baseline = group[(group.year >= ca.BASE_START) & (group.year <= ca.BASE_END)]
        recent = group[(group.year >= ca.RECENT_START) & (group.year <= ca.RECENT_END)]
        rows.append(
            {
                "city": city,
                "baseline_years": f"{int(baseline.year.min())}-{int(baseline.year.max())}",
                "baseline_tmean_c": baseline.tmean_c.mean(),
                "recent_years": f"{int(recent.year.min())}-{int(recent.year.max())}",
                "recent_tmean_c": recent.tmean_c.mean(),
                "change_c": recent.tmean_c.mean() - baseline.tmean_c.mean(),
                "baseline_hot_days": baseline.hot_days.mean(),
                "recent_hot_days": recent.hot_days.mean(),
                "change_hot_days": recent.hot_days.mean() - baseline.hot_days.mean(),
                "baseline_tropical_nights": baseline.tropical_nights.mean(),
                "recent_tropical_nights": recent.tropical_nights.mean(),
                "change_tropical_nights": recent.tropical_nights.mean()
                - baseline.tropical_nights.mean(),
                "baseline_precip_mm": baseline.precip_mm.mean(),
                "recent_precip_mm": recent.precip_mm.mean(),
            }
        )
    return pd.DataFrame(rows)


def seasonality() -> pd.DataFrame:
    rows = []
    for city in ca.CITIES:
        daily = ca.load_city(city)
        baseline = ca.monthly_climatology(daily, ca.BASE_START, ca.BASE_END)
        recent = ca.monthly_climatology(daily, ca.RECENT_START, ca.RECENT_END)
        for month in range(1, 13):
            rows.append(
                {
                    "city": city,
                    "month": month,
                    "baseline_c": baseline.get(month, np.nan),
                    "recent_c": recent.get(month, np.nan),
                    "shift_c": recent.get(month, np.nan) - baseline.get(month, np.nan),
                }
            )
    return pd.DataFrame(rows)


def validation() -> pd.DataFrame:
    rows = []
    for city, station_id in ca.GHCN_STATIONS.items():
        matched = ca.validation_table(city, station_id)
        metrics = ca.validation_metrics(matched)
        rows.append({"city": city, "station_id": station_id, **metrics})
    return pd.DataFrame(rows)


def figure_trends(annual: pd.DataFrame, trends: pd.DataFrame) -> None:
    fig, axes = plt.subplots(2, 2, figsize=(11, 7), sharex=True, sharey=True)
    for ax, city in zip(axes.ravel(), ca.CITIES):
        group = annual[annual.city == city].sort_values("year")
        color = ca.CITY_COLORS[city]
        ax.plot(group.year, group.tmean_c, color=color, lw=0.8, alpha=0.45, label="Annual mean")
        ax.plot(group.year, group.tmean_c.rolling(10, min_periods=5).mean(), color=color, lw=2.2, label="10-year mean")
        slope = trends[(trends.city == city) & (trends.indicator == "Annual mean temperature")].iloc[0]
        x = group.year.to_numpy(dtype=float)
        y = group.tmean_c.to_numpy(dtype=float)
        intercept = np.polyfit(x, y, 1)
        ax.plot(x, np.polyval(intercept, x), color="black", lw=1.2, ls="--", label="Linear trend")
        ax.set_title(f"{city}  ({slope.slope_per_decade:+.2f} °C/decade)")
        ax.set_ylabel("Mean temperature (°C)")
    for ax in axes[1]:
        ax.set_xlabel("Year")
    axes[0][0].legend(loc="upper left", fontsize=8)
    fig.suptitle("Egypt is warming: annual mean temperature, 1940-2024", fontweight="bold")
    fig.text(0.5, 0.005, SOURCE_NOTE, ha="center", fontsize=7.5, color="grey")
    fig.tight_layout(rect=(0, 0.02, 1, 0.96))
    fig.savefig(FIG / "fig1_annual_temperature_trends.png", bbox_inches="tight")
    plt.close(fig)


def figure_anomalies(annual: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(11, 5.2))
    for city in ca.CITIES:
        group = annual[annual.city == city].sort_values("year")
        ax.plot(
            group.year,
            group.anomaly_10yr,
            color=ca.CITY_COLORS[city],
            lw=2.2,
            label=city,
        )
    ax.axhline(0, color="black", lw=1, ls=":")
    ax.fill_between([ca.BASE_START, ca.BASE_END], -1.6, 2.2, color="grey", alpha=0.10)
    ax.text(ca.BASE_START + 1, -1.45, "1961-1990 reference period", fontsize=8, color="grey")
    ax.set_ylim(-1.6, 2.2)
    ax.set_xlim(1940, 2024)
    ax.set_ylabel("Anomaly vs 1961-1990 (°C)")
    ax.set_xlabel("Year")
    ax.set_title("Temperature anomaly from the 1961-1990 normal (10-year running mean)")
    ax.legend(ncol=4, loc="upper left", bbox_to_anchor=(0, 1.0))
    fig.text(0.5, -0.02, SOURCE_NOTE, ha="center", fontsize=7.5, color="grey")
    fig.tight_layout()
    fig.savefig(FIG / "fig2_temperature_anomalies.png", bbox_inches="tight")
    plt.close(fig)


def figure_hot_days(annual: pd.DataFrame) -> None:
    fig, axes = plt.subplots(2, 2, figsize=(11, 6.4), sharex=True)
    for ax, city in zip(axes.ravel(), ca.CITIES):
        group = annual[annual.city == city].sort_values("year")
        color = ca.CITY_COLORS[city]
        ax.bar(group.year, group.hot_days, color=color, alpha=0.35, width=1.0)
        ax.plot(group.year, group.hot_days.rolling(10, min_periods=5).mean(), color=color, lw=2.2)
        ax.set_title(city)
        ax.set_ylabel("Days with Tmax ≥ 40 °C")
        ax.set_ylim(bottom=0)
    for ax in axes[1]:
        ax.set_xlabel("Year")
    fig.suptitle("Very hot days per year (daily maximum at or above 40 °C)", fontweight="bold")
    fig.text(0.5, 0.005, SOURCE_NOTE, ha="center", fontsize=7.5, color="grey")
    fig.tight_layout(rect=(0, 0.02, 1, 0.95))
    fig.savefig(FIG / "fig3_hot_days.png", bbox_inches="tight")
    plt.close(fig)


def figure_seasonality(season: pd.DataFrame) -> None:
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    fig, axes = plt.subplots(2, 2, figsize=(11, 6.4), sharex=True, sharey=True)
    for ax, city in zip(axes.ravel(), ca.CITIES):
        group = season[season.city == city].sort_values("month")
        ax.plot(range(1, 13), group.baseline_c, color="#555555", lw=2, marker="o", ms=4, label="1961-1990")
        ax.plot(range(1, 13), group.recent_c, color=ca.CITY_COLORS[city], lw=2, marker="o", ms=4, label="1991-2020")
        ax.fill_between(range(1, 13), group.baseline_c, group.recent_c, color=ca.CITY_COLORS[city], alpha=0.15)
        ax.set_title(city)
        ax.set_ylabel("Monthly mean temperature (°C)")
        ax.set_xticks(range(1, 13))
        ax.set_xticklabels(months, fontsize=8)
    axes[0][0].legend(loc="lower center", ncol=2, fontsize=8)
    fig.suptitle("Monthly climatology: 1961-1990 versus 1991-2020", fontweight="bold")
    fig.text(0.5, 0.005, SOURCE_NOTE, ha="center", fontsize=7.5, color="grey")
    fig.tight_layout(rect=(0, 0.02, 1, 0.95))
    fig.savefig(FIG / "fig4_monthly_climatology.png", bbox_inches="tight")
    plt.close(fig)


def figure_rainfall(annual: pd.DataFrame) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.4), sharex=True)
    for ax, city in zip(axes, ["Alexandria", "Cairo"]):
        group = annual[annual.city == city].sort_values("year")
        color = ca.CITY_COLORS[city]
        ax.bar(group.year, group.precip_mm, color=color, alpha=0.55, width=1.0)
        ax.plot(group.year, group.precip_mm.rolling(10, min_periods=5).mean(), color="black", lw=1.8)
        ax.set_title(city)
        ax.set_ylabel("Annual precipitation (mm)")
        ax.set_xlabel("Year")
        ax.set_ylim(bottom=0)
    fig.suptitle("Annual rainfall on Egypt's north coast and inland (10-year mean in black)", fontweight="bold")
    fig.text(0.5, -0.03, SOURCE_NOTE, ha="center", fontsize=7.5, color="grey")
    fig.tight_layout()
    fig.savefig(FIG / "fig5_annual_rainfall.png", bbox_inches="tight")
    plt.close(fig)


def figure_validation(metrics: pd.DataFrame) -> None:
    fig, axes = plt.subplots(1, 3, figsize=(11, 4), sharex=True, sharey=True)
    for ax, city in zip(axes, metrics.city):
        station_id = ca.GHCN_STATIONS[city]
        matched = ca.validation_table(city, station_id)
        row = metrics[metrics.city == city].iloc[0]
        ax.scatter(matched.tmean_c_station, matched.tmean_c_era5, s=6, alpha=0.4, color=ca.CITY_COLORS[city])
        limits = [
            min(matched.tmean_c_station.min(), matched.tmean_c_era5.min()),
            max(matched.tmean_c_station.max(), matched.tmean_c_era5.max()),
        ]
        ax.plot(limits, limits, color="black", lw=1, ls="--")
        ax.set_title(f"{city}  (r = {row.correlation:.3f})")
        ax.set_xlabel("Station monthly mean (°C)")
    axes[0].set_ylabel("ERA5 monthly mean (°C)")
    fig.suptitle("ERA5 versus GHCN station observations, monthly means", fontweight="bold")
    fig.text(0.5, -0.03, "Station data: NOAA GHCN-Daily | Reanalysis: ERA5 via Open-Meteo", ha="center", fontsize=7.5, color="grey")
    fig.tight_layout()
    fig.savefig(FIG / "fig6_reanalysis_validation.png", bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    FIG.mkdir(parents=True, exist_ok=True)
    TAB.mkdir(parents=True, exist_ok=True)

    annual = load_everything()
    trends = trend_table(annual)
    changes = period_change(annual)
    season = seasonality()
    metrics = validation()

    annual.to_csv(TAB / "annual_series.csv", index=False)
    trends.round(4).to_csv(TAB / "trends.csv", index=False)
    changes.round(2).to_csv(TAB / "period_change.csv", index=False)
    season.round(2).to_csv(TAB / "monthly_climatology.csv", index=False)
    metrics.round(3).to_csv(TAB / "era5_vs_station_validation.csv", index=False)

    coverage = (
        annual.groupby("city")
        .agg(first_year=("year", "min"), last_year=("year", "max"), years_used=("year", "count"))
        .reset_index()
    )
    coverage.to_csv(TAB / "data_coverage.csv", index=False)
    pd.concat(
        [ca.validation_table(city, sid) for city, sid in ca.GHCN_STATIONS.items()]
    ).round(3).to_csv(TAB / "validation_pairs.csv", index=False)

    figure_trends(annual, trends)
    figure_anomalies(annual)
    figure_hot_days(annual)
    figure_seasonality(season)
    figure_rainfall(annual)
    figure_validation(metrics)

    warmest = annual.loc[annual.groupby("city").tmean_c.idxmax(), ["city", "year", "tmean_c"]]
    summary = {
        "data": {
            "cities": ca.CITIES,
            "period": f"{ca.START_YEAR}-{ca.END_YEAR}",
            "years_used": coverage.set_index("city").years_used.to_dict(),
            "reference_period": f"{ca.BASE_START}-{ca.BASE_END}",
            "recent_period": f"{ca.RECENT_START}-{ca.RECENT_END}",
        },
        "trends": {
            f"{row.city} | {row.indicator}": {
                "slope_per_decade": round(row.slope_per_decade, 4),
                "ci_low": round(row.ci_low, 4),
                "ci_high": round(row.ci_high, 4),
                "p_value": round(row.p_value, 5),
                "kendall_p": round(row.kendall_p, 5),
                "n_years": int(row.n_years),
            }
            for row in trends.itertuples()
        },
        "period_change": changes.set_index("city").round(2).to_dict(orient="index"),
        "validation": metrics.set_index("city").round(3).to_dict(orient="index"),
        "warmest_years": warmest.set_index("city").round(2).to_dict(orient="index"),
        "seasonality_shift": season.groupby("city").apply(
            lambda g: {
                "largest_month_shift": int(g.loc[g.shift_c.idxmax(), "month"]),
                "largest_shift_c": round(float(g.shift_c.max()), 2),
                "smallest_month_shift": int(g.loc[g.shift_c.idxmin(), "month"]),
                "smallest_shift_c": round(float(g.shift_c.min()), 2),
            },
            include_groups=False,
        ).to_dict(),
    }
    (ca.OUT / "summary.json").write_text(json.dumps(summary, indent=2, default=str))

    print(json.dumps({k: summary[k] for k in ["period_change", "validation", "warmest_years"]}, indent=2, default=str))
    print("\n-- trends (annual mean temperature) --")
    print(
        trends[trends.indicator == "Annual mean temperature"][
            ["city", "slope_per_decade", "ci_low", "ci_high", "p_value", "n_years"]
        ].round(3).to_string(index=False)
    )
    print("\n-- hot days trend --")
    print(
        trends[trends.indicator == "Hot days (Tmax >= 40 C)"][
            ["city", "slope_per_decade", "p_value", "n_years"]
        ].round(3).to_string(index=False)
    )
    print("\n-- rainfall trend --")
    print(
        trends[trends.indicator == "Annual precipitation"][
            ["city", "slope_per_decade", "p_value", "n_years"]
        ].round(2).to_string(index=False)
    )
    print("\nwrote outputs to", ca.OUT)


if __name__ == "__main__":
    main()
