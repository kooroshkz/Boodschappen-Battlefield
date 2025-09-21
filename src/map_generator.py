"""
Interactive map generator using Folium for visualizing supermarket coverage in Leiden.
Creates an interactive HTML map with layers, markers, coverage zones, and filtering.
"""

import folium
from folium import plugins
import geopandas as gpd
import pandas as pd
import json
import os
from typing import List, Dict, Optional, Tuple
import base64
from io import StringIO

from config import (
    LEIDEN_CENTER, MAP_ZOOM_LEVEL, BRAND_COLORS, 
    COVERAGE_RADIUS, OUTPUT_MAP, SUPERMARKET_BRANDS
)
from data_processor import SupermarketDataProcessor


class SupermarketMapGenerator:
    """Generates interactive maps showing supermarket coverage in Leiden."""
    
    def __init__(self, data_processor: SupermarketDataProcessor):
        """Initialize the map generator.
        
        Args:
            data_processor: Initialized SupermarketDataProcessor with loaded data
        """
        self.data_processor = data_processor
        self.map = None
        self.layer_groups = {}
        
    def create_base_map(self) -> folium.Map:
        """Create the base Folium map centered on Leiden.
        
        Returns:
            Folium Map object
        """
        # Create base map
        self.map = folium.Map(
            location=[LEIDEN_CENTER['lat'], LEIDEN_CENTER['lon']],
            zoom_start=MAP_ZOOM_LEVEL,
            tiles='OpenStreetMap'  # Default street map
        )
        
        return self.map
    
    def add_supermarket_markers(self, brands: Optional[List[str]] = None):
        """Create brand layer groups for supermarket organization.
        Brand logos are now added as part of coverage circles.
        
        Args:
            brands: List of brands to include (None for all brands)
        """
        if self.data_processor.supermarkets_gdf is None:
            print("No supermarket data available")
            return
        
        # Create feature groups for each brand (for layer control)
        for brand in SUPERMARKET_BRANDS:
            if brand not in self.layer_groups:
                self.layer_groups[brand] = folium.FeatureGroup(name=f'{brand} Stores')
                self.layer_groups[brand].add_to(self.map)
        
        print("✅ Brand layer groups created")
    
    def add_coverage_circles(self, brands: Optional[List[str]] = None, 
                           radius: int = COVERAGE_RADIUS):
        """Add circular coverage zones with radial gradient transparency around supermarkets.
        Creates a gradient effect: high transparency at center, fading to transparent at edges.
        
        Args:
            brands: List of brands to include (None for all brands)
            radius: Coverage radius in meters
        """
        if self.data_processor.supermarkets_gdf is None:
            print("No supermarket data available")
            return
        
        # Convert to WGS84 for display
        gdf_display = self.data_processor.supermarkets_gdf.to_crs('EPSG:4326')
        
        # Filter by brands if specified
        if brands:
            mask = gdf_display['brand'].isin(brands)
            gdf_display = gdf_display[mask]
        
        print(f"🎯 Generating gradient coverage circles for {len(gdf_display)} supermarkets...")
        
        # Define gradient layers - from outer (least transparent) to inner (most transparent)
        # Decreased transparency values for more subtle effect
        gradient_layers = [
            {"radius_percent": 1.0, "opacity": 0.02},    # Outermost layer - very faint
            {"radius_percent": 0.85, "opacity": 0.04},   # 
            {"radius_percent": 0.7, "opacity": 0.06},    #
            {"radius_percent": 0.55, "opacity": 0.08},   #
            {"radius_percent": 0.4, "opacity": 0.10},    #
            {"radius_percent": 0.25, "opacity": 0.12},   #
            {"radius_percent": 0.1, "opacity": 0.15},    # Innermost layer - most visible but still subtle
        ]
        
        # Add coverage circles for each store
        for idx, store in gdf_display.iterrows():
            brand = store['brand']
            color = BRAND_COLORS.get(brand, '#666666')
            
            # Create brand-specific layer if not exists
            if brand not in self.layer_groups:
                self.layer_groups[brand] = folium.FeatureGroup(name=f'{brand} Stores')
                self.layer_groups[brand].add_to(self.map)
            
            # Convert store location to UTM for accurate buffer calculation
            store_point = gpd.GeoDataFrame([1], geometry=[store.geometry], crs='EPSG:4326')
            store_utm = store_point.to_crs('EPSG:32631')  # UTM zone 31N for Netherlands
            
            # Create tooltip with store info (only add to the outermost circle)
            tooltip_text = f"{brand} - {radius}m coverage\nStore: {store.get('name', 'Unknown')}"
            
            # Create concentric circles for gradient effect
            for i, layer in enumerate(gradient_layers):
                layer_radius = radius * layer["radius_percent"]
                layer_opacity = layer["opacity"]
                
                # Create circular buffer for this layer
                buffered = store_utm.geometry.buffer(layer_radius)
                buffered_wgs84 = buffered.to_crs('EPSG:4326')
                
                # Extract coordinates for folium
                if hasattr(buffered_wgs84.iloc[0], 'exterior'):
                    coords = list(buffered_wgs84.iloc[0].exterior.coords)
                    coords_folium = [(lat, lon) for lon, lat in coords]
                    
                    # Add circle with no border and specific opacity for gradient effect
                    circle = folium.Polygon(
                        locations=coords_folium,
                        color=color,
                        weight=0,  # No border
                        fillColor=color,
                        fillOpacity=layer_opacity,  # Varying opacity for gradient
                        opacity=0,  # No border opacity
                        popup=f"{brand} - {radius}m coverage" if i == 0 else None,  # Only outermost gets popup
                        tooltip=tooltip_text if i == 0 else None  # Only outermost gets tooltip
                    )
                    circle.add_to(self.layer_groups[brand])
            
            # Add brand logo in the center
            self._add_brand_logo(store, brand, color)
        
        print("✅ Gradient coverage circles added to map")
    
    def _add_brand_logo(self, store, brand: str, color: str):
        """Add brand logo or icon in the center of coverage circle.
        
        Args:
            store: Store data with geometry
            brand: Brand name
            color: Brand color
        """
        store_lat = store.geometry.y
        store_lon = store.geometry.x
        
        # Create popup content with store details
        popup_html = f"""
        <div style="width: 200px;">
            <h4 style="color: {color}; margin-bottom: 10px;">
                <b>{brand}</b>
            </h4>
            <p><b>Name:</b> {store.get('name', 'N/A')}</p>
            <p><b>Address:</b> {store.get('address', 'N/A')}</p>
            <p><b>Phone:</b> {store.get('phone', 'N/A')}</p>
            <p><b>Distance from center:</b> {store.get('distance', 'N/A')}m</p>
        </div>
        """
        
        # Create a brand logo marker without border
        brand_logo = folium.CircleMarker(
            location=[store_lat, store_lon],
            radius=8,  # Small radius for logo
            popup=folium.Popup(popup_html, max_width=250),
            tooltip=f"{brand} - {store.get('name', 'Store')}",
            color=color,  # Use brand color for border
            weight=0,  # No border
            fillColor=color,
            fillOpacity=1.0,  # Solid logo
            opacity=0  # No border opacity
        )
        
        # Add logo to the same brand layer
        if brand in self.layer_groups:
            brand_logo.add_to(self.layer_groups[brand])
    
    def add_coverage_zones(self, brands: Optional[List[str]] = None, 
                          radius: int = COVERAGE_RADIUS):
        """Add simple circular coverage zones around supermarkets (legacy method - use add_coverage_circles instead).
        
        Args:
            brands: List of brands to include (None for all brands)
            radius: Coverage radius in meters
        """
        # Just call the new method for consistency
        self.add_coverage_circles(brands, radius)
    
    def add_uncovered_areas(self, brands: Optional[List[str]] = None,
                           radius: int = COVERAGE_RADIUS):
        """Add uncovered areas (grocery deserts) to the map.
        
        Args:
            brands: List of brands to consider (None for all brands)
            radius: Coverage radius in meters
        """
        uncovered = self.data_processor.calculate_uncovered_areas(brands, radius)
        
        if uncovered is None or uncovered.is_empty:
            print("No uncovered areas found")
            return
        
        # Create uncovered areas layer
        uncovered_layer = folium.FeatureGroup(name='Grocery Deserts')
        uncovered_layer.add_to(self.map)
        
        # Handle different geometry types
        if hasattr(uncovered, 'geoms'):  # MultiPolygon
            for geom in uncovered.geoms:
                self._add_uncovered_polygon(geom, uncovered_layer)
        else:  # Single Polygon
            self._add_uncovered_polygon(uncovered, uncovered_layer)
    
    def _add_uncovered_polygon(self, polygon, layer):
        """Add a single uncovered polygon to the map.
        
        Args:
            polygon: Shapely Polygon geometry
            layer: Folium layer to add the polygon to
        """
        if hasattr(polygon, 'exterior'):
            coords = list(polygon.exterior.coords)
            coords_folium = [(lat, lon) for lon, lat in coords]
            
            folium.Polygon(
                locations=coords_folium,
                color='red',
                weight=2,
                fillColor='red',
                fillOpacity=0.3,
                popup="Grocery Desert - No supermarket within coverage radius",
                tooltip="Area with limited supermarket access"
            ).add_to(layer)
    
    def add_custom_controls(self):
        """Add custom controls and widgets to the map."""
        # Add layer control (overlays only, no base layers)
        layer_control = folium.LayerControl(collapsed=False)
        layer_control.add_to(self.map)
        
        # Add measure control for distance measurement
        measure = plugins.MeasureControl(
            primary_length_unit='meters',
            secondary_length_unit='kilometers',
            primary_area_unit='sqmeters',
            secondary_area_unit='hectares'
        )
        measure.add_to(self.map)
        
        # Add fullscreen control
        plugins.Fullscreen().add_to(self.map)
        
        # Add minimap
        minimap = plugins.MiniMap(
            tile_layer='OpenStreetMap',
            position='bottomright',
            width=150,
            height=150
        )
        minimap.add_to(self.map)
    
    def add_statistics_panel(self):
        """Add a statistics panel to the map."""
        stats = self.data_processor.get_statistics()
        
        # Create HTML for statistics
        stats_html = f"""
        <div style="position: fixed; 
                    top: 10px; left: 10px; width: 220px; height: auto;
                    background-color: white; border: 2px solid grey; z-index:9999; 
                    font-size: 12px; padding: 10px; border-radius: 5px;
                    box-shadow: 0 0 15px rgba(0,0,0,0.2);">
            <h4 style="margin-top: 0; margin-bottom: 8px;">Leiden Supermarkets</h4>
            <p style="margin: 3px 0;"><b>Total Stores:</b> {stats.get('total_supermarkets', 0)}</p>
            <p style="margin: 3px 0;"><b>Brands:</b> {stats.get('unique_brands', 0)}</p>
            <hr style="margin: 8px 0;">
            <h5 style="margin: 5px 0;">Brand Breakdown:</h5>
        """
        
        for brand, count in stats.get('brand_counts', {}).items():
            color = BRAND_COLORS.get(brand, '#666666')
            stats_html += f'<p style="margin: 1px 0;"><span style="color: {color};">●</span> {brand}: {count}</p>'
        
        if stats.get('coverage_area_km2', 0) > 0:
            stats_html += f"""
            <hr style="margin: 8px 0;">
            <p style="margin: 2px 0;"><b>Coverage:</b> {stats['coverage_area_km2']:.1f} km²</p>
            <p style="margin: 2px 0;"><b>Uncovered:</b> {stats['uncovered_area_km2']:.1f} km²</p>
            """
        
        stats_html += "</div>"
        
        # Add the HTML to the map
        self.map.get_root().html.add_child(folium.Element(stats_html))
    
    def generate_map(self, brands: Optional[List[str]] = None,
                    show_coverage: bool = True, show_uncovered: bool = False,
                    radius: int = COVERAGE_RADIUS) -> folium.Map:
        """Generate the complete interactive map.
        
        Args:
            brands: List of brands to include (None for all brands)
            show_coverage: Whether to show coverage zones
            show_uncovered: Whether to show uncovered areas (grocery deserts)
            radius: Coverage radius in meters
            
        Returns:
            Complete Folium map object
        """
        print("Generating interactive map...")
        
        # Create base map
        self.create_base_map()
        
        # Add supermarket markers
        self.add_supermarket_markers(brands)
        
        # Add coverage zones if requested
        if show_coverage:
            print("⭕ Using circular coverage zones...")
            self.add_coverage_circles(brands, radius)
        
        # Add uncovered areas if requested
        if show_uncovered:
            self.add_uncovered_areas(brands, radius)
        
        # Add controls and widgets
        self.add_custom_controls()
        self.add_statistics_panel()
        
        print("Map generation complete!")
        return self.map
    
    def save_map(self, filepath: str = OUTPUT_MAP):
        """Save the generated map to an HTML file.
        
        Args:
            filepath: Path to save the HTML file
        """
        if self.map is None:
            print("No map to save. Generate a map first.")
            return
        
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        self.map.save(filepath)
        print(f"Map saved to: {filepath}")
        
        # Get file size for user information
        file_size = os.path.getsize(filepath) / 1024  # KB
        print(f"File size: {file_size:.1f} KB")
    
    def add_brand_filter_widget(self):
        """Add an interactive brand filter widget (experimental)."""
        # This would require custom JavaScript - for now, we use layer control
        # Future enhancement: Add custom HTML/JS widget for dynamic filtering
        pass


def create_leiden_supermarket_map(brands: Optional[List[str]] = None,
                                show_coverage: bool = True,
                                show_uncovered: bool = False,
                                radius: int = COVERAGE_RADIUS,
                                save_path: str = OUTPUT_MAP) -> str:
    """Convenience function to create and save the complete map.
    
    Args:
        brands: List of brands to include (None for all brands)
        show_coverage: Whether to show coverage zones
        show_uncovered: Whether to show uncovered areas (grocery deserts)
        radius: Coverage radius in meters
        save_path: Path to save the HTML file
        
    Returns:
        Path to the saved HTML file
    """
    # Load data processor
    from data_processor import load_processor
    processor = load_processor()
    
    if processor.supermarkets_df is None:
        print("No supermarket data available. Run tomtom_api.py first.")
        return ""
    
    # Create map generator
    map_generator = SupermarketMapGenerator(processor)
    
    # Generate map
    map_generator.generate_map(brands, show_coverage, show_uncovered, radius)
    
    # Save map
    map_generator.save_map(save_path)
    
    return save_path


if __name__ == "__main__":
    # Example usage - create full map with simple circular coverage
    map_path = create_leiden_supermarket_map(
        brands=None,  # Include all brands
        show_coverage=True,
        show_uncovered=False,  # Grocery deserts off by default
        radius=COVERAGE_RADIUS
    )
    
    if map_path:
        print(f"\nInteractive map created: {map_path}")
        print("Open the HTML file in a web browser to view the map.")
        
        # Print some usage instructions
        print("\nMap Features:")
        print("- Click layer control (top right) to toggle brands on/off")
        print("- Use measure tool to measure distances")
        print("- Click markers for supermarket details")
        print("- Colored circles show coverage zones around each store")
        print("- Simple circular coverage with fading transparency")