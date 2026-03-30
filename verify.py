import sqlite3
import pandas as pd

conn = sqlite3.connect("weather_etl.db")

# Row counts
print("Row counts:")
print("raw_countries:", pd.read_sql("SELECT COUNT(*) as count FROM raw_countries", conn).iloc[0,0])
print("raw_weather:  ", pd.read_sql("SELECT COUNT(*) as count FROM raw_weather", conn).iloc[0,0])
print("clean_weather:", pd.read_sql("SELECT COUNT(*) as count FROM clean_weather", conn).iloc[0,0])

# Checking for nulls in critical columns
print("\nNull check:")
nulls = pd.read_sql("""
    SELECT COUNT(*) as null_rows FROM clean_weather
    WHERE tmax IS NULL OR tmin IS NULL OR precipitation IS NULL
""", conn)
print("Rows with nulls:", nulls.iloc[0,0])

# Sanity check temperatures (no city should be below -60 or above 60)
print("\nTemperature sanity:")
weird_temps = pd.read_sql("""
    SELECT country, capital, date, tmax, tmin FROM clean_weather
    WHERE tmax > 60 OR tmin < -60 OR tmin > tmax
""", conn)
print("Suspicious temperature rows:", len(weird_temps))
if len(weird_temps) > 0:
    print(weird_temps)

# Checking that sunshine is in hours
print("\nChecking that sunshine is in hours:")
sunshine = pd.read_sql("SELECT MIN(sunshine_hours), MAX(sunshine_hours) FROM clean_weather", conn)
print(sunshine)

# Date range check
print("\nDate range:")
print(pd.read_sql("SELECT MIN(date), MAX(date) FROM clean_weather", conn))

# Checking how many unique countries made it in
print("\nCountries:")
print(pd.read_sql("SELECT COUNT(DISTINCT country) as countries FROM clean_weather", conn))

# Preview each view
print("\nView: avg temp (top 10)")
print(pd.read_sql("SELECT * FROM view_avg_temp LIMIT 10", conn).to_string(index=False))

print("\nView: rainfall (top 10)")
print(pd.read_sql("SELECT * FROM view_rainfall LIMIT 10", conn).to_string(index=False))

print("\nView: 30-day summary")
print(pd.read_sql("SELECT * FROM view_summary_30days LIMIT 53", conn).to_string(index=False))

conn.close()
print("\nVerification complete!")