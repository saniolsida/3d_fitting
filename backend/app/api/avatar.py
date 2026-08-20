from pathlib import Path
from uuid import UUID
from fastapi import (
    APIRouter,
    HTTPException,
)
from fastapi.responses import FileResponse
from typing import Literal

router = APIRouter(
    prefix="/avatar",
    tags=["avatar"],
)

PROJECT_DIR = Path(__file__).resolve().parents[3]
AVATAR_PATH = PROJECT_DIR / "outputs" / "fitted_avatar.glb"
AVATAR_OUTPUT_DIR = PROJECT_DIR / "outputs" / "avatars"
GARMENT_TEMPLATE_DIR = PROJECT_DIR / "backend" / "models" / "garments"


@router.get("/{avatar_id}/garments/{garment_id}")
async def get_generated_garment(
    avatar_id: str,
    garment_id: Literal["test_top", "shirt"],
) -> FileResponse:
    try:
        normalized_avatar_id = UUID(avatar_id).hex
    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=("올바르지 않은 아바타 ID입니다."),
        ) from error

    garment_path = AVATAR_OUTPUT_DIR / (f"{normalized_avatar_id}_{garment_id}.glb")

    # 아바타 전용 셔츠가 없으면 Blender에서 만든 공용 셔츠를 사용한다.
    if garment_id == "shirt" and not garment_path.exists():
        garment_path = GARMENT_TEMPLATE_DIR / "shirt_template.glb"

    if not garment_path.exists():
        raise HTTPException(
            status_code=404,
            detail="의상 파일을 찾을 수 없습니다.",
        )

    return FileResponse(
        path=garment_path,
        media_type="model/gltf-binary",
        filename=garment_path.name,
    )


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
