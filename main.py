
import time
import logging

from weather_bot import weather_bot

from config import (
    CURRENT_COLLECTION_INTERVAL,
    FORECAST_COLLECTION_INTERVAL
)

from logger_config import setup_logger


logger = setup_logger()


def main():

    logger.info("Starting Weather Data Collection Service")

    bot = weather_bot()

    last_current = 0
    last_forecast = 0

    while True:

        try:

            current_time = time.time()

            # Current weather collection
            if current_time - last_current >= CURRENT_COLLECTION_INTERVAL:

                logger.info("CURRENT WEATHER COLLECTION STARTED")

                bot.store_current_in_mysql_db()

                last_current = time.time()

                logger.info("CURRENT WEATHER COLLECTION COMPLETED")


            # Forecast collection
            if current_time - last_forecast >= FORECAST_COLLECTION_INTERVAL:

                logger.info("FORECAST COLLECTION STARTED")

                bot.store_forecast_in_msql()

                last_forecast = time.time()

                logger.info("FORECAST COLLECTION COMPLETED")


            time.sleep(5)

        except KeyboardInterrupt:

            logger.warning("Weather collector stopped manually")
            break

        except Exception:

            logger.exception(
                "Unexpected error in main execution loop"
            )

            time.sleep(30)


if __name__ == "__main__":

    main()
