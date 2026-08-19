from pathlib import Path

import smplx
import torch
import trimesh


BACKEND_DIR = Path(__file__).resolve().parents[1]
PROJECT_DIR = BACKEND_DIR.parent

MODEL_PATH = BACKEND_DIR / "models" / "smplx" / "SMPLX_NEUTRAL.npz"

OUTPUT_DIR = PROJECT_DIR / "outputs"

TARGET_HEIGHT_M = 1.87

BETA_VARIANTS = {
    "minus_2": -2.0,
    "zero": 0.0,
    "plus_2": 2.0,
}


model = smplx.create(
    str(MODEL_PATH),
    model_type="smplx",
    gender="neutral",
    ext="npz",
    use_pca=False,
    batch_size=1,
)


for name, beta_value in BETA_VARIANTS.items():
    betas = torch.zeros(
        (1, 10),
        dtype=torch.float32,
    )

    betas[0, 0] = beta_value

    with torch.no_grad():
        output = model(
            betas=betas,
            return_verts=True,
        )

    vertices = output.vertices[0].detach().cpu().numpy()

    current_height = vertices[:, 1].max() - vertices[:, 1].min()

    vertices *= TARGET_HEIGHT_M / current_height
    vertices[:, 1] -= vertices[:, 1].min()

    mesh = trimesh.Trimesh(
        vertices=vertices,
        faces=model.faces,
        process=False,
    )

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    output_path = OUTPUT_DIR / f"avatar_beta0_{name}.obj"

    mesh.export(output_path)

    print(name, "생성 완료:", output_path)
