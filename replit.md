# WE-QUANTS Financial Data Portal

## Overview

WE-QUANTS is a Flask-based web application for managing and distributing financial data files in Parquet format. The system implements role-based access control to provide different levels of data access to users based on their membership status. The application serves both web-based users and programmatic API clients, making it suitable for both manual data exploration and automated data processing workflows.

## System Architecture

The application follows a traditional Flask web application architecture with clear separation of concerns:

### Core Architecture Pattern
- **Model-View-Controller (MVC)**: Implemented using Flask blueprints for route organization
- **Layered Architecture**: Clear separation between presentation, business logic, and data layers
- **Service-Oriented**: API endpoints provide programmatic access alongside web interface

### Technology Stack
- **Backend**: Flask with SQLAlchemy ORM
- **Database**: PostgreSQL (production) / SQLite (development)
- **Authentication**: Flask-Login for sessions, API key-based for programmatic access
- **Frontend**: Bootstrap 5 with custom styling, vanilla JavaScript
- **Task Scheduling**: APScheduler for background tasks
- **Data Processing**: Pandas and PyArrow for Parquet file handling

## Key Components

### 1. User Management & Authentication
- **Role-based Access Control**: Three user roles (Guest, Member, Admin)
- **Dual Authentication**: Session-based for web, API key-based for REST endpoints
- **User Registration**: Passphrase-based member registration system
- **Account Management**: Download limits, account status tracking

### 2. File Management System
- **Hierarchical Storage**: Separate directories for guest and member data
- **File Metadata Tracking**: Database records for all managed files
- **Access Control**: Role-based file access restrictions
- **File Upload**: Web interface and REST API endpoints for file management

### 3. API System
- **REST Endpoints**: Programmatic access to file listings and downloads
- **API Key Management**: Secure key generation and validation
- **Rate Limiting**: Download count tracking and enforcement
- **Authentication Middleware**: API key validation for protected endpoints

### 4. Administrative Interface
- **User Management**: Full CRUD operations for user accounts
- **File Administration**: Upload, organize, and manage data files
- **Passphrase Management**: Create and manage member registration codes
- **System Monitoring**: User activity logs and system statistics

## Data Flow

### User Registration Flow
1. User accesses signup page
2. For member registration, validates passphrase
3. Creates user account with appropriate role
4. Generates initial API key for programmatic access

### File Access Flow
1. User authenticates (web session or API key)
2. System determines user role and access permissions
3. Filters available files based on role
4. Serves file metadata or actual files
5. Updates download counters and logs activity

### File Upload Flow (Admin)
1. Admin authenticates with elevated privileges
2. Selects target directory (guest/member)
3. Uploads file via web interface or API
4. System creates metadata record
5. File becomes available to appropriate user roles

## External Dependencies

### Core Dependencies
- **Flask Ecosystem**: Flask, Flask-SQLAlchemy, Flask-Login for web framework
- **Database**: psycopg2 for PostgreSQL connectivity
- **Data Processing**: pandas, pyarrow for Parquet file handling
- **Security**: Werkzeug for password hashing and security utilities
- **Scheduling**: APScheduler for background task management

### Frontend Dependencies
- **Bootstrap 5**: UI framework and styling
- **Font Awesome**: Icon library
- **Custom CSS/JS**: Application-specific styling and interactions

### Development Dependencies
- **Database Migration**: Custom migration scripts for schema updates
- **Error Handling**: Comprehensive retry logic for database operations
- **Logging**: Structured logging for debugging and monitoring

## Deployment Strategy

### Database Configuration
- **Connection Pooling**: Configured for production workloads with connection recycling
- **Retry Logic**: Automatic retry mechanisms for transient database failures
- **Migration Support**: Custom migration scripts for schema evolution

### File Storage
- **Local File System**: Files stored in organized directory structure
- **Directory Structure**: `/data/guest/` and `/data/member/` for role-based access
- **Metadata Tracking**: Database records maintain file information and access controls

### Security Considerations
- **Password Security**: Werkzeug password hashing
- **API Security**: UUID-based API keys with expiration tracking
- **Session Management**: Flask-Login session handling
- **Input Validation**: Form validation and sanitization

### Production Readiness
- **WSGI Compatibility**: Designed for Gunicorn deployment
- **Environment Configuration**: Environment variable-based configuration
- **Error Handling**: Comprehensive error handling and logging
- **Database Resilience**: Connection pooling and retry mechanisms

## Changelog

- August 10, 2025. Complete WE-QUANTS application implementation
  - Role-based access control (guest, member, admin)
  - Administrative passphrase management system
  - PostgreSQL database integration with connection stability improvements
  - API key management for programmatic access
  - File management and download functionality
- July 05, 2025. Initial setup

## User Preferences

Preferred communication style: Simple, everyday language.