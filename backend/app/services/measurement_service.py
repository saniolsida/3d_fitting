def calculate_pixel_scale(
    real_height_cm: float,
    segmentation: dict,
    image_name: str,
) -> dict:
    """실제 키와 실루엣 높이로 픽셀 비율을 계산한다."""

    if not segmentation.get("detected"):
        raise ValueError(f"{image_name} 사진에서 신체 실루엣을 찾을 수 없습니다.")
    bounding_box = segmentation.get("bounding_box")

    if bounding_box is None:
        raise ValueError(f"{image_name} 사진의 신체 경계를 계산할 수 없습니다.")

    if segmentation.get("touches_border"):
        raise ValueError(
            f"{image_name} 사진에서 신체 일부가 이미지 경계에 닿아 있습니다."
        )

    silhouette_height_pixels = bounding_box["height"]

    if silhouette_height_pixels <= 0:
        raise ValueError(f"{image_name} 사진의 신체 높이가 올바르지 않습니다.")

    cm_per_pixel = real_height_cm / silhouette_height_pixels

    pixels_per_cm = silhouette_height_pixels / real_height_cm

    return {
        "real_height_cm": real_height_cm,
        "silhouette_height_pixels": silhouette_height_pixels,
        "cm_per_pixel": cm_per_pixel,
        "pixels_per_cm": pixels_per_cm,
    }
