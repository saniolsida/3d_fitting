def analyze_front_pose_quality(
    pose: dict,
    wrist_margin: float = 0.05,
) -> dict:
    """정면 자세가 신체 폭 측정에 적합한지 검사한다."""

    warnings = []

    if not pose.get("detected"):
        return {
            "is_acceptable": False,
            "arms_clear": False,
            "warnings": ["정면 사진에서 자세를 감지할 수 없습니다."],
        }

    landmarks = pose["landmarks"]

    left_hip = landmarks[23]
    right_hip = landmarks[24]
    left_wrist = landmarks[15]
    right_wrist = landmarks[16]

    required_landmarks = [
        left_hip,
        right_hip,
        left_wrist,
        right_wrist,
    ]

    if any(landmark["visibility"] < 0.5 for landmark in required_landmarks):
        warnings.append("정면 사진에서 손목 또는 골반이 선명하게 보이지 않습니다.")

    hip_center_x = (left_hip["x"] + right_hip["x"]) / 2

    hip_half_width = abs(left_hip["x"] - right_hip["x"]) / 2

    minimum_wrist_distance = hip_half_width + wrist_margin

    left_wrist_distance = abs(left_wrist["x"] - hip_center_x)

    right_wrist_distance = abs(right_wrist["x"] - hip_center_x)

    arms_clear = (
        left_wrist_distance > minimum_wrist_distance
        and right_wrist_distance > minimum_wrist_distance
    )

    if not arms_clear:
        warnings.append("양팔을 몸통에서 조금 더 벌려주세요.")

    segmentation = pose.get("segmentation", {})

    if segmentation.get("touches_border"):
        warnings.append("신체 일부가 사진 경계에 닿거나 잘렸습니다.")

    return {
        "is_acceptable": len(warnings) == 0,
        "arms_clear": arms_clear,
        "warnings": warnings,
        "debug": {
            "minimum_wrist_distance": (minimum_wrist_distance),
            "left_wrist_distance": left_wrist_distance,
            "right_wrist_distance": right_wrist_distance,
        },
    }


def find_segment_x_at_y(
    start: dict,
    end: dict,
    target_y: float,
) -> float | None:
    """측면 자세가 신체 깊이 측정에 적합한지 검사한다."""

    start_y = start["y"]
    end_y = end["y"]

    if not (min(start_y, end_y) <= target_y <= max(start_y, end_y)):
        return None

    y_difference = end_y - start_y

    if abs(y_difference) < 1e-6:
        return None

    ratio = (target_y - start_y) / y_difference

    return start["x"] + (end["x"] - start["x"]) * ratio


def analyze_side_pose_quality(
    pose: dict,
    torso_margin: float = 0.12,
) -> dict:
    """측면 자세가 신체 깊이 측정에 적합한지 검사한다."""

    warnings = []

    if not pose.get("detected"):
        return {
            "is_acceptable": False,
            "is_side_on": False,
            "arms_clear": False,
            "warnings": ["측면 사진에서 자세를 감지할 수 없습니다."],
        }

    landmarks = pose["landmarks"]

    left_shoulder = landmarks[11]
    right_shoulder = landmarks[12]
    left_elbow = landmarks[13]
    right_elbow = landmarks[14]
    left_wrist = landmarks[15]
    right_wrist = landmarks[16]
    left_hip = landmarks[23]
    right_hip = landmarks[24]

    shoulder_separation = abs(left_shoulder["x"] - right_shoulder["x"])

    hip_separation = abs(left_hip["x"] - right_hip["x"])

    # 측면에서는 좌우 어깨와 골반이 화면상 겹쳐 보여야 한다.
    is_side_on = shoulder_separation < 0.10 and hip_separation < 0.08

    if not is_side_on:
        warnings.append("몸을 카메라에 대해 90도로 돌려주세요.")

    waist = pose.get("widths", {}).get("waist")

    arms_clear = False
    arm_crossings = []

    if waist and waist.get("normalized"):
        waist_y = waist["normalized"]["y"]

        hip_center_x = left_hip["x"] + right_hip["x"]

        arm_segments = [
            (left_shoulder, left_elbow),
            (left_elbow, left_wrist),
            (right_shoulder, right_elbow),
            (right_elbow, right_wrist),
        ]

        for start, end in arm_segments:
            crossing_x = find_segment_x_at_y(
                start,
                end,
                waist_y,
            )

            if crossing_x is not None:
                arm_crossings.append(crossing_x)

        arms_clear = all(
            abs(crossing_x - hip_center_x) > torso_margin
            for crossing_x in arm_crossings
        )

        if not arms_clear:
            warnings.append("측면 사진에서 팔을 몸통 앞으로 들어주세요.")
    else:
        warnings.append("측면 허리 측정선을 찾을 수 없습니다.")

    segmentation = pose.get("segmentation", {})

    if segmentation.get("touches_border"):
        warnings.append("신체 일부가 사진 경계에 닿거나 잘렸습니다.")

    return {
        "is_acceptable": len(warnings) == 0,
        "is_side_on": is_side_on,
        "arms_clear": arms_clear,
        "warnings": warnings,
        "debug": {
            "shoulder_separation": shoulder_separation,
            "hip_separation": hip_separation,
            "arm_crossings": arm_crossings,
        },
    }
