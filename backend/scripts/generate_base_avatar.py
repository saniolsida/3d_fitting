from pathlib import Path

import smplx
import torch
import trimesh

BACKEND_DIR = Path(__file__).resolve().parents[1]
PROJECT_DIR = BACKEND_DIR.parent

MODEL_PATH = BACKEND_DIR / "models" / "smplx" / "SMPLX_NEUTRAL.npz"

OUTPUT_DIR = PROJECT_DIR / "outputs"
OUTPUT_PATH = OUTPUT_DIR / "avartar_187cm.obj"

TARGET_HEIGHT_CM = 187


def generate_base_avatar() -> None:

    model = smplx.create(
        str(MODEL_PATH),
        model_type="smplx",
        gender="neutral",
        ext="npz",
        use_pca=False,
        batch_size=1,
    )

    with torch.no_grad():
        output = model(return_verts=True)

    vertices = output.vertices[0].detach().cpu().numpy()

    target_height_m = TARGET_HEIGHT_CM / 100

    current_height_m = vertices[:, 1].max() - vertices[:, 1].min()

    scale_factor = target_height_m / current_height_m

    vertices = vertices * scale_factor

    # 발바닥의 Y 좌표를 0으로 맞춘다.
    vertices[:, 1] = vertices[:, 1] - vertices[:, 1].min()

    faces = model.faces

    mesh = trimesh.Trimesh(
        vertices=vertices,
        faces=faces,
        process=False,
    )

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    mesh.export(OUTPUT_PATH)

    print("기본 아바타 생성 완료")
    print("정점 개수:", len(vertices))
    print("면 개수:", len(faces))
    print("저장 경로:", OUTPUT_PATH)

    print("기본 모델 키:", round(current_height_m * 100, 2), "cm")
    print("목표 키:", TARGET_HEIGHT_CM, "cm")
    print("확대 비율:", round(scale_factor, 4))


if __name__ == "__main__":
    generate_base_avatar()
