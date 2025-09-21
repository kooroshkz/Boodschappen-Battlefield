# Boodschappen Battlefield

🛒 **An interactive map showing the "battle" of supermarket chains in Leiden, Netherlands**

![Supermarket Coverage Map](https://img.shields.io/badge/Map-Interactive-blue) ![Python](https://img.shields.io/badge/Python-3.8+-green) ![License](https://img.shields.io/badge/License-MIT-yellow)

## 🎯 Project Overview

Boodschappen Battlefield visualizes the coverage areas of major supermarket chains (Jumbo, Albert Heijn, Lidl, Dirk, Aldi, Spar) in Leiden, Netherlands. The interactive map helps identify:

- 📍 **Supermarket locations** with brand-specific markers
- 🔵 **Coverage zones** showing 500m radius around each store  
- 🚨 **Grocery deserts** - areas with limited supermarket access
- 📊 **Coverage statistics** and accessibility analysis

## 🌐 View the Interactive Map

**[🗺️ Open Interactive Map](https://kooroshkz.github.io/Boodschappen-Battlefield/)**

## ✨ Features

### Interactive Map Features
- **Layer Control**: Toggle supermarket brands on/off
- **Coverage Zones**: Visual representation of 500m accessibility radius
- **Grocery Deserts**: Highlighted areas with limited access
- **Store Details**: Click markers for store information
- **Distance Measurement**: Built-in measurement tools
- **Multiple Map Styles**: Street, light, and dark themes

### Analysis Features
- Coverage percentage by brand
- Accessibility scoring for any location
- Coverage gap identification
- Statistical reporting
- Recommendations for improvement

## 🛠️ Tech Stack

- **Python 3.8+** with Folium for interactive maps
- **GeoPandas & Shapely** for geospatial analysis
- **TomTom Search API** for location data
- **OpenStreetMap** tiles for base maps
- **GitHub Pages** for hosting

## 📊 Data Sources

- **TomTom Search API**: Supermarket location data
- **OpenStreetMap**: Base map tiles
- **Local Storage**: JSON/CSV files for data persistence

## 🚀 Getting Started

### Prerequisites

```bash
# Install Python dependencies
pip install -r requirements.txt

# Get TomTom API key (free tier available)
# Sign up at: https://developer.tomtom.com/
```

### Setup

1. **Clone the repository**
   ```bash
   git clone https://github.com/kooroshkz/Boodschappen-Battlefield.git
   cd Boodschappen-Battlefield
   ```

2. **Configure API key**
   ```bash
   # Option 1: Environment variable
   export TOMTOM_API_KEY="your_api_key_here"
   
   # Option 2: Edit config.py
   # Replace 'YOUR_TOMTOM_API_KEY_HERE' with your key
   
   # Option 3: Create .env file
   cp .env.example .env
   # Edit .env and add your key
   ```

3. **Run the application**
   ```bash
   # Fetch data and generate map
   python main.py --fetch
   
   # Generate with specific brands only
   python main.py --brands Jumbo "Albert Heijn"
   
   # Use different coverage radius
   python main.py --radius 1000
   
   # Setup for GitHub Pages deployment
   python main.py --deploy
   ```

### Command Line Options

```bash
python main.py [options]

Data Options:
  --fetch              Fetch fresh data from TomTom API
  --force-refresh      Force refresh even if data exists

Analysis Options:
  --analyze-only       Only run analysis, don't generate map

Map Options:
  --brands BRAND [BRAND ...]  Include specific brands only
  --radius METERS      Coverage radius (default: 500)
  --no-coverage        Don't show coverage zones
  --no-uncovered       Don't show grocery deserts

Deployment:
  --deploy             Setup GitHub Pages files
```

## 📁 Project Structure

```
Boodschappen-Battlefield/
├── main.py                 # Main application script
├── config.py              # Configuration settings
├── requirements.txt       # Python dependencies
├── src/                   # Source code modules
│   ├── tomtom_api.py     # TomTom API integration
│   ├── data_processor.py # Data processing & analysis
│   ├── map_generator.py  # Interactive map generation
│   └── coverage_analyzer.py # Advanced coverage analysis
├── data/                  # Local data storage
│   ├── supermarkets_leiden.json
│   └── supermarkets_leiden.csv
├── output/               # Generated maps and reports
│   └── leiden_supermarket_map.html
└── assets/              # Static assets (logos, etc.)
```

## 🗺️ Map Layers

The interactive map includes several layers:

| Layer | Description | Toggle |
|-------|-------------|--------|
| **Supermarket Markers** | Brand-colored markers for each store | Per brand |
| **Coverage Zones** | 500m radius circles around stores | Per brand |
| **Grocery Deserts** | Areas >500m from any supermarket | Yes |
| **Base Maps** | Street, Light, Dark map styles | Yes |

## 📈 Coverage Analysis

The application provides detailed coverage analysis:

- **Overall Coverage**: Percentage of Leiden covered by supermarkets
- **Brand Analysis**: Coverage and store count per brand
- **Accessibility Scoring**: Custom scoring for any location
- **Coverage Gaps**: Identification of underserved areas
- **Recommendations**: Suggestions for improved coverage

## 🚀 Deployment

### GitHub Pages

The project is set up for easy deployment to GitHub Pages:

1. **Generate deployment files**
   ```bash
   python main.py --deploy
   ```

2. **Push to GitHub**
   ```bash
   git add .
   git commit -m "Add supermarket coverage map"
   git push origin main
   ```

3. **Enable GitHub Pages**
   - Go to repository Settings > Pages
   - Select "Deploy from a branch"
   - Choose "main" branch and "/ (root)" folder

Your map will be available at: `https://username.github.io/repository-name/`

### Local Hosting

For local development:

```bash
# Generate the map
python main.py

# Open in browser
open output/leiden_supermarket_map.html
```

## 🤝 Contributing

Contributions are welcome! Areas for improvement:

- **Additional Cities**: Extend to other Dutch cities
- **More Brands**: Include smaller supermarket chains
- **Better Boundaries**: Use official city boundary data
- **Demographics**: Add population density analysis
- **Transport**: Include public transport accessibility
- **Mobile App**: React Native or Flutter app

### Development Setup

```bash
# Fork and clone the repository
git clone https://github.com/yourusername/Boodschappen-Battlefield.git

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install development dependencies
pip install -r requirements.txt

# Make your changes and test
python main.py --fetch

# Submit a pull request
```

## 📊 Example Analysis Results

```
LEIDEN SUPERMARKET COVERAGE ANALYSIS
====================================

Overall Coverage:
  Covered area: 78.5%
  Uncovered area: 21.5%

Brand Analysis:
  Albert Heijn: 12 stores, 45.2% coverage
  Jumbo: 8 stores, 32.1% coverage
  Lidl: 6 stores, 28.7% coverage
  Dirk: 4 stores, 18.9% coverage
  Aldi: 3 stores, 15.4% coverage
  Spar: 2 stores, 8.1% coverage

Coverage Gaps:
  Number of gaps: 5
  Total gap area: 2.87 km²

Recommendations:
  • Consider a new store near lat: 52.1543, lon: 4.4823
  • Coverage analysis shows good supermarket accessibility
```

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- **TomTom** for providing the Search API
- **OpenStreetMap** contributors for map data
- **Folium** team for the excellent mapping library
- **GeoPandas** community for geospatial tools

## 📞 Contact

- **GitHub**: [@kooroshkz](https://github.com/kooroshkz)
- **Project**: [Boodschappen-Battlefield](https://github.com/kooroshkz/Boodschappen-Battlefield)

---

*Made with ❤️ for better grocery accessibility in Leiden*Boodschappen-Battlefield
A fun interactive map, showing the “battle” of supermarket chains (Jumbo, AH, Lidl, Dirk, Aldi, Spar). Visualizes their coverage areas and highlights empty spots with no easy grocery access.
