
from flask import render_template
from .web_app import app

# Only define the /home route, not / or index
@app.route('/home')
def homepage():
    return render_template('homepage.html')
