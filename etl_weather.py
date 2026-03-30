import requests
import sqlite3
from datetime import datetime, timedelta
import pandas as pd
import time

# Database setup

conn = sqlite3.connect("weather_etl.db")
cur = conn.cursor()

# Raw tables
cur.execute("""
CREATE TABLE IF NOT EXISTS raw_countries (
    name TEXT,
    capital TEXT,
    lat REAL,
    lon REAL,
    population INTEGER,
    area REAL
)
""")

cur.execute("""
CREATE TABLE IF NOT EXISTS raw_weather (
    capital TEXT,
    date TEXT,
    tmax REAL,
    tmin REAL,
    precipitation REAL,
    windspeed REAL,
    sunshine REAL
)
""")

# Clean tables
cur.execute("""
CREATE TABLE IF NOT EXISTS clean_weather (
    country TEXT,
    capital TEXT,
    date TEXT,
    tmax REAL,
    tmin REAL,
    precipitation REAL,
    windspeed REAL,
    sunshine_hours REAL
)
""")

conn.commit()


# Extract — RestCountries API

print("Fetching European countries...")

countries_url = "https://restcountries.com/v3.1/region/europe"
countries = requests.get(countries_url).json()

countries_clean = []

for c in countries:
    name = c.get("name", {}).get("common")
    capital_list = c.get("capital")
    capital = capital_list[0] if capital_list else None
    latlng = c.get("capitalInfo", {}).get("latlng")

    if not (capital and latlng):
        continue 

    population = c.get("population")
    area = c.get("area")

    countries_clean.append({
        "name": name,
        "capital": capital,
        "lat": latlng[0],
        "lon": latlng[1],
        "population": population,
        "area": area
    })

# Storing raw countries
pd.DataFrame(countries_clean).to_sql("raw_countries", conn, if_exists="replace", index=False)


# Extract — Open-Meteo Archive (last 30 days)

print("Fetching weather for 30 days...")

end_date = datetime.today().date()
start_date = end_date - timedelta(days=30)

weather_rows = []

for row in countries_clean:
    lat = row["lat"]
    lon = row["lon"]
    capital = row["capital"]

    weather_url = "https://archive-api.open-meteo.com/v1/archive"
    params = {
        "latitude": lat,
        "longitude": lon,
        "start_date": start_date.isoformat(),
        "end_date": end_date.isoformat(),
        "daily": [
            "temperature_2m_max",
            "temperature_2m_min",
            "precipitation_sum",
            "wind_speed_10m_max",
            "sunshine_duration"
        ],
        "timezone": "UTC"
    }

    for attempt in range(3):
        try:
            response = requests.get(
                weather_url,
                params=params,
                timeout=30,
                verify=False
            )
            data = response.json()
            break
        except Exception as e:
            print(f"Attempt {attempt+1} failed for {capital}: {e}")
            if attempt < 2:
                time.sleep(5)
            else:
                print(f"Skippikg {capital} after 3 attempts.")
                data = {}

    # Extracting daily values
    days = data.get("daily", {})
    if not days:
        continue

    for i, date in enumerate(days["time"]):
        weather_rows.append({
            "capital": capital,
            "date": date,
            "tmax": days["temperature_2m_max"][i],
            "tmin": days["temperature_2m_min"][i],
            "precipitation": days["precipitation_sum"][i],
            "windspeed": days["wind_speed_10m_max"][i],
            "sunshine": days["sunshine_duration"][i]
        })

# Storing raw weather
pd.DataFrame(weather_rows).to_sql("raw_weather", conn, if_exists="replace", index=False)


# Transform — cleaning
# Converting seconds to hours for sunshine

df_countries = pd.read_sql("SELECT * FROM raw_countries", conn)
df_weather = pd.read_sql("SELECT * FROM raw_weather", conn)

df_clean = df_weather.merge(df_countries, on="capital")
df_clean["sunshine_hours"] = df_clean["sunshine"] / 3600  # converting

df_clean_final = df_clean[[
    "name", "capital", "date", "tmax", "tmin", "precipitation", "windspeed", "sunshine_hours"
]].rename(columns={"name": "country"})

df_clean_final.to_sql("clean_weather", conn, if_exists="replace", index=False)


# Analytical views

cur.execute("DROP VIEW IF EXISTS view_avg_temp")
cur.execute("""
CREATE VIEW view_avg_temp AS
SELECT country, capital, AVG((tmax+tmin)/2) AS avg_temp
FROM clean_weather
GROUP BY country, capital
ORDER BY avg_temp DESC
""")

cur.execute("DROP VIEW IF EXISTS view_rainfall")
cur.execute("""
CREATE VIEW view_rainfall AS
SELECT country, SUM(precipitation) AS total_rainfall
FROM clean_weather
GROUP BY country
ORDER BY total_rainfall DESC
""")

cur.execute("DROP VIEW IF EXISTS view_summary_30days")
cur.execute("""
CREATE VIEW view_summary_30days AS
SELECT country,
       capital,
       MIN(date) AS period_start,
       MAX(date) AS period_end,
       AVG(tmax) AS avg_tmax,
       AVG(tmin) AS avg_tmin,
       SUM(precipitation) AS total_precip,
       AVG(windspeed) AS avg_wind,
       SUM(sunshine_hours) AS sun_hours
FROM clean_weather
GROUP BY country, capital
""")

conn.commit()
conn.close()

print("ETL pipeline completed successfully!")