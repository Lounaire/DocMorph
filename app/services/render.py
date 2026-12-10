"""Render Markdown into a document fragment."""

import re
from dataclasses import dataclass
from html import escape

import bleach
from markdown_it import MarkdownIt
from mdit_py_plugins.anchors import anchors_plugin
from mdit_py_plugins.footnote import footnote_plugin
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import TextLexer, get_lexer_by_name
from pygments.util import ClassNotFound


@dataclass(frozen=True)
class RenderedDocument:
    html: str
    title: str
    toc_html: str
    css: str
    warnings: list[str]


def render_markdown(
    text: str, *, allow_html: bool = False, title_hint: str = ""
) -> RenderedDocument:
    def highlight_code(code, language, _attrs):
        try:
            lexer = get_lexer_by_name(language) if language else TextLexer()
        except ClassNotFound:
            lexer = TextLexer()
        return highlight(code, lexer, HtmlFormatter(nowrap=True))

    parser = (
        MarkdownIt(
            "commonmark",
            {"html": allow_html, "typographer": True, "highlight": highlight_code},
        )
        .enable(["table", "strikethrough"])
        .use(anchors_plugin, min_level=1, max_level=6)
        .use(footnote_plugin)
    )
    tokens = parser.parse(text)
    first_title = ""
    headings = []
    for i, token in enumerate(tokens):
        if token.type == "heading_open":
            plain = tokens[i + 1].content
            if token.tag == "h1" and not first_title:
                first_title = plain
            if token.tag in ("h2", "h3"):
                headings.append(
                    f'<li><a href="#{escape(str(token.attrGet("id") or ""), quote=True)}">{escape(plain)}</a></li>'
                )
    html = parser.renderer.render(tokens, parser.options, {}).replace("↩︎", "[назад]")
    if allow_html:
        tags = set(bleach.sanitizer.ALLOWED_TAGS) | {
            "p",
            "h1",
            "h2",
            "h3",
            "h4",
            "h5",
            "h6",
            "pre",
            "code",
            "span",
            "table",
            "thead",
            "tbody",
            "tr",
            "th",
            "td",
            "hr",
            "br",
            "del",
            "sup",
            "section",
            "ol",
            "ul",
            "li",
            "blockquote",
            "img",
        }
        html = bleach.clean(
            html,
            tags=tags,
            attributes={
                "*": ["id", "class"],
                "a": ["href", "title", "rel"],
                "img": ["src", "alt", "title"],
            },
            protocols={"http", "https", "mailto", "data"},
            strip=True,
        )
    warnings = []
    if re.search(r'<img\b[^>]*\bsrc="https?://', html, re.IGNORECASE):
        warnings.append("Внешние изображения могут быть недоступны при конвертации.")
    return RenderedDocument(
        html,
        title_hint or first_title or "Документ",
        '<nav class="toc"><h2>Оглавление</h2><ol>' + "".join(headings) + "</ol></nav>"
        if headings
        else "",
        "\n".join(
            line
            for line in HtmlFormatter()
            .get_style_defs(".document pre code")
            .splitlines()
            if not line.startswith(".document pre code {")
        ),
        warnings,
    )
