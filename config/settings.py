from pathlib import Path
import os
BASE_DIR =Path(__file__).resolve().parent.parent
SECRET_KEY = "django-insecure-+&!@#%$^&*()_+1234567890abcdefghijklmnopqrstuvwxyz"
DEBUG = True
ALLOWED_HOSTS =[ "localhost", "127.0.0.1" ]
ROOT_URLCONF ="config.urls"
INSTALLED_APPS = [
    "apps.movies",
    "django.contrib.contenttypes",
    "django.contrib.auth",
    "django.contrib.sessions",
    "apps.ratings",
]
MIDDLEWARE = [
     "django.contrib.sessions.middleware.SessionMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
]
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
DATABASES = {
    "default" : {
        "ENGINE":"django.db.backends.postgresql",
        "NAME": os.getenv("POSTGRES_DB", "movie_project"),
        "USER": os.getenv("POSTGRES_USER", "movie_project_user"),
        "PASSWORD": os.getenv("POSTGRES_PASSWORD", ""),
        "HOST": os.getenv("POSTGRES_HOST", "localhost"),
        "PORT": os.getenv("POSTGRES_PORT", "5432"),
    }
}