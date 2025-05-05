import os
import time
import uuid
import pandas as pd
import pyarrow.parquet as pq
from datetime import datetime
from flask import Blueprint, request, jsonify, send_file, abort, current_app
from app import db
from models import User, ApiKey, Passphrase, FileMetadata, UserLog, ROLE_ADMIN
from utils import log_user_action

api_bp = Blueprint('api', __name__)

def validate_api_key(key):
    """Validate API key and return user."""
    if not key:
        return None
    
    api_key = ApiKey.query.filter_by(key=key, is_active=True).first()
    if not api_key:
        return None
    
    user = User.query.get(api_key.user_id)
    if not user or not user.is_active:
        return None
    
    # Update last used timestamp
    api_key.last_used = datetime.utcnow()
    db.session.commit()
    
    return user

@api_bp.route('/files/list', methods=['GET'])
def list_files():
    """List available files based on API key."""
    api_key = request.headers.get('X-API-Key')
    user = validate_api_key(api_key)
    
    if not user:
        return jsonify({'error': 'Invalid or missing API key'}), 401
    
    # Determine which files to show based on user role
    if user.is_admin():
        files = FileMetadata.query.all()
    elif user.is_member():
        files = FileMetadata.query.filter_by(file_type='member').all()
    else:
        files = FileMetadata.query.filter_by(file_type='guest').all()
    
    # Format the response
    file_list = [{
        'id': file.id,
        'filename': file.filename,
        'type': file.file_type,
        'description': file.description,
        'size_bytes': file.size_bytes,
        'data_date': file.data_date.isoformat() if file.data_date else None,
        'uploaded_at': file.uploaded_at.isoformat(),
    } for file in files]
    
    log_user_action(user.id, 'api_list_files', f'Listed {len(file_list)} files')
    
    return jsonify({
        'files': file_list,
        'count': len(file_list),
        'user': {
            'username': user.username,
            'role': user.role,
            'downloads_used': user.download_count,
            'downloads_limit': user.max_downloads
        }
    })

@api_bp.route('/files/download/<int:file_id>', methods=['GET'])
def download_file(file_id):
    """Download a file with optional date filtering."""
    api_key = request.headers.get('X-API-Key')
    user = validate_api_key(api_key)
    
    if not user:
        return jsonify({'error': 'Invalid or missing API key'}), 401
    
    # Get the file metadata
    file = FileMetadata.query.get_or_404(file_id)
    
    # Check if user has permission to download this file
    if file.file_type == 'member' and not (user.is_member() or user.is_admin()):
        return jsonify({'error': 'You do not have permission to download this file'}), 403
    
    # Check if user has reached download limit
    if not user.can_download() and not user.is_admin():
        return jsonify({
            'error': 'You have reached your download limit',
            'downloads_used': user.download_count,
            'downloads_limit': user.max_downloads
        }), 403
    
    # Check if file exists
    if not os.path.exists(file.filepath):
        return jsonify({'error': 'File not found on server'}), 404
    
    # Get date filter parameter
    date_from = request.args.get('date_from')
    
    # If no date filter or file is not a parquet, send the file directly
    if not date_from or not file.filepath.endswith('.parquet'):
        # Increment download count for non-admin users
        if not user.is_admin():
            user.increment_download_count()
        
        log_user_action(user.id, 'api_download_file', f'Downloaded {file.filename}')
        
        return send_file(file.filepath, as_attachment=True, download_name=file.filename)
    
    try:
        # Parse the date
        from_date = datetime.strptime(date_from, '%Y-%m-%d').date()
        
        # Read the parquet file
        table = pq.read_table(file.filepath)
        df = table.to_pandas()
        
        # Check if the dataframe has a date column
        date_columns = [col for col in df.columns if 'date' in col.lower() or 'time' in col.lower()]
        
        if not date_columns:
            return jsonify({'error': 'File does not contain date columns for filtering'}), 400
        
        # Use the first date column for filtering
        date_col = date_columns[0]
        
        # Ensure the date column is in datetime format
        df[date_col] = pd.to_datetime(df[date_col])
        
        # Filter data by date
        filtered_df = df[df[date_col].dt.date >= from_date]
        
        # Check if we have data after filtering
        if filtered_df.empty:
            return jsonify({'error': 'No data available for the specified date range'}), 404
        
        # Create a temporary file for the filtered data
        temp_filename = f"temp_{uuid.uuid4().hex}_{file.filename}"
        temp_filepath = os.path.join(current_app.config['TEMP_DIR'], temp_filename)
        
        # Save the filtered data as parquet
        filtered_df.to_parquet(temp_filepath, index=False)
        
        # Increment download count for non-admin users
        if not user.is_admin():
            user.increment_download_count()
        
        log_user_action(
            user.id, 
            'api_download_filtered_file', 
            f'Downloaded {file.filename} filtered from {date_from}'
        )
        
        # Send the filtered file
        return send_file(
            temp_filepath, 
            as_attachment=True, 
            download_name=f"filtered_{file.filename}"
        )
        
    except Exception as e:
        return jsonify({'error': f'Error processing file: {str(e)}'}), 500

@api_bp.route('/admin/upload', methods=['POST'])
def upload_file():
    """Admin API to upload files."""
    api_key = request.headers.get('X-API-Key')
    user = validate_api_key(api_key)
    
    if not user or not user.is_admin():
        return jsonify({'error': 'Unauthorized access'}), 403
    
    # Check if request has the file part
    if 'file' not in request.files:
        return jsonify({'error': 'No file part'}), 400
    
    file = request.files['file']
    
    # Check if file is selected
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    # Check file type
    if not file.filename.endswith('.parquet'):
        return jsonify({'error': 'Only parquet files are allowed'}), 400
    
    # Get file type (member or guest)
    file_type = request.form.get('type', 'guest')
    if file_type not in ['guest', 'member']:
        return jsonify({'error': 'Invalid file type. Must be "guest" or "member"'}), 400
    
    # Get optional description and data date
    description = request.form.get('description', '')
    data_date_str = request.form.get('data_date')
    data_date = None
    
    if data_date_str:
        try:
            data_date = datetime.strptime(data_date_str, '%Y-%m-%d').date()
        except ValueError:
            return jsonify({'error': 'Invalid date format. Use YYYY-MM-DD'}), 400
    
    # Determine target directory
    if file_type == 'guest':
        target_dir = current_app.config['GUEST_DATA_DIR']
    else:
        target_dir = current_app.config['MEMBER_DATA_DIR']
    
    # Ensure filename is safe
    import os
    from werkzeug.utils import secure_filename
    
    filename = secure_filename(file.filename)
    filepath = os.path.join(target_dir, filename)
    
    # Save the file
    file.save(filepath)
    
    # Get file size
    size_bytes = os.path.getsize(filepath)
    
    # Create file metadata
    file_metadata = FileMetadata(
        filename=filename,
        filepath=filepath,
        file_type=file_type,
        description=description,
        size_bytes=size_bytes,
        data_date=data_date,
        uploaded_by=user.id
    )
    
    db.session.add(file_metadata)
    db.session.commit()
    
    log_user_action(user.id, 'api_upload_file', f'Uploaded {filename} as {file_type} file')
    
    return jsonify({
        'success': True,
        'file_id': file_metadata.id,
        'message': f'File {filename} uploaded successfully as {file_type} file'
    })

@api_bp.route('/admin/passphrase', methods=['POST'])
def manage_passphrase():
    """Admin API to manage passphrases."""
    api_key = request.headers.get('X-API-Key')
    user = validate_api_key(api_key)
    
    if not user or not user.is_admin():
        return jsonify({'error': 'Unauthorized access'}), 403
    
    action = request.json.get('action')
    
    if action == 'create':
        passphrase = request.json.get('passphrase')
        description = request.json.get('description', '')
        
        if not passphrase:
            return jsonify({'error': 'Passphrase is required'}), 400
        
        # Check if passphrase already exists
        if Passphrase.query.filter_by(passphrase=passphrase).first():
            return jsonify({'error': 'Passphrase already exists'}), 400
        
        # Create new passphrase
        new_passphrase = Passphrase(
            passphrase=passphrase,
            description=description
        )
        
        db.session.add(new_passphrase)
        db.session.commit()
        
        log_user_action(user.id, 'api_create_passphrase', f'Created passphrase: {passphrase[:5]}...')
        
        return jsonify({
            'success': True,
            'id': new_passphrase.id,
            'message': 'Passphrase created successfully'
        })
        
    elif action == 'update':
        passphrase_id = request.json.get('id')
        new_passphrase = request.json.get('passphrase')
        description = request.json.get('description')
        is_active = request.json.get('is_active')
        
        if not passphrase_id:
            return jsonify({'error': 'Passphrase ID is required'}), 400
        
        # Get the passphrase
        passphrase_obj = Passphrase.query.get(passphrase_id)
        if not passphrase_obj:
            return jsonify({'error': 'Passphrase not found'}), 404
        
        # Update passphrase
        if new_passphrase:
            passphrase_obj.passphrase = new_passphrase
        if description is not None:
            passphrase_obj.description = description
        if is_active is not None:
            passphrase_obj.is_active = is_active
        
        db.session.commit()
        
        log_user_action(user.id, 'api_update_passphrase', f'Updated passphrase ID: {passphrase_id}')
        
        return jsonify({
            'success': True,
            'message': 'Passphrase updated successfully'
        })
        
    elif action == 'delete':
        passphrase_id = request.json.get('id')
        
        if not passphrase_id:
            return jsonify({'error': 'Passphrase ID is required'}), 400
        
        # Get the passphrase
        passphrase_obj = Passphrase.query.get(passphrase_id)
        if not passphrase_obj:
            return jsonify({'error': 'Passphrase not found'}), 404
        
        # Delete passphrase
        db.session.delete(passphrase_obj)
        db.session.commit()
        
        log_user_action(user.id, 'api_delete_passphrase', f'Deleted passphrase ID: {passphrase_id}')
        
        return jsonify({
            'success': True,
            'message': 'Passphrase deleted successfully'
        })
        
    else:
        return jsonify({'error': 'Invalid action'}), 400
