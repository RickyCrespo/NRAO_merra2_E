import openmeteo_requests

import pandas as pd
import requests_cache
from retry_requests import retry

def fetch(coords, year):
    _, lat, lon = coords
    # Setup the Open-Meteo API client with cache and retry on error
    cache_session = requests_cache.CachedSession('.cache', expire_after = -1)
    retry_session = retry(cache_session, retries = 5, backoff_factor = 0.2)
    openmeteo = openmeteo_requests.Client(session = retry_session)

    # Make sure all required weather variables are listed here
    # The order of variables in hourly or daily is important to assign them correctly below
    url = "https://archive-api.open-meteo.com/v1/archive"
    params = {
        "latitude": lat,
        "longitude": lon,
        "start_date": f"{year[0]}-01-01",
        "end_date": f"{year[-1]}-12-31",
        "hourly": "weather_code"
    }
    responses = openmeteo.weather_api(url, params=params)

    # Process first location. Add a for-loop for multiple locations or weather models
    response = responses[0]
    print(f"Coordinates {response.Latitude()}°N {response.Longitude()}°E")
    print(f"Elevation {response.Elevation()} m asl")
    print(f"Timezone {response.Timezone()}{response.TimezoneAbbreviation()}")
    print(f"Timezone difference to GMT+0 {response.UtcOffsetSeconds()} s")

    # Process hourly data. The order of variables needs to be the same as requested.
    hourly = response.Hourly()
    hourly_weather_code = hourly.Variables(0).ValuesAsNumpy()

    hourly_data = {"date": pd.date_range(
        start = pd.to_datetime(hourly.Time(), unit = "s", utc = True),
        end = pd.to_datetime(hourly.TimeEnd(), unit = "s", utc = True),
        freq = pd.Timedelta(seconds = hourly.Interval()),
        inclusive = "left"
    )}

    hourly_data["weather_code"] = hourly_weather_code

    df = pd.DataFrame(data = hourly_data)

    # Ensure the datetime is parsed and timezone-aware if not already
    df['date'] = pd.to_datetime(df['date'])

    # Create a new column for the date key (e.g., '2024722')
    df['date_key'] = df['date'].dt.strftime('%Y%m%d') # Note: %-m and %-d remove leading zeros (Linux/macOS)

    # Group by date_key and build nested dict of hour: weather_code
    WMO_dict = {
        date: group.set_index(group['date'].dt.hour)['weather_code'].to_dict()
        for date, group in df.groupby('date_key')
    }

    return WMO_dict