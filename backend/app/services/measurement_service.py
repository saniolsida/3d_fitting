import math


def estimate_waist_circumference(
    front_waist: dict | None,
    side_waist: dict | None,
    front_scale: dict,
    side_scale: dict,
    provided_waist_cm: float | None = None,
) -> dict:
    """정면 폭과 측면 깊이를 이용해 허리 둘레를 측정한다."""

    if front_waist is None:
        raise ValueError("정면 사진에서 허리 폭을 측정할 수 없습니다.")

    if side_waist is None:
        raise ValueError("측면 사진에서 허리 깊이를 측정할 수 없습니다.")

    front_width_cm = front_waist["width_pixels"] * front_scale["cm_per_pixel"]
    side_depth_cm = side_waist["width_pixels"] * side_scale["cm_per_pixel"]

    # 타원의 반지름
    a = front_width_cm / 2
    b = side_depth_cm / 2

    # 라마누잔 타원 둘레 근사식
    circumference_cm = math.pi * (3 * (a + b) - math.sqrt((3 * a + b) * (a + 3 * b)))

    result = {
        "front_width_cm": front_width_cm,
        "side_depth_cm": side_depth_cm,
        "estimated_circumference_cm": circumference_cm,
        "waist_ratio": front_waist.get("ratio"),
    }

    if provided_waist_cm is not None:
        difference_cm = circumference_cm - provided_waist_cm

        result["provided_circumference_cm"] = provided_waist_cm
        result["difference_cm"] = difference_cm
        result["absolute_error_cm"] = abs(difference_cm)
        result["error_percent"] = abs(difference_cm) / provided_waist_cm * 100

    return result


def calculate_pixel_scale(
    real_height_cm: float,
    segmentation: dict,
    image_name: str,
) -> dict:
    """실제 키와 실루엣 높이로 픽셀 비율을 계산한다."""

    if not segmentation.get("detected"):
        raise ValueError(f"{image_name} 사진에서 신체 실루엣을 찾을 수 없습니다.")
    bounding_box = segmentation.get("bounding_box")

    if bounding_box is None:
        raise ValueError(f"{image_name} 사진의 신체 경계를 계산할 수 없습니다.")

    if segmentation.get("touches_border"):
        raise ValueError(
            f"{image_name} 사진에서 신체 일부가 이미지 경계에 닿아 있습니다."
        )

    silhouette_height_pixels = bounding_box["height"]

    if silhouette_height_pixels <= 0:
        raise ValueError(f"{image_name} 사진의 신체 높이가 올바르지 않습니다.")

    cm_per_pixel = real_height_cm / silhouette_height_pixels

    pixels_per_cm = silhouette_height_pixels / real_height_cm

    return {
        "real_height_cm": real_height_cm,
        "silhouette_height_pixels": silhouette_height_pixels,
        "cm_per_pixel": cm_per_pixel,
        "pixels_per_cm": pixels_per_cm,
    }
