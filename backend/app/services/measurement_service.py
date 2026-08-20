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


def _landmark_distance_cm(
    start: dict,
    end: dict,
    image_width: int,
    image_height: int,
    cm_per_pixel: float,
) -> float:
    """두 랜드마크 사이의 2D 거리를 cm로 변환한다."""

    delta_x_pixels = (end["x"] - start["x"]) * image_width

    delta_y_pixels = (end["y"] - start["y"]) * image_height

    distance_pixels = math.hypot(
        delta_x_pixels,
        delta_y_pixels,
    )

    return distance_pixels * cm_per_pixel


def _move_landmark_toward(
    start: dict,
    target: dict,
    ratio: float,
) -> dict:
    """랜드마크를 다른 랜드마크 방향으로 일정 비율 이동한다."""

    return {
        "x": start["x"] + (target["x"] - start["x"]) * ratio,
        "y": start["y"] + (target["y"] - start["y"]) * ratio,
        "z": start["z"] + (target["z"] - start["z"]) * ratio,
    }


def estimate_body_segment_lengths(
    front_pose: dict,
    front_scale: dict,
    image_width: int,
    image_height: int,
) -> dict:
    """정면 자세에서 팔·다리·상체 길이를 추정한다."""

    if not front_pose.get("detected"):
        return {
            "is_acceptable": False,
            "warnings": ["정면 사진에서 자세를 감지할 수 없습니다."],
        }

    landmarks = front_pose["landmarks"]
    required_indexes = {
        "왼쪽 어깨": 11,
        "오른쪽 어깨": 12,
        "왼쪽 팔꿈치": 13,
        "오른쪽 팔꿈치": 14,
        "왼쪽 손목": 15,
        "오른쪽 손목": 16,
        "왼쪽 골반": 23,
        "오른쪽 골반": 24,
        "왼쪽 무릎": 25,
        "오른쪽 무릎": 26,
        "왼쪽 발목": 27,
        "오른쪽 발목": 28,
    }

    invisible_landmarks = [
        name
        for name, index in required_indexes.items()
        if landmarks[index]["visibility"] < 0.5
    ]

    if invisible_landmarks:
        return {
            "is_acceptable": False,
            "warnings": [
                "다음 관절이 선명하지 않습니다: " + ", ".join(invisible_landmarks)
            ],
        }

    cm_per_pixel = front_scale["cm_per_pixel"]
    real_height_cm = front_scale["real_height_cm"]

    def path_length_cm(
        indexes: list[int],
    ) -> float:
        total_length_cm = 0.0

        for start_index, end_index in zip(
            indexes,
            indexes[1:],
        ):
            total_length_cm += _landmark_distance_cm(
                landmarks[start_index],
                landmarks[end_index],
                image_width,
                image_height,
                cm_per_pixel,
            )
        return total_length_cm

    left_arm_cm = path_length_cm([11, 13, 15])
    right_arm_cm = path_length_cm([12, 14, 16])

    left_leg_cm = path_length_cm([23, 25, 27])
    right_leg_cm = path_length_cm([24, 26, 28])

    hip_correction_ratio = 0.15

    adjusted_left_hip = _move_landmark_toward(
        landmarks[23],
        landmarks[11],
        hip_correction_ratio,
    )

    adjusted_right_hip = _move_landmark_toward(
        landmarks[24],
        landmarks[12],
        hip_correction_ratio,
    )

    adjusted_left_leg_cm = _landmark_distance_cm(
        adjusted_left_hip,
        landmarks[25],
        image_width,
        image_height,
        cm_per_pixel,
    ) + _landmark_distance_cm(
        landmarks[25],
        landmarks[27],
        image_width,
        image_height,
        cm_per_pixel,
    )

    adjusted_right_leg_cm = _landmark_distance_cm(
        adjusted_right_hip,
        landmarks[26],
        image_width,
        image_height,
        cm_per_pixel,
    ) + _landmark_distance_cm(
        landmarks[26],
        landmarks[28],
        image_width,
        image_height,
        cm_per_pixel,
    )

    adjusted_average_leg_cm = (adjusted_left_leg_cm + adjusted_right_leg_cm) / 2

    average_arm_cm = (left_arm_cm + right_arm_cm) / 2

    average_leg_cm = (left_leg_cm + right_leg_cm) / 2

    shoulder_center = {
        "x": (landmarks[11]["x"] + landmarks[12]["x"]) / 2,
        "y": (landmarks[11]["y"] + landmarks[12]["y"]) / 2,
    }

    hip_center = {
        "x": (landmarks[23]["x"] + landmarks[24]["x"]) / 2,
        "y": (landmarks[23]["y"] + landmarks[24]["y"]) / 2,
    }

    torso_length_cm = _landmark_distance_cm(
        shoulder_center,
        hip_center,
        image_width,
        image_height,
        cm_per_pixel,
    )

    return {
        "is_acceptable": True,
        "warnings": [],
        "arm": {
            "left_cm": left_arm_cm,
            "right_cm": right_arm_cm,
            "average_cm": average_arm_cm,
            "height_ratio": (average_arm_cm / real_height_cm),
        },
        "leg": {
            "left_cm": left_leg_cm,
            "right_cm": right_leg_cm,
            "average_cm": average_leg_cm,
            "height_ratio": (average_leg_cm / real_height_cm),
            "adjusted_pelvis_to_ankle": {
                "left_cm": adjusted_left_leg_cm,
                "right_cm": adjusted_right_leg_cm,
                "average_cm": adjusted_average_leg_cm,
                "height_ratio": (adjusted_average_leg_cm / real_height_cm),
                "hip_correction_ratio": (hip_correction_ratio),
            },
        },
        "torso": {
            "length_cm": torso_length_cm,
            "height_ratio": (torso_length_cm / real_height_cm),
        },
    }
