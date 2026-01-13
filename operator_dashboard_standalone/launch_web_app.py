#!/usr/bin/env python3
"""
Simple launcher for the Operator Dashboard Web Application.
This avoids import issues by running the web app as a module.
"""
import sys
import os

def main():
    # Change to the project root directory
    project_root = os.path.dirname(os.path.abspath(__file__))
    os.chdir(project_root)
    
    # Add the project root to Python path
    if project_root not in sys.path:
        sys.path.insert(0, project_root)
    
    print("Starting Orion Tech Operator Dashboard Web Application...")
    print("Project root:", project_root)
    
    try:
        # Import and run the Flask app
        from src.operator_html_generator.web_app import app
        
        print("Dashboard will be available at: http://localhost:5000/home")
        print("Press Ctrl+C to stop the server")
        
        # Run the Flask app
        app.run(debug=True, host='0.0.0.0', port=5000)
        
    except ImportError as e:
        print(f"Import error: {e}")
        print("Make sure all dependencies are installed and the project structure is correct.")
        return 1
    except Exception as e:
        print(f"Error starting web application: {e}")
        return 1

if __name__ == '__main__':
    sys.exit(main())
