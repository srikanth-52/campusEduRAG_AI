"""
Django settings for student_portal project.
"""

from pathlib import Path
import importlib.util
import mimetypes
import os
from dotenv import load_dotenv

# Ensure proper MIME types on Windows so browsers never reject local CSS/JS
mimetypes.add_type('text/css', '.css', True)
mimetypes.add_type('application/javascript', '.js', True)

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

# Load environment variables from .env file
load_dotenv(BASE_DIR / '.env')

# Quick-start development settings - unsuitable for production
SECRET_KEY = os.getenv('SECRET_KEY', 'django-insecure-rag-student-portal-super-secret-key-2025-prod-xyz')

DEBUG = os.getenv('DEBUG', 'True').lower() in ('true', '1', 'yes')

ALLOWED_HOSTS = [
    h.strip() for h in os.getenv('ALLOWED_HOSTS', 'localhost,127.0.0.1,.vercel.app').split(',') if h.strip()
]

# Required for Django 5 POST forms (login, uploads, etc.) on Vercel HTTPS domains
CSRF_TRUSTED_ORIGINS = [
    origin.strip()
    for origin in os.getenv('CSRF_TRUSTED_ORIGINS', 'https://*.vercel.app').split(',')
    if origin.strip()
]

# Custom User Model
AUTH_USER_MODEL = 'accounts.User'

# Application definition
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.humanize',
    
    # Custom Apps
    'accounts.apps.AccountsConfig',
    'administration.apps.AdministrationConfig',
    'faculty.apps.FacultyConfig',
    'students.apps.StudentsConfig',
    'academics.apps.AcademicsConfig',
    'attendance.apps.AttendanceConfig',
    'examinations.apps.ExaminationsConfig',
    'notices.apps.NoticesConfig',
    'documents.apps.DocumentsConfig',
    'rag.apps.RagConfig',
    'chatbot.apps.ChatbotConfig',
    'communication.apps.CommunicationConfig',
    'fees.apps.FeesConfig',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    *(['whitenoise.middleware.WhiteNoiseMiddleware'] if importlib.util.find_spec('whitenoise') else []),
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'student_portal.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'communication.context_processors.unread_messages_processor',
            ],
        },
    },
]

WSGI_APPLICATION = 'student_portal.wsgi.application'
ASGI_APPLICATION = 'student_portal.asgi.application'

# Database
# Uses Supabase PostgreSQL when DATABASE_URL or Vercel-Supabase POSTGRES_URL is set.
# Falls back to local SQLite when neither is configured.
DATABASE_URL = (
    os.getenv('DATABASE_URL')
    or os.getenv('POSTGRES_URL')
    or os.getenv('POSTGRES_PRISMA_URL')
    or ''
).strip().strip('"').strip("'")

if DATABASE_URL:
    import dj_database_url
    from django.core.exceptions import ImproperlyConfigured

    db_config = dj_database_url.parse(
        DATABASE_URL,
        conn_max_age=0,  # Required for Vercel serverless + Supabase Transaction Pooler (port 6543)
        ssl_require=True,
    )
    if db_config.get('ENGINE') == 'django.db.backends.postgresql' and not db_config.get('NAME'):
        raise ImproperlyConfigured(
            "DATABASE_URL is missing the database name (expected `/postgres` at the end, "
            "or a special character like `@`, `#`, `?`, `/` in the password is not URL-encoded). "
            "Format: postgresql://postgres.<PROJECT_REF>:<URL_ENCODED_PASSWORD>@<POOLER_HOST>:5432/postgres?sslmode=require"
        )
    # Required for PgBouncer transaction pooling on Supabase
    db_config['DISABLE_SERVER_SIDE_CURSORS'] = True
    DATABASES = {'default': db_config}
else:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
            'OPTIONS': {
                'timeout': 20,
            }
        }
    }

# Password validation
AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
        'OPTIONS': {
            'min_length': 4,  # relaxed for educational demo ease
        }
    },
]

# Internationalization
LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'Asia/Kolkata'
USE_I18N = True
USE_TZ = True

# Static files (CSS, JavaScript, Images)
STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
STATIC_ROOT = BASE_DIR / 'staticfiles'
# Allow WhiteNoise to serve directly from STATICFILES_DIRS on serverless hosts (Vercel)
WHITENOISE_USE_FINDERS = True

# Media files (Uploaded PDFs, profile images)
MEDIA_URL = '/media/'
MEDIA_ROOT = Path(os.getenv('MEDIA_ROOT', str(BASE_DIR / 'media')))

# Vector Database storage path
VECTOR_DB_DIR = Path(os.getenv('VECTOR_DB_DIR', str(BASE_DIR / 'vector_db')))

# Authentication URLs
LOGIN_URL = 'accounts:login'
LOGIN_REDIRECT_URL = 'accounts:dashboard_redirect'
LOGOUT_REDIRECT_URL = 'accounts:login'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
