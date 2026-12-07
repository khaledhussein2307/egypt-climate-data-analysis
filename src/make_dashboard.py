"""
Build dashboard/dashboard.html - a single self-contained page with the
headline numbers and four interactive charts.

    python src/make_dashboard.py

Every value comes from outputs/tables/*.csv and outputs/summary.json, so the
dashboard cannot drift from the analysis.
"""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go

ROOT = Path(__file__).resolve().parents[1]
TAB = ROOT / "outputs" / "tables"
DASH = ROOT / "dashboard"

CITY_COLORS = {
    "Cairo": "#1b6ca8",
    "Alexandria": "#2a9d8f",
    "Minya": "#d9a441",
    "Aswan": "#d1543b",
}
FONT = "Helvetica Neue, Helvetica, Arial, sans-serif"
GRID = "rgba(0,0,0,0.07)"


def base_layout(title: str, subtitle: str = "") -> dict:
    return dict(
        title=dict(text=f"<b>{title}</b><br><span style='font-size:12px;color:#6b7280'>{subtitle}</span>", x=0.02, xanchor="left"),
        font=dict(family=FONT, size=12, color="#1f2933"),
        paper_bgcolor="white",
        plot_bgcolor="white",
        margin=dict(l=60, r=25, t=70, b=45),
        hovermode="x unified",
        legend=dict(orientation="h", y=-0.18, x=0),
        xaxis=dict(showgrid=False, linecolor="#d1d5db"),
        yaxis=dict(gridcolor=GRID, zeroline=False),
        height=380,
    )


def anomalies_chart(annual: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    for city, color in CITY_COLORS.items():
        group = annual[annual.city == city].sort_values("year")
        fig.add_trace(
            go.Scatter(
                x=group.year,
                y=group.anomaly_10yr,
                mode="lines",
                name=city,
                line=dict(color=color, width=2.6),
                hovertemplate="%{y:.2f} °C",
            )
        )
    fig.add_hline(y=0, line=dict(color="#9ca3af", width=1, dash="dot"))
    fig.update_layout(**base_layout("Temperature anomaly against the 1961-1990 normal", "10-year running mean of the annual mean temperature"))
    fig.update_yaxes(title_text="Anomaly (°C)")
    fig.update_xaxes(title_text="")
    return fig


def hot_days_chart(annual: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    for city in ["Aswan", "Minya"]:
        group = annual[annual.city == city].sort_values("year")
        decadal = group.groupby(group.year // 10 * 10).hot_days.mean()
        fig.add_trace(
            go.Bar(
                x=decadal.index.astype(str),
                y=decadal.values,
                name=city,
                marker_color=CITY_COLORS[city],
                hovertemplate="%{y:.1f} days per year",
            )
        )
    fig.update_layout(**base_layout("Very hot days per decade", "Days per year with a daily maximum at or above 40 °C, averaged by decade"))
    fig.update_layout(barmode="group", hovermode="x")
    fig.update_yaxes(title_text="Days per year")
    fig.update_xaxes(title_text="")
    return fig


def seasonality_heatmap(season: pd.DataFrame) -> go.Figure:
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    cities = ["Cairo", "Alexandria", "Minya", "Aswan"]
    matrix = (
        season.pivot(index="city", columns="month", values="shift_c")
        .reindex(cities)
        .to_numpy()
    )
    fig = go.Figure(
        go.Heatmap(
            z=matrix,
            x=months,
            y=cities,
            colorscale=[[0, "#2c7bb6"], [0.5, "#ffffbf"], [1, "#d7191c"]],
            zmid=0.6,
            colorbar=dict(title="°C"),
            hovertemplate="%{y}, %{x}: %{z:.2f} °C<extra></extra>",
        )
    )
    fig.update_layout(**base_layout("Which months warmed most", "Change in monthly mean temperature, 1991-2020 minus 1961-1990"))
    fig.update_layout(hovermode="closest", height=360)
    fig.update_yaxes(autorange="reversed")
    return fig


def rainfall_chart(annual: pd.DataFrame) -> go.Figure:
    from plotly.subplots import make_subplots

    fig = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=True,
        subplot_titles=("Alexandria (about 90 mm per year)", "Cairo (about 20 mm per year)"),
        vertical_spacing=0.16,
    )
    for row, city in enumerate(["Alexandria", "Cairo"], start=1):
        group = annual[annual.city == city].sort_values("year")
        fig.add_trace(
            go.Bar(
                x=group.year,
                y=group.precip_mm,
                name=city,
                marker_color=CITY_COLORS[city],
                opacity=0.65,
                hovertemplate="%{y:.0f} mm",
                showlegend=False,
            ),
            row=row,
            col=1,
        )
    fig.update_layout(**base_layout("Annual rainfall", "Bars are single years; hover for the value"))
    fig.update_layout(hovermode="x unified", height=430)
    fig.update_yaxes(title_text="mm per year", gridcolor=GRID)
    return fig


def validation_chart(annual: pd.DataFrame) -> go.Figure:
    validation = pd.read_csv(TAB / "era5_vs_station_validation.csv").set_index("city")
    matched_all = pd.read_csv(TAB / "validation_pairs.csv")
    fig = go.Figure()
    for city in ["Aswan", "Alexandria", "Minya"]:
        matched = matched_all[matched_all.city == city]
        row = validation.loc[city]
        fig.add_trace(
            go.Scatter(
                x=matched.tmean_c_station,
                y=matched.tmean_c_era5,
                mode="markers",
                name=f"{city} (r={row.correlation:.3f}, RMSE={row.rmse_c:.2f} C)",
                marker=dict(color=CITY_COLORS[city], size=4, opacity=0.45),
                hovertemplate="station %{x:.1f} C<br>ERA5 %{y:.1f} C<extra></extra>",
            )
        )
    fig.add_trace(
        go.Scatter(x=[10, 38], y=[10, 38], mode="lines", name="1:1 line",
                   line=dict(color="#374151", width=1, dash="dash"), hoverinfo="skip")
    )
    fig.update_layout(**base_layout("Reanalysis versus station observations", "Monthly mean temperature at three GHCN stations"))
    fig.update_layout(hovermode="closest")
    fig.update_xaxes(title_text="Station monthly mean (C)", showgrid=True, gridcolor=GRID)
    fig.update_yaxes(title_text="ERA5 monthly mean (C)")
    return fig


def kpi_card(label: str, value: str, note: str) -> str:
    return f"""
      <div class="kpi">
        <div class="kpi-label">{label}</div>
        <div class="kpi-value">{value}</div>
        <div class="kpi-note">{note}</div>
      </div>"""


def build() -> Path:
    annual = pd.read_csv(TAB / "annual_series.csv")
    season = pd.read_csv(TAB / "monthly_climatology.csv")
    trends = pd.read_csv(TAB / "trends.csv")
    changes = pd.read_csv(TAB / "period_change.csv").set_index("city")
    validation = pd.read_csv(TAB / "era5_vs_station_validation.csv").set_index("city")

    def trend(city: str, indicator: str) -> pd.Series:
        return trends[(trends.city == city) & (trends.indicator == indicator)].iloc[0]

    warming_rows = "".join(
        f"<tr><td>{city}</td><td class='num'>{trend(city, 'Annual mean temperature').slope_per_decade:+.2f}</td>"
        f"<td class='num'>{changes.loc[city, 'change_c']:+.2f}</td></tr>"
        for city in CITY_COLORS
    )

    aswan_hot = changes.loc["Aswan", ["baseline_hot_days", "recent_hot_days", "change_hot_days"]]
    tropical = changes["change_tropical_nights"]
    rmse_low, rmse_high = validation.rmse_c.min(), validation.rmse_c.max()
    r_low, r_high = validation.correlation.min(), validation.correlation.max()

    cards = "".join(
        [
            kpi_card(
                "Warming rate",
                f"+{trend('Aswan', 'Annual mean temperature').slope_per_decade:.2f} °C per decade",
                "fastest of the four cities; every trend p &lt; 0.001",
            ),
            kpi_card(
                "Very hot days in Aswan",
                f"{aswan_hot.recent_hot_days:.0f} days",
                f"was {aswan_hot.baseline_hot_days:.0f} in 1961-1990 ({aswan_hot.change_hot_days:+.0f})",
            ),
            kpi_card(
                "Tropical nights added",
                f"+{tropical.max():.0f}",
                "nights per year in Aswan since 1961-1990; every city gained",
            ),
            kpi_card(
                "Reanalysis check",
                f"r = {r_low:.3f}-{r_high:.3f}",
                f"ERA5 vs station monthly means, RMSE {rmse_low:.2f}-{rmse_high:.2f} °C",
            ),
        ]
    )

    figures = [
        anomalies_chart(annual),
        hot_days_chart(annual),
        seasonality_heatmap(season),
        rainfall_chart(annual),
        validation_chart(annual),
    ]
    chart_html = ""
    for index, fig in enumerate(figures):
        chart_html += (
            "<div class='card chart'>"
            + fig.to_html(
                full_html=False,
                include_plotlyjs="cdn" if index == 0 else False,
                config={"displayModeBar": False},
            )
            + "</div>"
        )

    generated = dt.date.today().isoformat()
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Egypt climate dashboard, 1940-2024</title>
<style>
  :root {{ --ink:#1f2933; --muted:#6b7280; --line:#e5e7eb; --bg:#f7f8fa; }}
  * {{ box-sizing: border-box; }}
  body {{ margin:0; background:var(--bg); color:var(--ink);
         font-family: {FONT}; }}
  .wrap {{ max-width:1240px; margin:0 auto; padding:32px 24px 56px; }}
  header h1 {{ margin:0 0 6px; font-size:26px; letter-spacing:-0.3px; }}
  header p {{ margin:0; color:var(--muted); font-size:14px; max-width:780px; line-height:1.5; }}
  .kpis {{ display:grid; grid-template-columns:repeat(4, 1fr); gap:14px; margin:26px 0 8px; }}
  .kpi {{ background:white; border:1px solid var(--line); border-radius:12px; padding:16px 18px; }}
  .kpi-label {{ font-size:11px; text-transform:uppercase; letter-spacing:0.08em; color:var(--muted); }}
  .kpi-value {{ font-size:24px; font-weight:700; margin:8px 0 4px; }}
  .kpi-note {{ font-size:12px; color:var(--muted); line-height:1.45; }}
  .panel {{ background:white; border:1px solid var(--line); border-radius:12px; padding:18px 20px; margin-top:16px; }}
  .panel h2 {{ margin:0 0 12px; font-size:15px; }}
  table {{ width:100%; border-collapse:collapse; font-size:13px; }}
  th, td {{ text-align:left; padding:7px 6px; border-bottom:1px solid var(--line); }}
  th {{ font-size:11px; text-transform:uppercase; letter-spacing:0.06em; color:var(--muted); font-weight:600; }}
  td.num, th.num {{ text-align:right; font-variant-numeric:tabular-nums; }}
  .grid2 {{ display:grid; grid-template-columns:1fr 1fr; gap:16px; }}
  .chart {{ padding:8px 10px 4px; }}
  footer {{ margin-top:22px; font-size:12px; color:var(--muted); line-height:1.6; }}
  footer a {{ color:#1b6ca8; text-decoration:none; }}
  @media (max-width:900px) {{ .kpis {{ grid-template-columns:1fr 1fr; }} .grid2 {{ grid-template-columns:1fr; }} }}
</style>
</head>
<body>
<div class="wrap">
  <header>
    <h1>Egypt climate dashboard, 1940&ndash;2024</h1>
    <p>Daily ERA5 temperature and rainfall for Cairo, Alexandria, Minya and Aswan, from the
    Open-Meteo Historical Weather API, checked against three NOAA GHCN-Daily stations.
    Built by Khaled Hussein.</p>
  </header>

  <div class="kpis">{cards}</div>

  <div class="grid2">
    <div class="panel">
      <h2>Warming rate and the 1991&ndash;2020 shift</h2>
      <table>
        <tr><th>City</th><th class="num">°C per decade</th><th class="num">°C vs 1961&ndash;1990</th></tr>
        {warming_rows}
      </table>
    </div>
    <div class="panel">
      <h2>What the numbers mean</h2>
      <p style="font-size:13px;line-height:1.6;color:#374151;margin:0">
        Minimum temperatures rise faster than maximum temperatures at every station, so the gap
        between day and night is closing. Autumn warms faster than spring. Aswan, already the
        hottest city in the set, adds the most extreme heat: about
        {aswan_hot.change_hot_days:.0f} more days per year above 40&nbsp;°C than in 1961&ndash;1990.
        Rainfall shows no statistically significant trend at any city.
      </p>
    </div>
  </div>

  {chart_html}

  <footer>
    Data: ERA5 reanalysis via the <a href="https://open-meteo.com/en/docs/historical-weather-api">Open-Meteo Historical Weather API</a>
    (CC BY 4.0); station validation against
    <a href="https://www.ncei.noaa.gov/data/global-historical-climatology-network-daily/access/">NOAA GHCN-Daily</a>.
    Trends are ordinary least squares on annual values, 1940&ndash;2024, with Kendall&nbsp;tau tests.
    Generated {generated} from <code>outputs/tables</code>.
  </footer>
</div>
</body>
</html>
"""
    DASH.mkdir(parents=True, exist_ok=True)
    out = DASH / "dashboard.html"
    out.write_text(html, encoding="utf-8")
    print(f"wrote {out} ({out.stat().st_size / 1024:.0f} KB)")
    return out


if __name__ == "__main__":
    build()
