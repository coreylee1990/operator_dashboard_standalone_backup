# Orion Tech Operator Dashboard - Web Application

This web application provides a modern web interface for the Orion Tech Operator Dashboard, preserving all existing functionality while adding a beautiful loading screen and web-based controls.

## Features

- 🌐 **Web Interface**: Modern, responsive web application
- 🎨 **Loading Screen**: Beautiful loading screen with Orion logo and progress tracking
- ⚡ **Real-time Status**: Live progress updates during dashboard generation
- 🔄 **Background Processing**: Non-blocking dashboard generation
- 📊 **Preserved Functionality**: All existing dashboard features maintained
- 🎯 **One-Click Generation**: Simple button to generate new dashboards
- 📱 **Responsive Design**: Works on desktop and mobile devices

## Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Run the Web Application

**Option A: Using the launcher script (Recommended)**
```bash
python run_web_dashboard.py
```

**Option B: Direct execution**
```bash
python src/operator_html_generator/web_app.py
```

### 3. Access the Dashboard

Open your web browser and navigate to:
```
http://localhost:5000
```

## How It Works

### Loading Screen
- Displays the Orion Tech logo with a pulsing animation
- Shows real-time progress during dashboard generation
- Automatically transitions to the main interface

### Main Interface
- **Generate Dashboard**: Creates a new operator analytics dashboard
- **View Dashboard**: Opens the generated dashboard in a new tab
- **Status Indicator**: Shows current generation status
- **Last Generated**: Displays when the dashboard was last created

### Dashboard Generation Process
1. Click "Generate Dashboard" button
2. Watch real-time progress updates
3. Once complete, click "View Dashboard" to see the results
4. The generated HTML file is saved to `reports/html_reports/operator_dashboard.html`

## API Endpoints

- `GET /` - Main web interface
- `GET /api/status` - Get generation status
- `POST /api/generate` - Start dashboard generation
- `GET /dashboard` - View generated dashboard
- `GET /logo` - Serve Orion logo

## File Structure

```
src/operator_html_generator/
├── web_app.py              # Flask web application
├── templates/
│   ├── web_dashboard.html  # Main web interface
│   └── no_dashboard.html   # Error page when no dashboard exists
├── static/                 # Static assets (CSS, JS)
├── orion-logo.svg         # Orion Tech logo
└── ...                    # All existing files preserved
```

## Preserved Functionality

All existing dashboard features are completely preserved:

- ✅ Operator status analysis
- ✅ Status transitions tracking
- ✅ Happy path progress metrics
- ✅ Risk assessment calculations
- ✅ Interactive data tables
- ✅ Charts and visualizations
- ✅ Export functionality (CSV, Excel, PDF, Print)
- ✅ Responsive design
- ✅ Dark/light theme toggle

## Troubleshooting

### Port Already in Use
If port 5000 is already in use, you can modify the port in `web_app.py`:
```python
app.run(debug=True, host='0.0.0.0', port=5001)  # Change to different port
```

### Missing Dependencies
If you get import errors, ensure all dependencies are installed:
```bash
pip install -r requirements.txt
```

### Logo Not Found
The application looks for the Orion logo in multiple locations:
1. `src/operator_html_generator/orion-logo.svg`
2. `misc/orion-logo.svg`

### Dashboard Generation Fails
Check the console output for detailed error messages. Common issues:
- Missing data files
- Permission issues with output directory
- Python path issues

## Development

### Adding New Features
The web application is built on top of the existing system, so you can:
1. Modify `web_app.py` to add new routes
2. Update `web_dashboard.html` for UI changes
3. Add new API endpoints for additional functionality

### Customization
- Colors: Modify CSS variables in `web_dashboard.html`
- Logo: Replace `orion-logo.svg` with your own logo
- Styling: Update CSS in the template files

## Security Notes

- The web application runs on `0.0.0.0:5000` by default (accessible from any network interface)
- For production use, consider:
  - Using a reverse proxy (nginx, Apache)
  - Adding authentication
  - Running on HTTPS
  - Restricting network access

## Support

For issues or questions:
1. Check the console output for error messages
2. Verify all dependencies are installed
3. Ensure data files are in the correct locations
4. Check file permissions for output directories 