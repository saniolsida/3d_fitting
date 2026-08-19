from pathlib import Path
from uuid import UUID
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
AVATAR_OUTPUT_DIR = PROJECT_DIR / "outputs" / "avatars"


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


@router.get("/{avatar_id}")
async def get_generated_avatar(
    avatar_id: str,
) -> FileResponse:
    try:
        normalized_avatar_id = UUID(avatar_id).hex
    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail="올바르지 않은 아바타 ID입니다.",
        ) from error

    avatar_path = AVATAR_OUTPUT_DIR / f"{normalized_avatar_id}.glb"

    if not avatar_path.exists():
        raise HTTPException(
            status_code=404,
            detail="아바타 파일을 찾을 수 없습니다.",
        )

    return FileResponse(
        path=avatar_path,
        media_type="model/gltf-binary",
        filename=f"{normalized_avatar_id}.glb",
    )
