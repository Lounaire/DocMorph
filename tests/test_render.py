from app.services.render import render_markdown


def test_markdown_and_anchors():
    doc = render_markdown(
        "# Привет\n\n## Раздел\n\n## Раздел\n\n**жирный** *курсив*\n\n- пункт\n\n| A | B |\n|---|---|\n| 1 | 2 |\n\n```python\nprint(1)\n```\n\n[ссылка](https://example.com)"
    )
    for value in ("Привет", "жирный", "курсив", "пункт", "<table>", "print", "ссылка"):
        assert value in doc.html
    assert 'id="раздел"' in doc.html and 'id="раздел-1"' in doc.html
    assert "Раздел" in doc.toc_html


def test_html_is_escaped_or_sanitized():
    text = "<script>alert(1)</script><img src=x onerror=alert(1)>"
    assert "&lt;script&gt;" in render_markdown(text).html
    cleaned = render_markdown(text, allow_html=True).html
    assert "<script" not in cleaned and "onerror" not in cleaned


def test_footnotes_and_links():
    doc = render_markdown(
        "Ссылка [пример](https://example.com) и сноска[^1].\n\n[^1]: Примечание."
    )
    assert "https://example.com" in doc.html
    assert "Примечание" in doc.html and "[назад]" in doc.html
