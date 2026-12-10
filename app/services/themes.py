"""Available document themes."""

from app.config import THEMES_DIR

THEMES = {
    "paper": {
        "id": "paper",
        "name": "Paper",
        "description": "Тёплая бумага",
        "accent": "#b88d7a",
        "default": True,
    },
    "modern": {
        "id": "modern",
        "name": "Modern",
        "description": "Чистый современный стиль",
        "accent": "#2563a6",
        "default": False,
    },
    "academic": {
        "id": "academic",
        "name": "Academic",
        "description": "Классическое оформление",
        "accent": "#694236",
        "default": False,
    },
    "minimal": {
        "id": "minimal",
        "name": "Minimal",
        "description": "Лаконичный чёрно-белый стиль",
        "accent": "#555555",
        "default": False,
    },
    "dark": {
        "id": "dark",
        "name": "Dark",
        "description": "Тёмный фон и светлый текст",
        "accent": "#92b8ff",
        "default": False,
    },
}
for theme in THEMES.values():
    theme["css_url"] = f"/static/themes/{theme['id']}.css"
    if not (THEMES_DIR / f"{theme['id']}.css").is_file():
        raise RuntimeError(f"Missing theme stylesheet: {theme['id']}")


def get_theme(theme_id: str) -> dict:
    return THEMES[theme_id]


def theme_path(theme_id: str):
    get_theme(theme_id)
    return THEMES_DIR / f"{theme_id}.css"
