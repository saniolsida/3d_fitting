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
