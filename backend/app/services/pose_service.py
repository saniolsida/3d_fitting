from pathlib import Path
import cv2
import mediapipe as mp
import numpy as np
from app.services.segmentation_service import (
    analyze_segmentation_mask,
    measure_mask_width,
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


def detect_pose(image_bgr: np.ndarray) -> dict:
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

    shoulder_center_x = (left_shoulder.x + right_shoulder.x) / 2

    shoulder_center_y = (left_shoulder.y + right_shoulder.y) / 2

    hip_center_x = (left_hip.x + right_hip.x) / 2

    hip_center_y = (left_hip.y + right_hip.y) / 2

    waist_ratio = 0.70

    waist_x = shoulder_center_x + (hip_center_x - shoulder_center_x) * waist_ratio

    waist_y = shoulder_center_y + (hip_center_y - shoulder_center_y) * waist_ratio

    waist_width = None

    if segmentation_mask is not None:
        waist_width = measure_mask_width(
            segmentation_mask,
            normalized_y=waist_y,
            normalized_center_x=waist_x,
        )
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
        "widths": {
            "waist": waist_width,
        },
    }
