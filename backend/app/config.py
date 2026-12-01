import os
from dotenv import load_dotenv

# Securely load variables from the .env file
load_dotenv()


class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY')
    DB_HOST = os.environ.get('DB_HOST')
    DB_USER = os.environ.get('DB_USER')
    DB_PASSWORD = os.environ.get('DB_PASSWORD')
    DB_NAME = os.environ.get('DB_NAME')

    # Admin Credentials
    ADMIN_USERNAME = os.environ.get('ADMIN_USERNAME')
    ADMIN_PASSWORD = os.environ.get('ADMIN_PASSWORD')

    # Allowed CORS Origins
    cors_env = os.environ.get('CORS_ORIGINS', 'http://localhost:5173,http://localhost:3000')
    CORS_ORIGINS = [origin.strip() for origin in cors_env.split(',') if origin.strip()]

    # JWT Config
    JWT_EXPIRATION_HOURS = 12

    # Attendance: minutes since midnight after which a scan counts as "Late".
    # 9*60 = 9:00 AM.
    LATE_CUTOFF_MINUTES = 9 * 60
