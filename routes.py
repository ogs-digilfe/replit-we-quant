import os
from datetime import datetime
from flask import Blueprint, render_template, redirect, url_for, flash, request, send_from_directory, abort
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
from app import app, db
from models import User, FileMetadata, UserLog, ROLE_ADMIN, ROLE_MEMBER
from utils import log_user_action, admin_required

main_bp = Blueprint('main', __name__)

@main_bp.route('/')
def index():
    """Home page route."""
    return render_template('index.html')

@main_bp.route('/guest/download')
def guest_download():
    """Guest download page."""
    # Get the sample file metadata
    sample_files = FileMetadata.query.filter_by(file_type='guest').all()
    return render_template('guest_download.html', files=sample_files)

@main_bp.route('/guest/download/sample')
def download_sample():
    """Download sample data file for guests."""
    # Check if sample zip exists, otherwise redirect to guest page with error
    sample_path = os.path.join(app.config['GUEST_DATA_DIR'], 'sampledata.zip')
    if not os.path.exists(sample_path):
        flash('Sample data file not available.', 'danger')
        return redirect(url_for('main.guest_download'))
    
    # Log the download attempt (anonymously)
    log_entry = UserLog()
    log_entry.user_id = current_user.id if not current_user.is_anonymous else None
    log_entry.action = 'download_sample'
    log_entry.details = 'Downloaded sampledata.zip'
    log_entry.ip_address = request.remote_addr
    db.session.add(log_entry)
    db.session.commit()
    
    # Send the file
    return send_from_directory(
        app.config['GUEST_DATA_DIR'], 
        'sampledata.zip', 
        as_attachment=True
    )

@main_bp.route('/dashboard')
@login_required
def dashboard():
    """User dashboard based on role."""
    if current_user.is_admin():
        # Redirect admin to admin dashboard
        return redirect(url_for('main.admin_dashboard'))
    elif current_user.is_member():
        # Show member dashboard
        return render_template('member/dashboard.html')
    else:
        # Guest users shouldn't reach this, redirect to home
        flash('Access denied.', 'danger')
        return redirect(url_for('main.index'))

@main_bp.route('/profile')
@login_required
def profile():
    """User profile page."""
    from models import UserLog
    return render_template('member/profile.html', UserLog=UserLog)

@main_bp.route('/member/files')
@login_required
def member_files():
    """Member files page."""
    if not current_user.is_admin() and not current_user.is_member():
        flash('Access denied.', 'danger')
        return redirect(url_for('main.index'))
    
    # Get member files
    files = FileMetadata.query.filter_by(file_type='member').all()
    return render_template('member_download.html', files=files)

# Admin routes
@main_bp.route('/admin')
@admin_required
def admin_dashboard():
    """Admin dashboard."""
    # Count statistics for the dashboard
    user_count = User.query.count()
    member_count = User.query.filter_by(role=ROLE_MEMBER).count()
    file_count = FileMetadata.query.count()
    recent_logs = UserLog.query.order_by(UserLog.timestamp.desc()).limit(10).all()
    
    return render_template('admin/index.html', 
                          user_count=user_count, 
                          member_count=member_count,
                          file_count=file_count,
                          recent_logs=recent_logs)

@main_bp.route('/admin/users')
@admin_required
def admin_users():
    """User management for admins."""
    users = User.query.all()
    return render_template('admin/users.html', users=users)

@main_bp.route('/admin/users/<int:user_id>/edit', methods=['GET', 'POST'])
@admin_required
def admin_edit_user(user_id):
    """Edit user page for admins."""
    from models import UserLog
    user = User.query.get_or_404(user_id)
    
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        role = request.form.get('role')
        max_downloads = request.form.get('max_downloads')
        is_active = 'is_active' in request.form
        
        # Update user
        user.username = username
        user.email = email
        user.role = role
        user.max_downloads = int(max_downloads) if max_downloads and max_downloads.isdigit() else 100
        user.account_active = is_active  # Use account_active field instead of is_active property
        
        # If password provided, update it
        password = request.form.get('password')
        if password and password.strip():
            user.set_password(password)
        
        db.session.commit()
        log_user_action(current_user.id, 'edit_user', f'Edited user {user.username}')
        
        flash('User updated successfully.', 'success')
        return redirect(url_for('main.admin_users'))
    
    return render_template('admin/edit_user.html', user=user, UserLog=UserLog)

@main_bp.route('/admin/users/<int:user_id>/delete', methods=['POST'])
@admin_required
def admin_delete_user(user_id):
    """Delete user."""
    user = User.query.get_or_404(user_id)
    
    # Prevent self-deletion
    if user.id == current_user.id:
        flash('You cannot delete your own account.', 'danger')
        return redirect(url_for('main.admin_users'))
    
    username = user.username
    db.session.delete(user)
    db.session.commit()
    
    log_user_action(current_user.id, 'delete_user', f'Deleted user {username}')
    flash('User deleted successfully.', 'success')
    return redirect(url_for('main.admin_users'))

@main_bp.route('/admin/files')
@admin_required
def admin_files():
    """File management for admins."""
    guest_files = FileMetadata.query.filter_by(file_type='guest').all()
    member_files = FileMetadata.query.filter_by(file_type='member').all()
    return render_template('admin/files.html', 
                          guest_files=guest_files, 
                          member_files=member_files)

@main_bp.route('/admin/passphrases')
@admin_required
def admin_passphrases():
    """Passphrase management for admins."""
    from models import Passphrase, ApiKey
    passphrases = Passphrase.query.all()
    
    # Get current user's API key for AJAX requests
    api_key = ApiKey.query.filter_by(user_id=current_user.id, is_active=True).first()
    
    return render_template('admin/passphrases.html', 
                          passphrases=passphrases,
                          user_api_key=api_key.key if api_key else None)

@main_bp.route('/admin/passphrases/add', methods=['POST'])
@admin_required
def admin_add_passphrase():
    """Add new passphrase via web form."""
    from models import Passphrase
    
    passphrase = request.form.get('passphrase')
    description = request.form.get('description', '')
    
    if not passphrase:
        flash('Passphrase is required.', 'danger')
        return redirect(url_for('main.admin_passphrases'))
    
    # Check if passphrase already exists
    if Passphrase.query.filter_by(passphrase=passphrase).first():
        flash('Passphrase already exists.', 'danger')
        return redirect(url_for('main.admin_passphrases'))
    
    # Create new passphrase
    new_passphrase = Passphrase()
    new_passphrase.passphrase = passphrase
    new_passphrase.description = description
    
    db.session.add(new_passphrase)
    db.session.commit()
    
    log_user_action(current_user.id, 'create_passphrase', f'Created passphrase: {passphrase[:5]}...')
    
    flash('Passphrase created successfully.', 'success')
    return redirect(url_for('main.admin_passphrases'))

@main_bp.route('/admin/passphrases/<int:passphrase_id>/edit', methods=['POST'])
@admin_required
def admin_edit_passphrase(passphrase_id):
    """Edit passphrase via web form."""
    from models import Passphrase
    
    passphrase_obj = Passphrase.query.get_or_404(passphrase_id)
    
    new_passphrase = request.form.get('passphrase')
    description = request.form.get('description')
    is_active = 'is_active' in request.form
    
    # Update passphrase
    if new_passphrase:
        passphrase_obj.passphrase = new_passphrase
    if description is not None:
        passphrase_obj.description = description
    passphrase_obj.is_active = is_active
    
    db.session.commit()
    
    log_user_action(current_user.id, 'edit_passphrase', f'Updated passphrase ID: {passphrase_id}')
    
    flash('Passphrase updated successfully.', 'success')
    return redirect(url_for('main.admin_passphrases'))

@main_bp.route('/admin/passphrases/<int:passphrase_id>/delete', methods=['POST'])
@admin_required
def admin_delete_passphrase(passphrase_id):
    """Delete passphrase via web form."""
    from models import Passphrase
    
    passphrase_obj = Passphrase.query.get_or_404(passphrase_id)
    
    # Store passphrase for logging before deletion
    passphrase_text = passphrase_obj.passphrase
    
    # Delete passphrase
    db.session.delete(passphrase_obj)
    db.session.commit()
    
    log_user_action(current_user.id, 'delete_passphrase', f'Deleted passphrase: {passphrase_text[:5]}...')
    
    flash('Passphrase deleted successfully.', 'success')
    return redirect(url_for('main.admin_passphrases'))

@main_bp.route('/admin/apikeys')
@admin_required
def admin_apikeys():
    """API key management for admins."""
    from models import ApiKey
    
    # Get all API keys with user information
    api_keys = ApiKey.query.join(User).all()
    return render_template('admin/apikeys.html', api_keys=api_keys)
