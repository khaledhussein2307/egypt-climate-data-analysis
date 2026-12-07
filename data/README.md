# Data sources

All data here is public and free to redistribute.

## `era5_<city>_daily.csv` - ERA5 reanalysis via Open-Meteo

- Provider: Open-Meteo Historical Weather API, `https://archive-api.open-meteo.com/v1/archive`
  (documentation: https://open-meteo.com/en/docs/historical-weather-api)
- Underlying model: ERA5 reanalysis, ECMWF / Copernicus Climate Change Service
  (https://cds.climate.copernicus.eu/datasets/reanalysis-era5-single-levels), licence CC BY 4.0.
- Request: daily `temperature_2m_mean`, `temperature_2m_max`, `temperature_2m_min`,
  `precipitation_sum`, 1940-01-01 to 2024-12-31, timezone Africa/Cairo, for the
  coordinates of Cairo, Alexandria, Minya and Aswan. Open-Meteo snaps each
  request to the nearest ERA5 grid cell; the cell centre and elevation are
  reported in the download log.
- Columns: `date, tmean_c, tmax_c, tmin_c, precip_mm`. Units are °C and mm/day.
- 31,047 daily records per city. The only missing values are on 1940-01-01, the first
  day of the archive, where `tmean_c` and `precip_mm` are empty (maximum and minimum are
  present). Every other day is complete.

## `ghcn_<station_id>.csv` - GHCN-Daily station observations

- Provider: NOAA National Centers for Environmental Information, GHCN-Daily
  (https://www.ncei.noaa.gov/data/global-historical-climatology-network-daily/access/).
  US Government work, public domain.
- Stations used: `EG000062414` Aswan, `EGM00062318` Alexandria International,
  `EGM00062387` Minya.
- Original NOAA columns are kept unchanged. Temperatures are stored in tenths of
  a degree Celsius and precipitation in tenths of a millimetre; missing values
  are `-9999`. `src/climate_analysis.py` does the unit conversion and masks the
  sentinel values.
- These records are incomplete (stations skip days, months and whole years).
  They are used only to validate the ERA5 series, never to build the long trends.

Re-download both datasets with `python src/download_data.py --force`.
