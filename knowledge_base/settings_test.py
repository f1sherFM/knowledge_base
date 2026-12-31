"""Deterministic, isolated settings for the clean-checkout test suite."""

import os

os.environ["DJANGO_ENV"] = "test"
os.environ["DEBUG"] = "false"
os.environ["SECRET_KEY"] = ""
# NEVER inherit a deployment database. PostgreSQL CI opts in via a distinct URL.
os.environ["DATABASE_URL"] = os.environ.get("KB_TEST_DATABASE_URL", "sqlite:///:memory:")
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
