
import logging
import datetime
import time

import pandas as pd
import openmeteo_requests
import requests_cache

from retry_requests import retry

from config import (
    OPENMETEO_URL,
    OPENMETEO_API_KEY,
    API_RETRIES,
    API_BACKOFF_FACTOR,
    API_CACHE_EXPIRY,
    CURRENT_VARIABLES,
    FORECAST_VARIABLES,
    FORECAST_DAYS,
    CURRENT_TABLE,
    FORECAST_TABLE
)

from database import get_db_connection, get_locations


logger = logging.getLogger("WEATHER DATA COLLECTOR")


class weather_bot:

    def __init__(self):

        logger.info("Initialising weather_bot")

        self.openmeteo = None

        self.initialize_api()

        logger.info("weather_bot initialised successfully")


    # ------------------------------------------------
    # OPEN METEO INITIALISATION
    # ------------------------------------------------

    def initialize_api(self):

        try:

            logger.info("Initialising Open-Meteo API client")

            cache_session = requests_cache.CachedSession(
                ".cache",
                expire_after=API_CACHE_EXPIRY
            )

            retry_session = retry(
                cache_session,
                retries=API_RETRIES,
                backoff_factor=API_BACKOFF_FACTOR
            )

            self.openmeteo = openmeteo_requests.Client(
                session=retry_session
            )

            logger.info("Open-Meteo API client ready")

        except Exception:

            logger.exception("Open-Meteo initialisation failed")
            raise


    # ------------------------------------------------
    # LOCATION MASTER
    # ------------------------------------------------

    def getLocation(self):

        try:

            logger.info("Fetching location master from MySQL")

            locations = get_locations()

            if not locations:

                logger.warning("No active locations found")
                return []

            for location in locations:

                logger.info(
                    "Location: %s | Latitude: %s | Longitude: %s",
                    location["location_name"],
                    location["latitude"],
                    location["longitude"]
                )

            return locations

        except Exception:

            logger.exception("Location retrieval failed")
            raise


    # ------------------------------------------------
    # CURRENT WEATHER API
    # ------------------------------------------------

    def call_current_api(self):

        try:

            locations = self.getLocation()

            if not locations:
                return []

            logger.info(
                "Starting current weather API for %s locations",
                len(locations)
            )

            params = {

                "latitude": [
                    float(x["latitude"]) for x in locations
                ],

                "longitude": [
                    float(x["longitude"]) for x in locations
                ],

                "current": CURRENT_VARIABLES,

                "timezone": "Asia/Kolkata",

                "apikey": OPENMETEO_API_KEY
            }

            responses = self.openmeteo.weather_api(
                OPENMETEO_URL,
                params=params
            )

            results = []

            for location, response in zip(locations, responses):

                try:

                    current = response.Current()

                    weather_data = {

                        "location_id": location["id"],

                        "temperature": current.Variables(0).Value(),

                        "humidity": current.Variables(1).Value(),

                        "apparent_temperature": current.Variables(2).Value(),

                        "precipitation": current.Variables(3).Value(),

                        "weather_code": current.Variables(4).Value(),

                        "wind_speed": current.Variables(5).Value(),

                        "observation_time": datetime.datetime.fromtimestamp(
                            current.Time(),
                            datetime.timezone.utc
                        ).replace(tzinfo=None)

                    }

                    results.append(weather_data)

                    logger.info(
                        "Current weather fetched | %s | Temperature: %.2f C",
                        location["location_name"],
                        weather_data["temperature"]
                    )

                except Exception:

                    logger.exception(
                        "Current weather processing failed for %s",
                        location["location_name"]
                    )

            return results

        except Exception:

            logger.exception("Current weather API failed")
            raise


    # ------------------------------------------------
    # STORE CURRENT WEATHER IN MYSQL
    # ------------------------------------------------

    def store_current_in_mysql_db(self):

        connection = None

        try:

            weather_data = self.call_current_api()

            if not weather_data:
                logger.warning("No current weather data to store")
                return

            connection = get_db_connection()

            query = f"""
                INSERT INTO {CURRENT_TABLE}
                (
                    location_id,
                    temperature,
                    humidity,
                    apparent_temperature,
                    precipitation,
                    weather_code,
                    wind_speed,
                    observation_time,
                    created_on
                )
                VALUES
                (
                    %s, %s, %s, %s, %s, %s, %s, %s, NOW()
                )
            """

            with connection.cursor() as cursor:

                cursor.executemany(
                    query,
                    [
                        (
                            x["location_id"],
                            x["temperature"],
                            x["humidity"],
                            x["apparent_temperature"],
                            x["precipitation"],
                            x["weather_code"],
                            x["wind_speed"],
                            x["observation_time"]
                        )
                        for x in weather_data
                    ]
                )

            connection.commit()

            logger.info(
                "Successfully stored %s current weather records",
                len(weather_data)
            )

        except Exception:

            if connection:
                connection.rollback()

            logger.exception("Current weather database storage failed")
            raise

        finally:

            if connection:
                connection.close()
                logger.info("Current weather DB connection closed")


    # ------------------------------------------------
    # FORECAST API
    # ------------------------------------------------

    def call_forecast_api(self):

        try:

            locations = self.getLocation()

            if not locations:
                return []

            logger.info(
                "Starting forecast API for %s locations",
                len(locations)
            )

            params = {

                "latitude": [
                    float(x["latitude"]) for x in locations
                ],

                "longitude": [
                    float(x["longitude"]) for x in locations
                ],

                "hourly": FORECAST_VARIABLES,

                "forecast_days": FORECAST_DAYS,

                "timezone": "Asia/Kolkata",

                "apikey": OPENMETEO_API_KEY
            }

            responses = self.openmeteo.weather_api(
                OPENMETEO_URL,
                params=params
            )

            results = []

            for location, response in zip(locations, responses):

                try:

                    hourly = response.Hourly()

                    timestamps = pd.date_range(
                        start=pd.to_datetime(
                            hourly.Time(),
                            unit="s",
                            utc=True
                        ),
                        end=pd.to_datetime(
                            hourly.TimeEnd(),
                            unit="s",
                            utc=True
                        ),
                        freq=pd.Timedelta(
                            seconds=hourly.Interval()
                        ),
                        inclusive="left"
                    )

                    # Convert UTC timestamps to Indian Standard Time
                    timestamps = timestamps.tz_convert(
                        "Asia/Kolkata"
                    ).tz_localize(None)

                    temperature = (
                        hourly.Variables(0).ValuesAsNumpy()
                    )

                    humidity = (
                        hourly.Variables(1).ValuesAsNumpy()
                    )

                    precipitation = (
                        hourly.Variables(2).ValuesAsNumpy()
                    )

                    weather_code = (
                        hourly.Variables(3).ValuesAsNumpy()
                    )

                    wind_speed = (
                        hourly.Variables(4).ValuesAsNumpy()
                    )

                    df = pd.DataFrame({

                        "location_id": location["id"],

                        "forecast_time": timestamps,

                        "temperature": temperature,

                        "humidity": humidity,

                        "precipitation": precipitation,

                        "weather_code": weather_code,

                        "wind_speed": wind_speed

                    })

                    results.append(df)

                    logger.info(
                        "Forecast fetched | %s | Records: %s",
                        location["location_name"],
                        len(df)
                    )

                except Exception:

                    logger.exception(
                        "Forecast processing failed for %s",
                        location["location_name"]
                    )

            return results

        except Exception:

            logger.exception("Forecast API failed")
            raise


    # ------------------------------------------------
    # STORE FORECAST IN MYSQL
    # ------------------------------------------------

    def store_forecast_in_msql(self):

        connection = None

        try:

            forecast_data = self.call_forecast_api()

            if not forecast_data:
                logger.warning("No forecast data to store")
                return

            connection = get_db_connection()

            query = f"""
                INSERT INTO {FORECAST_TABLE}
                (
                    location_id,
                    forecast_time,
                    temperature,
                    humidity,
                    precipitation,
                    weather_code,
                    wind_speed,
                    created_on
                )
                VALUES
                (
                    %s, %s, %s, %s, %s, %s, %s, NOW()
                )
            """

            total_records = 0

            with connection.cursor() as cursor:

                for df in forecast_data:

                    records = [
                        (
                            int(row.location_id),
                            row.forecast_time.to_pydatetime(),
                            float(row.temperature),
                            float(row.humidity),
                            float(row.precipitation),
                            int(row.weather_code),
                            float(row.wind_speed)
                        )
                        for row in df.itertuples(index=False)
                    ]

                    cursor.executemany(query, records)

                    total_records += len(records)

            connection.commit()

            logger.info(
                "Successfully stored %s forecast records",
                total_records
            )

        except Exception:

            if connection:
                connection.rollback()

            logger.exception("Forecast database storage failed")
            raise

        finally:

            if connection:
                connection.close()
                logger.info("Forecast DB connection closed")
