
from pathlib import Path

import pandas as pd


data_folder = Path(__file__).parent / "data"

raw_file = data_folder / "raw_weather.csv"
clean_file = data_folder / "clean_weather.csv"


df = pd.read_csv(raw_file)


# original data
print("========== BEFORE CLEANING ==========")
print(df.to_string(index=False))

print("\nMissing values:")
print(df.isna().sum())

print("\nDuplicate city records:")
print(df.duplicated(subset=["City", "Country"]).sum())


#copy for cleaning
clean_df = df.copy()


#remove duplicate city-country records
clean_df = clean_df.drop_duplicates(
    subset=["City", "Country"],
    keep="first"
)


#remove extra spaces from text columns
text_columns = [
    "City",
    "Country",
    "Conditions",
    "Temperature",
    "Wind Speed",
]

for column in text_columns:
    clean_df[column] = (
        clean_df[column]
        .astype("string")
        .str.strip()
    )


# numeric temperature values
clean_df["Temperature (°F)"] = pd.to_numeric(
    clean_df["Temperature"].str.extract(
        r"(-?\d+(?:\.\d+)?)"
    )[0],
    errors="coerce"
)


# numeric wind speed values
clean_df["Wind Speed (mph)"] = pd.to_numeric(
    clean_df["Wind Speed"].str.extract(
        r"(-?\d+(?:\.\d+)?)"
    )[0],
    errors="coerce"
)


# remove rows with missing or invalid measurements
clean_df = clean_df.dropna(
    subset=[
        "City",
        "Country",
        "Temperature (°F)",
        "Wind Speed (mph)",
    ]
)


# remove records with missing weather conditions
clean_df = clean_df[
    clean_df["Conditions"].notna()
    & (clean_df["Conditions"] != "")
]


#convert Fahrenheit to Celsius
clean_df["Temperature (°C)"] = (
    clean_df["Temperature (°F)"] - 32
) * 5 / 9


#convert mph to km/h
clean_df["Wind Speed (km/h)"] = (
    clean_df["Wind Speed (mph)"] * 1.60934
)


#round converted values
clean_df["Temperature (°C)"] = (
    clean_df["Temperature (°C)"].round(1)
)

clean_df["Wind Speed (km/h)"] = (
    clean_df["Wind Speed (km/h)"].round(1)
)


# reset index
clean_df = clean_df.reset_index(drop=True)


#cleaned data
print("\n========== AFTER CLEANING ==========")
print(clean_df.to_string(index=False))


# before and after cleaning
print("\n========== CLEANING SUMMARY ==========")

print("Original rows:", len(df))
print("Cleaned rows:", len(clean_df))
print("Rows removed:", len(df) - len(clean_df))


#group cities by weather conditions
print("\n========== WEATHER CONDITIONS SUMMARY ==========")

conditions_summary = (
    clean_df.groupby("Conditions")
    .size()
    .reset_index(name="Number of Cities")
    .sort_values(
        by="Number of Cities",
        ascending=False
    )
)

print(conditions_summary.to_string(index=False))


# filter cities with temperatures above 20°C
print("\n========== CITIES ABOVE 20°C ==========")

warm_cities = clean_df[
    clean_df["Temperature (°C)"] > 20
]

print(
    warm_cities[
        ["City", "Country", "Temperature (°C)"]
    ].to_string(index=False)
)


#save cleaned data separately
clean_df.to_csv(clean_file, index=False)

print(f"\nCleaned CSV saved to: {clean_file}")
