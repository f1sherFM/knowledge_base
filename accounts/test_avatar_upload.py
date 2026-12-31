"""Exercise the normal image upload entry point with supported image formats."""

from io import BytesIO

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from PIL import Image


@pytest.mark.django_db
@pytest.mark.parametrize(("image_format", "extension"), [("PNG", "png"), ("JPEG", "jpg")])
def test_admin_profile_avatar_validation(
    client, settings, tmp_path, user_factory, image_format, extension
):
    settings.MEDIA_ROOT = tmp_path
    admin = user_factory(is_staff=True, is_superuser=True)
    user = user_factory()
    profile = user.profile
    client.force_login(admin)
    url = reverse("admin:accounts_profile_change", args=[profile.pk])

    content = BytesIO()
    Image.new("RGB", (16, 16), "#20a098").save(content, format=image_format)
    avatar = SimpleUploadedFile(
        f"avatar.{extension}", content.getvalue(), content_type=f"image/{image_format.lower()}"
    )
    response = client.post(url, {"user": user.pk, "bio": "Synthetic profile", "avatar": avatar})
    assert response.status_code == 302
    profile.refresh_from_db()
    assert profile.avatar.name.endswith(extension)
    with profile.avatar.open("rb") as file, Image.open(file) as image:
        image.load()
        assert image.format == image_format
        assert image.size == (16, 16)
    original_name = profile.avatar.name

    invalid = SimpleUploadedFile("invalid.png", b"not an image", content_type="image/png")
    response = client.post(url, {"user": user.pk, "bio": "Rejected update", "avatar": invalid})
    assert response.status_code == 200
    assert response.context["adminform"].form.errors.get("avatar")
    profile.refresh_from_db()
    assert profile.avatar.name == original_name
    assert profile.bio == "Synthetic profile"
