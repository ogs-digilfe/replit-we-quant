import os
import shutil
import time
import logging
import pytz
import functools
from datetime import datetime, timedelta
from functools import wraps
from flask import redirect, url_for, flash, current_app, abort, request
from flask_login import current_user
from app import db
from models import UserLog, BatchLog
from sqlalchemy.exc import OperationalError, SQLAlchemyError, DBAPIError
from sqlalchemy import event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import scoped_session, sessionmaker
from sqlalchemy import create_engine
from contextlib import contextmanager

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Max retry attempts for database operations
MAX_RETRIES = 3
RETRY_DELAY = 0.5  # seconds

def with_db_retry(f):
    """Decorator to add retry logic to database operations."""
    @functools.wraps(f)
    def wrapper(*args, **kwargs):
        retries = 0
        last_error = None
        
        while retries < MAX_RETRIES:
            try:
                return f(*args, **kwargs)
            except (OperationalError, DBAPIError) as e:
                last_error = e
                retries += 1
                if retries < MAX_RETRIES:
                    logger.warning(f"Database operation failed, retrying ({retries}/{MAX_RETRIES}): {str(e)}")
                    time.sleep(RETRY_DELAY * retries)  # Exponential backoff
                    # Manually rollback any failed transaction
                    try:
                        db.session.rollback()
                    except:
                        pass
                else:
                    logger.error(f"Database operation failed after {MAX_RETRIES} retries: {str(e)}")
        
        # If we get here, all retries failed
        if hasattr(db, 'session'):
            try:
                db.session.rollback()
            except:
                pass
        
        # Re-raise the last error
        raise last_error
    
    return wrapper

def admin_required(f):
    """Decorator to require admin role for a view."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin():
            flash('Access denied. Admin privileges required.', 'danger')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated_function

@with_db_retry
def log_user_action(user_id, action, details, ip_address=None):
    """Log user actions to the database."""
    if not ip_address:
        # Try to get IP from Flask request
        try:
            ip_address = request.remote_addr
        except:
            ip_address = 'unknown'
    
    log_entry = UserLog(
        user_id=user_id,
        action=action,
        details=details,
        ip_address=ip_address,
        timestamp=datetime.now(pytz.UTC)
    )
    
    db.session.add(log_entry)
    try:
        db.session.commit()
    except Exception as e:
        logger.error(f"Failed to log user action: {str(e)}")
        db.session.rollback()
        raise

@with_db_retry
def cleanup_temp_files():
    """Clean up temporary download files older than 1 hour."""
    temp_dir = current_app.config['TEMP_DIR']
    cutoff_time = datetime.now(pytz.UTC) - timedelta(hours=1)
    deleted_count = 0
    
    # Start batch log
    batch_log = BatchLog(
        job_name='cleanup_temp_files',
        status='running',
        start_time=datetime.now(pytz.UTC)
    )
    db.session.add(batch_log)
    try:
        db.session.commit()
    except Exception as e:
        logger.error(f"Failed to create batch log: {str(e)}")
        db.session.rollback()
        raise
    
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
        batch_log.end_time = datetime.now(pytz.UTC)
    except Exception as e:
        # Update batch log with error
        logger.error(f"Error cleaning up temp files: {str(e)}")
        batch_log.status = 'failed'
        batch_log.details = f'Error cleaning up temporary files: {str(e)}'
        batch_log.end_time = datetime.now(pytz.UTC)
    finally:
        try:
            db.session.commit()
        except Exception as commit_err:
            logger.error(f"Failed to update batch log: {str(commit_err)}")
            db.session.rollback()
    
    return deleted_count
