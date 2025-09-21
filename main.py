#!/usr/bin/env python3
"""
Main application script for the Boodschappen Battlefield project.
Orchestrates data fetching, processing, analysis, and map generation.
"""

import os
import sys
import argparse
from typing import List, Optional
import json

# Add src directory to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from src.tomtom_api import fetch_and_save_data, TomTomAPIClient
from src.data_processor import load_processor, SupermarketDataProcessor
from src.map_generator import create_leiden_supermarket_map, SupermarketMapGenerator
from src.coverage_analyzer import CoverageAnalyzer, analyze_supermarket_coverage
from config import (
    TOMTOM_API_KEY, SUPERMARKET_BRANDS, COVERAGE_RADIUS,
    OUTPUT_MAP, SUPERMARKETS_JSON, SUPERMARKETS_CSV
)


def setup_environment():
    """Setup the environment and check requirements."""
    print("Boodschappen Battlefield - Leiden Supermarket Coverage Map")
    print("=" * 60)
    
    # Create necessary directories
    os.makedirs("data", exist_ok=True)
    os.makedirs("output", exist_ok=True)
    os.makedirs("assets", exist_ok=True)
    
    # Check if API key is configured
    api_key = os.getenv('TOMTOM_API_KEY', TOMTOM_API_KEY)
    if not api_key or api_key == "YOUR_TOMTOM_API_KEY_HERE":
        print("\n⚠️  WARNING: TomTom API key not configured!")
        print("Please set your API key in one of the following ways:")
        print("1. Set environment variable: export TOMTOM_API_KEY='your_key_here'")
        print("2. Edit config.py and replace 'YOUR_TOMTOM_API_KEY_HERE' with your key")
        print("3. Copy .env.example to .env and add your key there")
        print("\nYou can get a free API key at: https://developer.tomtom.com/")
        return False
    
    return True


def fetch_data(force_refresh: bool = False):
    """Fetch supermarket data from TomTom API.
    
    Args:
        force_refresh: Whether to fetch fresh data even if files exist
    """
    print("\n📡 Fetching supermarket data...")
    
    api_key = os.getenv('TOMTOM_API_KEY', TOMTOM_API_KEY)
    
    if not force_refresh and os.path.exists(SUPERMARKETS_JSON):
        print("✅ Data already exists. Use --force-refresh to update.")
        return True
    
    try:
        fetch_and_save_data(api_key, force_refresh=force_refresh)
        
        # Verify data was saved
        if os.path.exists(SUPERMARKETS_JSON):
            print("✅ Data fetching completed successfully!")
            return True
        else:
            print("❌ Data fetching failed - no output files created.")
            return False
            
    except Exception as e:
        print(f"❌ Error fetching data: {e}")
        return False


def analyze_data():
    """Analyze supermarket coverage data."""
    print("\n📊 Analyzing coverage data...")
    
    try:
        # Load and analyze data
        report = analyze_supermarket_coverage()
        
        if not report:
            print("❌ No data available for analysis.")
            return False
        
        # Display key results
        print("\n📈 Analysis Results:")
        print("-" * 30)
        
        # Overall statistics
        basic_stats = report.get('basic_statistics', {})
        print(f"Total supermarkets: {basic_stats.get('total_supermarkets', 0)}")
        print(f"Unique brands: {basic_stats.get('unique_brands', 0)}")
        
        # Coverage overview
        overall = report.get('overall_coverage', {})
        print(f"Area covered: {overall.get('covered_percentage', 0):.1f}%")
        print(f"Coverage radius: {report.get('analysis_parameters', {}).get('coverage_radius_m', 0)}m")
        
        # Brand breakdown
        print("\nBrand breakdown:")
        brand_analysis = report.get('brand_analysis', {})
        for brand, data in brand_analysis.items():
            print(f"  • {brand}: {data['store_count']} stores ({data['coverage_percentage']:.1f}% coverage)")
        
        # Coverage gaps
        gaps = report.get('coverage_gaps', {})
        if gaps.get('total_gaps', 0) > 0:
            print(f"\nCoverage gaps: {gaps['total_gaps']} areas ({gaps['total_gap_area_km2']:.2f} km²)")
        
        # Recommendations
        recommendations = report.get('recommendations', [])
        if recommendations:
            print("\n💡 Recommendations:")
            for rec in recommendations[:3]:  # Show first 3 recommendations
                print(f"  • {rec}")
        
        print("✅ Coverage analysis completed!")
        return True
        
    except Exception as e:
        print(f"❌ Error analyzing data: {e}")
        return False


def generate_map(brands: Optional[List[str]] = None, 
               show_coverage: bool = True,
               show_uncovered: bool = False,
               radius: int = COVERAGE_RADIUS):
    """Generate the interactive map.
    
    Args:
        brands: List of brands to include (None for all)
        show_coverage: Whether to show coverage zones
        show_uncovered: Whether to show uncovered areas (grocery deserts)
        radius: Coverage radius in meters
    """
    print("\n🗺️  Generating interactive map...")
    
    try:
        # Generate map
        map_path = create_leiden_supermarket_map(
            brands=brands,
            show_coverage=show_coverage,
            show_uncovered=show_uncovered,
            radius=radius
        )
        
        if map_path and os.path.exists(map_path):
            file_size = os.path.getsize(map_path) / 1024  # KB
            print(f"✅ Map generated successfully!")
            print(f"   📄 File: {map_path}")
            print(f"   📏 Size: {file_size:.1f} KB")
            print(f"   🌐 Open in browser to view the interactive map")
            return map_path
        else:
            print("❌ Map generation failed.")
            return None
            
    except Exception as e:
        print(f"❌ Error generating map: {e}")
        return None


def create_github_pages_setup():
    """Create files needed for GitHub Pages deployment."""
    print("\n🚀 Setting up GitHub Pages deployment...")
    
    try:
        # Create index.html that redirects to the map
        index_html = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Boodschappen Battlefield - Leiden Supermarket Map</title>
    <style>
        body {
            font-family: Arial, sans-serif;
            margin: 0;
            padding: 20px;
            background-color: #f5f5f5;
        }
        .container {
            max-width: 800px;
            margin: 0 auto;
            background: white;
            padding: 30px;
            border-radius: 10px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }
        h1 {
            color: #333;
            text-align: center;
            margin-bottom: 30px;
        }
        .description {
            font-size: 16px;
            line-height: 1.6;
            color: #666;
            margin-bottom: 30px;
        }
        .map-link {
            display: block;
            background-color: #007bff;
            color: white;
            padding: 15px 30px;
            text-decoration: none;
            border-radius: 5px;
            text-align: center;
            font-size: 18px;
            font-weight: bold;
            margin: 20px 0;
            transition: background-color 0.3s;
        }
        .map-link:hover {
            background-color: #0056b3;
        }
        .features {
            margin-top: 30px;
        }
        .features h3 {
            color: #333;
        }
        .features ul {
            list-style-type: none;
            padding: 0;
        }
        .features li {
            padding: 5px 0;
            color: #666;
        }
        .features li:before {
            content: "✓ ";
            color: #28a745;
            font-weight: bold;
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>🛒 Boodschappen Battlefield</h1>
        <div class="description">
            <p>An interactive map showing the "battle" of supermarket chains in Leiden, Netherlands. 
            Visualize coverage areas of major supermarket brands and discover areas with limited grocery access.</p>
        </div>
        
        <a href="output/leiden_supermarket_map.html" class="map-link">
            🗺️ View Interactive Map
        </a>
        
        <div class="features">
            <h3>Map Features:</h3>
            <ul>
                <li>Interactive markers for all supermarket locations</li>
                <li>Coverage zones showing 500m radius around each store</li>
                <li>Toggle layers by supermarket brand</li>
                <li>Highlighted "grocery deserts" with limited access</li>
                <li>Distance measurement tools</li>
                <li>Detailed store information in popups</li>
            </ul>
        </div>
        
        <div class="features">
            <h3>Supermarket Brands:</h3>
            <ul>
                <li>Albert Heijn (AH)</li>
                <li>Jumbo</li>
                <li>Lidl</li>
                <li>Dirk</li>
                <li>Aldi</li>
                <li>Spar</li>
            </ul>
        </div>
    </div>
</body>
</html>"""
        
        with open("index.html", "w", encoding="utf-8") as f:
            f.write(index_html)
        
        # Create _config.yml for Jekyll
        config_yml = """title: Boodschappen Battlefield
description: Interactive map of supermarket coverage in Leiden, Netherlands
theme: minima
plugins:
  - jekyll-feed

# Include HTML files in output
include:
  - output/
  - assets/

# Exclude development files
exclude:
  - src/
  - data/
  - requirements.txt
  - config.py
  - .env*
  - __pycache__/
  - "*.py"
"""
        
        with open("_config.yml", "w", encoding="utf-8") as f:
            f.write(config_yml)
        
        # Create deployment README
        deploy_readme = """# Deployment Instructions

## GitHub Pages Setup

1. Push all files to your GitHub repository
2. Go to repository Settings > Pages
3. Select "Deploy from a branch"
4. Choose "main" branch and "/ (root)" folder
5. Your map will be available at: https://USERNAME.github.io/REPOSITORY-NAME/

## Files for Deployment

- `index.html` - Landing page with map link
- `output/leiden_supermarket_map.html` - Interactive map
- `_config.yml` - Jekyll configuration
- All files in `assets/` directory (if any)

## Updating the Map

1. Run the main script with fresh data: `python main.py --force-refresh`
2. Commit and push the updated `output/leiden_supermarket_map.html`
3. GitHub Pages will automatically update

## Notes

- The map is self-contained and doesn't require server-side processing
- All data is embedded in the HTML file
- Works on mobile devices and all modern browsers
"""
        
        with open("DEPLOYMENT.md", "w", encoding="utf-8") as f:
            f.write(deploy_readme)
        
        print("✅ GitHub Pages setup completed!")
        print("   📄 Created: index.html")
        print("   📄 Created: _config.yml") 
        print("   📄 Created: DEPLOYMENT.md")
        print("   📖 See DEPLOYMENT.md for deployment instructions")
        
        return True
        
    except Exception as e:
        print(f"❌ Error setting up GitHub Pages: {e}")
        return False


def main():
    """Main application entry point."""
    parser = argparse.ArgumentParser(
        description="Generate interactive supermarket coverage map for Leiden",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py                           # Generate map with existing data
  python main.py --fetch                   # Fetch fresh data and generate map
  python main.py --analyze-only            # Only run coverage analysis
  python main.py --brands Jumbo "Albert Heijn"  # Map specific brands only
  python main.py --radius 1000             # Use 1km coverage radius
  python main.py --show-uncovered          # Include grocery deserts on map
  python main.py --deploy                  # Setup GitHub Pages deployment
        """
    )
    
    # Data options
    parser.add_argument('--fetch', action='store_true',
                       help='Fetch fresh data from TomTom API')
    parser.add_argument('--force-refresh', action='store_true',
                       help='Force refresh data even if files exist')
    
    # Analysis options
    parser.add_argument('--analyze-only', action='store_true',
                       help='Only run coverage analysis, don\'t generate map')
    
    # Map options
    parser.add_argument('--brands', nargs='+',
                       help='Include only specific brands (e.g., --brands Jumbo "Albert Heijn")')
    parser.add_argument('--radius', type=int, default=COVERAGE_RADIUS,
                       help=f'Coverage radius in meters (default: {COVERAGE_RADIUS})')
    parser.add_argument('--no-coverage', action='store_true',
                       help='Don\'t show coverage zones on map')
    parser.add_argument('--show-uncovered', action='store_true',
                       help='Show uncovered areas (grocery deserts) on map')
    
    # Deployment options
    parser.add_argument('--deploy', action='store_true',
                       help='Setup files for GitHub Pages deployment')
    
    args = parser.parse_args()
    
    # Setup environment
    if not setup_environment():
        return 1
    
    success = True
    
    # Fetch data if requested
    if args.fetch or args.force_refresh:
        if not fetch_data(force_refresh=args.force_refresh):
            success = False
    
    # Check if data exists
    if not os.path.exists(SUPERMARKETS_JSON) and not os.path.exists(SUPERMARKETS_CSV):
        print("\n❌ No supermarket data found!")
        print("Run with --fetch to download data from TomTom API")
        return 1
    
    # Run analysis
    if not analyze_data():
        success = False
    
    # Generate map (unless analyze-only)
    if not args.analyze_only:
        map_path = generate_map(
            brands=args.brands,
            show_coverage=not args.no_coverage,
            show_uncovered=args.show_uncovered,  # Default is False now
            radius=args.radius
        )
        if not map_path:
            success = False
    
    # Setup deployment if requested
    if args.deploy:
        if not create_github_pages_setup():
            success = False
    
    # Final status
    print("\n" + "=" * 60)
    if success:
        print("🎉 All operations completed successfully!")
        if not args.analyze_only:
            print(f"📍 Your interactive map is ready at: {OUTPUT_MAP}")
            print("🌐 Open the HTML file in a web browser to explore!")
        if args.deploy:
            print("🚀 GitHub Pages deployment files are ready!")
            print("📖 Check DEPLOYMENT.md for deployment instructions")
    else:
        print("⚠️  Some operations had errors. Check the output above.")
        return 1
    
    return 0


if __name__ == "__main__":
    sys.exit(main())