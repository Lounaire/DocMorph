"""PDF generation with restricted resource fetching."""

import logging
from html import escape
from pathlib import Path
from urllib.parse import unquote, urlsplit

from weasyprint import CSS, HTML
from weasyprint.urls import URLFetcher

from app import __version__
from app.config import ALLOW_REMOTE_IMAGES, STATIC_DIR
from app.services.pdf_css import build_page_css
from app.services.themes import theme_path

# WeasyPrint diagnostics can contain user-controlled URLs or text.
logging.getLogger("weasyprint").addFilter(lambda record: False)


class SafeURLFetcher(URLFetcher):
    def fetch(self, url, headers=None):
        parsed = urlsplit(url)
        if parsed.scheme == "data":
            return super().fetch(url, headers)
        if parsed.scheme == "file" and parsed.netloc in ("", "localhost"):
            path = Path(unquote(parsed.path)).resolve()
            if path.is_relative_to(STATIC_DIR.resolve()):
                return super().fetch(url, headers)
        if ALLOW_REMOTE_IMAGES and parsed.scheme in ("http", "https"):
            return super().fetch(url, headers)
        raise ValueError("Resource URL is not allowed")


def render_pdf(document, options):
    toc = document.toc_html if options.toc else ""
    source = f'<!doctype html><html><head><meta charset="utf-8"><title>{escape(document.title)}</title><meta name="author" content="{escape(options.author, quote=True)}"><meta name="generator" content="DocMorph {__version__}"></head><body><article class="document">{toc}{document.html}</article></body></html>'
    styles = [
        CSS(filename=str(STATIC_DIR / "print.css")),
        CSS(filename=str(theme_path(options.theme))),
        CSS(string=build_page_css(options)),
        CSS(string=document.css),
    ]
    return HTML(
        string=source, base_url=str(STATIC_DIR), url_fetcher=SafeURLFetcher()
    ).write_pdf(stylesheets=styles)
