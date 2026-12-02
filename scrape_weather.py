
from pathlib import Path
from datetime import datetime
from urllib.parse import urljoin

import pandas as pd
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from webdriver_manager.chrome import ChromeDriverManager


URL = "https://www.timeanddate.com/weather/"

TARGET_CITIES = {
    "los angeles": "usa",
    "new york": "usa",
    "mexico city": "mexico",
    "london": "united kingdom",
    "paris": "france",
    "tokyo": "japan",
    "seoul": "south korea",
    "sydney": "australia",
    "cairo": "egypt",
    "são paulo": "brazil",
}


def find_weather_table(driver):
    """Find the table containing the weather information."""

    tables = driver.find_elements(By.TAG_NAME, "table")

    for table in tables:
        headers = table.find_elements(By.CSS_SELECTOR, "tr th")

        header_names = [
            header.text.strip().lower()
            for header in headers
        ]

        required_headers = [
            "city",
            "country",
            "weather condition",
            "temp",
            "wind",
        ]

        if all(header in header_names for header in required_headers):
            return table, header_names

    return None, []


def find_next_page(driver):
    """Look for a next-page link."""

    links = driver.find_elements(
        By.CSS_SELECTOR,
        "a[rel='next']"
    )

    for link in links:
        href = link.get_attribute("href")
        if href:
            return href

    return None


def main():

    options = webdriver.ChromeOptions()
    options.add_argument("--headless=new")

    driver = webdriver.Chrome(
        service=Service(ChromeDriverManager().install()),
        options=options
    )

    results = []
    visited_pages = set()

    try:

        current_url = URL
        max_pages = 5

        while current_url and len(visited_pages) < max_pages:

            if current_url in visited_pages:
                break

            visited_pages.add(current_url)

            print(f"Scraping: {current_url}")

            driver.get(current_url)

            WebDriverWait(driver, 15).until(
                lambda d: len(
                    d.find_elements(By.TAG_NAME, "table")
                ) > 0
            )

            # Display the browser's user-agent
            user_agent = driver.execute_script(
                "return navigator.userAgent"
            )

            print("User-agent:", user_agent)

            weather_table, headers = find_weather_table(driver)

            if weather_table is None:
                print("Weather table not found.")
                break

            column_indexes = {
                name: headers.index(name)
                for name in [
                    "city",
                    "country",
                    "weather condition",
                    "temp",
                    "wind",
                ]
            }

            if "time" in headers:
                column_indexes["time"] = headers.index("time")

            rows = weather_table.find_elements(
                By.CSS_SELECTOR, "tr"
            )

            for row in rows:

                cells = row.find_elements(By.TAG_NAME, "td")

                if not cells:
                    continue

                if len(cells) <= max(column_indexes.values()):
                    continue

                city = cells[column_indexes["city"]].text.strip()
                country = cells[column_indexes["country"]].text.strip()

                if not city or not country:
                    continue

                if TARGET_CITIES.get(city.casefold()) != country.casefold():
                    continue

                conditions = cells[
                    column_indexes["weather condition"]
                ].text.strip()

                temperature = cells[
                    column_indexes["temp"]
                ].text.strip()

                wind_speed = cells[
                    column_indexes["wind"]
                ].text.strip()

                local_time = (
                    cells[column_indexes["time"]].text.strip()
                    if "time" in column_indexes
                    else ""
                )

                results.append({
                    "City": city,
                    "Country": country,
                    "Conditions": conditions,
                    "Temperature": temperature,
                    "Wind Speed": wind_speed,
                    "Local Time": local_time,
                    "Scraped At": datetime.now().isoformat(
                        timespec="seconds"
                    )
                })

            # Stop when all selected cities have been found
            found_cities = {
                (item["City"].casefold(), item["Country"].casefold())
                for item in results
            }

            if len(found_cities) == len(TARGET_CITIES):
                print("All 10 cities found!")
                break

            # Look for another page if necessary
            next_page = find_next_page(driver)

            if next_page:
                current_url = urljoin(current_url, next_page)
            else:
                current_url = None

        # Create the raw DataFrame
        df = pd.DataFrame(results)

        if df.empty:
            print("No weather data was collected.")
            return

        # Remove duplicate city-country records
        df = df.drop_duplicates(
            subset=["City", "Country"]
        )

        # Save raw data without cleaning or changing the original values
        data_folder = Path(__file__).parent / "data"
        data_folder.mkdir(exist_ok=True)

        output_file = data_folder / "raw_weather.csv"

        df.to_csv(output_file, index=False)

        print("\nRAW WEATHER DATA")
        print(df.to_string(index=False))

        print(f"\nTotal cities collected: {len(df)}")
        print(f"Raw CSV saved to: {output_file}")

        # Identify cities that were not found
        collected = {
            (item["City"].casefold(), item["Country"].casefold())
            for item in results
        }

        missing_cities = [
            city for city, country in TARGET_CITIES.items()
            if (city, country) not in collected
        ]

        if missing_cities:
            print("\nCities not found:", missing_cities)

    finally:
        driver.quit()


if __name__ == "__main__":
    main()
