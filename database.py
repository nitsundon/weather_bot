
import pymysql
import logging

from config import (
    DB_HOST,
    DB_PORT,
    DB_NAME,
    DB_USER,
    DB_PASSWORD
)

logger = logging.getLogger("WEATHER DATA COLLECTOR")


def get_db_connection():

    try:

        logger.info(
            "Connecting to MySQL server %s:%s",
            DB_HOST,
            DB_PORT
        )

        connection = pymysql.connect(
            host=DB_HOST,
            port=DB_PORT,
            user=DB_USER,
            password=DB_PASSWORD,
            database=DB_NAME,
            charset="utf8mb4",
            cursorclass=pymysql.cursors.DictCursor,
            connect_timeout=10,
            read_timeout=30,
            write_timeout=30,
            autocommit=False
        )

        logger.info("MySQL connection successful")

        return connection

    except Exception:

        logger.exception("MySQL connection failed")
        raise


def get_locations():

    connection = None

    try:

        connection = get_db_connection()

        query = f"""
            SELECT
                id,
                location_name,
                latitude,
                longitude
            FROM {LOCATION_TABLE}
            WHERE is_active = 1
        """

        with connection.cursor() as cursor:

            cursor.execute(query)
            locations = cursor.fetchall()

        logger.info(
            "Retrieved %s active locations",
            len(locations)
        )

        return locations

    except Exception:

        logger.exception("Failed to retrieve locations")
        raise

    finally:

        if connection:
            connection.close()
            logger.info("Location database connection closed")
