from fastapi import (
    APIRouter,
    File,
    Form,
    HTTPException,
    UploadFile,
)

from app.services.image_service import (
    decode_image_bytes,
    get_image_info,
)

router = APIRouter(
    prefix="/body-analysis",
    tags=["body analysis"],
)

ALLOWED_IMAGE_TYPES = {
    "image/jpeg",
    "image_png",
    "image/webp",
}
MAX_IMAGE_SIZE = 10 * 1024 * 1024


async def read_validated_image(
    upload_file: UploadFile,
    image_name: str,
) -> bytes:
    if upload_file.content_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(
            status_code=415,
            detail=(f"{image_name} 사진은 JPEG, PNG 또는 WebP 형식이어야 합니다."),
        )
    image_bytes = await upload_file.read(MAX_IMAGE_SIZE + 1)

    if not image_bytes:
        raise HTTPException(
            status_code=400,
            detail=f"{image_name} 사진이 비어 있습니다.",
        )
    if len(image_bytes) > MAX_IMAGE_SIZE:
        raise HTTPException(
            status_code=413,
            detail=(f"{image_name} 사진은 10MB 이하여야 합니다."),
        )

    return image_bytes


@router.post("")
async def analyze_body(
    height: float = Form(..., ge=100, le=230),
    weight: float = Form(..., ge=30, le=250),
    waist: float | None = Form(None, ge=40, le=200),
    front_image: UploadFile = File(...),
    side_image: UploadFile = File(...),
):
    front_bytes = await read_validated_image(
        front_image,
        "정면",
    )

    side_bytes = await read_validated_image(
        side_image,
        "측면",
    )
    try:
        front = decode_image_bytes(
            front_bytes,
            "정면",
        )

        side = decode_image_bytes(
            side_bytes,
            "측면",
        )
    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        ) from error

    return {
        "body_info": {
            "height": height,
            "weight": weight,
            "waist": waist,
        },
        "images": {
            "front": {
                "filename": front_image.filename,
                "content_type": front_image.content_type,
                **get_image_info(front),
            },
            "side": {
                "filename": side_image.filename,
                "content_type": side_image.content_type,
                **get_image_info(side),
            },
        },
    }
