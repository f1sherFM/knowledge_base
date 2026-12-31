import os
import subprocess
import sys
from pathlib import Path

import pytest
from django.contrib.staticfiles.storage import staticfiles_storage
from django.core.management import call_command
from django.core.management.utils import get_random_secret_key

ROOT = Path(__file__).resolve().parents[1]


def settings_check(*, mode="production", key="", debug="false"):
    env = {
        name: os.environ[name]
        for name in ("PATH", "SYSTEMROOT", "WINDIR", "TMP", "TEMP", "LD_LIBRARY_PATH")
        if name in os.environ
    }
    env.update(DJANGO_ENV=mode, SECRET_KEY=key, DEBUG=debug, PYTHONDONTWRITEBYTECODE="1")
    return subprocess.run(
        [
            sys.executable,
            "-c",
            "from knowledge_base import settings; "
            "print(settings.DEBUG, settings.SESSION_COOKIE_SECURE, settings.CSRF_COOKIE_SECURE)",
        ],
        cwd=ROOT,
        env=env,
        text=True,
        capture_output=True,
        check=False,
        timeout=30,
    )


@pytest.mark.parametrize("key", ["", "placeholder", "a" * 60])
def test_production_rejects_missing_or_weak_key(key):
    result = settings_check(key=key)
    assert result.returncode != 0
    assert "deployment-provided SECRET_KEY is required" in result.stderr


def test_production_rejects_debug_even_with_valid_key():
    result = settings_check(key=get_random_secret_key(), debug="true")
    assert result.returncode != 0
    assert "DEBUG must be disabled in production" in result.stderr


def test_valid_production_settings_remain_secure():
    result = settings_check(key=get_random_secret_key())
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "False True True"


def test_explicit_development_profile_works_without_a_key():
    result = settings_check(mode="development", debug="true")
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "True False False"


@pytest.mark.django_db
def test_production_manifest_renders_in_clean_directory(settings, client, tmp_path):
    settings.STATIC_ROOT = tmp_path
    settings.STORAGES = {
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
    }
    settings.DEBUG = False
    call_command("collectstatic", interactive=False, verbosity=0)
    assert (tmp_path / "staticfiles.json").exists()
    response = client.get("/")
    assert response.status_code == 200
    assert b"/static/css/styles." in response.content
    assert b"/static/css/styles.css" not in response.content
    asset = client.get(staticfiles_storage.url("css/styles.css"))
    assert asset.status_code == 200 and asset["Content-Type"].startswith("text/css")
    assert b"".join(asset.streaming_content)


def test_docker_context_excludes_local_environment_variants():
    patterns = set((ROOT / ".dockerignore").read_text().splitlines())
    assert ".env" in patterns
    assert ".env.*" in patterns
