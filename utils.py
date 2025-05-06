import os
import shutil
import time
import logging
import pytz
from datetime import datetime, timedelta
from functools import wraps
from flask import redirect, url_for, flash, current_app, abort
from flask_login import current_user
from app import db
from models import UserLog, BatchLog
from sqlalchemy.exc import OperationalError, SQLAlchemyError
from sqlalchemy import event
from sqlalchemy.engine import Engine

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def admin_required(f):
    """Decorator to require admin role for a view."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin():
            flash('Access denied. Admin privileges required.', 'danger')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated_function

def log_user_action(user_id, action, details, ip_address=None):
    """Log user actions to the database."""
    if not ip_address:
        # Try to get IP from Flask request
        try:
            from flask import request
            ip_address = request.remote_addr
        except:
            ip_address = 'unknown'
    
    log_entry = UserLog(
        user_id=user_id,
        action=action,
        details=details,
        ip_address=ip_address,
        timestamp=datetime.utcnow()
    )
    
    db.session.add(log_entry)
    try:
        db.session.commit()
    except:
        db.session.rollback()

def cleanup_temp_files():
    """Clean up temporary download files older than 1 hour."""
    temp_dir = current_app.config['TEMP_DIR']
    cutoff_time = datetime.utcnow() - timedelta(hours=1)
    deleted_count = 0
    
    # Start batch log
    batch_log = BatchLog(
        job_name='cleanup_temp_files',
        status='running',
        start_time=datetime.utcnow()
    )
    db.session.add(batch_log)
    db.session.commit()
    
    try:
        # Ensure temp directory exists
        if not os.path.exists(temp_dir):
            os.makedirs(temp_dir)
        
        # Get all files in the temp directory
        for filename in os.listdir(temp_dir):
            filepath = os.path.join(temp_dir, filename)
            
            # Check if it's a file and not a directory
            if os.path.isfile(filepath):
                # Get file modification time
                file_time = datetime.fromtimestamp(os.path.getmtime(filepath))
                
                # Delete if older than cutoff
                if file_time < cutoff_time:
                    os.remove(filepath)
                    deleted_count += 1
        
        # Update batch log with success
        batch_log.status = 'success'
        batch_log.details = f'Deleted {deleted_count} temporary files older than 1 hour'
        batch_log.affected_items = deleted_count
        batch_log.end_time = datetime.utcnow()
    except Exception as e:
        # Update batch log with error
        batch_log.status = 'failed'
        batch_log.details = f'Error cleaning up temporary files: {str(e)}'
        batch_log.end_time = datetime.utcnow()
    finally:
        db.session.commit()
    
    return deleted_count
