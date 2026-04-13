# run.py  (sits at the root of backend/)
# This is the entry point for running the Flask backend API.
# It imports the application factory from api/app.py, creates the app, and runs it.

import sys
import os

# Add the project root to Python's search path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from backend.api.app import create_app

app = create_app()

if __name__ == "__main__":
    app.run(debug=True)