from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_user, logout_user, current_user, login_required
from werkzeug.security import check_password_hash
from app import db
from models import User, ApiKey, Passphrase, UserLog, ROLE_GUEST, ROLE_MEMBER, ROLE_ADMIN
from utils import log_user_action

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    """User login page."""
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        remember = 'remember' in request.form
        
        user = User.query.filter_by(username=username).first()
        
        if not user or not user.check_password(password):
            flash('Invalid username or password.', 'danger')
            return render_template('login.html')
        
        # is_active is now a property that returns account_active
        if not user.is_active:
            flash('Your account is disabled. Please contact the administrator.', 'danger')
            return render_template('login.html')
        
        login_user(user, remember=remember)
        user.last_login = datetime.utcnow()
        db.session.commit()
        
        log_user_action(user.id, 'login', 'User logged in')
        
        next_page = request.args.get('next')
        if not next_page or not next_page.startswith('/'):
            next_page = url_for('main.dashboard')
        
        flash(f'Welcome, {user.username}!', 'success')
        return redirect(next_page)
    
    return render_template('login.html')

@auth_bp.route('/login/api', methods=['POST'])
def login_api():
    """Login with API key."""
    api_key = request.form.get('api_key')
    
    if not api_key:
        flash('API key is required.', 'danger')
        return render_template('login.html')
    
    api_key_obj = ApiKey.query.filter_by(key=api_key, is_active=True).first()
    
    if not api_key_obj:
        flash('Invalid or inactive API key.', 'danger')
        return render_template('login.html')
    
    user = User.query.get(api_key_obj.user_id)
    
    if not user or not user.is_active:
        flash('User account is inactive or does not exist.', 'danger')
        return render_template('login.html')
    
    login_user(user)
    user.last_login = datetime.utcnow()
    api_key_obj.last_used = datetime.utcnow()
    db.session.commit()
    
    log_user_action(user.id, 'login_api', 'User logged in with API key')
    
    flash(f'Welcome, {user.username}!', 'success')
    return redirect(url_for('main.dashboard'))

@auth_bp.route('/logout')
@login_required
def logout():
    """User logout."""
    log_user_action(current_user.id, 'logout', 'User logged out')
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('main.index'))

@auth_bp.route('/signup', methods=['GET', 'POST'])
def signup():
    """User signup page."""
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        role = request.form.get('role', ROLE_GUEST)
        passphrase = request.form.get('passphrase', '')
        
        # Check if username or email exists
        if User.query.filter_by(username=username).first():
            flash('Username already exists.', 'danger')
            return render_template('signup.html')
        
        if User.query.filter_by(email=email).first():
            flash('Email already registered.', 'danger')
            return render_template('signup.html')
        
        # Check if trying to register as a member
        if role == ROLE_MEMBER:
            valid_passphrase = Passphrase.query.filter_by(
                passphrase=passphrase, 
                is_active=True
            ).first()
            
            if not valid_passphrase:
                flash('Invalid passphrase for member registration.', 'danger')
                return render_template('signup.html')
        
        # Create new user
        user = User(
            username=username,
            email=email,
            role=role,
            max_downloads=100 if role == ROLE_MEMBER else 10
        )
        user.set_password(password)
        
        db.session.add(user)
        db.session.commit()
        
        # Generate API key for the user
        api_key = ApiKey(user_id=user.id, key=ApiKey.generate_key())
        db.session.add(api_key)
        db.session.commit()
        
        log_user_action(user.id, 'signup', f'New user registered with role {role}')
        
        # Log in the new user
        login_user(user)
        
        flash(f'Welcome, {user.username}! Your API key is: {api_key.key}', 'success')
        return redirect(url_for('main.dashboard'))
    
    return render_template('signup.html')

@auth_bp.route('/apikey/regenerate', methods=['POST'])
@login_required
def regenerate_apikey():
    """Regenerate API key for the current user."""
    # Get current API key
    api_key = ApiKey.query.filter_by(user_id=current_user.id, is_active=True).first()
    
    if api_key:
        # Deactivate current key
        api_key.is_active = False
    
    # Generate new key
    new_key = ApiKey(user_id=current_user.id, key=ApiKey.generate_key())
    db.session.add(new_key)
    db.session.commit()
    
    log_user_action(current_user.id, 'regenerate_apikey', 'API key regenerated')
    
    flash(f'Your new API key is: {new_key.key}', 'success')
    return redirect(url_for('main.profile'))

@auth_bp.route('/password/change', methods=['POST'])
@login_required
def change_password():
    """Change password for the current user."""
    current_password = request.form.get('current_password')
    new_password = request.form.get('new_password')
    confirm_password = request.form.get('confirm_password')
    
    # Verify current password
    if not current_user.check_password(current_password):
        flash('Current password is incorrect.', 'danger')
        return redirect(url_for('main.profile'))
    
    # Verify new password confirmation
    if new_password != confirm_password:
        flash('New passwords do not match.', 'danger')
        return redirect(url_for('main.profile'))
    
    # Update password
    current_user.set_password(new_password)
    db.session.commit()
    
    log_user_action(current_user.id, 'change_password', 'Password changed')
    
    flash('Password changed successfully.', 'success')
    return redirect(url_for('main.profile'))
