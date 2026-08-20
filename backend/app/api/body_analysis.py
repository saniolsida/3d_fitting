from fastapi import (
    APIRouter,
    File,
    Form,
    HTTPException,
    UploadFile,
)
from typing import Literal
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
    estimate_hip_circumference,
    estimate_shoulder_width,
    estimate_waist_circumference,
    estimate_chest_circumference,
    estimate_body_segment_lengths,
)
from app.services.pose_quality_service import (
    analyze_front_pose_quality,
    analyze_side_pose_quality,
)
from app.services.pose_service import detect_pose
from starlette.concurrency import run_in_threadpool
from app.services.avatar_service import (
    create_fitted_avatar,
)
from uuid import UUID, uuid4
from app.services.analysis_job_service import (
    complete_analysis_job,
    create_analysis_job,
    fail_analysis_job,
    get_analysis_job,
    update_analysis_job,
)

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


@router.get("/progress/{job_id}")
async def get_analysis_progress(
    job_id: str,
):
    try:
        normalized_job_id = UUID(job_id).hex
    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail="올바르지 않은 작업 ID입니다.",
        ) from error

    job = get_analysis_job(normalized_job_id)

    if job is None:
        raise HTTPException(
            status_code=404,
            detail="분석 작업을 찾을 수 없습니다.",
        )

    return job


@router.post("")
async def analyze_body(
    height: float = Form(..., ge=100, le=230),
    weight: float = Form(..., ge=30, le=250),
    waist: float | None = Form(None, ge=40, le=200),
    gender: Literal["male", "female"] = Form(...),
    job_id: str | None = Form(None),
    front_image: UploadFile = File(...),
    side_image: UploadFile = File(...),
):

    if job_id is None:
        normalized_job_id = uuid4().hex
    else:
        try:
            normalized_job_id = UUID(job_id).hex
        except ValueError as error:
            raise HTTPException(
                status_code=400,
                detail="올바르지 않은 작업 ID입니다.",
            ) from error

    create_analysis_job(normalized_job_id)

    update_analysis_job(
        normalized_job_id,
        5,
        "사진 파일을 확인하고 있습니다.",
    )

    try:
        front_bytes = await read_validated_image(
            front_image,
            "정면",
        )

        side_bytes = await read_validated_image(
            side_image,
            "측면",
        )
    except HTTPException as error:
        fail_analysis_job(
            normalized_job_id,
            str(error.detail),
        )

        raise

    update_analysis_job(
        normalized_job_id,
        10,
        "사진을 불러왔습니다.",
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

        front_analysis_info = get_image_info(front_for_analysis)
        side_analysis_info = get_image_info(side_for_analysis)

        front_quality = analyze_image_quality(front_for_analysis)
        side_quality = analyze_image_quality(side_for_analysis)

        update_analysis_job(
            normalized_job_id,
            25,
            "사진 품질을 확인했습니다.",
        )
        front_pose = detect_pose(front_for_analysis)

        front_pose_quality = analyze_front_pose_quality(
            front_pose,
        )

        side_pose = detect_pose(
            side_for_analysis,
            waist_ratio=front_pose.get("waist_ratio"),
            hip_ratio=front_pose.get("hip_ratio"),
            chest_ratio=front_pose.get("chest_ratio"),
        )

        side_pose_quality = analyze_side_pose_quality(side_pose)

        update_analysis_job(
            normalized_job_id,
            45,
            "신체 자세와 실루엣을 분석했습니다.",
        )

        front_scale = calculate_pixel_scale(height, front_pose["segmentation"], "정면")

        side_scale = calculate_pixel_scale(
            height,
            side_pose["segmentation"],
            "측면",
        )

        body_segment_measurement = None
        shoulder_measurement = None
        waist_measurement = None
        hip_measurement = None
        waist_to_hip_ratio = None
        chest_measurement = None
        avatar_result = None

        pose_is_acceptable = (
            front_pose_quality["is_acceptable"] and side_pose_quality["is_acceptable"]
        )

        if not pose_is_acceptable:
            raise ValueError("촬영 자세가 적합하지 않아 아바타를 생성할 수 없습니다.")

        if front_pose_quality["is_acceptable"]:
            shoulder_measurement = estimate_shoulder_width(
                front_pose=front_pose,
                front_scale=front_scale,
                image_width=front_analysis_info["width"],
                image_height=front_analysis_info["height"],
            )

            body_segment_measurement = estimate_body_segment_lengths(
                front_pose=front_pose,
                front_scale=front_scale,
                image_width=front_analysis_info["width"],
                image_height=front_analysis_info["height"],
            )

        if pose_is_acceptable:
            waist_measurement = estimate_waist_circumference(
                front_waist=front_pose["widths"]["waist"],
                side_waist=side_pose["widths"]["waist"],
                front_scale=front_scale,
                side_scale=side_scale,
                provided_waist_cm=waist,
            )

            hip_measurement = estimate_hip_circumference(
                front_hip=front_pose["widths"]["hip"],
                side_hip=side_pose["widths"]["hip"],
                front_scale=front_scale,
                side_scale=side_scale,
            )

            waist_to_hip_ratio = (
                waist_measurement["estimated_circumference_cm"]
                / hip_measurement["estimated_circumference_cm"]
            )

            chest_measurement = estimate_chest_circumference(
                front_chest=front_pose["widths"]["chest"],
                side_chest=side_pose["widths"]["chest"],
                front_scale=front_scale,
                side_scale=side_scale,
            )

            update_analysis_job(
                normalized_job_id,
                60,
                "신체 치수 계산을 완료했습니다.",
            )

            target_waist_cm = (
                waist
                if waist is not None
                else waist_measurement["estimated_circumference_cm"]
            )

            chest_ratio = front_pose.get("chest_ratio")
            waist_ratio = front_pose.get("waist_ratio")
            hip_ratio = front_pose.get("hip_ratio")

            if chest_ratio is None:
                chest_ratio = 0.44

            if waist_ratio is None:
                waist_ratio = 0.61

            if hip_ratio is None:
                hip_ratio = 0.10

            avatar_result = await run_in_threadpool(
                create_fitted_avatar,
                height_cm=height,
                gender=gender,
                chest_cm=chest_measurement["estimated_circumference_cm"],
                waist_cm=target_waist_cm,
                hip_cm=hip_measurement["estimated_circumference_cm"],
                chest_ratio=chest_ratio,
                waist_ratio=waist_ratio,
                hip_ratio=hip_ratio,
                progress_callback=(
                    lambda progress, message: update_analysis_job(
                        normalized_job_id,
                        progress,
                        message,
                    )
                ),
            )

    except ValueError as error:
        fail_analysis_job(
            normalized_job_id,
            str(error),
        )

        raise HTTPException(
            status_code=400,
            detail=str(error),
        ) from error

    except Exception:
        fail_analysis_job(
            normalized_job_id,
            "아바타 생성 중 오류가 발생했습니다.",
        )

        raise

    complete_analysis_job(normalized_job_id)

    return {
        "analysis_job_id": normalized_job_id,
        "body_info": {
            "height": height,
            "weight": weight,
            "gender": gender,
            "waist": waist,
        },
        "measurements": {
            "shoulder": shoulder_measurement,
            "body_segments": body_segment_measurement,
            "chest": chest_measurement,
            "waist": waist_measurement,
            "hip": hip_measurement,
            "waist_to_hip_ratio": waist_to_hip_ratio,
        },
        "avatar": avatar_result,
        "images": {
            "front": {
                "filename": front_image.filename,
                "content_type": front_image.content_type,
                "original": get_image_info(front),
                "analysis": front_analysis_info,
                "quality": front_quality,
                "pose_quality": front_pose_quality,
                "pose": front_pose,
                "scale": front_scale,
            },
            "side": {
                "filename": side_image.filename,
                "content_type": side_image.content_type,
                "original": get_image_info(side),
                "analysis": side_analysis_info,
                "quality": side_quality,
                "pose_quality": side_pose_quality,
                "pose": side_pose,
                "scale": side_scale,
            },
        },
    }
