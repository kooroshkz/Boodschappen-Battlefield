"""
TomTom API integration for fetching supermarket locations in Leiden.
This module handles API requests, data collection, and local storage.
"""

import json
import csv
import os
import requests
import time
from typing import List, Dict, Optional
import pandas as pd
from config import (
    TOMTOM_API_KEY, TOMTOM_BASE_URL, TOMTOM_CATEGORY_URL, LEIDEN_CENTER, 
    SUPERMARKET_BRANDS, DATA_DIR, SUPERMARKETS_JSON, SUPERMARKETS_CSV
)


class TomTomAPIClient:
    """Client for interacting with TomTom Search API to fetch supermarket locations."""
    
    def __init__(self, api_key: str):
        """Initialize the TomTom API client.
        
        Args:
            api_key: TomTom API key for authentication
        """
        self.api_key = api_key
        self.base_url = TOMTOM_BASE_URL
        self.category_url = TOMTOM_CATEGORY_URL
        self.session = requests.Session()
        
    def _is_valid_supermarket(self, poi_data: Dict, brand: str) -> bool:
        """Filter out incorrect supermarket matches.
        
        Args:
            poi_data: POI data from TomTom API
            brand: Expected brand name
            
        Returns:
            True if this is a valid supermarket, False otherwise
        """
        name = poi_data.get('name', '').lower()
        categories = poi_data.get('categories', [])
        
        # Exclude parking lots and garages
        parking_keywords = ['parking', 'parkeer', 'garage', 'parkeerplaats', 'parkeergarage']
        if any(keyword in name for keyword in parking_keywords):
            return False
        
        # Brand-specific filtering
        if brand.lower() == 'plus':
            # Exclude libraries, kebab shops, and other businesses with "plus" in name
            exclude_keywords = [
                'bibliotheek', 'library', 'kebap', 'kebab', 'ultra', 'acrylit', 
                'centrum voor kunst', 'cultuur', 'stichting'
            ]
            if any(keyword in name for keyword in exclude_keywords):
                return False
            
            # For PLUS, require it to be exactly "plus" or start with "plus "
            if not (name == 'plus' or name.startswith('plus ') or 'plus supermarkt' in name):
                return False
        
        # Require supermarket-related categories
        supermarket_categories = [
            'supermarkets hypermarkets', 'market', 'grocery', 'food',
            'retail', 'shopping', 'supermarket'
        ]
        
        # Check if any category contains supermarket-related terms
        has_supermarket_category = False
        for category in categories:
            category_lower = category.lower()
            if any(sm_cat in category_lower for sm_cat in supermarket_categories):
                has_supermarket_category = True
                break
        
        # Require either proper category or exact brand match in name
        brand_in_name = brand.lower() in name
        
        return has_supermarket_category or brand_in_name

    def search_supermarkets(self, brand: str, center_lat: float, center_lon: float, 
                          radius: int = 10000, limit: int = 100) -> List[Dict]:
        """Search for supermarkets of a specific brand around a location.
        
        Args:
            brand: Supermarket brand name to search for
            center_lat: Latitude of search center
            center_lon: Longitude of search center
            radius: Search radius in meters (default: 10km)
            limit: Maximum number of results (default: 100)
            
        Returns:
            List of supermarket locations with their details
        """
        # Use fuzzy search with brand + city combination
        query = f"{brand} Leiden"
        search_url = f"{self.base_url}/{query}.json"
        
        params = {
            'key': self.api_key,
            'apiVersion': '1',
            'geobias': f'point:{center_lat},{center_lon}',
            'radius': radius,
            'limit': limit
        }
        
        try:
            print(f"Searching for {brand} supermarkets...")
            response = self.session.get(search_url, params=params)
            response.raise_for_status()
            
            data = response.json()
            results = []
            
            if 'results' in data:
                for result in data['results']:
                    # Get position data
                    position = result.get('position', {})
                    lat = position.get('lat')
                    lon = position.get('lon')
                    
                    if lat is None or lon is None:
                        continue
                    
                    # Filter to ensure we're in Leiden area (approximate bounding box)
                    if (52.13 <= lat <= 52.18) and (4.45 <= lon <= 4.55):
                        poi = result.get('poi', {})
                        address = result.get('address', {})
                        
                        # Apply filtering to exclude incorrect matches
                        if not self._is_valid_supermarket(poi, brand):
                            continue
                        
                        supermarket_data = {
                            'brand': brand,
                            'name': poi.get('name', ''),
                            'latitude': lat,
                            'longitude': lon,
                            'address': address.get('freeformAddress', ''),
                            'phone': poi.get('phone', ''),
                            'categories': poi.get('categories', []),
                            'id': result.get('id', ''),
                            'distance': result.get('dist', 0),
                            'score': result.get('score', 0)
                        }
                        results.append(supermarket_data)
            
            print(f"Found {len(results)} {brand} locations in Leiden")
            return results
            
        except requests.exceptions.RequestException as e:
            print(f"Error fetching data for {brand}: {e}")
            
            # Try alternative approach with category search
            try:
                print(f"Trying alternative search for {brand}...")
                return self._search_with_category(brand, center_lat, center_lon, radius)
            except Exception as e2:
                print(f"Alternative search also failed for {brand}: {e2}")
                return []
    
    def _search_with_category(self, brand: str, center_lat: float, center_lon: float, 
                            radius: int = 10000) -> List[Dict]:
        """Alternative search using category search endpoint.
        
        Args:
            brand: Supermarket brand name to search for
            center_lat: Latitude of search center
            center_lon: Longitude of search center
            radius: Search radius in meters
            
        Returns:
            List of supermarket locations with their details
        """
        category_url = f"{self.category_url}/{brand}.json"
        
        params = {
            'key': self.api_key,
            'apiVersion': '1',
            'geobias': f'point:{center_lat},{center_lon}',
            'radius': radius
        }
        
        response = self.session.get(category_url, params=params)
        response.raise_for_status()
        
        data = response.json()
        results = []
        
        if 'results' in data:
            for result in data['results']:
                position = result.get('position', {})
                lat = position.get('lat')
                lon = position.get('lon')
                
                if lat is None or lon is None:
                    continue
                
                # Filter to Leiden area
                if (52.13 <= lat <= 52.18) and (4.45 <= lon <= 4.55):
                    poi = result.get('poi', {})
                    address = result.get('address', {})
                    
                    # Apply filtering to exclude incorrect matches
                    if not self._is_valid_supermarket(poi, brand):
                        continue
                    
                    supermarket_data = {
                        'brand': brand,
                        'name': poi.get('name', ''),
                        'latitude': lat,
                        'longitude': lon,
                        'address': address.get('freeformAddress', ''),
                        'phone': poi.get('phone', ''),
                        'categories': poi.get('categories', []),
                        'id': result.get('id', ''),
                        'distance': result.get('dist', 0),
                        'score': result.get('score', 0)
                    }
                    results.append(supermarket_data)
        
        return results
    
    def fetch_all_supermarkets(self) -> List[Dict]:
        """Fetch all supermarket brands in Leiden.
        
        Returns:
            List of all supermarket locations
        """
        all_supermarkets = []
        
        for brand in SUPERMARKET_BRANDS:
            # Add delay between requests to respect API rate limits
            time.sleep(1)
            
            brand_results = self.search_supermarkets(
                brand=brand,
                center_lat=LEIDEN_CENTER['lat'],
                center_lon=LEIDEN_CENTER['lon']
            )
            all_supermarkets.extend(brand_results)
        
        return all_supermarkets


def save_to_json(data: List[Dict], filepath: str):
    """Save supermarket data to JSON file.
    
    Args:
        data: List of supermarket dictionaries
        filepath: Path to save JSON file
    """
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    
    print(f"Saved {len(data)} supermarkets to {filepath}")


def save_to_csv(data: List[Dict], filepath: str):
    """Save supermarket data to CSV file.
    
    Args:
        data: List of supermarket dictionaries
        filepath: Path to save CSV file
    """
    if not data:
        print("No data to save to CSV")
        return
    
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    
    df = pd.DataFrame(data)
    df.to_csv(filepath, index=False, encoding='utf-8')
    
    print(f"Saved {len(data)} supermarkets to {filepath}")


def load_from_json(filepath: str) -> Optional[List[Dict]]:
    """Load supermarket data from JSON file.
    
    Args:
        filepath: Path to JSON file
        
    Returns:
        List of supermarket dictionaries or None if file doesn't exist
    """
    if not os.path.exists(filepath):
        return None
    
    with open(filepath, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    print(f"Loaded {len(data)} supermarkets from {filepath}")
    return data


def load_from_csv(filepath: str) -> Optional[pd.DataFrame]:
    """Load supermarket data from CSV file.
    
    Args:
        filepath: Path to CSV file
        
    Returns:
        DataFrame with supermarket data or None if file doesn't exist
    """
    if not os.path.exists(filepath):
        return None
    
    df = pd.read_csv(filepath, encoding='utf-8')
    print(f"Loaded {len(df)} supermarkets from {filepath}")
    return df


def fetch_and_save_data(api_key: str, force_refresh: bool = False):
    """Main function to fetch supermarket data and save it locally.
    
    Args:
        api_key: TomTom API key
        force_refresh: If True, fetch fresh data even if files exist
    """
    # Check if data already exists
    if not force_refresh and os.path.exists(SUPERMARKETS_JSON):
        print("Supermarket data already exists. Use force_refresh=True to update.")
        return
    
    if not api_key or api_key == "YOUR_TOMTOM_API_KEY_HERE":
        print("Please set your TomTom API key in config.py or environment variable")
        return
    
    # Initialize API client and fetch data
    client = TomTomAPIClient(api_key)
    supermarkets = client.fetch_all_supermarkets()
    
    if supermarkets:
        # Save to both JSON and CSV formats
        save_to_json(supermarkets, SUPERMARKETS_JSON)
        save_to_csv(supermarkets, SUPERMARKETS_CSV)
        
        # Print summary
        brand_counts = {}
        for sm in supermarkets:
            brand = sm['brand']
            brand_counts[brand] = brand_counts.get(brand, 0) + 1
        
        print("\nSummary:")
        for brand, count in brand_counts.items():
            print(f"  {brand}: {count} locations")
        print(f"  Total: {len(supermarkets)} supermarkets")
    else:
        print("No supermarket data was fetched.")


if __name__ == "__main__":
    # Example usage
    import os
    
    # Try to get API key from environment variable first
    api_key = os.getenv('TOMTOM_API_KEY', TOMTOM_API_KEY)
    
    fetch_and_save_data(api_key, force_refresh=True)