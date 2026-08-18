import cv2
import numpy as np

MIN_WIDTH = 480
MIN_HEIGHT = 720

MIN_BRIGHTNESS = 45
MAX_BRIGHTNESS = 210

MIN_SHARPNESS = 80


def analyze_image_quality(
    image: np.ndarray,
) -> dict:
    height, width = image.shape[:2]

    grayscale = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

    brightness = float(np.mean(grayscale))

    sharpness = float(
        cv2.Laplacian(
            grayscale,
            cv2.CV_64F,
        ).var()
    )

    orientation = "portrait" if height >= width else "landscape"

    warnings = []

    if width < MIN_WIDTH or height < MIN_HEIGHT:
        warnings.append("이미지 해상도가 너무 낮습니다.")
    if orientation == "landscape":
        warnings.append("세로 방향으로 촬영해주세요.")

    if brightness > MAX_BRIGHTNESS:
        warnings.append("사진이 너무 밝습니다.")

    if sharpness < MIN_SHARPNESS:
        warnings.append("사진이 흐릿할 수 있습니다.")

    return {
        "orientation": orientation,
        "brightness": round(brightness, 2),
        "sharpness": round(sharpness, 2),
        "is_acceptable": len(warnings) == 0,
        "warnings": warnings,
    }
