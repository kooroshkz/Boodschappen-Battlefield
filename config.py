# Configuration file for the Leiden Supermarket Map project

import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# TomTom API Configuration
TOMTOM_API_KEY = os.getenv('TOMTOM_API_KEY', "YOUR_TOMTOM_API_KEY_HERE")
TOMTOM_BASE_URL = "https://api.tomtom.com/maps/orbis/places/search"
TOMTOM_CATEGORY_URL = "https://api.tomtom.com/maps/orbis/places/categorySearch"

# Map Configuration
LEIDEN_CENTER = {"lat": 52.1601, "lon": 4.4970}  # Leiden city center
MAP_ZOOM_LEVEL = 13
COVERAGE_RADIUS = 800  # meters - increased to cover Leiden neighborhoods

# Supermarket brands to search for
SUPERMARKET_BRANDS = [
    "Jumbo",
    "Albert Heijn",
    "Lidl",
    "Dirk",
    "Aldi", 
    "Spar",
    "Hoogvliet",
    "PLUS"
]

# Brand colors for map visualization
BRAND_COLORS = {
    "Jumbo": "#FFD100",  # Yellow
    "Albert Heijn": "#0066CC",  # Blue
    "Lidl": "#0066CC",  # Blue
    "Dirk": "#E60026",  # Red
    "Aldi": "#FF6600",  # Orange
    "Spar": "#009639",   # Green
    "Hoogvliet": "#FF1493",  # Deep Pink
    "PLUS": "#10E44F"   # Purple
}

# File paths
DATA_DIR = "data"
OUTPUT_DIR = "output"
ASSETS_DIR = "assets"
SUPERMARKETS_JSON = f"{DATA_DIR}/supermarkets_leiden.json"
SUPERMARKETS_CSV = f"{DATA_DIR}/supermarkets_leiden.csv"
OUTPUT_MAP = f"{OUTPUT_DIR}/leiden_supermarket_map.html"