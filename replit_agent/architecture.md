# Architecture Overview

## 1. Overview

The application is a Flask-based web platform for managing and distributing financial data files (in Parquet format) to different user roles. The system implements a role-based access control system with three user roles: admin, member, and guest. It provides both a web interface for human users and an API interface for programmatic access.

### Core Features
- Authentication and authorization with multiple user roles
- File management for financial data in Parquet format
- Role-based access to different types of financial data
- Web interface for human interaction
- REST API for programmatic access
- API key management for secure API access

## 2. System Architecture

The application follows a typical Flask web application architecture with a layered approach:

```
User Interface Layer (Templates) → Routes → Business Logic → Data Access Layer
```

### Architectural Pattern
The application implements a variant of the Model-View-Controller (MVC) pattern:
- **Models**: SQLAlchemy models in `models.py`
- **Views**: Jinja2 templates in the `templates/` directory
- **Controllers**: Route handlers in various blueprint files (`routes.py`, `api.py`, `auth.py`)

## 3. Key Components

### 3.1 Backend Framework
- **Flask**: Primary web framework
- **Flask-SQLAlchemy**: ORM for database interactions
- **Flask-Login**: User authentication management

### 3.2 Database
- **PostgreSQL**: Primary database (configurable via environment variables)
- **SQLite**: Development/fallback option

### 3.3 Authentication System
- **Session-based**: For web interface via Flask-Login
- **API key-based**: For programmatic access via API

### 3.4 User Roles
- **Admin**: Full access to all files and user management
- **Member**: Access to member-level files and guest files
- **Guest**: Access to guest-level files only

### 3.5 File Storage
- **File System**: Files are stored in a directory structure on the server
  - `/data/guest`: Files accessible to all users
  - `/data/member`: Files accessible to members and admins only
  - `/data/temp`: Temporary files (cleaned up periodically)

### 3.6 API Layer
- RESTful API endpoints for programmatic access
- API key authentication
- Endpoints for file listing, downloading, and uploading (admin only)

### 3.7 Background Tasks
- **APScheduler**: Background task scheduler for maintenance operations like cleaning up temporary files

## 4. Data Models

### 4.1 Core Models
- **User**: User accounts with role-based permissions
- **ApiKey**: API keys linked to users for programmatic access
- **Passphrase**: Special codes that allow registration as a member
- **FileMetadata**: Metadata about financial data files
- **UserLog**: Audit trail of user actions
- **BatchLog**: Logs for batch operations

### 4.2 Database Schema

#### User
- id (PK)
- username
- email
- password_hash
- role ('guest', 'member', or 'admin')
- download_count
- max_downloads
- created_at
- last_login
- is_active

#### ApiKey
- id (PK)
- user_id (FK to User)
- key
- created_at
- last_used
- is_active

#### Passphrase
- id (PK)
- passphrase
- description
- created_at
- expires_at
- is_active

#### FileMetadata
- id (PK)
- filename
- file_path
- file_type ('guest' or 'member')
- description
- size_bytes
- creation_date
- data_date

#### UserLog
- id (PK)
- user_id (FK to User, nullable)
- action
- details
- ip_address
- timestamp

## 5. Authentication Flow

### 5.1 Web Interface Authentication
1. User navigates to login page
2. User submits credentials
3. Flask-Login authenticates and creates a session
4. User is redirected to appropriate dashboard based on role

### 5.2 API Authentication
1. Client includes API key in request header (`X-API-Key`)
2. Server validates API key and identifies associated user
3. Request is processed based on user's role permissions
4. API key usage is logged and timestamp updated

## 6. Data Flow

### 6.1 User Registration
1. User fills out registration form
2. If registering as a member, passphrase is validated
3. User account is created with appropriate role
4. User is redirected to login

### 6.2 File Downloads
1. User browses available files based on their role
2. User requests file download
3. System validates user permissions
4. System increments download count
5. System serves file to user

### 6.3 File Uploads (Admin only)
1. Admin uploads file through web interface or API
2. System validates file format
3. System stores file in appropriate directory based on file type
4. System creates metadata record for the file

## 7. External Dependencies

### 7.1 Core Dependencies
- **Flask**: Web framework
- **Flask-SQLAlchemy**: ORM for database access
- **Flask-Login**: Authentication management
- **Pandas/PyArrow**: For handling Parquet files
- **APScheduler**: Background task scheduling
- **Gunicorn**: WSGI HTTP server for production

### 7.2 Frontend Dependencies
- **Bootstrap**: CSS framework for responsive design
- **Font Awesome**: Icon library
- **Custom JavaScript**: For interactive elements

## 8. Deployment Strategy

The application is configured for deployment on Google Cloud Engine (GCE) via Replit, with the following characteristics:

### 8.1 Infrastructure
- **Google Cloud Engine**: Primary hosting platform
- **PostgreSQL**: Production database
- **Gunicorn**: WSGI server with multiple workers

### 8.2 Configuration
- Environment variables for sensitive configuration
- `config.py` for application settings
- `.replit` for Replit-specific deployment configuration

### 8.3 Process Management
- Gunicorn workers: 2 (configurable)
- Timeout: 60 seconds
- Binding to port 5000 internally, exposed as port 80 externally

### 8.4 Database Migrations
The application doesn't explicitly show a migration strategy, but likely relies on SQLAlchemy's model definitions for initial schema creation.

## 9. Security Considerations

### 9.1 Password Security
- Passwords are hashed using Werkzeug's security functions
- No plaintext passwords are stored in the database

### 9.2 API Security
- API keys are randomly generated
- API keys can be revoked by either users or admins
- API key usage is logged for audit purposes

### 9.3 Access Control
- Role-based permissions control access to files and features
- File paths are not directly exposed to clients
- Files are served through application routes that check permissions

### 9.4 Audit Logging
- User actions are logged with timestamps and IP addresses
- Download counts are tracked per user

## 10. Future Improvement Opportunities

### 10.1 Potential Enhancements
- Implement a more sophisticated API versioning strategy
- Add rate limiting for API requests
- Implement file chunking for larger file uploads/downloads
- Add search capability for files
- Implement data analytics on file usage patterns