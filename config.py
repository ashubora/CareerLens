import os
from pathlib import Path
BASE_DIR = Path(__file__).resolve().parent
SECRET_KEY = os.environ.get('SECRET_KEY', 'dev-change-this-before-deployment')
SQLALCHEMY_DATABASE_URI = 'sqlite:///' + str(BASE_DIR / 'database' / 'app.db')
SQLALCHEMY_TRACK_MODIFICATIONS = False
MAX_CONTENT_LENGTH = 20 * 1024 * 1024
UPLOAD_FOLDER = BASE_DIR / 'uploads' / 'resumes'
ALLOWED_EXTENSIONS = {'pdf'}
