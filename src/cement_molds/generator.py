"""Core mold generation logic using build123d."""

from pathlib import Path
from typing import List
import math

from build123d import (
    BuildPart,
    BuildSketch,
    Plane,
    Text,
    extrude,
    export_stl,
    Rectangle,
    Part,
    Align,
    Location,
    loft,
    Face,
)
from .types import Mode


def generate_mold(
    letter: str,
    font: str,
    base_width: float,
    height: float,
    wall_thickness: float,
    draft_angle: float,
    mode: Mode,
    output_path: Path,
) -> List[Path]:
    """
    Generate letter mold(s) based on the specified mode.

    Returns list of generated file paths.
    """
    files_generated: List[Path] = []

    if mode in (Mode.POSITIVE, Mode.BOTH):
        positive_shape = _create_positive_with_draft(
            letter=letter,
            font=font,
            base_width=base_width,
            height=height,
            draft_angle=draft_angle,
        )

        positive_path = (
            output_path
            if mode == Mode.POSITIVE
            else _insert_suffix(output_path, "_positive")
        )
        if not positive_path.suffix:
            positive_path = positive_path.with_suffix(".stl")

        export_stl(positive_shape, str(positive_path))
        files_generated.append(positive_path)

    if mode in (Mode.NEGATIVE, Mode.BOTH):
        negative_shape = _create_negative_shape(
            letter=letter,
            font=font,
            base_width=base_width,
            height=height,
            wall_thickness=wall_thickness,
            draft_angle=draft_angle,
        )

        negative_path = (
            output_path
            if mode == Mode.NEGATIVE
            else _insert_suffix(output_path, "_negative")
        )
        if not negative_path.suffix:
            negative_path = negative_path.with_suffix(".stl")

        export_stl(negative_shape, str(negative_path))
        files_generated.append(negative_path)

    return files_generated


def _create_positive_with_draft(
    letter: str,
    font: str,
    base_width: float,
    height: float,
    draft_angle: float,
) -> Part:
    """Create positive shape with outer and inner loops drafted in opposite directions."""
    return _create_text_with_lofted_draft(
        letter=letter,
        font=font,
        base_width=base_width,
        height=height,
        draft_angle=draft_angle,
        outer_scale=1.0
        + 2.0 * math.tan(math.radians(draft_angle)) * height / base_width,
        inner_scale=1.0
        - 2.0 * math.tan(math.radians(draft_angle)) * height / base_width,
    )


def _create_inward_tapered_cavity(
    letter: str,
    font: str,
    base_width: float,
    height: float,
    draft_angle: float,
) -> Part:
    """Create cavity draft where outer and inner loops move in opposite directions."""
    return _create_text_with_lofted_draft(
        letter=letter,
        font=font,
        base_width=base_width,
        height=height,
        draft_angle=draft_angle,
        outer_scale=1.0
        + 2.0 * math.tan(math.radians(draft_angle)) * height / base_width,
        inner_scale=1.0
        - 2.0 * math.tan(math.radians(draft_angle)) * height / base_width,
    )


def _create_text_with_lofted_draft(
    letter: str,
    font: str,
    base_width: float,
    height: float,
    draft_angle: float,
    outer_scale: float,
    inner_scale: float,
) -> Part:
    """Create a text profile using lofted loops with opposite loop scaling."""
    font_path = str(font) if Path(font).exists() else None
    font_name = font if not Path(font).exists() else None

    if outer_scale <= 0.0 or inner_scale <= 0.0:
        raise ValueError(
            "Draft too steep for current base size/height. Reduce --angle or increase --base."
        )

    with BuildSketch(Plane.XY) as base_profile:
        Text(
            txt=letter,
            font_size=base_width,
            font_path=font_path,
            font=font_name,
            align=(Align.CENTER, Align.CENTER),
        )

    base_face = list(base_profile.sketch.faces())[0]

    # Preserve behavior for tiny angles by still running through loft path.
    top_outer_wire = base_face.outer_wire().scale(outer_scale)
    top_inner_wires = [wire.scale(inner_scale) for wire in base_face.inner_wires()]
    top_face = Face(top_outer_wire, top_inner_wires).move(Location((0, 0, height)))

    # Informative safety check for extremely aggressive angles.
    if draft_angle > 0.0 and (
        abs(outer_scale - 1.0) > 0.001 or abs(inner_scale - 1.0) > 0.001
    ):
        print(
            f"  Draft: {draft_angle}° → outer scale {outer_scale:.3f}, inner scale {inner_scale:.3f}"
        )

    with BuildPart() as part:
        loft((base_face, top_face))

    return part.part


def _create_negative_shape(
    letter: str,
    font: str,
    base_width: float,
    height: float,
    wall_thickness: float,
    draft_angle: float,
) -> Part:
    """Create the negative mold shape."""
    cavity = _create_inward_tapered_cavity(
        letter=letter,
        font=font,
        base_width=base_width,
        height=height,
        draft_angle=draft_angle,
    )

    draft_percent = 2.0 * math.tan(math.radians(draft_angle)) * height / base_width
    top_size = base_width * (1.0 + draft_percent)
    if top_size <= 0:
        raise ValueError("Draft/geometry produced a non-positive top size.")

    box_width = top_size + 2 * wall_thickness
    box_depth = top_size + 2 * wall_thickness
    box_height = height + wall_thickness

    with BuildPart() as mold:
        with BuildSketch(Plane.XY):
            Rectangle(box_width, box_depth)
        extrude(amount=box_height)

    cavity_moved = cavity.move(Location((0, 0, wall_thickness)))
    result = mold.part - cavity_moved

    return result


def _insert_suffix(path: Path, suffix: str) -> Path:
    """Insert a suffix before the file extension."""
    if path.suffix:
        return (
            path.with_suffix("")
            .with_name(f"{path.stem}{suffix}")
            .with_suffix(path.suffix)
        )
    else:
        return path.with_name(f"{path.name}{suffix}")
