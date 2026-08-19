from pathlib import Path

import trimesh


PROJECT_DIR = Path(__file__).resolve().parents[2]
OUTPUT_DIR = PROJECT_DIR / "outputs"

OBJ_PATH = OUTPUT_DIR / "fitted_avatar.obj"
GLB_PATH = OUTPUT_DIR / "fitted_avatar.glb"


def convert_to_glb() -> None:
    mesh = trimesh.load(
        OBJ_PATH,
        force="mesh",
        process=False,
    )

    mesh.export(
        GLB_PATH,
        file_type="glb",
    )

    print("GLB 변환 완료")
    print("정점 개수:", len(mesh.vertices))
    print("면 개수:", len(mesh.faces))
    print("저장 경로:", GLB_PATH)


if __name__ == "__main__":
    convert_to_glb()
