import logging
import re
from dataclasses import asdict
from urllib.parse import quote

from fastapi import APIRouter, Request
from fastapi.responses import Response

from app.config import ALLOW_HTML, MAX_MARKDOWN_BYTES
from app.schemas import ConvertRequest
from app.services.pdf import render_pdf
from app.services.render import render_markdown
from app.services.themes import THEMES, get_theme

router = APIRouter(prefix="/api")
logger = logging.getLogger(__name__)


class ApiError(Exception):
    def __init__(self, status, code, message):
        self.status, self.code, self.message = status, code, message


def prepare(payload):
    if len(payload.markdown.encode("utf-8")) > MAX_MARKDOWN_BYTES:
        raise ApiError(413, "document_too_large", "Документ больше допустимого размера")
    if not payload.markdown.strip():
        raise ApiError(400, "empty_document", "Документ пуст")
    try:
        get_theme(payload.options.theme)
    except KeyError:
        raise ApiError(404, "theme_not_found", "Тема не найдена") from None
    return render_markdown(
        payload.markdown, allow_html=ALLOW_HTML, title_hint=payload.options.title
    )


@router.get("/themes")
def themes():
    return {"themes": list(THEMES.values())}


@router.post("/preview")
def preview(payload: ConvertRequest, request: Request):
    try:
        document = prepare(payload)
    except ApiError:
        raise
    except Exception as exc:  # noqa: BLE001 - prevent document data leaking into server tracebacks
        logger.error(
            "Rendering failed, request_id=%s, type=%s",
            request.state.request_id,
            type(exc).__name__,
        )
        raise ApiError(500, "render_failed", "Не удалось обработать документ") from None
    result = asdict(document)
    if not payload.options.toc:
        result["toc_html"] = ""
    return result


@router.post("/convert")
def convert(payload: ConvertRequest, request: Request):
    try:
        document = prepare(payload)
        pdf = render_pdf(document, payload.options)
    except ApiError:
        raise
    except Exception as exc:  # noqa: BLE001 - prevent document data leaking into server tracebacks
        logger.error(
            "Rendering failed, request_id=%s, type=%s",
            request.state.request_id,
            type(exc).__name__,
        )
        raise ApiError(500, "render_failed", "Не удалось обработать документ") from None
    filename = (
        re.sub(r"[^\w .-]", "", document.title, flags=re.UNICODE).strip(" .")[:115]
        or "document"
    )
    header = f"attachment; filename=\"document.pdf\"; filename*=UTF-8''{quote(filename + '.pdf', safe='')}"
    return Response(
        pdf, media_type="application/pdf", headers={"Content-Disposition": header}
    )
