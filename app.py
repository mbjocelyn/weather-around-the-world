
from pathlib import Path
import sqlite3

import pandas as pd
import plotly.express as px
import streamlit as st


#page configuration
st.set_page_config(
    page_title="Weather Around the World",
    page_icon="🌎",
    layout="wide"
)


#database connection
PROJECT_FOLDER = Path(__file__).parent

DATABASE_OPTIONS = [
    PROJECT_FOLDER / "weather.db",
    PROJECT_FOLDER / "data" / "weather.db"
]


def get_database_path():
    """Find the SQLite database containing weather tables."""

    for database_path in DATABASE_OPTIONS:

        if not database_path.exists():
            continue

        connection = sqlite3.connect(database_path)

        try:
            tables = pd.read_sql_query(
                """
                SELECT name
                FROM sqlite_master
                WHERE type = 'table'
                """,
                connection
            )["name"].tolist()

            if "clean_weather" in tables:
                return database_path

        finally:
            connection.close()

    raise FileNotFoundError(
        "No database containing the clean_weather table was found. "
        "Check your database.py script and database location."
    )


@st.cache_data
def load_weather_data():

    database_path = get_database_path()

    connection = sqlite3.connect(database_path)

    try:
        df = pd.read_sql_query(
            "SELECT * FROM clean_weather",
            connection
        )

    finally:
        connection.close()

    return df


 #loading data 
try:
    df = load_weather_data()

except Exception as error:

    st.error(f"Unable to load weather data: {error}")

    st.info(
        "Make sure your SQLite database has been created "
        "and contains the clean_weather table."
    )

    st.stop()

# prepping data

required_columns = [
    "City",
    "Country",
    "Conditions",
    "Temperature (°F)",
    "Temperature (°C)",
    "Wind Speed (mph)",
    "Wind Speed (km/h)"
]

missing_columns = [
    column for column in required_columns
    if column not in df.columns
]

if missing_columns:

    st.error(
        f"Missing required database columns: {missing_columns}"
    )

    st.stop()


df["Temperature (°F)"] = pd.to_numeric(
    df["Temperature (°F)"],
    errors="coerce"
)

df["Temperature (°C)"] = pd.to_numeric(
    df["Temperature (°C)"],
    errors="coerce"
)

df["Wind Speed (mph)"] = pd.to_numeric(
    df["Wind Speed (mph)"],
    errors="coerce"
)

df["Wind Speed (km/h)"] = pd.to_numeric(
    df["Wind Speed (km/h)"],
    errors="coerce"
)

df = df.dropna(
    subset=[
        "Temperature (°F)",
        "Temperature (°C)",
        "Wind Speed (mph)",
        "Wind Speed (km/h)"
    ]
)


#dashboard tittles
st.title("🌎 Weather Around the World")

st.markdown(
    """
    Explore weather conditions across 10 cities around the world.

    This dashboard uses data collected through web scraping,
    cleaned with Python and Pandas, and stored in a SQLite database.

    Use the filters to compare temperatures, wind speeds,
    and weather conditions across different locations.
    """
)

st.divider()


#sidebar filters 
st.sidebar.title("Dashboard Filters")

st.sidebar.markdown(
    "Customize the weather information displayed below."
)

available_cities = sorted(df["City"].unique())

selected_cities = st.sidebar.multiselect(
    "Select cities",
    options=available_cities,
    default=available_cities
)

temperature_unit = st.sidebar.selectbox(
    "Temperature unit",
    options=["Fahrenheit (°F)", "Celsius (°C)"]
)

if not selected_cities:

    st.warning("Please select at least one city.")

    st.stop()


filtered_df = df[
    df["City"].isin(selected_cities)
].copy()


#select measurement units
if temperature_unit == "Fahrenheit (°F)":

    temperature_column = "Temperature (°F)"
    temperature_label = "Temperature (°F)"

else:

    temperature_column = "Temperature (°C)"
    temperature_label = "Temperature (°C)"


#weather summary metrics
st.header("Weather Overview")

col1, col2, col3, col4 = st.columns(4)

average_temperature = filtered_df[
    temperature_column
].mean()

average_wind = filtered_df[
    "Wind Speed (mph)"
].mean()

warmest_city = filtered_df.loc[
    filtered_df[temperature_column].idxmax(),
    "City"
]

coldest_city = filtered_df.loc[
    filtered_df[temperature_column].idxmin(),
    "City"
]

with col1:
    st.metric(
        "Cities Selected",
        len(filtered_df)
    )

with col2:
    st.metric(
        "Average Temperature",
        f"{average_temperature:.1f} {'°F' if temperature_unit == 'Fahrenheit (°F)' else '°C'}"
    )

with col3:
    st.metric(
        "Average Wind Speed",
        f"{average_wind:.1f} mph"
    )

with col4:
    st.metric(
        "Warmest City",
        warmest_city
    )

st.caption(f"Coldest city: {coldest_city}")

st.divider()


#temp by city 
st.header("1. Temperature Comparison")

st.write(
    "Compare temperatures across the selected cities."
)

temperature_df = filtered_df.sort_values(
    by=temperature_column,
    ascending=False
)

fig_temperature = px.bar(
    temperature_df,
    x="City",
    y=temperature_column,
    color=temperature_column,
    hover_data=["Country", "Conditions"],
    title="Temperature by City",
    labels={
        temperature_column: temperature_label,
        "City": "City"
    },
    color_continuous_scale="RdYlBu_r"
)

fig_temperature.update_layout(
    xaxis_title="City",
    yaxis_title=temperature_label
)

st.plotly_chart(
    fig_temperature,
    use_container_width=True
)


#wind speed by city 
st.header("2. Wind Speed Comparison")

st.write(
    "Compare wind speeds across different locations."
)

wind_df = filtered_df.sort_values(
    by="Wind Speed (km/h)",
    ascending=False
)

fig_wind = px.bar(
    wind_df,
    x="City",
    y="Wind Speed (km/h)",
    color="Wind Speed (km/h)",
    hover_data=["Country", "Conditions"],
    title="Wind Speed by City",
    labels={
        "Wind Speed (km/h)": "Wind Speed (km/h)"
    },
    color_continuous_scale="Blues"
)

st.plotly_chart(
    fig_wind,
    use_container_width=True
)


#weather condition
st.header("3. Weather Conditions Distribution")

st.write(
    "Explore the different weather conditions "
    "recorded across the selected cities."
)

conditions_df = (
    filtered_df.groupby("Conditions")
    .size()
    .reset_index(name="Number of Cities")
)

fig_conditions = px.pie(
    conditions_df,
    names="Conditions",
    values="Number of Cities",
    title="Distribution of Weather Conditions",
    hole=0.4
)

fig_conditions.update_traces(
    textposition="inside",
    textinfo="percent+label"
)

st.plotly_chart(
    fig_conditions,
    use_container_width=True
)


#temp vs. windspeed

st.header("4. Temperature and Wind Speed Relationship")

st.write(
    "Explore the relationship between temperature "
    "and wind speed across the selected cities."
)

fig_scatter = px.scatter(
    filtered_df,
    x=temperature_column,
    y="Wind Speed (km/h)",
    color="Conditions",
    hover_name="City",
    hover_data=["Country"],
    title="Temperature vs. Wind Speed",
    labels={
        temperature_column: temperature_label,
        "Wind Speed (km/h)": "Wind Speed (km/h)"
    },
    size_max=15
)

st.plotly_chart(
    fig_scatter,
    use_container_width=True
)


#weather datatable

st.header("Weather Data Details")

st.write(
    "View the underlying weather measurements "
    "for the selected cities."
)

display_columns = [
    "City",
    "Country",
    "Conditions",
    "Temperature (°F)",
    "Temperature (°C)",
    "Wind Speed (mph)",
    "Wind Speed (km/h)",
    "Local Time",
    "Scraped At"
]

available_display_columns = [
    column for column in display_columns
    if column in filtered_df.columns
]

st.dataframe(
    filtered_df[available_display_columns],
    use_container_width=True,
    hide_index=True
)


#project info

st.divider()

with st.expander("About This Project"):

    st.write(
        """
        Weather Around the World is a data analysis project
        that collects weather information from 10 international
        cities using web scraping.

        Project technologies:

        - Python: Main programming language.
        - Selenium: Web scraping.
        - Pandas: Data cleaning and analysis.
        - SQLite: Data storage.
        - Plotly: Interactive data visualizations.
        - Streamlit: Interactive dashboard.

        The data was collected, cleaned, and stored in a
        SQLite database before being displayed in this dashboard.
        """
    )

st.caption(
    "Weather Around the World | Python Data Analysis Capstone"
)
