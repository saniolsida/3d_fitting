from functools import lru_cache
import json
from pathlib import Path
from typing import Literal
from uuid import uuid4

import numpy as np
from scipy.optimize import minimize
import smplx
import torch
import trimesh
from collections.abc import Callable
from app.services.garment_service import (
    create_test_top_mesh,
)
from app.services.blender_garment_service import (
    create_physics_shirt,
)

Gender = Literal["male", "female"]

BACKEND_DIR = Path(__file__).resolve().parents[2]
PROJECT_DIR = BACKEND_DIR.parent

MODEL_DIR = BACKEND_DIR / "models" / "smplx"
AVATAR_OUTPUT_DIR = PROJECT_DIR / "outputs" / "avatars"

MODEL_FILES = {
    "male": "SMPLX_MALE.npz",
    "female": "SMPLX_FEMALE.npz",
}


@lru_cache(maxsize=2)
def load_body_model(gender: Gender):
    model_path = MODEL_DIR / MODEL_FILES[gender]

    if not model_path.exists():
        raise ValueError(f"{gender} SMPL-X 모델 파일이 없습니다.")

    return smplx.create(
        str(model_path),
        model_type="smplx",
        gender=gender,
        ext="npz",
        use_pca=False,
        batch_size=1,
    )


def generate_geometry(
    model,
    beta_values: np.ndarray,
    height_cm: float,
) -> tuple[np.ndarray, np.ndarray]:
    betas = torch.tensor(
        beta_values,
        dtype=torch.float32,
    ).reshape(1, 10)

    with torch.no_grad():
        output = model(
            betas=betas,
            return_verts=True,
        )

    vertices = output.vertices[0].detach().cpu().numpy().copy()

    joints = output.joints[0].detach().cpu().numpy().copy()

    current_height = vertices[:, 1].max() - vertices[:, 1].min()

    if current_height <= 0:
        raise ValueError("SMPL-X 모델의 키를 계산할 수 없습니다.")

    target_height_m = height_cm / 100
    scale_factor = target_height_m / current_height

    vertices *= scale_factor
    joints *= scale_factor

    floor_offset = -vertices[:, 1].min()

    vertices[:, 1] += floor_offset
    joints[:, 1] += floor_offset

    return vertices, joints


def measure_joint_path_cm(
    joints: np.ndarray,
    indexes: list[int],
) -> float:
    """여러 관절을 연결한 3D 경로 길이를 cm로 계산한다."""

    total_length_m = 0.0

    for start_index, end_index in zip(
        indexes,
        indexes[1:],
    ):
        total_length_m += np.linalg.norm(joints[end_index] - joints[start_index])
    return float(total_length_m * 100)


def measure_avatar_body_segments(
    joints: np.ndarray,
    height_cm: float,
) -> dict:
    """SMPL-X 아바타의 팔·다리·상체 길이를 계산한다."""

    # SMPL-X 관절 번호
    # 골반: 1, 2
    # 무릎: 4, 5
    # 발목: 7, 8
    # 어깨: 16, 17
    # 팔꿈치: 18, 19
    # 손목: 20, 21

    left_arm_cm = measure_joint_path_cm(
        joints,
        [16, 18, 20],
    )

    right_arm_cm = measure_joint_path_cm(
        joints,
        [17, 19, 21],
    )

    left_leg_cm = measure_joint_path_cm(
        joints,
        [1, 4, 7],
    )

    right_leg_cm = measure_joint_path_cm(
        joints,
        [2, 5, 8],
    )

    average_arm_cm = (left_arm_cm + right_arm_cm) / 2

    average_leg_cm = (left_leg_cm + right_leg_cm) / 2

    shoulder_center = (joints[16] + joints[17]) / 2

    hip_center = (joints[1] + joints[2]) / 2

    torso_length_cm = float(np.linalg.norm(shoulder_center - hip_center) * 100)

    return {
        "arm": {
            "left_cm": left_arm_cm,
            "right_cm": right_arm_cm,
            "average_cm": average_arm_cm,
            "height_ratio": (average_arm_cm / height_cm),
        },
        "leg": {
            "left_cm": left_leg_cm,
            "right_cm": right_leg_cm,
            "average_cm": average_leg_cm,
            "height_ratio": (average_leg_cm / height_cm),
        },
        "torso": {
            "length_cm": torso_length_cm,
            "height_ratio": (torso_length_cm / height_cm),
        },
    }


def measure_section(
    mesh: trimesh.Trimesh,
    section_y: float,
) -> float:
    section = mesh.section(
        plane_origin=[0, section_y, 0],
        plane_normal=[0, 1, 0],
    )

    if section is None:
        raise ValueError("아바타의 신체 단면을 계산할 수 없습니다.")

    return float(section.length * 100)


def measure_avatar(
    model,
    beta_values: np.ndarray,
    height_cm: float,
    chest_ratio: float,
    waist_ratio: float,
    hip_ratio: float,
) -> np.ndarray:
    vertices, joints = generate_geometry(
        model,
        beta_values,
        height_cm,
    )

    mesh = trimesh.Trimesh(
        vertices=vertices,
        faces=model.faces,
        process=False,
    )

    shoulder_y = (joints[16, 1] + joints[17, 1]) / 2

    hip_y = (joints[1, 1] + joints[2, 1]) / 2

    knee_y = (joints[4, 1] + joints[5, 1]) / 2

    waist_y = shoulder_y + (hip_y - shoulder_y) * waist_ratio

    chest_y = shoulder_y + (waist_y - shoulder_y) * chest_ratio

    hip_section_y = hip_y + (knee_y - hip_y) * hip_ratio

    return np.array(
        [
            measure_section(mesh, chest_y),
            measure_section(mesh, waist_y),
            measure_section(mesh, hip_section_y),
        ],
        dtype=np.float64,
    )


def create_fitted_avatar(
    height_cm: float,
    gender: Gender,
    chest_cm: float,
    waist_cm: float,
    hip_cm: float,
    chest_ratio: float,
    waist_ratio: float,
    hip_ratio: float,
    progress_callback: (Callable[[int, str], None] | None) = None,
) -> dict:
    model = load_body_model(gender)

    target_measurements = np.array(
        [chest_cm, waist_cm, hip_cm],
        dtype=np.float64,
    )

    evaluation_count = 0

    def objective(
        beta_values: np.ndarray,
    ) -> float:
        nonlocal evaluation_count
        evaluation_count += 1

        if progress_callback is not None and evaluation_count % 25 == 0:
            optimization_progress = (
                60
                + min(
                    evaluation_count / 3500,
                    1.0,
                )
                * 35
            )

            progress_callback(
                round(optimization_progress),
                "3D 체형을 측정값에 맞추고 있습니다.",
            )

        measurements = measure_avatar(
            model=model,
            beta_values=beta_values,
            height_cm=height_cm,
            chest_ratio=chest_ratio,
            waist_ratio=waist_ratio,
            hip_ratio=hip_ratio,
        )

        measurement_error = (measurements - target_measurements) / 5.0

        regularization = 0.02 * np.sum(beta_values**2)

        return float(np.sum(measurement_error**2) + regularization)

    initial_betas = np.zeros(
        10,
        dtype=np.float64,
    )

    optimization_result = minimize(
        objective,
        initial_betas,
        method="Powell",
        bounds=[(-3.0, 3.0)] * 10,
        options={
            "maxiter": 30,
            "xtol": 1e-3,
            "ftol": 1e-4,
            "disp": False,
        },
    )

    if progress_callback is not None:
        progress_callback(
            96,
            "3D 모델 파일을 생성하고 있습니다.",
        )

    fitted_measurements = measure_avatar(
        model=model,
        beta_values=optimization_result.x,
        height_cm=height_cm,
        chest_ratio=chest_ratio,
        waist_ratio=waist_ratio,
        hip_ratio=hip_ratio,
    )

    vertices, joints = generate_geometry(
        model=model,
        beta_values=optimization_result.x,
        height_cm=height_cm,
    )

    fitted_body_segments = measure_avatar_body_segments(
        joints=joints,
        height_cm=height_cm,
    )
    mesh = trimesh.Trimesh(
        vertices=vertices,
        faces=model.faces,
        process=False,
    )

    test_top_mesh = create_test_top_mesh(
        vertices=vertices,
        faces=model.faces,
        joints=joints,
    )
    avatar_id = uuid4().hex

    AVATAR_OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    glb_path = AVATAR_OUTPUT_DIR / f"{avatar_id}.glb"

    test_top_path = AVATAR_OUTPUT_DIR / f"{avatar_id}_test_top.glb"

    shirt_path = AVATAR_OUTPUT_DIR / f"{avatar_id}_shirt.glb"

    metadata_path = AVATAR_OUTPUT_DIR / f"{avatar_id}.json"

    mesh.export(
        glb_path,
        file_type="glb",
    )

    test_top_mesh.export(
        test_top_path,
        file_type="glb",
    )

    if progress_callback is not None:
        progress_callback(
            96,
            "셔츠 물리 시뮬레이션을 준비하고 있습니다.",
        )

    create_physics_shirt(
        avatar_path=glb_path,
        output_path=shirt_path,
        progress_callback=progress_callback,
    )

    if progress_callback is not None:
        progress_callback(
            99,
            "아바타와 셔츠 저장을 완료하고 있습니다.",
        )

    result = {
        "avatar_id": avatar_id,
        "avatar_url": f"/avatar/{avatar_id}",
        "garments": [
            {
                "id": "test_top",
                "name": "테스트 상의",
                "url": (f"/avatar/{avatar_id}/garments/test_top"),
            },
            {
                "id": "shirt",
                "name": "물리 시뮬레이션 셔츠",
                "url": f"/avatar/{avatar_id}/garments/shirt",
            },
        ],
        "gender": gender,
        "height_cm": height_cm,
        "betas": optimization_result.x.tolist(),
        "optimization_success": bool(optimization_result.success),
        "evaluation_count": evaluation_count,
        "target_measurements_cm": {
            "chest": chest_cm,
            "waist": waist_cm,
            "hip": hip_cm,
        },
        "fitted_measurements_cm": {
            "chest": float(fitted_measurements[0]),
            "waist": float(fitted_measurements[1]),
            "hip": float(fitted_measurements[2]),
        },
        "fitted_body_segments_cm": fitted_body_segments,
    }

    metadata_path.write_text(
        json.dumps(
            result,
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    return result
