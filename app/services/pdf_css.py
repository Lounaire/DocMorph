"""Generate CSS for page and typography options."""

from app.schemas import ConvertOptions


def build_page_css(options: ConvertOptions) -> str:
    m = options.margins
    fonts = {
        "sans": "DejaVu Sans, sans-serif",
        "serif": "DejaVu Serif, serif",
        "mono": "DejaVu Sans Mono, monospace",
    }

    def css_text(value):
        return (
            '"'
            + value.replace("\\", "\\\\")
            .replace('"', '\\"')
            .replace("\n", "\\a ")
            .replace("\r", "")
            + '"'
        )

    header = css_text(options.header_text)
    footer = css_text(options.footer_text)
    numbers = (
        (' " "' if options.footer_text else "") + ' counter(page) " / " counter(pages)'
        if options.page_numbers
        else ""
    )
    return f"@page {{ size: {options.page_size} {options.orientation}; margin: {m.top}mm {m.right}mm {m.bottom}mm {m.left}mm; @top-center {{ content: {header}; }} @bottom-center {{ content: {footer}{numbers}; }} }} .document {{ font-family: {fonts[options.font_family]}; font-size: {options.font_size_pt}pt; line-height: {options.line_height}; }} h2 {{ break-after: avoid; }} pre, table, blockquote {{ break-inside: avoid; }} p {{ orphans: 3; widows: 3; }}"
