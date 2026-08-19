from pathlib import Path

import smplx
import torch
import trimesh


BACKEND_DIR = Path(__file__).resolve().parents[1]

MODEL_PATH = BACKEND_DIR / "models" / "smplx" / "SMPLX_NEUTRAL.npz"

TARGET_HEIGHT_M = 1.87

CHEST_RATIO = 0.44
WAIST_RATIO = 0.61
HIP_RATIO = 0.10


model = smplx.create(
    str(MODEL_PATH),
    model_type="smplx",
    gender="neutral",
    ext="npz",
    use_pca=False,
    batch_size=1,
)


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


def measure_betas(
    betas: torch.Tensor,
) -> tuple[float, float, float]:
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

    return (
        measure_section(mesh, chest_y),
        measure_section(mesh, waist_y),
        measure_section(mesh, hip_section_y),
    )


for beta_index in range(10):
    results = []

    for beta_value in (-1.0, 1.0):
        betas = torch.zeros(
            (1, 10),
            dtype=torch.float32,
        )

        betas[0, beta_index] = beta_value

        measurements = measure_betas(betas)

        results.append(measurements)

    minus_result, plus_result = results

    print(
        f"beta[{beta_index}] "
        f"-1: 가슴 {minus_result[0]:.2f}, "
        f"허리 {minus_result[1]:.2f}, "
        f"엉덩이 {minus_result[2]:.2f} | "
        f"+1: 가슴 {plus_result[0]:.2f}, "
        f"허리 {plus_result[1]:.2f}, "
        f"엉덩이 {plus_result[2]:.2f}"
    )
