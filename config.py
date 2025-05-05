import os

# Base directory
BASE_DIR = os.path.abspath(os.path.dirname(__file__))

# Application configuration
SECRET_KEY = os.environ.get('SECRET_KEY', 'dev_secret_key')
DEBUG = os.environ.get('FLASK_DEBUG', True)

# Database configuration
SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL', 'sqlite:///' + os.path.join(BASE_DIR, 'app.db'))
SQLALCHEMY_TRACK_MODIFICATIONS = False

# Data directories
DATA_DIR = os.path.join(BASE_DIR, 'data')
GUEST_DATA_DIR = os.path.join(DATA_DIR, 'guest')
MEMBER_DATA_DIR = os.path.join(DATA_DIR, 'member')
TEMP_DIR = os.path.join(DATA_DIR, 'temp')

# Upload configuration
MAX_CONTENT_LENGTH = 100 * 1024 * 1024  # 100MB max upload size

# API configuration
API_TOKEN_EXPIRATION = 3600  # 1 hour

# File types
ALLOWED_EXTENSIONS = {'parquet'}

# Create data directories if they don't exist
for directory in [DATA_DIR, GUEST_DATA_DIR, MEMBER_DATA_DIR, TEMP_DIR]:
    if not os.path.exists(directory):
        os.makedirs(directory)
