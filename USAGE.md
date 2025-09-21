# Usage Instructions

## Quick Start

1. **Get a TomTom API Key**
   - Go to [TomTom Developer Portal](https://developer.tomtom.com/)
   - Sign up for a free account
   - Create an API key (free tier: 2,500 requests/day)

2. **Set up the environment**
   ```bash
   # Clone repository
   git clone https://github.com/kooroshkz/Boodschappen-Battlefield.git
   cd Boodschappen-Battlefield
   
   # Install dependencies
   pip install -r requirements.txt
   
   # Set API key
   export TOMTOM_API_KEY="your_api_key_here"
   ```

3. **Generate the map**
   ```bash
   # Fetch data and create map
   python main.py --fetch
   
   # Open the generated map
   open output/leiden_supermarket_map.html
   ```

## Command Examples

### Basic Usage
```bash
# Generate map with existing data
python main.py

# Fetch fresh data from API
python main.py --fetch

# Force refresh even if data exists
python main.py --force-refresh
```

### Customization
```bash
# Show only specific brands
python main.py --brands Jumbo "Albert Heijn"

# Use different coverage radius (in meters)
python main.py --radius 1000

# Hide coverage zones
python main.py --no-coverage

# Hide grocery deserts
python main.py --no-uncovered
```

### Analysis Only
```bash
# Run analysis without generating map
python main.py --analyze-only
```

### GitHub Pages Setup
```bash
# Setup deployment files
python main.py --deploy
```

## File Outputs

After running the script, you'll find:

- `data/supermarkets_leiden.json` - Raw supermarket data
- `data/supermarkets_leiden.csv` - Supermarket data in CSV format
- `output/leiden_supermarket_map.html` - Interactive map
- `output/coverage_analysis_report.json` - Detailed analysis report

## Troubleshooting

### API Key Issues
```bash
# Check if API key is set
echo $TOMTOM_API_KEY

# Alternative: set in config.py
# Edit config.py and replace TOMTOM_API_KEY value
```

### Import Errors
```bash
# Make sure all dependencies are installed
pip install -r requirements.txt

# Check Python version (requires 3.8+)
python --version
```

### No Data Found
```bash
# Fetch data first
python main.py --fetch

# Check if data files exist
ls -la data/
```

### Map Not Displaying
- Ensure output/leiden_supermarket_map.html exists
- Open in a modern web browser
- Check browser console for JavaScript errors

## Map Features Guide

### Layer Control
- Click the layers icon (top right) to toggle brands on/off
- Toggle base map styles (Street, Light, Dark)
- Show/hide coverage zones and grocery deserts

### Interactive Elements
- **Click markers** for store details
- **Use measure tool** for distance measurement
- **Zoom and pan** to explore different areas
- **Fullscreen mode** for better viewing

### Statistics Panel
- View real-time statistics in the top right
- Shows total stores, coverage percentages
- Brand breakdown with color coding

### Legend
- Bottom left shows color coding for brands
- Explains map symbols and zones