import cv2
import numpy as np


def decode_image_bytes(
    image_bytes: bytes,
    image_name: str,
) -> np.ndarray:
    image_buffer = np.frombuffer(
        image_bytes,
        dtype=np.uint8,
    )

    image = cv2.imdecode(
        image_buffer,
        cv2.IMREAD_COLOR,
    )

    if image is None:
        raise ValueError(f"{image_name} 이미지를 읽을 수 없습니다.")

    return image


def get_image_info(image: np.ndarray) -> dict:
    height, width = image.shape[:2]

    channels = image.shape[2] if image.ndim == 3 else 1

    return {
        "width": width,
        "height": height,
        "channels": channels,
    }


def resize_for_analysis(
    image: np.ndarray,
    max_long_side: int = 1280,
) -> np.ndarray:
    height, width = image.shape[:2]

    long_side = max(height, width)

    if long_side <= max_long_side:
        return image

    scale = max_long_side / long_side

    new_width = round(width * scale)
    new_height = round(height * scale)

    resized = cv2.resize(image, (new_width, new_height), interpolation=cv2.INTER_AREA)
    return resized
