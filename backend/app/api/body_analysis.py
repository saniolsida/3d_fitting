from fastapi import (
    APIRouter,
    File,
    Form,
    HTTPException,
    UploadFile,
)

from app.services.image_quality_service import (
    analyze_image_quality,
)
from app.services.image_service import (
    decode_image_bytes,
    get_image_info,
    resize_for_analysis,
)
from app.services.measurement_service import (
    calculate_pixel_scale,
    estimate_waist_circumference,
)
from app.services.pose_quality_service import (
    analyze_front_pose_quality,
    analyze_side_pose_quality,
)
from app.services.pose_service import detect_pose

router = APIRouter(
    prefix="/body-analysis",
    tags=["body analysis"],
)

ALLOWED_IMAGE_TYPES = {
    "image/jpeg",
    "image/png",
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

        front_for_analysis = resize_for_analysis(front)
        side_for_analysis = resize_for_analysis(side)

        front_quality = analyze_image_quality(front_for_analysis)
        side_quality = analyze_image_quality(side_for_analysis)

        front_pose = detect_pose(front_for_analysis)

        front_pose_quality = analyze_front_pose_quality(
            front_pose,
        )

        side_pose = detect_pose(
            side_for_analysis,
            waist_ratio=front_pose.get("waist_ratio"),
        )

        side_pose_quality = analyze_side_pose_quality(side_pose)

        front_scale = calculate_pixel_scale(height, front_pose["segmentation"], "정면")

        side_scale = calculate_pixel_scale(
            height,
            side_pose["segmentation"],
            "측면",
        )

        waist_measurement = estimate_waist_circumference(
            front_waist=front_pose["widths"]["waist"],
            side_waist=side_pose["widths"]["waist"],
            front_scale=front_scale,
            side_scale=side_scale,
            provided_waist_cm=waist,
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
        "measurements": {
            "waist": waist_measurement,
        },
        "images": {
            "front": {
                "filename": front_image.filename,
                "content_type": front_image.content_type,
                "original": get_image_info(front),
                "analysis": get_image_info(front_for_analysis),
                "quality": front_quality,
                "pose_quality": front_pose_quality,
                "pose": front_pose,
                "scale": front_scale,
            },
            "side": {
                "filename": side_image.filename,
                "content_type": side_image.content_type,
                "original": get_image_info(side),
                "analysis": get_image_info(side_for_analysis),
                "quality": side_quality,
                "pose_quality": side_pose_quality,
                "pose": side_pose,
                "scale": side_scale,
            },
        },
    }
