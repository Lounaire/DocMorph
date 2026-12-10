from io import BytesIO

import pytest
from pypdf import PdfReader

from app.schemas import ConvertOptions
from app.services.pdf import SafeURLFetcher, render_pdf
from app.services.render import render_markdown


def test_pdf_text_and_size():
    data = render_pdf(render_markdown("# Привет\n\nТекст"), ConvertOptions())
    page = PdfReader(BytesIO(data)).pages[0]
    assert "Привет" in page.extract_text()
    assert abs(float(page.mediabox.width) - 595) < 2
    assert abs(float(page.mediabox.height) - 842) < 2


def test_remote_and_outside_files_blocked():
    fetcher = SafeURLFetcher()
    for url in ("http://169.254.169.254/", "file:///etc/passwd"):
        with pytest.raises(ValueError):
            fetcher(url)


def test_external_image_never_reaches_fetcher(monkeypatch):
    from weasyprint.urls import URLFetcher

    calls = []
    original = URLFetcher.fetch

    def record(self, url, headers=None):
        calls.append(url)
        return original(self, url, headers)

    monkeypatch.setattr(URLFetcher, "fetch", record)
    data = render_pdf(
        render_markdown("# Проверка\n\n![image](http://169.254.169.254/latest)"),
        ConvertOptions(),
    )
    assert data.startswith(b"%PDF-")
    assert not any("169.254.169.254" in url for url in calls)


def test_letter_landscape_toc_and_headers():
    options = ConvertOptions(
        page_size="Letter",
        orientation="landscape",
        toc=True,
        header_text="Заголовок",
        footer_text="Нижний колонтитул",
    )
    document = render_markdown("# Отчёт\n\n## Раздел\n\nТекст")
    page = PdfReader(BytesIO(render_pdf(document, options))).pages[0]
    text = page.extract_text()
    assert all(
        value in text
        for value in ("Оглавление", "Раздел", "Заголовок", "Нижний колонтитул 1 / 1")
    )
    assert abs(float(page.mediabox.width) - 792) < 2
    assert abs(float(page.mediabox.height) - 612) < 2


def test_theme_changes_pdf():
    document = render_markdown("# Тема\n\nТекст")
    assert render_pdf(document, ConvertOptions(theme="paper")) != render_pdf(
        document, ConvertOptions(theme="dark")
    )


def test_multi_page_numbers_match_page_count():
    text = "# Много страниц\n\n" + "\n\n".join(
        f"Абзац {i}: содержание страницы." for i in range(100)
    )
    document = render_markdown(text)
    pages = PdfReader(BytesIO(render_pdf(document, ConvertOptions()))).pages
    assert len(pages) > 1
    for number, page in enumerate(pages, 1):
        assert f"{number} / {len(pages)}" in page.extract_text()
    pages_without_numbers = PdfReader(
        BytesIO(render_pdf(document, ConvertOptions(page_numbers=False)))
    ).pages
    assert all(
        f"{number} / {len(pages_without_numbers)}" not in page.extract_text()
        for number, page in enumerate(pages_without_numbers, 1)
    )


def test_denied_image_url_is_not_logged(caplog):
    secret = "private-document-marker-8172"
    document = render_markdown(f"# Отчёт\n\n![image](http://169.254.169.254/{secret})")
    render_pdf(document, ConvertOptions())
    assert secret not in caplog.text
