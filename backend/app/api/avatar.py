from pathlib import Path

from fastapi import (
    APIRouter,
    HTTPException,
)
from fastapi.responses import FileResponse

router = APIRouter(
    prefix="/avatar",
    tags=["avatar"],
)

PROJECT_DIR = Path(__file__).resolve().parents[3]
AVATAR_PATH = PROJECT_DIR / "outputs" / "fitted_avatar.glb"


@router.get("")
async def get_avatar() -> FileResponse:
    if not AVATAR_PATH.exists():
        raise HTTPException(
            status_code=404,
            detail="생성된 아바타 파일이 없습니다.",
        )

    return FileResponse(
        path=AVATAR_PATH,
        media_type="model/gltf-binary",
        filename="fitted_avatar.glb",
    )
