"""
Data processing module for supermarket location analysis.
Handles loading, processing, and geometric operations for coverage analysis.
"""

import json
import pandas as pd
import geopandas as gpd
import numpy as np
from shapely.geometry import Point, Polygon, MultiPolygon
from shapely.ops import unary_union
from typing import List, Dict, Tuple, Optional
import os

from config import (
    SUPERMARKETS_JSON, SUPERMARKETS_CSV, COVERAGE_RADIUS, 
    BRAND_COLORS, LEIDEN_CENTER
)


class SupermarketDataProcessor:
    """Handles processing and analysis of supermarket location data."""
    
    def __init__(self):
        """Initialize the data processor."""
        self.supermarkets_df = None
        self.supermarkets_gdf = None
        
    def load_data(self, source: str = "json") -> bool:
        """Load supermarket data from file.
        
        Args:
            source: Data source format ("json" or "csv")
            
        Returns:
            True if data loaded successfully, False otherwise
        """
        try:
            if source.lower() == "json":
                if not os.path.exists(SUPERMARKETS_JSON):
                    print(f"JSON file not found: {SUPERMARKETS_JSON}")
                    return False
                
                with open(SUPERMARKETS_JSON, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                self.supermarkets_df = pd.DataFrame(data)
                
            elif source.lower() == "csv":
                if not os.path.exists(SUPERMARKETS_CSV):
                    print(f"CSV file not found: {SUPERMARKETS_CSV}")
                    return False
                
                self.supermarkets_df = pd.read_csv(SUPERMARKETS_CSV, encoding='utf-8')
            
            else:
                print(f"Unsupported source format: {source}")
                return False
            
            # Convert to GeoDataFrame
            self._create_geodataframe()
            
            print(f"Loaded {len(self.supermarkets_df)} supermarkets from {source.upper()}")
            return True
            
        except Exception as e:
            print(f"Error loading data: {e}")
            return False
    
    def _create_geodataframe(self):
        """Convert DataFrame to GeoDataFrame with Point geometries."""
        if self.supermarkets_df is None or self.supermarkets_df.empty:
            return
        
        # Create Point geometries from latitude/longitude
        geometry = [
            Point(lon, lat) for lon, lat in 
            zip(self.supermarkets_df['longitude'], self.supermarkets_df['latitude'])
        ]
        
        # Create GeoDataFrame with WGS84 CRS
        self.supermarkets_gdf = gpd.GeoDataFrame(
            self.supermarkets_df, 
            geometry=geometry, 
            crs='EPSG:4326'  # WGS84
        )
        
        # Convert to UTM for accurate distance calculations (Netherlands: UTM Zone 31N)
        self.supermarkets_gdf = self.supermarkets_gdf.to_crs('EPSG:32631')
    
    def get_brand_data(self, brand: str) -> Optional[gpd.GeoDataFrame]:
        """Get data for a specific supermarket brand.
        
        Args:
            brand: Brand name to filter by
            
        Returns:
            GeoDataFrame containing only the specified brand's locations
        """
        if self.supermarkets_gdf is None:
            print("No data loaded. Call load_data() first.")
            return None
        
        brand_data = self.supermarkets_gdf[
            self.supermarkets_gdf['brand'].str.contains(brand, case=False, na=False)
        ]
        
        return brand_data if not brand_data.empty else None
    
    def create_coverage_zones(self, brands: Optional[List[str]] = None, 
                            radius: int = COVERAGE_RADIUS) -> gpd.GeoDataFrame:
        """Create coverage zones (circles) around supermarkets.
        
        Args:
            brands: List of brands to include (None for all brands)
            radius: Coverage radius in meters
            
        Returns:
            GeoDataFrame with coverage zone polygons
        """
        if self.supermarkets_gdf is None:
            print("No data loaded. Call load_data() first.")
            return gpd.GeoDataFrame()
        
        # Filter by brands if specified
        if brands:
            mask = self.supermarkets_gdf['brand'].isin(brands)
            filtered_gdf = self.supermarkets_gdf[mask].copy()
        else:
            filtered_gdf = self.supermarkets_gdf.copy()
        
        if filtered_gdf.empty:
            return gpd.GeoDataFrame()
        
        # Create circular buffers (coverage zones)
        filtered_gdf['coverage_zone'] = filtered_gdf.geometry.buffer(radius)
        
        # Convert back to WGS84 for display
        coverage_gdf = filtered_gdf.set_geometry('coverage_zone').to_crs('EPSG:4326')
        
        return coverage_gdf
    
    def calculate_uncovered_areas(self, brands: Optional[List[str]] = None,
                                radius: int = COVERAGE_RADIUS) -> Optional[Polygon]:
        """Calculate areas not covered by any supermarket.
        
        Args:
            brands: List of brands to consider (None for all brands)
            radius: Coverage radius in meters
            
        Returns:
            Polygon representing uncovered areas within Leiden
        """
        if self.supermarkets_gdf is None:
            print("No data loaded. Call load_data() first.")
            return None
        
        # Create Leiden boundary (approximate rectangular area)
        leiden_bounds = self._create_leiden_boundary()
        
        # Get coverage zones
        coverage_gdf = self.create_coverage_zones(brands, radius)
        
        if coverage_gdf.empty:
            return leiden_bounds
        
        # Convert to UTM for accurate calculations
        leiden_bounds_utm = gpd.GeoSeries([leiden_bounds], crs='EPSG:4326').to_crs('EPSG:32631')[0]
        coverage_utm = coverage_gdf.set_geometry('coverage_zone').to_crs('EPSG:32631')
        
        # Union all coverage zones
        all_coverage = unary_union(coverage_utm.geometry)
        
        # Calculate uncovered area
        uncovered_utm = leiden_bounds_utm.difference(all_coverage)
        
        # Convert back to WGS84
        if uncovered_utm.is_empty:
            return None
        
        uncovered_gdf = gpd.GeoSeries([uncovered_utm], crs='EPSG:32631').to_crs('EPSG:4326')
        return uncovered_gdf[0]
    
    def _create_leiden_boundary(self) -> Polygon:
        """Create an approximate boundary polygon for Leiden.
        
        Returns:
            Polygon representing Leiden's approximate boundaries
        """
        # Leiden approximate bounding box
        # These coordinates roughly encompass the main urban area of Leiden
        leiden_coords = [
            (4.45, 52.13),  # Southwest
            (4.55, 52.13),  # Southeast  
            (4.55, 52.18),  # Northeast
            (4.45, 52.18),  # Northwest
            (4.45, 52.13)   # Close the polygon
        ]
        
        return Polygon(leiden_coords)
    
    def get_statistics(self) -> Dict:
        """Get statistics about the loaded supermarket data.
        
        Returns:
            Dictionary containing various statistics
        """
        if self.supermarkets_df is None:
            return {}
        
        stats = {
            'total_supermarkets': len(self.supermarkets_df),
            'unique_brands': self.supermarkets_df['brand'].nunique(),
            'brand_counts': self.supermarkets_df['brand'].value_counts().to_dict(),
            'coverage_area_km2': 0,  # Will be calculated if needed
            'uncovered_area_km2': 0  # Will be calculated if needed
        }
        
        # Calculate coverage statistics
        try:
            # Total coverage area (union of all coverage zones)
            coverage_gdf = self.create_coverage_zones()
            if not coverage_gdf.empty:
                coverage_utm = coverage_gdf.set_geometry('coverage_zone').to_crs('EPSG:32631')
                total_coverage = unary_union(coverage_utm.geometry)
                stats['coverage_area_km2'] = total_coverage.area / 1_000_000  # Convert to km²
                
                # Uncovered area
                uncovered = self.calculate_uncovered_areas()
                if uncovered and not uncovered.is_empty:
                    uncovered_utm = gpd.GeoSeries([uncovered], crs='EPSG:4326').to_crs('EPSG:32631')[0]
                    stats['uncovered_area_km2'] = uncovered_utm.area / 1_000_000
                
        except Exception as e:
            print(f"Error calculating coverage statistics: {e}")
        
        return stats
    
    def get_brand_colors(self) -> Dict[str, str]:
        """Get color mapping for brands.
        
        Returns:
            Dictionary mapping brand names to colors
        """
        return BRAND_COLORS.copy()
    
    def filter_by_distance(self, center_lat: float, center_lon: float, 
                         max_distance: float) -> gpd.GeoDataFrame:
        """Filter supermarkets by distance from a center point.
        
        Args:
            center_lat: Latitude of center point
            center_lon: Longitude of center point  
            max_distance: Maximum distance in meters
            
        Returns:
            Filtered GeoDataFrame
        """
        if self.supermarkets_gdf is None:
            return gpd.GeoDataFrame()
        
        # Create center point in UTM
        center_point = gpd.GeoSeries([Point(center_lon, center_lat)], crs='EPSG:4326').to_crs('EPSG:32631')[0]
        
        # Calculate distances
        distances = self.supermarkets_gdf.geometry.distance(center_point)
        
        # Filter by distance
        mask = distances <= max_distance
        return self.supermarkets_gdf[mask].to_crs('EPSG:4326')
    
    def export_for_web(self, output_path: str, format: str = "geojson"):
        """Export processed data for web visualization.
        
        Args:
            output_path: Path to save the exported data
            format: Export format ("geojson", "json", or "csv")
        """
        if self.supermarkets_gdf is None:
            print("No data to export. Load data first.")
            return
        
        # Convert to WGS84 for web use
        web_gdf = self.supermarkets_gdf.to_crs('EPSG:4326')
        
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        
        if format.lower() == "geojson":
            web_gdf.to_file(output_path, driver='GeoJSON')
        elif format.lower() == "json":
            # Convert to regular JSON with lat/lon
            data = []
            for _, row in web_gdf.iterrows():
                record = row.drop('geometry').to_dict()
                record['latitude'] = row.geometry.y
                record['longitude'] = row.geometry.x
                data.append(record)
            
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
        elif format.lower() == "csv":
            # Convert to CSV with lat/lon columns
            df_export = web_gdf.drop(columns=['geometry']).copy()
            df_export['latitude'] = web_gdf.geometry.y
            df_export['longitude'] = web_gdf.geometry.x
            df_export.to_csv(output_path, index=False)
        
        print(f"Exported data to {output_path} in {format.upper()} format")


def load_processor() -> SupermarketDataProcessor:
    """Convenience function to load a data processor with data.
    
    Returns:
        Initialized SupermarketDataProcessor with loaded data
    """
    processor = SupermarketDataProcessor()
    
    # Try to load from JSON first, then CSV
    if not processor.load_data("json"):
        if not processor.load_data("csv"):
            print("No supermarket data found. Run tomtom_api.py first to fetch data.")
            return processor
    
    return processor


if __name__ == "__main__":
    # Example usage
    processor = load_processor()
    
    if processor.supermarkets_df is not None:
        stats = processor.get_statistics()
        print("\nSupermarket Statistics:")
        print(f"Total supermarkets: {stats['total_supermarkets']}")
        print(f"Unique brands: {stats['unique_brands']}")
        print("\nBrand breakdown:")
        for brand, count in stats['brand_counts'].items():
            print(f"  {brand}: {count}")
        
        if stats['coverage_area_km2'] > 0:
            print(f"\nCoverage area: {stats['coverage_area_km2']:.2f} km²")
            print(f"Uncovered area: {stats['uncovered_area_km2']:.2f} km²")