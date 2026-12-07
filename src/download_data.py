"""
Download the public datasets used in this project.

Two sources, both free and openly licensed:

1. ERA5 reanalysis, delivered by the Open-Meteo Historical Weather API
   (https://open-meteo.com/en/docs/historical-weather-api) - daily mean, max
   and min 2 m temperature plus precipitation for four Egyptian cities,
   1940-2024. ERA5 is produced by ECMWF/Copernicus (licence: CC BY 4.0).
2. GHCN-Daily station observations from NOAA NCEI
   (https://www.ncei.noaa.gov/data/global-historical-climatology-network-daily/access/)
   for the three Egyptian stations used to validate the reanalysis
   (US Government work, public domain).

Usage:
    python src/download_data.py            # skip files that already exist
    python src/download_data.py --force    # re-download everything
"""
from __future__ import annotations

import argparse
import io
import time
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"

# ERA5 grid points are requested at the city coordinates; Open-Meteo snaps each
# request to the nearest ERA5 cell and reports the cell centre in the response.
CITIES = {
    "Cairo": (30.0444, 31.2357),
    "Alexandria": (31.2001, 29.9187),
    "Minya": (28.1099, 30.7503),
    "Aswan": (24.0889, 32.8998),
}

GHCN_STATIONS = {
    "Aswan": "EG000062414",
    "Alexandria": "EGM00062318",
    "Minya": "EGM00062387",
}

START_DATE = "1940-01-01"
END_DATE = "2024-12-31"
DAILY_VARS = [
    "temperature_2m_mean",
    "temperature_2m_max",
    "temperature_2m_min",
    "precipitation_sum",
]

OPEN_METEO_URL = "https://archive-api.open-meteo.com/v1/archive"
GHCN_URL = (
    "https://www.ncei.noaa.gov/data/"
    "global-historical-climatology-network-daily/access/{station_id}.csv"
)


def fetch_json(url: str, params: dict, attempts: int = 4) -> dict:
    for attempt in range(1, attempts + 1):
        try:
            response = requests.get(url, params=params, timeout=120)
            response.raise_for_status()
            return response.json()
        except Exception as exc:  # network hiccups: back off and retry
            if attempt == attempts:
                raise
            print(f"  retry {attempt}/{attempts - 1} after error: {exc}")
            time.sleep(5 * attempt)
    raise RuntimeError("unreachable")


def download_era5(force: bool = False) -> None:
    for city, (lat, lon) in CITIES.items():
        out = RAW / f"era5_{city.lower()}_daily.csv"
        if out.exists() and not force:
            print(f"skip {out.name} (already downloaded)")
            continue
        print(f"downloading ERA5 daily series for {city} ...")
        payload = fetch_json(
            OPEN_METEO_URL,
            {
                "latitude": lat,
                "longitude": lon,
                "start_date": START_DATE,
                "end_date": END_DATE,
                "daily": ",".join(DAILY_VARS),
                "timezone": "Africa/Cairo",
            },
        )
        daily = payload["daily"]
        frame = pd.DataFrame(
            {
                "date": daily["time"],
                "tmean_c": daily["temperature_2m_mean"],
                "tmax_c": daily["temperature_2m_max"],
                "tmin_c": daily["temperature_2m_min"],
                "precip_mm": daily["precipitation_sum"],
            }
        )
        frame.to_csv(out, index=False)
        time.sleep(15)  # the free API rate-limits bursts of long requests
        print(
            f"  wrote {out.name}: {len(frame)} days, grid cell "
            f"{payload['latitude']:.3f}, {payload['longitude']:.3f}, "
            f"elev {payload['elevation']:.0f} m"
        )


def download_ghcn(force: bool = False) -> None:
    for city, station_id in GHCN_STATIONS.items():
        out = RAW / f"ghcn_{station_id}.csv"
        if out.exists() and not force:
            print(f"skip {out.name} (already downloaded)")
            continue
        print(f"downloading GHCN-Daily station {station_id} ({city}) ...")
        response = requests.get(GHCN_URL.format(station_id=station_id), timeout=180)
        response.raise_for_status()
        out.write_bytes(response.content)
        rows = sum(1 for _ in io.StringIO(response.text)) - 1
        print(f"  wrote {out.name}: {rows} daily records")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--force", action="store_true", help="re-download existing files")
    args = parser.parse_args()
    RAW.mkdir(parents=True, exist_ok=True)
    download_era5(args.force)
    download_ghcn(args.force)
    print("done")


if __name__ == "__main__":
    main()
