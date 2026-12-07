# Egypt Climate Data Analysis, 1940–2024

Eighty-five years of daily temperature and rainfall for four Egyptian cities, built from
ERA5 reanalysis and checked against NOAA station records. The project covers data
acquisition, cleaning, a station-based validation of the reanalysis, trend analysis,
extremes, seasonality, a notebook and an interactive dashboard.

**Data:** [ERA5 reanalysis via Open-Meteo](https://open-meteo.com/en/docs/historical-weather-api) (CC BY 4.0) ·
[NOAA GHCN-Daily](https://www.ncei.noaa.gov/data/global-historical-climatology-network-daily/access/) (public domain)

![Dashboard](docs/dashboard.png)

## Key findings

Every number below is produced by `src/run_analysis.py` from the files in `data/raw`.
The full tables are in [`outputs/tables/`](outputs/tables).

1. **All four cities are warming, and the south is warming fastest.**
   Annual mean temperature, 1940–2024 (85 years, all trends p < 0.001):
   Aswan **+0.150 °C per decade** (95% CI 0.103 to 0.198), Cairo **+0.116** (0.058 to 0.173),
   Minya **+0.115** (0.068 to 0.162), Alexandria **+0.099** (0.062 to 0.136).

2. **Compared with the 1961–1990 normal, the 1991–2020 period was warmer everywhere:**
   Aswan **+0.80 °C**, Cairo **+0.65 °C**, Minya **+0.51 °C**, Alexandria **+0.45 °C**.
   The warmest year in the record is 2024 at Cairo (24.20 °C), Minya (24.77 °C) and
   Alexandria (21.80 °C), and 2010 at Aswan (28.66 °C).

3. **Nights are warming faster than days, so the day–night gap is closing.**
   Minimum temperature trends are +0.19 °C per decade at Cairo, +0.22 at Minya, +0.19 at
   Alexandria and +0.17 at Aswan. The diurnal range falls by **−0.12 to −0.25 °C per decade**
   and the trend is significant at Cairo, Minya and Alexandria (at Alexandria the mean daily
   maximum actually shows a slight, non-significant decline).

4. **Extreme heat is concentrated in Upper Egypt.**
   Aswan now averages **92 days a year at or above 40 °C**, up from 64 in 1961–1990
   (+28 days), a trend of **+4.95 days per decade** (p < 0.001). Minya adds
   **+1.10 days per decade** (p = 0.011). Cairo (+0.40) and Alexandria (−0.03) show no
   significant change because they rarely reach 40 °C.

5. **Tropical nights (minimum at or above 25 °C) are multiplying.**
   Aswan 66.7 → **95.8** nights per year between the two periods (+29.1), Minya 9.5 → 17.7,
   Alexandria 1.6 → 6.5, Cairo 0.5 → 1.9. Trends: +4.46, +3.16, +1.42 and +0.72 nights per
   decade respectively (all p < 0.001).

6. **Autumn warms faster than spring.** September and October shifted by +1.24 and +1.10 °C
   at Cairo, +1.30 and +1.36 °C at Aswan, while March and April stayed within −0.39 to
   +0.47 °C at every city.

7. **Rainfall shows no significant trend.** Alexandria, the wettest city, gains
   +3.1 mm per decade but the trend is not significant (p = 0.11); Cairo, Minya and Aswan
   are flat or slightly down and also not significant. Interannual variability dominates.

8. **The reanalysis agrees with the thermometers.** Monthly mean temperature from ERA5 versus
   three GHCN stations: r = **0.993 to 0.998**, RMSE 0.57 to 1.12 °C, bias −0.41 to +0.89 °C
   over 527 to 672 matched months per station.

## Data

| Dataset | Source | Coverage | Licence |
| --- | --- | --- | --- |
| `data/raw/era5_<city>_daily.csv` | ERA5 reanalysis, delivered by the [Open-Meteo Historical Weather API](https://open-meteo.com/en/docs/historical-weather-api) | Daily `tmean`, `tmax`, `tmin`, `precip` for Cairo, Alexandria, Minya, Aswan, 1940-01-01 to 2024-12-31, 31,047 days each; the only gap is 1940-01-01, where mean temperature and precipitation are missing | CC BY 4.0 (ECMWF/Copernicus) |
| `data/raw/ghcn_<station>.csv` | [NOAA NCEI GHCN-Daily](https://www.ncei.noaa.gov/data/global-historical-climatology-network-daily/access/) | Stations `EG000062414` Aswan, `EGM00062318` Alexandria Intl, `EGM00062387` Minya, 1957 onwards, incomplete | Public domain |

Details and column definitions: [`data/README.md`](data/README.md).

The station records are patchy (some decades have fewer than 100 valid days), so they are
used only to validate the reanalysis, never to build the 1940–2024 trends. ERA5 has one missing day at the very start of the record and
nothing after it, which is why it carries the long analysis.

## Method

- **Loading.** ERA5 CSVs are read as daily values in °C and mm. GHCN files keep NOAA's raw
  columns; `src/climate_analysis.py` converts tenths of a degree and tenths of a millimetre,
  masks the `-9999` missing sentinel, drops duplicate dates and requires at least 25 valid
  days for a monthly mean.
- **Annual metrics.** Mean temperature, mean daily maximum and minimum, diurnal range,
  hot days (daily maximum ≥ 40 °C), tropical nights (daily minimum ≥ 25 °C), annual
  precipitation and rain days (≥ 1 mm). A year is kept only if it has at least 330 valid
  days; all 85 years pass for all four cities.
- **Trends.** Ordinary least squares on annual values against the year, reported per decade,
  with a 95% confidence interval from the standard error and a Kendall tau trend test as a
  non-parametric cross-check. A trend is described as a trend only when p < 0.05.
- **Periods.** 1961–1990 is used as the reference normal (WMO convention) and 1991–2020 as
  the recent period, for the anomaly, seasonality and extreme-day comparisons.
- **Validation.** ERA5 and station monthly means are matched by year and month, then compared
  with bias, mean absolute error, RMSE and Pearson correlation.

## Repository structure

```
egypt-climate-data-analysis/
├── data/
│   ├── README.md                 # sources, licences, column notes
│   └── raw/                      # 4 ERA5 city files + 3 GHCN station files
├── src/
│   ├── download_data.py          # re-downloads both datasets
│   ├── climate_analysis.py       # loading, cleaning, trend and validation helpers
│   ├── run_analysis.py           # builds every figure, table and summary number
│   └── make_dashboard.py         # builds dashboard/dashboard.html
├── notebooks/
│   └── egypt_climate_analysis.ipynb   # narrative walkthrough, executed
├── outputs/
│   ├── figures/                  # 6 PNG figures
│   ├── tables/                   # trends, annual series, climatology, validation
│   └── summary.json
├── dashboard/dashboard.html      # single-file interactive dashboard
├── docs/dashboard.png            # dashboard screenshot used above
├── requirements.txt
└── LICENSE
```

## Run it

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

python src/download_data.py     # skip if data/raw is already populated
python src/run_analysis.py      # figures, tables, summary.json
python src/make_dashboard.py    # dashboard/dashboard.html

jupyter notebook notebooks/egypt_climate_analysis.ipynb
```

`download_data.py` waits 15 seconds between requests because the free Open-Meteo tier
rate-limits bursts of long range queries.

## Results files

| File | Contents |
| --- | --- |
| [`outputs/tables/trends.csv`](outputs/tables/trends.csv) | 32 rows: slope per decade, 95% CI, p-value, Kendall tau and p, R², years used |
| [`outputs/tables/annual_series.csv`](outputs/tables/annual_series.csv) | One row per city and year with every annual indicator and the anomaly |
| [`outputs/tables/period_change.csv`](outputs/tables/period_change.csv) | 1961–1990 versus 1991–2020 means and their difference |
| [`outputs/tables/monthly_climatology.csv`](outputs/tables/monthly_climatology.csv) | Monthly mean temperature for both periods and the shift |
| [`outputs/tables/era5_vs_station_validation.csv`](outputs/tables/era5_vs_station_validation.csv) | Bias, MAE, RMSE and correlation per station |
| [`outputs/tables/validation_pairs.csv`](outputs/tables/validation_pairs.csv) | The matched monthly pairs behind the validation plot |

## Limitations

- ERA5 is a reanalysis, not a thermometer. Each city value is one grid cell of roughly
  25–30 km, so the urban heat island and local site effects are not resolved. Aswan's grid
  cell sits at 105 m elevation while the station is at 200 m, which is part of why the
  reanalysis runs about 0.3 °C cool there, while Minya runs about 0.9 °C warm.
- Only three Egyptian GHCN stations have enough overlap with 1940–2024 to validate, and none
  of them is Cairo, so the capital's series is reanalysis-only.
- Rainfall in Egypt is small and convective, which is the hardest thing for a reanalysis to
  get right. The rainfall results are reported as "no significant trend", not as a proven
  decline or increase.
- The analysis describes what the data shows. It does not attribute the changes to a cause.

## Licence and attribution

Code: MIT (see [LICENSE](LICENSE)). ERA5 data: generated using Copernicus Climate Change
Service information, delivered by Open-Meteo, CC BY 4.0. Station data: NOAA NCEI, public
domain.

## Author

Khaled Hussein, data analyst (SQL, Power BI, Python). Background in archaeology and
palaeoclimate research, which is where the interest in long temperature records comes from.
