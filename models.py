from datetime import datetime
import pytz
from app import db, login_manager
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
import uuid
import secrets

# UTC timezone for database timestamps
def utcnow():
    return datetime.now(pytz.UTC)

# User roles
ROLE_GUEST = 'guest'
ROLE_MEMBER = 'member'
ROLE_ADMIN = 'admin'

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), nullable=False, default=ROLE_GUEST)
    download_count = db.Column(db.Integer, default=0)
    max_downloads = db.Column(db.Integer, default=100)
    created_at = db.Column(db.DateTime, default=utcnow)
    last_login = db.Column(db.DateTime)
    account_active = db.Column(db.Boolean, default=True)
    
    api_keys = db.relationship('ApiKey', backref='user', lazy='dynamic', cascade='all, delete-orphan')
    logs = db.relationship('UserLog', backref='user', lazy='dynamic', cascade='all, delete-orphan')
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
        
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def is_admin(self):
        return self.role == ROLE_ADMIN
    
    def is_member(self):
        return self.role == ROLE_MEMBER
    
    def can_download(self):
        return self.download_count < self.max_downloads
    
    def increment_download_count(self):
        self.download_count += 1
        db.session.commit()
    
    @property
    def is_active(self):
        """Required by Flask-Login, returns account status."""
        return self.account_active
        
    def __repr__(self):
        return f'<User {self.username}>'

@login_manager.user_loader
def load_user(id):
    try:
        # Try to get the user from the database
        return User.query.get(int(id))
    except Exception as e:
        # Log the error but don't crash
        print(f"Error loading user {id}: {str(e)}")
        return None  # Return None to indicate the user couldn't be loaded

class ApiKey(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(64), unique=True, nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow)
    last_used = db.Column(db.DateTime)
    is_active = db.Column(db.Boolean, default=True)
    
    @staticmethod
    def generate_key():
        return secrets.token_urlsafe(32)
    
    def __repr__(self):
        return f'<ApiKey {self.key[:8]}...>'

class Passphrase(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    passphrase = db.Column(db.String(128), unique=True, nullable=False)
    description = db.Column(db.String(256))
    created_at = db.Column(db.DateTime, default=utcnow)
    expires_at = db.Column(db.DateTime, nullable=True)
    is_active = db.Column(db.Boolean, default=True)
    
    def __repr__(self):
        return f'<Passphrase {self.passphrase[:10]}...>'

class FileMetadata(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    filename = db.Column(db.String(256), nullable=False)
    filepath = db.Column(db.String(512), nullable=False)
    file_type = db.Column(db.String(64), nullable=False)  # 'guest' or 'member'
    description = db.Column(db.Text)
    size_bytes = db.Column(db.Integer)
    data_date = db.Column(db.Date, nullable=True)
    uploaded_at = db.Column(db.DateTime, default=utcnow)
    uploaded_by = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    
    uploader = db.relationship('User', backref='uploaded_files')
    
    def __repr__(self):
        return f'<FileMetadata {self.filename}>'

class UserLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    action = db.Column(db.String(64), nullable=False)
    details = db.Column(db.Text)
    ip_address = db.Column(db.String(64))
    timestamp = db.Column(db.DateTime, default=utcnow)
    
    def __repr__(self):
        return f'<UserLog {self.action} by User {self.user_id}>'

class BatchLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    job_name = db.Column(db.String(64), nullable=False)
    status = db.Column(db.String(32), nullable=False)  # 'success', 'failed'
    details = db.Column(db.Text)
    affected_items = db.Column(db.Integer, default=0)
    start_time = db.Column(db.DateTime, default=utcnow)
    end_time = db.Column(db.DateTime)
    
    def __repr__(self):
        return f'<BatchLog {self.job_name} {self.status}>'
