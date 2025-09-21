"""
Advanced coverage analysis module for supermarket accessibility in Leiden.
Provides detailed analysis of coverage gaps, accessibility metrics, and demographic insights.
"""

import geopandas as gpd
import pandas as pd
import numpy as np
from shapely.geometry import Point, Polygon, MultiPolygon
from shapely.ops import unary_union, voronoi_diagram
from typing import List, Dict, Tuple, Optional
import json
import os

from config import COVERAGE_RADIUS, LEIDEN_CENTER, BRAND_COLORS
from data_processor import SupermarketDataProcessor


class CoverageAnalyzer:
    """Advanced analysis of supermarket coverage and accessibility."""
    
    def __init__(self, data_processor: SupermarketDataProcessor):
        """Initialize the coverage analyzer.
        
        Args:
            data_processor: Initialized SupermarketDataProcessor with loaded data
        """
        self.data_processor = data_processor
        self.leiden_boundary = self._create_detailed_leiden_boundary()
    
    def _create_detailed_leiden_boundary(self) -> Polygon:
        """Create a more detailed boundary polygon for Leiden.
        
        Returns:
            Polygon representing Leiden's boundaries
        """
        # More detailed Leiden boundary approximation
        # These coordinates better follow the actual city boundaries
        leiden_coords = [
            (4.456, 52.130),  # Southwest
            (4.470, 52.125),  # South
            (4.490, 52.128),  # Southeast
            (4.520, 52.135),  # East
            (4.535, 52.145),  # Northeast corner
            (4.540, 52.160),  # North
            (4.535, 52.175),  # Northwest
            (4.520, 52.180),  # Northwest corner
            (4.480, 52.178),  # West
            (4.450, 52.170),  # West
            (4.440, 52.155),  # Southwest
            (4.445, 52.140),  # Southwest
            (4.456, 52.130)   # Close the polygon
        ]
        
        return Polygon(leiden_coords)
    
    def analyze_coverage_by_brand(self, radius: int = COVERAGE_RADIUS) -> Dict:
        """Analyze coverage statistics by brand.
        
        Args:
            radius: Coverage radius in meters
            
        Returns:
            Dictionary with coverage statistics by brand
        """
        if self.data_processor.supermarkets_gdf is None:
            return {}
        
        analysis = {}
        
        for brand in self.data_processor.supermarkets_df['brand'].unique():
            brand_data = self.data_processor.get_brand_data(brand)
            if brand_data is None or brand_data.empty:
                continue
            
            # Calculate coverage for this brand
            coverage_gdf = self.data_processor.create_coverage_zones([brand], radius)
            
            if not coverage_gdf.empty:
                # Convert to UTM for accurate area calculations
                coverage_utm = coverage_gdf.set_geometry('coverage_zone').to_crs('EPSG:32631')
                leiden_utm = gpd.GeoSeries([self.leiden_boundary], crs='EPSG:4326').to_crs('EPSG:32631')[0]
                
                # Calculate coverage area
                brand_coverage = unary_union(coverage_utm.geometry)
                covered_area = brand_coverage.intersection(leiden_utm)
                
                analysis[brand] = {
                    'store_count': len(brand_data),
                    'coverage_area_km2': covered_area.area / 1_000_000,
                    'coverage_percentage': (covered_area.area / leiden_utm.area) * 100,
                    'avg_distance_between_stores': self._calculate_avg_distance_between_stores(brand_data),
                    'color': BRAND_COLORS.get(brand, '#666666')
                }
        
        return analysis
    
    def _calculate_avg_distance_between_stores(self, brand_data: gpd.GeoDataFrame) -> float:
        """Calculate average distance between stores of the same brand.
        
        Args:
            brand_data: GeoDataFrame with store locations
            
        Returns:
            Average distance in meters
        """
        if len(brand_data) < 2:
            return 0.0
        
        distances = []
        points = brand_data.geometry.tolist()
        
        for i in range(len(points)):
            for j in range(i + 1, len(points)):
                distance = points[i].distance(points[j])
                distances.append(distance)
        
        return np.mean(distances) if distances else 0.0
    
    def find_coverage_gaps(self, radius: int = COVERAGE_RADIUS, 
                          min_gap_area: float = 10000) -> gpd.GeoDataFrame:
        """Find significant coverage gaps (grocery deserts).
        
        Args:
            radius: Coverage radius in meters
            min_gap_area: Minimum area in square meters to consider a significant gap
            
        Returns:
            GeoDataFrame with coverage gap polygons
        """
        uncovered = self.data_processor.calculate_uncovered_areas(None, radius)
        
        if uncovered is None or uncovered.is_empty:
            return gpd.GeoDataFrame()
        
        # Convert to UTM for area calculations
        uncovered_utm = gpd.GeoSeries([uncovered], crs='EPSG:4326').to_crs('EPSG:32631')[0]
        
        gaps = []
        
        if hasattr(uncovered_utm, 'geoms'):  # MultiPolygon
            for geom in uncovered_utm.geoms:
                if geom.area >= min_gap_area:
                    gaps.append(geom)
        else:  # Single Polygon
            if uncovered_utm.area >= min_gap_area:
                gaps.append(uncovered_utm)
        
        if not gaps:
            return gpd.GeoDataFrame()
        
        # Convert back to WGS84
        gaps_gdf = gpd.GeoDataFrame(
            {'gap_id': range(len(gaps)), 'area_m2': [g.area for g in gaps]},
            geometry=gaps,
            crs='EPSG:32631'
        ).to_crs('EPSG:4326')
        
        # Add gap center points for labeling
        gaps_gdf['center_lat'] = gaps_gdf.geometry.centroid.y
        gaps_gdf['center_lon'] = gaps_gdf.geometry.centroid.x
        gaps_gdf['area_km2'] = gaps_gdf['area_m2'] / 1_000_000
        
        return gaps_gdf
    
    def calculate_accessibility_score(self, point_lat: float, point_lon: float) -> Dict:
        """Calculate accessibility score for a specific location.
        
        Args:
            point_lat: Latitude of the point
            point_lon: Longitude of the point
            
        Returns:
            Dictionary with accessibility metrics
        """
        if self.data_processor.supermarkets_gdf is None:
            return {}
        
        # Create point in UTM for accurate distance calculations
        point = gpd.GeoSeries([Point(point_lon, point_lat)], crs='EPSG:4326').to_crs('EPSG:32631')[0]
        supermarkets_utm = self.data_processor.supermarkets_gdf.to_crs('EPSG:32631')
        
        # Calculate distances to all supermarkets
        distances = supermarkets_utm.geometry.distance(point)
        
        # Find closest supermarket overall
        closest_idx = distances.idxmin()
        closest_supermarket = supermarkets_utm.loc[closest_idx]
        closest_distance = distances[closest_idx]
        
        # Find closest supermarket by brand
        brand_distances = {}
        for brand in self.data_processor.supermarkets_df['brand'].unique():
            brand_mask = supermarkets_utm['brand'] == brand
            if brand_mask.any():
                brand_distances[brand] = distances[brand_mask].min()
        
        # Calculate accessibility metrics
        accessibility = {
            'closest_supermarket': {
                'brand': closest_supermarket['brand'],
                'name': closest_supermarket.get('name', ''),
                'distance_m': closest_distance,
                'within_500m': closest_distance <= 500,
                'within_1km': closest_distance <= 1000
            },
            'brand_distances': brand_distances,
            'supermarkets_within_500m': (distances <= 500).sum(),
            'supermarkets_within_1km': (distances <= 1000).sum(),
            'accessibility_score': self._calculate_access_score(distances)
        }
        
        return accessibility
    
    def _calculate_access_score(self, distances: pd.Series) -> float:
        """Calculate a normalized accessibility score (0-100).
        
        Args:
            distances: Series of distances to all supermarkets
            
        Returns:
            Accessibility score from 0 (poor) to 100 (excellent)
        """
        # Weight function: closer stores contribute more to the score
        weights = 1 / (1 + distances / 500)  # 500m reference distance
        raw_score = weights.sum()
        
        # Normalize to 0-100 scale (this is a simplified normalization)
        # In practice, you might calibrate this based on city-wide statistics
        max_possible_score = len(distances)  # Theoretical max if all stores were at same location
        normalized_score = min(100, (raw_score / max_possible_score) * 100)
        
        return normalized_score
    
    def create_accessibility_grid(self, grid_size: float = 0.005) -> gpd.GeoDataFrame:
        """Create a grid of accessibility scores across Leiden.
        
        Args:
            grid_size: Grid cell size in degrees (approximately 500m at this latitude)
            
        Returns:
            GeoDataFrame with grid cells and accessibility scores
        """
        if self.data_processor.supermarkets_gdf is None:
            return gpd.GeoDataFrame()
        
        # Get Leiden bounds
        bounds = self.leiden_boundary.bounds  # minx, miny, maxx, maxy
        
        # Create grid
        x_coords = np.arange(bounds[0], bounds[2], grid_size)
        y_coords = np.arange(bounds[1], bounds[3], grid_size)
        
        grid_cells = []
        for x in x_coords:
            for y in y_coords:
                # Create grid cell polygon
                cell = Polygon([
                    (x, y), (x + grid_size, y),
                    (x + grid_size, y + grid_size), (x, y + grid_size)
                ])
                
                # Check if cell intersects with Leiden boundary
                if cell.intersects(self.leiden_boundary):
                    # Calculate accessibility for cell center
                    center_lat = y + grid_size / 2
                    center_lon = x + grid_size / 2
                    
                    accessibility = self.calculate_accessibility_score(center_lat, center_lon)
                    
                    grid_cells.append({
                        'geometry': cell,
                        'center_lat': center_lat,
                        'center_lon': center_lon,
                        'accessibility_score': accessibility.get('accessibility_score', 0),
                        'closest_distance_m': accessibility.get('closest_supermarket', {}).get('distance_m', 9999),
                        'supermarkets_within_500m': accessibility.get('supermarkets_within_500m', 0)
                    })
        
        if not grid_cells:
            return gpd.GeoDataFrame()
        
        grid_gdf = gpd.GeoDataFrame(grid_cells, crs='EPSG:4326')
        return grid_gdf
    
    def generate_coverage_report(self, radius: int = COVERAGE_RADIUS) -> Dict:
        """Generate a comprehensive coverage analysis report.
        
        Args:
            radius: Coverage radius in meters
            
        Returns:
            Dictionary with comprehensive coverage statistics
        """
        if self.data_processor.supermarkets_gdf is None:
            return {}
        
        # Basic statistics
        basic_stats = self.data_processor.get_statistics()
        
        # Brand-specific analysis
        brand_analysis = self.analyze_coverage_by_brand(radius)
        
        # Coverage gaps
        gaps = self.find_coverage_gaps(radius)
        
        # Overall coverage
        total_coverage = self.data_processor.calculate_uncovered_areas(None, radius)
        leiden_utm = gpd.GeoSeries([self.leiden_boundary], crs='EPSG:4326').to_crs('EPSG:32631')[0]
        
        if total_coverage and not total_coverage.is_empty:
            uncovered_utm = gpd.GeoSeries([total_coverage], crs='EPSG:4326').to_crs('EPSG:32631')[0]
            uncovered_percentage = (uncovered_utm.area / leiden_utm.area) * 100
            covered_percentage = 100 - uncovered_percentage
        else:
            uncovered_percentage = 0
            covered_percentage = 100
        
        report = {
            'analysis_parameters': {
                'coverage_radius_m': radius,
                'total_area_km2': leiden_utm.area / 1_000_000
            },
            'overall_coverage': {
                'covered_percentage': covered_percentage,
                'uncovered_percentage': uncovered_percentage,
                'coverage_area_km2': (leiden_utm.area * covered_percentage / 100) / 1_000_000,
                'uncovered_area_km2': (leiden_utm.area * uncovered_percentage / 100) / 1_000_000
            },
            'basic_statistics': basic_stats,
            'brand_analysis': brand_analysis,
            'coverage_gaps': {
                'total_gaps': len(gaps) if not gaps.empty else 0,
                'total_gap_area_km2': gaps['area_km2'].sum() if not gaps.empty else 0,
                'largest_gap_km2': gaps['area_km2'].max() if not gaps.empty else 0
            },
            'recommendations': self._generate_recommendations(brand_analysis, gaps)
        }
        
        return report
    
    def _generate_recommendations(self, brand_analysis: Dict, gaps: gpd.GeoDataFrame) -> List[str]:
        """Generate recommendations based on coverage analysis.
        
        Args:
            brand_analysis: Brand-specific coverage analysis
            gaps: Coverage gaps GeoDataFrame
            
        Returns:
            List of recommendation strings
        """
        recommendations = []
        
        # Analyze coverage balance
        if brand_analysis:
            coverage_percentages = [data['coverage_percentage'] for data in brand_analysis.values()]
            avg_coverage = np.mean(coverage_percentages)
            
            if avg_coverage < 50:
                recommendations.append("Overall supermarket coverage is below 50%. Consider attracting more stores.")
            
            # Find underrepresented brands
            min_coverage_brand = min(brand_analysis.items(), key=lambda x: x[1]['coverage_percentage'])
            max_coverage_brand = max(brand_analysis.items(), key=lambda x: x[1]['coverage_percentage'])
            
            if min_coverage_brand[1]['coverage_percentage'] < max_coverage_brand[1]['coverage_percentage'] / 2:
                recommendations.append(f"{min_coverage_brand[0]} has significantly lower coverage than {max_coverage_brand[0]}.")
        
        # Analyze gaps
        if not gaps.empty:
            large_gaps = gaps[gaps['area_km2'] > 0.5]  # Gaps larger than 0.5 km²
            if not large_gaps.empty:
                recommendations.append(f"Found {len(large_gaps)} large coverage gaps (>0.5 km²) that could benefit from new stores.")
                
                # Suggest locations for new stores
                for idx, gap in large_gaps.iterrows():
                    recommendations.append(
                        f"Consider a new store near lat: {gap['center_lat']:.4f}, "
                        f"lon: {gap['center_lon']:.4f} (gap area: {gap['area_km2']:.2f} km²)"
                    )
        
        if not recommendations:
            recommendations.append("Coverage analysis shows good supermarket accessibility across Leiden.")
        
        return recommendations
    
    def export_analysis(self, output_dir: str = "output"):
        """Export coverage analysis results to files.
        
        Args:
            output_dir: Directory to save analysis files
        """
        os.makedirs(output_dir, exist_ok=True)
        
        # Generate comprehensive report
        report = self.generate_coverage_report()
        
        # Save report as JSON
        report_path = os.path.join(output_dir, "coverage_analysis_report.json")
        with open(report_path, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False, default=str)
        
        print(f"Coverage analysis report saved to: {report_path}")
        
        # Save coverage gaps as GeoJSON
        gaps = self.find_coverage_gaps()
        if not gaps.empty:
            gaps_path = os.path.join(output_dir, "coverage_gaps.geojson")
            gaps.to_file(gaps_path, driver='GeoJSON')
            print(f"Coverage gaps saved to: {gaps_path}")
        
        # Create accessibility grid and save
        grid = self.create_accessibility_grid()
        if not grid.empty:
            grid_path = os.path.join(output_dir, "accessibility_grid.geojson")
            grid.to_file(grid_path, driver='GeoJSON')
            print(f"Accessibility grid saved to: {grid_path}")


def analyze_supermarket_coverage(radius: int = COVERAGE_RADIUS) -> Dict:
    """Convenience function to perform complete coverage analysis.
    
    Args:
        radius: Coverage radius in meters
        
    Returns:
        Comprehensive coverage analysis report
    """
    from data_processor import load_processor
    
    processor = load_processor()
    if processor.supermarkets_df is None:
        print("No supermarket data available. Run tomtom_api.py first.")
        return {}
    
    analyzer = CoverageAnalyzer(processor)
    report = analyzer.generate_coverage_report(radius)
    
    return report


if __name__ == "__main__":
    # Example usage
    report = analyze_supermarket_coverage()
    
    if report:
        print("\n" + "="*50)
        print("LEIDEN SUPERMARKET COVERAGE ANALYSIS")
        print("="*50)
        
        overall = report.get('overall_coverage', {})
        print(f"\nOverall Coverage:")
        print(f"  Covered area: {overall.get('covered_percentage', 0):.1f}%")
        print(f"  Uncovered area: {overall.get('uncovered_percentage', 0):.1f}%")
        
        print(f"\nBrand Analysis:")
        for brand, data in report.get('brand_analysis', {}).items():
            print(f"  {brand}: {data['store_count']} stores, {data['coverage_percentage']:.1f}% coverage")
        
        gaps = report.get('coverage_gaps', {})
        print(f"\nCoverage Gaps:")
        print(f"  Number of gaps: {gaps.get('total_gaps', 0)}")
        print(f"  Total gap area: {gaps.get('total_gap_area_km2', 0):.2f} km²")
        
        print(f"\nRecommendations:")
        for rec in report.get('recommendations', []):
            print(f"  • {rec}")
        
        # Export analysis
        from data_processor import load_processor
        processor = load_processor()
        analyzer = CoverageAnalyzer(processor)
        analyzer.export_analysis()