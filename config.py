
import os
from dotenv import load_dotenv

load_dotenv()

# ------------------------------------------------
# APPLICATION SETTINGS
# ------------------------------------------------

APP_NAME = "WEATHER DATA COLLECTOR"
LOG_LEVEL = "INFO"

# Logging
LOG_DIR = "logs"
LOG_FILE = os.path.join(LOG_DIR, "weather_collector.log")
LOG_MAX_BYTES = 10 * 1024 * 1024  # 10 MB
LOG_BACKUP_COUNT = 10

# ------------------------------------------------
# OPEN-METEO API SETTINGS
# ------------------------------------------------

OPENMETEO_URL = "https://customer-api.open-meteo.com/v1/forecast"
OPENMETEO_API_KEY = os.getenv("OPENMETEO_API_KEY")

API_RETRIES = 5
API_BACKOFF_FACTOR = 0.2
API_CACHE_EXPIRY = 3600

# Current weather variables
CURRENT_VARIABLES = [
    "temperature_2m",
    "relative_humidity_2m",
    "apparent_temperature",
    "precipitation",
    "weather_code",
    "wind_speed_10m"
]

# Hourly forecast variables
FORECAST_VARIABLES = [
    "temperature_2m",
    "relative_humidity_2m",
    "precipitation",
    "weather_code",
    "wind_speed_10m"
]

FORECAST_DAYS = 2

# ------------------------------------------------
# MYSQL DATABASE SETTINGS
# ------------------------------------------------

DB_HOST = os.getenv("DB_HOST", "192.168.0.10")
DB_PORT = int(os.getenv("DB_PORT", "3306"))
DB_NAME = os.getenv("DB_NAME", "anuman")
DB_USER = os.getenv("DB_USER", "weather_user")
DB_PASSWORD = os.getenv("DB_PASSWORD", "sealdc123")

# Location master table
LOCATION_TABLE = "weather_locations"

# Data tables
CURRENT_TABLE = "weather_current"
FORECAST_TABLE = "weather_forecast"

# ------------------------------------------------
# EXECUTION SETTINGS
# ------------------------------------------------

# Collection interval in seconds
CURRENT_COLLECTION_INTERVAL = 15 * 60

# Forecast collection interval
FORECAST_COLLECTION_INTERVAL = 60 * 60
