import cv2
import numpy as np


def analyze_segmentation_mask(
    segmentation_mask: np.ndarray,
    threshold: float = 0.5,
) -> dict:
    """MediaPipe 마스크에서 사람 영역의 경계를 구한다."""

    mask = np.squeeze(segmentation_mask)

    binary_mask = (mask >= threshold).astype(np.uint8)

    foreground_points = cv2.findNonZero(binary_mask)

    if foreground_points is None:
        return {
            "detected": False,
            "bounding_box": None,
        }

    x, y, width, height = cv2.boundingRect(foreground_points)

    image_height, image_width = binary_mask.shape

    touches_border = (
        x == 0 or y == 0 or x + width >= image_width or y + height >= image_height
    )

    return {
        "detected": True,
        "bounding_box": {
            "x": x,
            "y": y,
            "width": width,
            "height": height,
            "top": y,
            "bottom": y + height - 1,
            "left": x,
            "right": x + width - 1,
        },
        "foreground_ratio": float(binary_mask.mean()),
        "touches_border": touches_border,
    }


def measure_mask_width(
    segmentation_mask: np.ndarray,
    normalized_y: float,
    normalized_center_x: float,
    threshold: float = 0.5,
) -> dict | None:
    """지정된 높이에서 몸통이 차지하는 가로 폭을 측정한다."""

    mask = np.squeeze(segmentation_mask)
    binary_mask = (mask >= threshold).astype(np.uint8)

    image_height, image_width = binary_mask.shape

    row_y = int(
        np.clip(
            round(normalized_y * (image_height - 1)),
            0,
            image_height - 1,
        )
    )

    center_x = int(
        np.clip(
            round(normalized_center_x * (image_width - 1)),
            0,
            image_width - 1,
        )
    )

    row = binary_mask[row_y]
    foreground_x = np.flatnonzero(row)

    if foreground_x.size == 0:
        return None

    if row[center_x] == 0:
        nearest_index = np.argmin(np.abs(foreground_x - center_x))
        center_x = int(foreground_x[nearest_index])

    left = center_x
    while left > 0 and row[left - 1] == 1:
        left -= 1

    right = center_x
    while right < image_width - 1 and row[right + 1] == 1:
        right += 1

    return {
        "row_y": row_y,
        "left": left,
        "right": right,
        "width_pixels": right - left + 1,
        "normalized": {
            "y": row_y / (image_height - 1),
            "left": left / (image_width - 1),
            "right": right / (image_width - 1),
        },
    }


def find_narrowest_torso_width(
    segmentation_mask: np.ndarray,
    shoulder_center_x: float,
    shoulder_center_y: float,
    hip_center_x: float,
    hip_center_y: float,
    min_ratio: float = 0.55,
    max_ratio: float = 0.80,
    sample_count: int = 26,
) -> dict | None:
    """어꺠와 골반 사이에서 가장 좁은 몸통 위치를 찾는다."""

    best_measurement = None

    ratios = np.linspace(
        min_ratio,
        max_ratio,
        sample_count,
    )

    for ratio in ratios:
        center_x = shoulder_center_x + (hip_center_x - shoulder_center_x) * ratio

        row_y = shoulder_center_y + (hip_center_y - shoulder_center_y) * ratio

        measurement = measure_mask_width(
            segmentation_mask,
            normalized_y=row_y,
            normalized_center_x=center_x,
        )

        if measurement is None:
            continue

        candidate = {
            **measurement,
            "ratio": float(ratio),
        }

        if (
            best_measurement is None
            or candidate["width_pixels"] < best_measurement["width_pixels"]
        ):
            best_measurement = candidate

    return best_measurement


def find_widest_hip_width(
    segmentation_mask: np.ndarray,
    hip_center_x: float,
    hip_center_y: float,
    knee_center_x: float,
    knee_center_y: float,
    min_ratio: float = 0.0,
    max_ratio: float = 0.35,
    sample_count: int = 36,
) -> dict | None:
    """골반과 무릎 사이에서 가장 넓은 엉덩이 위치를 찾는다."""

    best_measurement = None

    ratios = np.linspace(
        min_ratio,
        max_ratio,
        sample_count,
    )

    for ratio in ratios:
        center_x = hip_center_x + (knee_center_x - hip_center_x) * ratio

        row_y = hip_center_y + (knee_center_y - hip_center_y) * ratio

        measurement = measure_mask_width(
            segmentation_mask,
            normalized_y=row_y,
            normalized_center_x=center_x,
        )

        if measurement is None:
            continue

        candidate = {
            **measurement,
            "ratio": float(ratio),
        }

        if (
            best_measurement is None
            or candidate["width_pixels"] > best_measurement["width_pixels"]
        ):
            best_measurement = candidate

    return best_measurement


def find_widest_chest_width(
    segmentation_mask: np.ndarray,
    shoulder_center_x: float,
    shoulder_center_y: float,
    shoulder_width: float,
    waist_center_x: float,
    waist_center_y: float,
    min_ratio: float = 0.20,
    max_ratio: float = 0.70,
    sample_count: int = 26,
) -> dict | None:
    """어깨와 허리 사이에서 가장 넓은 가슴 위치를 찾는다."""

    best_measurement = None

    image_width = np.squeeze(segmentation_mask).shape[1]

    ratios = np.linspace(
        min_ratio,
        max_ratio,
        sample_count,
    )

    for ratio in ratios:
        center_x = shoulder_center_x + (waist_center_x - shoulder_center_x) * ratio

        row_y = shoulder_center_y + (waist_center_y - shoulder_center_y) * ratio

        measurement = measure_mask_width(
            segmentation_mask,
            normalized_y=row_y,
            normalized_center_x=center_x,
        )

        if measurement is None:
            continue

        candidate = {
            **measurement,
            "ratio": float(ratio),
        }

        center_x_pixel = int(
            np.clip(
                round(center_x * (image_width - 1)),
                0,
                image_width - 1,
            )
        )

        left_distance = center_x_pixel - candidate["left"]
        right_distance = candidate["right"] - center_x_pixel

        shorter_distance = min(left_distance, right_distance)
        longer_distance = max(left_distance, right_distance)

        if shorter_distance <= 0:
            continue

        # 한쪽 폭이 반대쪽보다 지나치게 넓다면 팔이 포함된 것으로 판단한다.
        asymmetry_ratio = longer_distance / shorter_distance

        if asymmetry_ratio > 1.25:
            continue

        candidate_width_ratio = (
            candidate["normalized"]["right"] - candidate["normalized"]["left"]
        )

        maximum_chest_width = shoulder_width * 1.5

        if candidate_width_ratio > maximum_chest_width:
            continue

        if (
            best_measurement is None
            or candidate["width_pixels"] > best_measurement["width_pixels"]
        ):
            best_measurement = candidate

    return best_measurement
