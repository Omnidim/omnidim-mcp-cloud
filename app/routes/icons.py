from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import FileResponse

from app.config import get_settings

router = APIRouter(tags=["icons"])

_STATIC = Path(__file__).parent.parent / "static"
_CACHE_HEADERS = {"Cache-Control": "public, max-age=86400"}
_PNG_PATH = "/apple-touch-icon.png"


@router.get("/favicon.ico", include_in_schema=False)
async def favicon() -> FileResponse:
    return FileResponse(_STATIC / "favicon.ico", media_type="image/x-icon", headers=_CACHE_HEADERS)


@router.get(_PNG_PATH, include_in_schema=False)
async def apple_touch_icon() -> FileResponse:
    return FileResponse(
        _STATIC / "apple-touch-icon.png", media_type="image/png", headers=_CACHE_HEADERS
    )


def server_icons() -> list[dict[str, object]]:
    return [
        {
            "src": f"{get_settings().issuer}{_PNG_PATH}",
            "mimeType": "image/png",
            "sizes": ["180x180"],
        }
    ]
