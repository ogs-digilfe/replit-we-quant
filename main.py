
from app import app

if __name__ == "__main__":
    # Development settings
    app.run(host="0.0.0.0", port=5000, debug=True)
else:
    # Production settings - Gunicorn will use this
    app.debug = False
