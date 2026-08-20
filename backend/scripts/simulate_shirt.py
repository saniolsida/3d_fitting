"""Fit and simulate the reusable shirt on one generated avatar.

Run this script with Blender, not the regular Python interpreter:

    Blender --background shirt_physics_template.blend \
      --python simulate_shirt.py -- \
      --avatar outputs/avatars/<avatar_id>.glb \
      --output outputs/avatars/<avatar_id>_shirt.glb
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import bpy
from mathutils import Vector


TEMPLATE_HEIGHT_M = 1.87
SIMULATION_END_FRAME = 60
BODY_CLEARANCE_M = 0.015


def parse_arguments() -> argparse.Namespace:
    script_arguments = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []

    parser = argparse.ArgumentParser()
    parser.add_argument("--avatar", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    return parser.parse_args(script_arguments)


def report_progress(progress: int, message: str) -> None:
    print(f"SHIRT_PROGRESS:{progress}:{message}", flush=True)


def remove_object(object_name: str) -> None:
    object_to_remove = bpy.data.objects.get(object_name)

    if object_to_remove is not None:
        bpy.data.objects.remove(object_to_remove, do_unlink=True)


def import_avatar(avatar_path: Path) -> bpy.types.Object:
    existing_objects = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(avatar_path))

    imported_meshes = [
        object_item
        for object_item in bpy.data.objects
        if object_item not in existing_objects and object_item.type == "MESH"
    ]

    if len(imported_meshes) != 1:
        raise RuntimeError(
            "아바타 GLB에는 하나의 Mesh 객체가 있어야 합니다. "
            f"현재 개수: {len(imported_meshes)}"
        )

    avatar = imported_meshes[0]
    avatar.name = "Avatar_Collision"
    return avatar


def world_vertices(object_item: bpy.types.Object) -> list[Vector]:
    return [object_item.matrix_world @ vertex.co for vertex in object_item.data.vertices]


def axis_bounds(points: list[Vector], axis: int) -> tuple[float, float]:
    values = [point[axis] for point in points]
    return min(values), max(values)


def torso_vertices(
    object_item: bpy.types.Object,
    body_height_m: float,
) -> list[Vector]:
    lower_z = body_height_m * 0.50
    upper_z = body_height_m * 0.78
    points = world_vertices(object_item)
    torso_points = [point for point in points if lower_z <= point.z <= upper_z]

    if not torso_points:
        raise RuntimeError("몸통 크기를 계산할 정점을 찾지 못했습니다.")

    return torso_points


def apply_object_scale(object_item: bpy.types.Object) -> None:
    bpy.ops.object.select_all(action="DESELECT")
    object_item.select_set(True)
    bpy.context.view_layer.objects.active = object_item
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)


def fit_shirt_before_simulation(
    shirt: bpy.types.Object,
    avatar: bpy.types.Object,
) -> float:
    avatar_points = world_vertices(avatar)
    avatar_min_z, avatar_max_z = axis_bounds(avatar_points, 2)
    avatar_height_m = avatar_max_z - avatar_min_z

    height_scale = avatar_height_m / TEMPLATE_HEIGHT_M
    shirt.scale = (
        shirt.scale.x * height_scale,
        shirt.scale.y * height_scale,
        shirt.scale.z * height_scale,
    )
    apply_object_scale(shirt)

    avatar_torso = torso_vertices(avatar, avatar_height_m)
    shirt_torso = torso_vertices(shirt, avatar_height_m)

    avatar_x = axis_bounds(avatar_torso, 0)
    avatar_y = axis_bounds(avatar_torso, 1)
    shirt_x = axis_bounds(shirt_torso, 0)
    shirt_y = axis_bounds(shirt_torso, 1)

    avatar_width = avatar_x[1] - avatar_x[0]
    avatar_depth = avatar_y[1] - avatar_y[0]
    shirt_width = shirt_x[1] - shirt_x[0]
    shirt_depth = shirt_y[1] - shirt_y[0]

    width_scale = max(
        (avatar_width + BODY_CLEARANCE_M * 2) / shirt_width,
        1.0,
    )
    depth_scale = max(
        (avatar_depth + BODY_CLEARANCE_M * 2) / shirt_depth,
        1.0,
    )

    shirt.scale.x *= width_scale
    shirt.scale.y *= depth_scale

    avatar_center_x = (avatar_x[0] + avatar_x[1]) / 2
    avatar_center_y = (avatar_y[0] + avatar_y[1]) / 2
    shirt_center_x = (shirt_x[0] + shirt_x[1]) / 2
    shirt_center_y = (shirt_y[0] + shirt_y[1]) / 2

    shirt.location.x += avatar_center_x - shirt_center_x
    shirt.location.y += avatar_center_y - shirt_center_y
    apply_object_scale(shirt)

    print(
        "SHIRT_SCALE:"
        f"height={height_scale:.4f},"
        f"width={width_scale:.4f},"
        f"depth={depth_scale:.4f}",
        flush=True,
    )

    return avatar_height_m


def add_avatar_collision(avatar: bpy.types.Object) -> None:
    collision_modifier = avatar.modifiers.new(
        name="Collision",
        type="COLLISION",
    )

    if collision_modifier is None:
        raise RuntimeError("아바타에 Collision을 추가하지 못했습니다.")

    avatar.collision.thickness_outer = 0.005
    avatar.collision.thickness_inner = 0.003
    avatar.collision.cloth_friction = 5.0


def configure_shirt_cloth(shirt: bpy.types.Object) -> bpy.types.ClothModifier:
    cloth_modifier = next(
        (modifier for modifier in shirt.modifiers if modifier.type == "CLOTH"),
        None,
    )

    if cloth_modifier is None:
        raise RuntimeError("Shirt_Sim에 Cloth Modifier가 없습니다.")

    scene = bpy.context.scene
    scene.frame_set(1)

    bpy.ops.object.select_all(action="DESELECT")
    shirt.select_set(True)
    bpy.context.view_layer.objects.active = shirt
    bpy.ops.ptcache.free_bake_all()

    cloth_modifier.settings.quality = 8
    cloth_modifier.collision_settings.use_collision = True
    cloth_modifier.collision_settings.collision_quality = 6
    cloth_modifier.collision_settings.distance_min = 0.005
    cloth_modifier.collision_settings.use_self_collision = True
    cloth_modifier.collision_settings.self_distance_min = 0.003
    cloth_modifier.collision_settings.self_friction = 5.0
    cloth_modifier.point_cache.frame_start = 1
    cloth_modifier.point_cache.frame_end = SIMULATION_END_FRAME

    return cloth_modifier


def simulate_cloth(shirt: bpy.types.Object) -> None:
    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = SIMULATION_END_FRAME
    scene.frame_set(1)

    for frame in range(1, SIMULATION_END_FRAME + 1):
        scene.frame_set(frame)
        bpy.context.view_layer.update()

        if frame % 10 == 0:
            progress = 35 + round(frame / SIMULATION_END_FRAME * 50)
            report_progress(progress, f"Cloth 시뮬레이션 {frame}/{SIMULATION_END_FRAME}")


def create_evaluated_export_object(shirt: bpy.types.Object) -> bpy.types.Object:
    dependency_graph = bpy.context.evaluated_depsgraph_get()
    evaluated_shirt = shirt.evaluated_get(dependency_graph)
    export_mesh = bpy.data.meshes.new_from_object(
        evaluated_shirt,
        preserve_all_data_layers=True,
        depsgraph=dependency_graph,
    )
    export_object = bpy.data.objects.new("Shirt_Export_Final", export_mesh)
    bpy.context.collection.objects.link(export_object)
    return export_object


def export_shirt(export_object: bpy.types.Object, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)

    bpy.ops.object.select_all(action="DESELECT")
    export_object.select_set(True)
    bpy.context.view_layer.objects.active = export_object

    bpy.ops.export_scene.gltf(
        filepath=str(output_path),
        export_format="GLB",
        use_selection=True,
    )


def main() -> None:
    arguments = parse_arguments()
    avatar_path = arguments.avatar.expanduser().resolve()
    output_path = arguments.output.expanduser().resolve()

    if not avatar_path.exists():
        raise FileNotFoundError(f"아바타 파일을 찾을 수 없습니다: {avatar_path}")

    shirt = bpy.data.objects.get("Shirt_Sim")

    if shirt is None:
        raise RuntimeError("템플릿에서 Shirt_Sim 객체를 찾을 수 없습니다.")

    report_progress(5, "물리 템플릿을 준비하고 있습니다.")
    remove_object("Shirt_Export")
    remove_object("Template_Body")

    report_progress(15, "개인 아바타를 불러오고 있습니다.")
    avatar = import_avatar(avatar_path)
    add_avatar_collision(avatar)
    configure_shirt_cloth(shirt)

    report_progress(25, "셔츠의 초기 크기를 체형에 맞추고 있습니다.")
    fit_shirt_before_simulation(shirt, avatar)

    report_progress(35, "Cloth 시뮬레이션을 시작합니다.")
    simulate_cloth(shirt)

    report_progress(90, "시뮬레이션 결과를 Mesh로 변환하고 있습니다.")
    export_object = create_evaluated_export_object(shirt)
    export_shirt(export_object, output_path)

    report_progress(100, f"셔츠 생성 완료: {output_path}")


if __name__ == "__main__":
    main()
