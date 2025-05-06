import os
import logging
import pytz
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase
from flask_login import LoginManager
from apscheduler.schedulers.background import BackgroundScheduler
from werkzeug.middleware.proxy_fix import ProxyFix
from datetime import datetime

# Configure logging
logging.basicConfig(level=logging.DEBUG)

# Define base model class
class Base(DeclarativeBase):
    pass

# Initialize extensions
db = SQLAlchemy(model_class=Base)
login_manager = LoginManager()
scheduler = BackgroundScheduler({
    'apscheduler.timezone': pytz.UTC
})

# Create the Flask application
app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "dev_secret_key")
app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)

# Configure the application
app.config.from_object('config')

# Remove existing SQLALCHEMY_ENGINE_OPTIONS if any to avoid duplicates
if 'SQLALCHEMY_ENGINE_OPTIONS' in app.config:
    del app.config['SQLALCHEMY_ENGINE_OPTIONS']

# Configure database connection settings
app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {
    'pool_pre_ping': True,       # Check if connection is valid before using it
    'pool_recycle': 60,          # Recycle connections every 60 seconds (very conservative)
    'pool_timeout': 20,          # Wait 20 seconds for connection to be available
    'pool_size': 5,              # Maximum number of connections to keep
    'max_overflow': 5,           # Maximum number of connections above pool_size
    'poolclass': None,           # Use QueuePool by default  
    'execution_options': {
        "isolation_level": "READ COMMITTED"  # Good isolation level for web applications
    },
    'connect_args': {
        'connect_timeout': 10,       # Connection timeout in seconds
        'application_name': 'WE-QUANTS',  # Application name for easier identification in logs
        'keepalives': 1,             # Enable TCP keepalives
        'keepalives_idle': 30,       # Seconds of inactivity before sending keepalive
        'keepalives_interval': 10,   # Seconds between keepalive probes
        'keepalives_count': 5,       # Number of retransmissions of keepalives
        'sslmode': 'prefer',         # Prefer SSL but allow fallback to non-SSL
        'options': '-c statement_timeout=15000'  # 15 second statement timeout
    }
}

# Initialize extensions with the app
db.init_app(app)
login_manager.init_app(app)
login_manager.login_view = 'auth.login'
login_manager.login_message = 'Please log in to access this page.'

# Create data directories if they don't exist
with app.app_context():
    data_dir = app.config['DATA_DIR']
    guest_dir = app.config['GUEST_DATA_DIR']
    member_dir = app.config['MEMBER_DATA_DIR']
    temp_dir = app.config['TEMP_DIR']
    
    for directory in [data_dir, guest_dir, member_dir, temp_dir]:
        if not os.path.exists(directory):
            os.makedirs(directory)

# Import models and create tables
with app.app_context():
    from models import User, ApiKey, Passphrase, FileMetadata, UserLog, BatchLog
    db.create_all()

# Import and register blueprints
from routes import main_bp
from auth import auth_bp
from api import api_bp

app.register_blueprint(main_bp)
app.register_blueprint(auth_bp)
app.register_blueprint(api_bp, url_prefix='/api')

# Import and start scheduled jobs
from utils import cleanup_temp_files

def start_scheduler():
    if not scheduler.running:
        scheduler.add_job(cleanup_temp_files, 'interval', hours=2, id='cleanup_temp_files')
        scheduler.start()

def initialize():
    start_scheduler()

# Add context processor for templates
@app.context_processor
def utility_processor():
    return {
        'now': lambda: datetime.now(pytz.UTC)
    }

# Use with_app_context to initialize scheduler
with app.app_context():
    initialize()
