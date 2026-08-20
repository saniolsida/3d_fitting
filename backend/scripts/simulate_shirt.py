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
from mathutils.kdtree import KDTree


SIMULATION_END_FRAME = 60
BODY_CLEARANCE_M = 0.012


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


def wrap_shirt_to_avatar(
    shirt: bpy.types.Object,
    template_body: bpy.types.Object,
    avatar: bpy.types.Object,
) -> None:
    template_vertices = world_vertices(template_body)
    avatar_vertices = world_vertices(avatar)

    if len(template_vertices) != len(avatar_vertices):
        raise RuntimeError(
            "템플릿 몸과 개인 아바타의 정점 개수가 다릅니다: "
            f"{len(template_vertices)} != {len(avatar_vertices)}",
        )

    template_tree = KDTree(len(template_vertices))

    for vertex_index, coordinate in enumerate(template_vertices):
        template_tree.insert(coordinate, vertex_index)

    template_tree.balance()

    shirt_inverse_matrix = shirt.matrix_world.inverted()
    avatar_normal_matrix = avatar.matrix_world.to_3x3().inverted().transposed()
    mapping_distances: list[float] = []

    for shirt_vertex in shirt.data.vertices:
        shirt_world_coordinate = shirt.matrix_world @ shirt_vertex.co
        _, body_vertex_index, distance = template_tree.find(
            shirt_world_coordinate,
        )
        mapping_distances.append(distance)

        avatar_vertex = avatar.data.vertices[body_vertex_index]
        avatar_world_coordinate = avatar.matrix_world @ avatar_vertex.co
        avatar_world_normal = (
            avatar_normal_matrix @ avatar_vertex.normal
        ).normalized()

        fitted_world_coordinate = (
            avatar_world_coordinate
            + avatar_world_normal * BODY_CLEARANCE_M
        )
        shirt_vertex.co = shirt_inverse_matrix @ fitted_world_coordinate

    shirt.data.update()

    print(
        "SHIRT_WRAP:"
        f"vertices={len(mapping_distances)},"
        f"average_source_distance={sum(mapping_distances) / len(mapping_distances):.6f},"
        f"maximum_source_distance={max(mapping_distances):.6f}",
        flush=True,
    )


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
    cloth_modifier.settings.tension_stiffness = 40.0
    cloth_modifier.settings.compression_stiffness = 40.0
    cloth_modifier.settings.shear_stiffness = 20.0
    cloth_modifier.settings.bending_stiffness = 1.0
    cloth_modifier.settings.pin_stiffness = 25.0
    cloth_modifier.collision_settings.use_collision = True
    cloth_modifier.collision_settings.collision_quality = 6
    cloth_modifier.collision_settings.distance_min = 0.005
    cloth_modifier.collision_settings.use_self_collision = True
    cloth_modifier.collision_settings.self_distance_min = 0.003
    cloth_modifier.collision_settings.self_friction = 5.0
    cloth_modifier.point_cache.frame_start = 1
    cloth_modifier.point_cache.frame_end = SIMULATION_END_FRAME

    return cloth_modifier


def create_shoulder_pin_group(
    shirt: bpy.types.Object,
    avatar: bpy.types.Object,
    cloth_modifier: bpy.types.ClothModifier,
) -> None:
    avatar_points = world_vertices(avatar)
    minimum_z = min(point.z for point in avatar_points)
    maximum_z = max(point.z for point in avatar_points)
    body_height = maximum_z - minimum_z
    center_x = (
        min(point.x for point in avatar_points)
        + max(point.x for point in avatar_points)
    ) / 2

    minimum_pin_z = minimum_z + body_height * 0.79
    maximum_pin_x_distance = body_height * 0.24
    pin_group = shirt.vertex_groups.get("Shoulder_Pin")

    if pin_group is None:
        pin_group = shirt.vertex_groups.new(name="Shoulder_Pin")

    pinned_vertex_indexes = []

    for vertex in shirt.data.vertices:
        world_coordinate = shirt.matrix_world @ vertex.co

        if (
            world_coordinate.z >= minimum_pin_z
            and abs(world_coordinate.x - center_x) <= maximum_pin_x_distance
        ):
            pinned_vertex_indexes.append(vertex.index)

    if not pinned_vertex_indexes:
        raise RuntimeError("셔츠에서 어깨 고정 정점을 찾지 못했습니다.")

    pin_group.add(
        pinned_vertex_indexes,
        1.0,
        "REPLACE",
    )
    cloth_modifier.settings.vertex_group_mass = pin_group.name

    print(
        f"SHIRT_PIN:vertices={len(pinned_vertex_indexes)}",
        flush=True,
    )


def evaluated_maximum_edge_length(object_item: bpy.types.Object) -> float:
    dependency_graph = bpy.context.evaluated_depsgraph_get()
    evaluated_object = object_item.evaluated_get(dependency_graph)
    evaluated_mesh = evaluated_object.to_mesh()
    world_matrix = evaluated_object.matrix_world
    maximum_length = 0.0

    try:
        for edge in evaluated_mesh.edges:
            start = world_matrix @ evaluated_mesh.vertices[edge.vertices[0]].co
            end = world_matrix @ evaluated_mesh.vertices[edge.vertices[1]].co
            maximum_length = max(maximum_length, (end - start).length)
    finally:
        evaluated_object.to_mesh_clear()

    return maximum_length


def simulate_cloth(shirt: bpy.types.Object) -> None:
    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = SIMULATION_END_FRAME
    scene.frame_set(1)
    initial_maximum_edge = evaluated_maximum_edge_length(shirt)
    maximum_allowed_edge = initial_maximum_edge * 1.8
    last_stable_frame = 1

    for frame in range(1, SIMULATION_END_FRAME + 1):
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        maximum_edge = evaluated_maximum_edge_length(shirt)

        if maximum_edge <= maximum_allowed_edge:
            last_stable_frame = frame
        else:
            print(
                "SHIRT_UNSTABLE:"
                f"frame={frame},"
                f"maximum_edge={maximum_edge:.6f},"
                f"allowed={maximum_allowed_edge:.6f}",
                flush=True,
            )
            break

        if frame % 10 == 0:
            progress = 35 + round(frame / SIMULATION_END_FRAME * 50)
            report_progress(progress, f"Cloth 시뮬레이션 {frame}/{SIMULATION_END_FRAME}")

    scene.frame_set(last_stable_frame)
    bpy.context.view_layer.update()

    print(
        "SHIRT_FINAL_FRAME:"
        f"frame={last_stable_frame},"
        f"maximum_edge={evaluated_maximum_edge_length(shirt):.6f}",
        flush=True,
    )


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

    template_body = bpy.data.objects.get("Template_Body")

    if template_body is None:
        raise RuntimeError("템플릿에서 Template_Body 객체를 찾을 수 없습니다.")

    report_progress(15, "개인 아바타를 불러오고 있습니다.")
    avatar = import_avatar(avatar_path)
    add_avatar_collision(avatar)
    cloth_modifier = configure_shirt_cloth(shirt)

    report_progress(25, "셔츠를 개인 체형의 표면에 맞추고 있습니다.")
    wrap_shirt_to_avatar(shirt, template_body, avatar)
    create_shoulder_pin_group(shirt, avatar, cloth_modifier)
    remove_object("Template_Body")

    report_progress(35, "Cloth 시뮬레이션을 시작합니다.")
    simulate_cloth(shirt)

    report_progress(90, "시뮬레이션 결과를 Mesh로 변환하고 있습니다.")
    export_object = create_evaluated_export_object(shirt)
    export_shirt(export_object, output_path)

    report_progress(100, f"셔츠 생성 완료: {output_path}")


if __name__ == "__main__":
    main()
