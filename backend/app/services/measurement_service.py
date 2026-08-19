import math


def calculate_ellipse_circumference(
    front_width_cm: float,
    side_depth_cm: float,
) -> float:
    """정면 지름과 측면 지름으로 타원 둘레를 계산한다."""

    a = front_width_cm / 2
    b = side_depth_cm / 2

    return math.pi * (3 * (a + b) - math.sqrt((3 * a + b) * (a + 3 * b)))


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

    # 라마누잔 타원 둘레 근사식
    circumference_cm = calculate_ellipse_circumference(front_width_cm, side_depth_cm)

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


def estimate_hip_circumference(
    front_hip: dict | None,
    side_hip: dict | None,
    front_scale: dict,
    side_scale: dict,
) -> dict:
    """정면 폭과 측면 깊이로 엉덩이둘레를 추정한다."""

    if front_hip is None:
        raise ValueError("정면 사진에서 엉덩이 폭을 측정할 수 없습니다.")

    if side_hip is None:
        raise ValueError("측면 사진에서 엉덩이 깊이를 측정할 수 없습니다.")

    front_width_cm = front_hip["width_pixels"] * front_scale["cm_per_pixel"]

    side_depth_cm = side_hip["width_pixels"] * side_scale["cm_per_pixel"]

    circumference_cm = calculate_ellipse_circumference(
        front_width_cm,
        side_depth_cm,
    )

    return {
        "front_width_cm": front_width_cm,
        "side_depth_cm": side_depth_cm,
        "estimated_circumference_cm": circumference_cm,
        "hip_ratio": front_hip.get("ratio"),
    }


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


def estimate_shoulder_width(
    front_pose: dict,
    front_scale: dict,
    image_width: int,
    image_height: int,
) -> dict:
    """정면 사진의 양쪽 어깨 관절 사이 거리를 계산한다."""

    if not front_pose.get("detected"):
        raise ValueError("정면 사진에서 어깨를 감지할 수 없습니다.")

    landmarks = front_pose["landmarks"]

    left_shoulder = landmarks[11]
    right_shoulder = landmarks[12]

    if left_shoulder["visibility"] < 0.5 or right_shoulder["visibility"] < 0.5:
        raise ValueError("정면 사진에서 양쪽 어깨가 선명하게 보이지 않습니다.")

    delta_x_pixels = (right_shoulder["x"] - left_shoulder["x"]) * image_width

    delta_y_pixels = (right_shoulder["y"] - left_shoulder["y"]) * image_height

    distance_pixels = math.hypot(
        delta_x_pixels,
        delta_y_pixels,
    )

    distance_cm = distance_pixels * front_scale["cm_per_pixel"]

    return {
        "width_pixels": distance_pixels,
        "estimated_joint_width_cm": distance_cm,
        "left_landmark_index": 11,
        "right_landmark_index": 12,
    }


def estimate_chest_circumference(
    front_chest: dict | None,
    side_chest: dict | None,
    front_scale: dict,
    side_scale: dict,
) -> dict:
    """정면 가슴 폭과 측면 가슴 깊이로 가슴둘레를 추정한다."""

    if front_chest is None:
        raise ValueError("정면 사진에서 가슴 폭을 측정할 수 없습니다.")

    if side_chest is None:
        raise ValueError("측면 사진에서 가슴 깊이를 측정할 수 없습니다.")
    front_width_cm = front_chest["width_pixels"] * front_scale["cm_per_pixel"]

    side_depth_cm = side_chest["width_pixels"] * side_scale["cm_per_pixel"]

    circumference_cm = calculate_ellipse_circumference(
        front_width_cm,
        side_depth_cm,
    )

    return {
        "front_width_cm": front_width_cm,
        "side_depth_cm": side_depth_cm,
        "estimated_circumference_cm": circumference_cm,
        "chest_ratio": front_chest.get("ratio"),
    }
