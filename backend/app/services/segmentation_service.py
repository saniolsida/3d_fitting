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
