
from pathlib import Path
import sqlite3
import pandas as pd



project_folder = Path(__file__).parent
data_folder = project_folder / "data"

raw_file = data_folder / "raw_weather.csv"
clean_file = data_folder / "clean_weather.csv"

database_file = project_folder / "weather.db"


def main():

    #check that both CSV files exist
    if not raw_file.exists():
        raise FileNotFoundError(
            f"Raw CSV file not found: {raw_file}"
        )

    if not clean_file.exists():
        raise FileNotFoundError(
            f"Clean CSV file not found: {clean_file}"
        )

    #load CSV files into pandas dataFrames
    raw_df = pd.read_csv(raw_file)
    clean_df = pd.read_csv(clean_file)

    print("========== RAW DATA ==========")
    print(raw_df.head())

    print("\n========== CLEANED DATA ==========")
    print(clean_df.head())

    #SQL databse connection
    connection = sqlite3.connect(database_file)

    try:

        # raw data into its own table
        raw_df.to_sql(
            "raw_weather",
            connection,
            if_exists="replace",
            index=False
        )

        #  cleaned data into its own table
        clean_df.to_sql(
            "clean_weather",
            connection,
            if_exists="replace",
            index=False
        )

        print("\n========== DATABASE TABLES ==========")

        #tables
        tables = pd.read_sql_query(
            """
            SELECT name
            FROM sqlite_master
            WHERE type='table';
            """,
            connection
        )

        print(tables)

        #raw weather records
        print("\n========== RAW WEATHER TABLE ==========")

        raw_results = pd.read_sql_query(
            "SELECT * FROM raw_weather;",
            connection
        )

        print(raw_results.to_string(index=False))

        #cleaned weather records
        print("\n========== CLEAN WEATHER TABLE ==========")

        clean_results = pd.read_sql_query(
            "SELECT * FROM clean_weather;",
            connection
        )

        print(clean_results.to_string(index=False))

       
        print("\n========== DATABASE RECORD COUNTS ==========")

        raw_count = pd.read_sql_query(
            "SELECT COUNT(*) AS total FROM raw_weather;",
            connection
        )

        clean_count = pd.read_sql_query(
            "SELECT COUNT(*) AS total FROM clean_weather;",
            connection
        )

        print("Raw weather records:", raw_count.iloc[0, 0])
        print("Clean weather records:", clean_count.iloc[0, 0])

       
        print("\n========== CITIES BY WEATHER CONDITIONS ==========")

        conditions_summary = pd.read_sql_query(
            """
            SELECT
                Conditions,
                COUNT(*) AS Number_of_Cities
            FROM clean_weather
            GROUP BY Conditions
            ORDER BY Number_of_Cities DESC;
            """,
            connection
        )

        print(conditions_summary.to_string(index=False))

        
        print("\n========== CITIES ABOVE 20 DEGREES CELSIUS ==========")

        warm_cities = pd.read_sql_query(
            """
            SELECT
                City,
                Country,
                "Temperature (°C)"
            FROM clean_weather
            WHERE "Temperature (°C)" > 20
            ORDER BY "Temperature (°C)" DESC;
            """,
            connection
        )

        print(warm_cities.to_string(index=False))

        print("\nDatabase successfully created!")
        print(f"Database location: {database_file}")

    finally:
        connection.close()


if __name__ == "__main__":
    main()
