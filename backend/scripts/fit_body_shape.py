from pathlib import Path
import json

import numpy as np
from scipy.optimize import minimize
import smplx
import torch
import trimesh


BACKEND_DIR = Path(__file__).resolve().parents[1]
PROJECT_DIR = BACKEND_DIR.parent

MODEL_PATH = BACKEND_DIR / "models" / "smplx" / "SMPLX_NEUTRAL.npz"

OUTPUT_DIR = PROJECT_DIR / "outputs"
OBJ_PATH = OUTPUT_DIR / "fitted_avatar.obj"
RESULT_PATH = OUTPUT_DIR / "fitted_avatar.json"

TARGET_HEIGHT_M = 1.87

TARGET_MEASUREMENTS = np.array(
    [98.95, 82.00, 101.39],
    dtype=np.float64,
)

CHEST_RATIO = 0.44
WAIST_RATIO = 0.61
HIP_RATIO = 0.10

evaluation_count = 0


model = smplx.create(
    str(MODEL_PATH),
    model_type="smplx",
    gender="neutral",
    ext="npz",
    use_pca=False,
    batch_size=1,
)


def generate_avatar(
    beta_values: np.ndarray,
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

    vertices = output.vertices[0].cpu().numpy()
    joints = output.joints[0].cpu().numpy()

    current_height = vertices[:, 1].max() - vertices[:, 1].min()

    scale_factor = TARGET_HEIGHT_M / current_height

    vertices *= scale_factor
    joints *= scale_factor

    floor_offset = -vertices[:, 1].min()

    vertices[:, 1] += floor_offset
    joints[:, 1] += floor_offset

    return vertices, joints


def measure_section(
    mesh: trimesh.Trimesh,
    section_y: float,
) -> float:
    section = mesh.section(
        plane_origin=[0, section_y, 0],
        plane_normal=[0, 1, 0],
    )

    if section is None:
        raise ValueError("메시 단면을 찾지 못했습니다.")

    return float(section.length * 100)


def measure_avatar(
    beta_values: np.ndarray,
) -> np.ndarray:
    vertices, joints = generate_avatar(beta_values)

    mesh = trimesh.Trimesh(
        vertices=vertices,
        faces=model.faces,
        process=False,
    )

    shoulder_y = (joints[16, 1] + joints[17, 1]) / 2

    hip_y = (joints[1, 1] + joints[2, 1]) / 2

    knee_y = (joints[4, 1] + joints[5, 1]) / 2

    waist_y = shoulder_y + (hip_y - shoulder_y) * WAIST_RATIO

    chest_y = shoulder_y + (waist_y - shoulder_y) * CHEST_RATIO

    hip_section_y = hip_y + (knee_y - hip_y) * HIP_RATIO

    return np.array(
        [
            measure_section(mesh, chest_y),
            measure_section(mesh, waist_y),
            measure_section(mesh, hip_section_y),
        ],
        dtype=np.float64,
    )


def objective(
    beta_values: np.ndarray,
) -> float:
    global evaluation_count

    evaluation_count += 1

    measurements = measure_avatar(beta_values)

    measurement_error = (measurements - TARGET_MEASUREMENTS) / 5.0

    # 측정값이 비슷하다면 더 작은 beta 조합을 선호한다.
    regularization = 0.02 * np.sum(beta_values**2)

    loss = np.sum(measurement_error**2) + regularization

    if evaluation_count % 250 == 0:
        print(
            f"{evaluation_count}회 탐색:",
            np.round(measurements, 2),
        )

    return float(loss)


def main() -> None:
    initial_betas = np.zeros(
        10,
        dtype=np.float64,
    )

    print(
        "기본 체형:",
        np.round(measure_avatar(initial_betas), 2),
    )

    print(
        "목표 체형:",
        TARGET_MEASUREMENTS,
    )

    result = minimize(
        objective,
        initial_betas,
        method="Powell",
        bounds=[(-3.0, 3.0)] * 10,
        options={
            "maxiter": 30,
            "xtol": 1e-3,
            "ftol": 1e-4,
            "disp": True,
        },
    )

    fitted_measurements = measure_avatar(result.x)
    vertices, _ = generate_avatar(result.x)

    fitted_mesh = trimesh.Trimesh(
        vertices=vertices,
        faces=model.faces,
        process=False,
    )

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    fitted_mesh.export(OBJ_PATH)

    result_data = {
        "betas": result.x.tolist(),
        "target_measurements_cm": {
            "chest": float(TARGET_MEASUREMENTS[0]),
            "waist": float(TARGET_MEASUREMENTS[1]),
            "hip": float(TARGET_MEASUREMENTS[2]),
        },
        "fitted_measurements_cm": {
            "chest": float(fitted_measurements[0]),
            "waist": float(fitted_measurements[1]),
            "hip": float(fitted_measurements[2]),
        },
    }

    RESULT_PATH.write_text(
        json.dumps(
            result_data,
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    print("최적 beta:", np.round(result.x, 4))
    print("최종 측정값:", np.round(fitted_measurements, 2))
    print("OBJ 저장:", OBJ_PATH)
    print("결과 저장:", RESULT_PATH)


if __name__ == "__main__":
    main()
