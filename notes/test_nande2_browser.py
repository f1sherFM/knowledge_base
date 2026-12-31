"""Optional real Chromium journey. Requires playwright and KB_BROWSER_EXECUTABLE."""

import os
from datetime import timedelta
from pathlib import Path

import pytest
from django.utils import timezone

from comments.models import Comment
from notes.models import Note
from votes.models import Vote

pytestmark = [
    pytest.mark.django_db(transaction=True),
    pytest.mark.skipif(os.getenv("KB_TEST_BROWSER") != "1", reason="optional browser smoke"),
]


def test_catalog_reader_editor_browser(live_server, user_factory, note_factory, tmp_path):
    from playwright.sync_api import sync_playwright

    user = user_factory(username="editor")
    reader = user_factory(username="reader")
    article = note_factory(
        author=user,
        title="Django ORM: запросы без N+1",
        content=(
            "Проверяем узкие места в запросах и избежание повторных SELECT.\n\n"
            "Используйте select_related для связи ForeignKey, а prefetch_related — "
            "для отношений many-to-many. Профилирование базы данных помогает "
            "отделить проблему SQL от сетевого ожидания."
        ),
        tags=["django", "оптимизация", "python"],
    )
    for i, title in enumerate(
        ["PostgreSQL: индексы и план запроса", "Памятка: обработка ошибок Python", "HTTP и кеш"]
    ):
        draft = note_factory(
            author=reader, title=title, content="Технические заметки и примеры " * 8
        )
        Vote.objects.create(note=draft, user=user, value=1 if i < 2 else -1)
    note_factory(author=user, title="Приватная записка", is_public=False)
    note_factory(author=reader, title="Чужой секрет", is_public=False)
    long = note_factory(author=reader, title="Д" * 255, content="Я" * 400, tags=["т" * 100])
    Comment.objects.create(note=article, author=reader, text="Спасибо! Полезная памятка.")
    Note.objects.filter(pk=long.pk).update(created_at=timezone.now() - timedelta(days=1))
    Note.objects.filter(pk=article.pk).update(created_at=timezone.now())
    screenshots = Path(os.environ.get("KB_BROWSER_SCREENSHOTS", str(tmp_path)))
    screenshots.mkdir(parents=True, exist_ok=True)
    browser_args = {"args": ["--no-sandbox", "--disable-dev-shm-usage"]}
    if executable := os.getenv("KB_BROWSER_EXECUTABLE"):
        browser_args["executable_path"] = executable

    def no_overflow(page):
        info = page.evaluate(
            """() => ({width:document.documentElement.clientWidth,
                      scroll:document.documentElement.scrollWidth})"""
        )
        assert info["scroll"] <= info["width"] + 1, (page.url, info)

    def capture(page, name):
        page.screenshot(path=str(screenshots / f"{name}.png"), full_page=False)

    with sync_playwright() as pw:
        browser = pw.chromium.launch(**browser_args)
        context = browser.new_context(locale="ru-RU", viewport={"width": 1440, "height": 960})
        page = context.new_page()
        errors = []
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        base = live_server.url
        page.goto(base)
        page.keyboard.press("Tab")
        assert page.evaluate("document.activeElement.className") == "nande-skip-link"
        page.keyboard.press("Enter")
        assert page.evaluate("document.activeElement.id") == "main-content"
        assert page.locator(".ecosystem-switcher a[aria-current=page]").count() == 1
        assert (
            page.locator(".ecosystem-switcher").evaluate("el=>getComputedStyle(el).position")
            == "sticky"
        )
        assert page.get_by_text("Чужой секрет", exact=True).count() == 0
        page.goto(base)
        capture(page, "kb-discovery-guest-desktop")
        for width in [320, 390, 768, 1440]:
            page.set_viewport_size({"width": width, "height": 900})
            for path in ["/", "/notes/", long.get_absolute_url(), "/accounts/login/"]:
                assert page.goto(base + path).status == 200
                no_overflow(page)
            if width == 390:
                page.goto(base)
                capture(page, "kb-discovery-guest-mobile")
        page.goto(base + "/accounts/login/")
        page.locator("#id_username").fill(user.username)
        page.locator("#id_password").fill("StrongPass123!")
        page.get_by_role("button", name="Войти").click()
        assert page.url.rstrip("/") == base.rstrip("/")
        assert page.get_by_text("Приватная записка", exact=True).count() == 1
        assert page.get_by_text("Чужой секрет", exact=True).count() == 0
        capture(page, "kb-discovery-owner-desktop")
        page.locator("#catalog-q").fill("django")
        page.get_by_role("button", name="Найти", exact=True).click()
        assert page.locator(".note-card").count() == 1
        page.get_by_role("link", name=article.title).click()
        page.get_by_role("button", name="+1 Полезно").click()
        assert page.get_by_role("button", name="+1 Полезно").get_attribute("aria-pressed") == "true"
        page.get_by_role("button", name="Избранное", exact=True).click()
        assert (
            page.get_by_role("button", name="Избранное", exact=True).get_attribute("aria-pressed")
            == "true"
        )
        page.locator("#id_text").fill("Проверка комментария в браузере")
        page.get_by_role("button", name="Добавить комментарий").click()
        assert page.get_by_text("Проверка комментария в браузере", exact=True).count() == 1
        for width in [320, 390, 768, 1440]:
            page.set_viewport_size({"width": width, "height": 900})
            page.goto(base + article.get_absolute_url())
            no_overflow(page)
            if width in [390, 1440]:
                capture(page, f"kb-reader-{width}")
            page.get_by_role("link", name="Редактировать заметку", exact=True).click()
            no_overflow(page)
            if width in [390, 1440]:
                capture(page, f"kb-editor-{width}")
        page.goto(base + "/notes/create/")
        assert not page.locator("#id_is_public").is_checked()
        page.locator("#id_title").fill("Браузерная заметка")
        page.locator("#id_content").fill("Тестовая рукопись")
        assert "симв." in page.locator("[data-editor-count]").inner_text()
        page.locator("#id_tags_input").fill("тест, python")
        page.get_by_role("button", name="Сохранить заметку").click()
        assert page.get_by_role("heading", name="Браузерная заметка").count() == 1
        assert page.get_by_text("Приватная", exact=True).count() >= 1
        page.get_by_role("link", name="Редактировать заметку", exact=True).click()
        edit_url = page.url
        page.locator("#id_content").fill("Черновик конфликтующей вкладки")
        other = context.new_page()
        other.goto(edit_url)
        other.locator("#id_content").fill("Другая вкладка")
        other.get_by_role("button", name="Сохранить заметку").click()
        assert other.get_by_text("Другая вкладка", exact=True).count() == 1
        page.get_by_role("button", name="Сохранить заметку").click()
        assert page.locator(".form-alert").count() == 1
        assert page.locator("#id_content").input_value() == "Черновик конфликтующей вкладки"
        other.reload()
        assert other.get_by_text("Другая вкладка", exact=True).count() == 1
        assert not errors
        # All core browsing and publishing journeys remain available without script.
        native = browser.new_page(
            locale="ru-RU", java_script_enabled=False, viewport={"width": 390, "height": 900}
        )
        native.goto(base + "/accounts/login/")
        native.locator("#id_username").fill(user.username)
        native.locator("#id_password").fill("StrongPass123!")
        native.get_by_role("button", name="Войти").click()
        native.goto(base + "/notes/create/")
        native.locator("#id_title").fill("Без JavaScript")
        native.locator("#id_content").fill("Публичная заметка.")
        native.locator("#id_is_public").check()
        native.get_by_role("button", name="Сохранить заметку").click()
        assert native.get_by_text("Публичная", exact=True).count() >= 1
        native.goto(base + "/favorites/")
        assert native.get_by_role("link", name=article.title).count() == 1
        browser.close()


def test_bilingual_switcher_and_editor_browser(live_server, user_factory, note_factory, tmp_path):
    from playwright.sync_api import sync_playwright

    user = user_factory(username="bilingual")
    note = note_factory(author=user, title="C++ and Кириллица", tags=["django", "данные"])
    secret = note_factory(author=user_factory(), title="Private secret", is_public=False)
    delete_url = f"/notes/{note.slug}/delete/"
    screenshots = Path(os.environ.get("KB_BROWSER_SCREENSHOTS", str(tmp_path)))
    screenshots.mkdir(parents=True, exist_ok=True)
    options = {"args": ["--no-sandbox", "--disable-dev-shm-usage"]}
    if executable := os.getenv("KB_BROWSER_EXECUTABLE"):
        options["executable_path"] = executable
    base = live_server.url
    variants = {
        "en": {
            "home": "Knowledge Base",
            "login": "Sign in",
            "save": "Save note",
            "counter": "chars.",
        },
        "ru": {
            "home": "База знаний",
            "login": "Войти",
            "save": "Сохранить заметку",
            "counter": "симв.",
        },
    }

    with sync_playwright() as pw:
        browser = pw.chromium.launch(**options)
        context = browser.new_context(locale="ru-RU")
        page = context.new_page()
        for lang, labels in variants.items():
            page.goto(base + "/?lang=ru&q=C%2B%2B")
            switch = page.get_by_role("button", name={"en": "English", "ru": "Русский"}[lang])
            switch.click()
            assert page.locator("html").get_attribute("lang") == lang
            assert page.get_by_role("heading", name=labels["home"], exact=True).count() == 1
            assert page.locator("#catalog-q").input_value() == "C++"
            assert "lang=" not in page.url
            assert page.locator(".ecosystem-switcher a[aria-current=page]").count() == 1
            assert switch.get_attribute("aria-pressed") == "true"
            for app in page.locator(".ecosystem-switcher__app").all():
                assert f"lang={lang}" in app.get_attribute("href")
            # Login once using whichever language was explicitly selected.
            if lang == "en":
                page.goto(base + "/accounts/login/")
                page.locator("#id_username").fill(user.username)
                page.locator("#id_password").fill("StrongPass123!")
                page.get_by_role("button", name=labels["login"], exact=True).click()
            for width in [320, 1440]:
                page.set_viewport_size({"width": width, "height": 900})
                for path in [
                    "/",
                    "/notes/",
                    note.get_absolute_url(),
                    "/notes/create/",
                    "/favorites/",
                    f"/profile/{user.username}/",
                    "/tags/django/",
                    delete_url,
                ]:
                    response = page.goto(base + path)
                    assert response.status == 200, (lang, path, response.status)
                    assert page.locator("html").get_attribute("lang") == lang
                    assert page.get_by_text(secret.title, exact=True).count() == 0
                    overflow = page.evaluate(
                        "document.documentElement.scrollWidth - "
                        "document.documentElement.clientWidth"
                    )
                    assert overflow <= 1, (lang, width, path, overflow)
                    if path == "/":
                        page.screenshot(path=str(screenshots / f"kb-{lang}-home-{width}.png"))
                    if path == "/notes/create/":
                        page.locator("#id_content").fill("123abc")
                        assert (
                            f"6 {labels['counter']}"
                            == page.locator("[data-editor-count]").inner_text()
                        )
                        assert (
                            page.get_by_role("button", name=labels["save"], exact=True).count() >= 1
                        )
                        page.screenshot(path=str(screenshots / f"kb-{lang}-editor-{width}.png"))
        # The switch does not depend on JavaScript, and cookies retain the new locale.
        native = browser.new_page(
            java_script_enabled=False, locale="en-US", viewport={"width": 320, "height": 900}
        )
        native.goto(base)
        assert native.locator("html").get_attribute("lang") == "en"
        native.get_by_role("button", name="Русский").click()
        native.goto(base + "/notes/")
        assert native.locator("html").get_attribute("lang") == "ru"
        browser.close()
