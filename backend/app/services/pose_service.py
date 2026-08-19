from pathlib import Path
import cv2
import mediapipe as mp
import numpy as np
from app.services.segmentation_service import (
    analyze_segmentation_mask,
    measure_mask_width,
    find_narrowest_torso_width,
    find_widest_hip_width,
    find_widest_chest_width,
)

MODEL_PATH = (
    Path(__file__).resolve().parents[2] / "models" / "pose_landmarker_lite.task"
)

BaseOptions = mp.tasks.BaseOptions
PoseLandmarker = mp.tasks.vision.PoseLandmarker
PoseLandmarkerOptions = mp.tasks.vision.PoseLandmarkerOptions
RunningMode = mp.tasks.vision.RunningMode

options = PoseLandmarkerOptions(
    base_options=BaseOptions(model_asset_path=str(MODEL_PATH)),
    running_mode=RunningMode.IMAGE,
    num_poses=1,
    min_pose_detection_confidence=0.5,
    min_pose_presence_confidence=0.5,
    output_segmentation_masks=True,
)

landmarker = PoseLandmarker.create_from_options(options)


def detect_pose(
    image_bgr: np.ndarray,
    waist_ratio: float | None = None,
    hip_ratio: float | None = None,
    chest_ratio: float | None = None,
) -> dict:
    """OpenCV 이미지를 받아 신체 관절 좌표를 반환한다."""

    image_rgb = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB)

    mediapipe_image = mp.Image(
        image_format=mp.ImageFormat.SRGB,
        data=image_rgb,
    )

    result = landmarker.detect(mediapipe_image)

    segmentation_mask = None

    segmentation = {
        "detected": False,
        "bounding_box": None,
    }
    if result.segmentation_masks:
        segmentation_mask = result.segmentation_masks[0].numpy_view()

        segmentation = analyze_segmentation_mask(
            segmentation_mask,
        )

    if not result.pose_landmarks:
        return {"detected": False, "landmarks": [], "segmentation": segmentation}

    pose_landmarks = result.pose_landmarks[0]

    left_shoulder = pose_landmarks[11]
    right_shoulder = pose_landmarks[12]
    left_hip = pose_landmarks[23]
    right_hip = pose_landmarks[24]
    left_knee = pose_landmarks[25]
    right_knee = pose_landmarks[26]

    shoulder_center_x = (left_shoulder.x + right_shoulder.x) / 2

    shoulder_width = abs(left_shoulder.x - right_shoulder.x)

    shoulder_center_y = (left_shoulder.y + right_shoulder.y) / 2

    hip_center_x = (left_hip.x + right_hip.x) / 2

    hip_center_y = (left_hip.y + right_hip.y) / 2

    knee_center_x = (left_knee.x + right_knee.x) / 2

    knee_center_y = (left_knee.y + right_knee.y) / 2

    waist_width = None
    selected_waist_ratio = waist_ratio

    chest_width = None
    selected_chest_ratio = chest_ratio

    if segmentation_mask is not None:
        # 정면처럼 비율이 전달되지 않았다면 자동 탐색한다.
        if selected_waist_ratio is None:
            waist_width = find_narrowest_torso_width(
                segmentation_mask,
                shoulder_center_x=shoulder_center_x,
                shoulder_center_y=shoulder_center_y,
                hip_center_x=hip_center_x,
                hip_center_y=hip_center_y,
            )

            if waist_width is not None:
                selected_waist_ratio = waist_width["ratio"]

        # 자동 탐색도 실패했을 때만 기본값을 사용한다.
        if selected_waist_ratio is None:
            selected_waist_ratio = 0.65

        # 자동 탐색 결과가 없다면 지정된 비율로 측정한다.
        if waist_width is None:
            waist_x = (
                shoulder_center_x
                + (hip_center_x - shoulder_center_x) * selected_waist_ratio
            )

            waist_y = (
                shoulder_center_y
                + (hip_center_y - shoulder_center_y) * selected_waist_ratio
            )

            waist_width = measure_mask_width(
                segmentation_mask,
                normalized_y=waist_y,
                normalized_center_x=waist_x,
            )

            if waist_width is not None:
                waist_width["ratio"] = selected_waist_ratio

    if segmentation_mask is not None and waist_width is not None:
        waist_normalized = waist_width["normalized"]

        waist_center_x = (waist_normalized["left"] + waist_normalized["right"]) / 2

        waist_center_y = waist_normalized["y"]

        if selected_chest_ratio is None:
            chest_width = find_widest_chest_width(
                segmentation_mask,
                shoulder_center_x=shoulder_center_x,
                shoulder_center_y=shoulder_center_y,
                shoulder_width=shoulder_width,
                waist_center_x=waist_center_x,
                waist_center_y=waist_center_y,
            )

            if chest_width is not None:
                selected_chest_ratio = chest_width["ratio"]

        if selected_chest_ratio is None:
            selected_chest_ratio = 0.45

        if chest_width is None:
            chest_x = (
                shoulder_center_x
                + (waist_center_x - shoulder_center_x) * selected_chest_ratio
            )

            chest_y = (
                shoulder_center_y
                + (waist_center_y - shoulder_center_y) * selected_chest_ratio
            )

            chest_width = measure_mask_width(
                segmentation_mask,
                normalized_y=chest_y,
                normalized_center_x=chest_x,
            )

            if chest_width is not None:
                chest_width["ratio"] = selected_chest_ratio

    hip_width = None
    selected_hip_ratio = hip_ratio

    if segmentation_mask is not None:
        if selected_hip_ratio is None:
            hip_width = find_widest_hip_width(
                segmentation_mask,
                hip_center_x=hip_center_x,
                hip_center_y=hip_center_y,
                knee_center_x=knee_center_x,
                knee_center_y=knee_center_y,
            )

            if hip_width is not None:
                selected_hip_ratio = hip_width["ratio"]

        if selected_hip_ratio is None:
            selected_hip_ratio = 0.15

        if hip_width is None:
            hip_x = hip_center_x + (knee_center_x - hip_center_x) * selected_hip_ratio

            hip_y = hip_center_y + (knee_center_y - hip_center_y) * selected_hip_ratio

            hip_width = measure_mask_width(
                segmentation_mask,
                normalized_y=hip_y,
                normalized_center_x=hip_x,
            )

            if hip_width is not None:
                hip_width["ratio"] = selected_hip_ratio

    landmarks = [
        {
            "index": index,
            "x": landmark.x,
            "y": landmark.y,
            "z": landmark.z,
            "visibility": landmark.visibility,
            "presence": landmark.presence,
        }
        for index, landmark in enumerate(pose_landmarks)
    ]

    return {
        "detected": True,
        "landmarks": landmarks,
        "segmentation": segmentation,
        "waist_ratio": selected_waist_ratio,
        "hip_ratio": selected_hip_ratio,
        "chest_ratio": selected_chest_ratio,
        "widths": {
            "chest": chest_width,
            "waist": waist_width,
            "hip": hip_width,
        },
    }
