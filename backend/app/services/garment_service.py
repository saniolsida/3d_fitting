import numpy as np
import trimesh


def _points_near_bone_segment(
    points: np.ndarray,
    start: np.ndarray,
    end: np.ndarray,
    min_ratio: float,
    max_ratio: float,
    max_distance: float,
) -> np.ndarray:
    """관절 구간 주변에 있는 정점을 찾는다."""

    bone_vector = end - start

    bone_length_squared = float(
        np.dot(
            bone_vector,
            bone_vector,
        )
    )

    if bone_length_squared <= 0:
        return np.zeros(
            len(points),
            dtype=bool,
        )

    ratios = ((points - start) @ bone_vector) / bone_length_squared

    clamped_ratios = np.clip(
        ratios,
        min_ratio,
        max_ratio,
    )

    closest_points = start + clamped_ratios[:, None] * bone_vector

    distances = np.linalg.norm(
        points - closest_points,
        axis=1,
    )

    return (ratios >= min_ratio) & (ratios <= max_ratio) & (distances <= max_distance)


def create_test_top_mesh(
    vertices: np.ndarray,
    faces: np.ndarray,
    joints: np.ndarray,
    surface_offset_m: float = 0.008,
) -> trimesh.Trimesh:
    """목구멍과 짧은 소매가 있는 테스트 티셔츠를 만든다."""

    left_hip = joints[1]
    right_hip = joints[2]

    neck = joints[12]

    left_shoulder = joints[16]
    right_shoulder = joints[17]

    left_elbow = joints[18]
    right_elbow = joints[19]

    shoulder_center = (left_shoulder + right_shoulder) / 2

    hip_center = (left_hip + right_hip) / 2

    shoulder_y = shoulder_center[1]
    hip_y = hip_center[1]

    shoulder_half_width = abs(left_shoulder[0] - right_shoulder[0]) / 2

    # 상의 밑단: 어깨에서 골반까지 약 75% 위치
    lower_y = shoulder_y + (hip_y - shoulder_y) * 0.75

    # 목 주변까지 몸통 표면을 포함한다.
    upper_y = neck[1] + 0.02

    maximum_torso_x_distance = shoulder_half_width * 1.18

    torso_vertex_mask = (
        (vertices[:, 1] >= lower_y)
        & (vertices[:, 1] <= upper_y)
        & (np.abs(vertices[:, 0] - shoulder_center[0]) <= maximum_torso_x_distance)
    )

    # 어깨부터 팔꿈치까지 약 48%를 짧은 소매로 사용한다.
    sleeve_radius = max(
        0.065,
        shoulder_half_width * 0.42,
    )

    left_sleeve_mask = _points_near_bone_segment(
        points=vertices,
        start=left_shoulder,
        end=left_elbow,
        min_ratio=-0.08,
        max_ratio=0.48,
        max_distance=sleeve_radius,
    )

    right_sleeve_mask = _points_near_bone_segment(
        points=vertices,
        start=right_shoulder,
        end=right_elbow,
        min_ratio=-0.08,
        max_ratio=0.48,
        max_distance=sleeve_radius,
    )

    garment_vertex_mask = torso_vertex_mask | left_sleeve_mask | right_sleeve_mask

    # 목 관절 주위의 원통형 영역을 제거해 목구멍을 만든다.
    neck_radius = max(
        0.075,
        shoulder_half_width * 0.42,
    )

    neck_distance_xz = np.linalg.norm(
        vertices[:, [0, 2]] - neck[[0, 2]],
        axis=1,
    )

    neckline_min_y = shoulder_y - 0.015

    neck_opening_mask = (vertices[:, 1] >= neckline_min_y) & (
        neck_distance_xz < neck_radius
    )

    garment_vertex_mask &= ~neck_opening_mask

    # 세 정점이 모두 의상 영역에 속하는 면만 사용한다.
    garment_face_mask = np.all(
        garment_vertex_mask[faces],
        axis=1,
    )

    selected_faces = faces[garment_face_mask]

    if len(selected_faces) == 0:
        raise ValueError("테스트 티셔츠로 사용할 면을 찾을 수 없습니다.")

    garment_mesh = trimesh.Trimesh(
        vertices=vertices.copy(),
        faces=selected_faces.copy(),
        process=False,
    )

    garment_mesh.remove_unreferenced_vertices()

    # 아바타와 표면이 겹치지 않도록 바깥으로 이동한다.
    vertex_normals = garment_mesh.vertex_normals.copy()

    garment_mesh.vertices += vertex_normals * surface_offset_m

    # 테스트용 보라색 재질
    garment_mesh.visual.face_colors = np.tile(
        np.array(
            [88, 101, 242, 255],
            dtype=np.uint8,
        ),
        (
            len(garment_mesh.faces),
            1,
        ),
    )

    return garment_mesh
