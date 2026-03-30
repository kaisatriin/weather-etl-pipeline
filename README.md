# Weather ETL Pipeline

A Python ETL pipeline that collects 30 days of weather data for European capital cities and stores it in a local SQLite database.

## Data Sources
- [RestCountries API](https://restcountries.com/v3.1/region/europe) — country and capital coordinates
- [Open-Meteo Archive API](https://archive-api.open-meteo.com/v1/archive) — historical weather data

## Pipeline Steps
1. **Extract** — fetches all European countries and 30 days of weather per capital
2. **Transform** — cleans data, converts sunshine duration from seconds to hours
3. **Load** — stores raw and cleaned data in SQLite, builds 3 analytical views

## Analytical Views
- `view_avg_temp` — capitals ranked by average temperature
- `view_rainfall` — countries ranked by total rainfall
- `view_summary_30days` — full 30-day summary per country

## How to Run
```bash
python -m venv venv
source venv/bin/activate
pip install requests pandas
python etl_weather.py
python verify.py  # optional data verification
```