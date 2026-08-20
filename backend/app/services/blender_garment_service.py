from collections.abc import Callable
import os
from pathlib import Path
import re
import shutil
import subprocess


BACKEND_DIR = Path(__file__).resolve().parents[2]
PROJECT_DIR = BACKEND_DIR.parent
PHYSICS_TEMPLATE_PATH = (
    BACKEND_DIR
    / "models"
    / "garments"
    / "shirt_physics_template.blend"
)
SIMULATION_SCRIPT_PATH = (
    BACKEND_DIR
    / "scripts"
    / "simulate_shirt.py"
)

PROGRESS_PATTERN = re.compile(
    r"^SHIRT_PROGRESS:(\d+):(.*)$",
)


def find_blender_executable() -> Path:
    configured_path = os.environ.get("BLENDER_EXECUTABLE")

    if configured_path:
        return Path(configured_path).expanduser().resolve()

    command_path = shutil.which("blender")

    if command_path:
        return Path(command_path).resolve()

    return Path(
        "/Applications/Blender.app/Contents/MacOS/Blender",
    )


def create_physics_shirt(
    avatar_path: Path,
    output_path: Path,
    progress_callback: Callable[[int, str], None] | None = None,
) -> Path:
    blender_executable = find_blender_executable()

    required_paths = {
        "Blender 실행 파일": blender_executable,
        "셔츠 물리 템플릿": PHYSICS_TEMPLATE_PATH,
        "셔츠 시뮬레이션 스크립트": SIMULATION_SCRIPT_PATH,
        "아바타 파일": avatar_path,
    }

    for path_name, required_path in required_paths.items():
        if not required_path.exists():
            raise RuntimeError(
                f"{path_name}을(를) 찾을 수 없습니다: {required_path}",
            )

    command = [
        str(blender_executable),
        "--background",
        str(PHYSICS_TEMPLATE_PATH),
        "--python",
        str(SIMULATION_SCRIPT_PATH),
        "--",
        "--avatar",
        str(avatar_path),
        "--output",
        str(output_path),
    ]

    process = subprocess.Popen(
        command,
        cwd=PROJECT_DIR,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
    )

    recent_output: list[str] = []

    if process.stdout is None:
        process.kill()
        raise RuntimeError("Blender 실행 결과를 읽을 수 없습니다.")

    for raw_line in process.stdout:
        line = raw_line.strip()

        if not line:
            continue

        print(f"[Blender] {line}", flush=True)
        recent_output.append(line)
        recent_output = recent_output[-20:]

        progress_match = PROGRESS_PATTERN.match(line)

        if progress_match and progress_callback is not None:
            shirt_progress = int(progress_match.group(1))
            message = progress_match.group(2)
            total_progress = 96 + round(shirt_progress / 100 * 3)
            progress_callback(total_progress, message)

    return_code = process.wait()

    if return_code != 0:
        output_summary = "\n".join(recent_output)
        raise RuntimeError(
            "Blender 셔츠 시뮬레이션에 실패했습니다.\n"
            f"{output_summary}",
        )

    if not output_path.exists():
        raise RuntimeError(
            f"Blender가 셔츠 파일을 생성하지 않았습니다: {output_path}",
        )

    return output_path
