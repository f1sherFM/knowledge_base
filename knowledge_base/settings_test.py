"""Deterministic, isolated settings for the clean-checkout test suite."""

import os

os.environ["DJANGO_ENV"] = "test"
os.environ["DEBUG"] = "false"
os.environ["SECRET_KEY"] = ""
os.environ["CELERY_BROKER_URL"] = "memory://"
os.environ["CELERY_RESULT_BACKEND"] = "cache+memory://"
os.environ["CELERY_TASK_ALWAYS_EAGER"] = "true"
os.environ["DATABASE_URL"] = "sqlite:///:memory:"
os.environ["ALLOWED_HOSTS"] = "localhost,testserver"

from knowledge_base.settings import *  # noqa: E402, F403

# Unit/integration page rendering must not depend on generated assets from a
# prior deployment. A dedicated smoke test exercises the real manifest backend.
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
}

# Test accounts need authentication behavior, not expensive production hashing.
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
